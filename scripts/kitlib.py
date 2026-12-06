"""Shared helpers for the Claude SEO + GEO kit scripts. Python 3.9+, standard library only.

- fetch(): polite HTTP GET with redirects recorded, gzip support and a size limit
- Robots: robots.txt parser and matcher following RFC 9309 (groups, longest match, * and $)
- PageParser: HTML parser that collects the on-page SEO signals the agents need
"""
import gzip
import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request
import zlib
from html.parser import HTMLParser

USER_AGENT = "Mozilla/5.0 (compatible; ClaudeSEOGEOKit/1.0; +https://github.com/iPand-AI/claude-seo-geo-kit)"
KIT_TOKEN = "ClaudeSEOGEOKit"
MAX_BYTES = 3_000_000


class _Recorder(urllib.request.HTTPRedirectHandler):
    """Records every redirect hop instead of hiding it."""

    def __init__(self):
        super().__init__()
        self.hops = []

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        self.hops.append({"status": code, "url": req.full_url, "to": newurl})
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def fetch(url, timeout=15, user_agent=USER_AGENT, method="GET", max_bytes=MAX_BYTES):
    """Returns a dict: url, final_url, status, headers (lowercase keys), body (str or None), bytes, ms, redirects, error."""
    rec = _Recorder()
    opener = urllib.request.build_opener(rec)
    req = urllib.request.Request(url, method=method, headers={
        "User-Agent": user_agent,
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,text/plain;q=0.8,*/*;q=0.5",
        "Accept-Encoding": "gzip, deflate",
        "Accept-Language": "en,fr;q=0.8,*;q=0.5",
    })
    t0 = time.time()
    out = {"url": url, "final_url": url, "status": None, "headers": {}, "body": None, "bytes": 0, "ms": None,
           "redirects": [], "error": None}
    try:
        resp = opener.open(req, timeout=timeout)
        status, headers = resp.status, resp.headers
        raw = resp.read(max_bytes + 1) if method != "HEAD" else b""
        final = resp.geturl()
    except urllib.error.HTTPError as e:
        status, headers, final = e.code, e.headers, e.geturl() or url
        try:
            raw = e.read(max_bytes + 1)
        except Exception:
            raw = b""
    except Exception as e:  # DNS, TLS, timeout, connection reset
        out["error"] = f"{type(e).__name__}: {e}"[:300]
        out["ms"] = int((time.time() - t0) * 1000)
        out["redirects"] = rec.hops
        return out
    out["ms"] = int((time.time() - t0) * 1000)
    out["status"] = status
    out["final_url"] = final
    out["redirects"] = rec.hops
    out["headers"] = {k.lower(): v for k, v in headers.items()} if headers else {}
    if len(raw) > max_bytes:
        out["error"] = f"body larger than {max_bytes} bytes, truncated"
        raw = raw[:max_bytes]
    enc = out["headers"].get("content-encoding", "").lower()
    try:
        if "gzip" in enc or raw[:2] == b"\x1f\x8b":
            raw = gzip.decompress(raw)
        elif "deflate" in enc:
            raw = zlib.decompress(raw)
    except Exception:
        pass
    out["bytes"] = len(raw)
    ctype = out["headers"].get("content-type", "")
    m = re.search(r"charset=([\w-]+)", ctype, re.I)
    charset = m.group(1) if m else None
    if not charset:
        m = re.search(rb'<meta[^>]+charset=["\']?([\w-]+)', raw[:4000], re.I)
        charset = m.group(1).decode("ascii", "ignore") if m else "utf-8"
    try:
        out["body"] = raw.decode(charset, errors="replace")
    except LookupError:
        out["body"] = raw.decode("utf-8", errors="replace")
    return out


def normalize_url(url):
    url = url.strip()
    if not re.match(r"^https?://", url, re.I):
        url = "https://" + url
    p = urllib.parse.urlsplit(url)
    path = p.path or "/"
    return urllib.parse.urlunsplit((p.scheme.lower(), p.netloc.lower(), path, p.query, ""))


def same_site(a, b):
    """Same host, ignoring a leading www."""
    ha = urllib.parse.urlsplit(a).netloc.lower().split(":")[0]
    hb = urllib.parse.urlsplit(b).netloc.lower().split(":")[0]
    return ha.removeprefix("www.") == hb.removeprefix("www.")


# ---------------------------------------------------------------- robots.txt (RFC 9309)

class Robots:
    def __init__(self, text, status=200):
        self.status = status
        self.groups = []      # list of (agents, rules) ; rules = [(allow: bool, path)]
        self.sitemaps = []
        self.raw = text or ""
        if text:
            self._parse(text)

    def _parse(self, text):
        agents, rules, last_was_agent = [], [], False
        for line in text.splitlines():
            line = line.split("#", 1)[0].strip()
            if ":" not in line:
                continue
            key, val = line.split(":", 1)
            key, val = key.strip().lower(), val.strip()
            if key == "user-agent":
                if not last_was_agent and (agents or rules):
                    self.groups.append((agents, rules))
                    agents, rules = [], []
                agents.append(val.lower())
                last_was_agent = True
            elif key in ("allow", "disallow"):
                if agents:
                    rules.append((key == "allow", val))
                last_was_agent = False
            elif key == "sitemap":
                self.sitemaps.append(val)
            else:
                last_was_agent = False if key != "crawl-delay" else last_was_agent
        if agents or rules:
            self.groups.append((agents, rules))

    def rules_for(self, token):
        """Rules that apply to a product token, and which group was used ('specific', '*' or 'none')."""
        t = token.lower()
        hit = [r for a, r in self.groups if t in a]
        if hit:
            return [x for r in hit for x in r], "specific"
        star = [r for a, r in self.groups if "*" in a]
        if star:
            return [x for r in star for x in r], "*"
        return [], "none"

    @staticmethod
    def _pattern(path):
        anchored = path.endswith("$")
        core = path[:-1] if anchored else path
        rx = "".join(".*" if ch == "*" else re.escape(ch) for ch in core)
        return re.compile("^" + rx + ("$" if anchored else ""))

    def allowed(self, token, url_or_path):
        """(allowed, matched_rule, group). Unreachable robots.txt (5xx) means everything is disallowed."""
        if self.status is not None and self.status >= 500:
            return False, "robots.txt unreachable (server error)", "none"
        if self.status is not None and 400 <= self.status < 500:
            return True, "no robots.txt", "none"
        p = urllib.parse.urlsplit(url_or_path)
        path = (p.path or "/") + (("?" + p.query) if p.query else "")
        if path == "/robots.txt":
            return True, None, "none"
        rules, group = self.rules_for(token)
        best = None
        for allow, rp in rules:
            if not rp:
                continue
            if self._pattern(rp).match(path):
                key = (len(rp), allow)  # longest match wins, allow wins a tie
                if best is None or key > best[0]:
                    best = (key, allow, rp)
        if best is None:
            return True, None, group
        return best[1], ("Allow: " if best[1] else "Disallow: ") + best[2], group


# ---------------------------------------------------------------- HTML

SKIP_TEXT = {"script", "style", "noscript", "template", "svg", "head"}
QUESTION_WORDS = re.compile(r"^(how|what|why|when|where|which|who|can|do|does|is|are|should|comment|pourquoi|quand|quel|quelle|quels|quelles|qui|combien|est-ce|faut-il|où|wie|was|warum|qué|cómo|cuál|por qué)\b", re.I)


class PageParser(HTMLParser):
    def __init__(self, base_url):
        super().__init__(convert_charrefs=True)
        self.base = base_url
        self.title = None
        self._in_title = False
        self.meta = {}
        self.links_rel = []
        self.headings = []         # (level, text)
        self._hstack = None
        self.lang = None
        self.links = []            # (absolute url, nofollow, anchor text)
        self._a = None
        self.images = []           # (src, has_alt, alt_text)
        self.jsonld_raw = []
        self._in_jsonld = False
        self._buf = []
        self._skip = 0
        self.text_parts = []
        self.counts = {"ul": 0, "ol": 0, "table": 0, "form": 0, "iframe": 0, "video": 0}

    def handle_starttag(self, tag, attrs):
        a = {k.lower(): (v or "") for k, v in attrs}
        if tag == "html" and a.get("lang"):
            self.lang = a["lang"]
        if tag in SKIP_TEXT and not (tag == "head"):
            self._skip += 1
        if tag == "title" and self.title is None:
            self._in_title, self._buf = True, []
        elif tag == "meta":
            name = (a.get("name") or a.get("property") or a.get("http-equiv") or "").lower()
            if name and name not in self.meta:
                self.meta[name] = a.get("content", "")
            if a.get("charset"):
                self.meta.setdefault("charset", a["charset"])
        elif tag == "link":
            self.links_rel.append({"rel": a.get("rel", "").lower(), "href": urllib.parse.urljoin(self.base, a.get("href", "")),
                                   "hreflang": a.get("hreflang"), "type": a.get("type")})
        elif tag in ("h1", "h2", "h3"):
            self._hstack, self._buf = tag, []
        elif tag == "a":
            href = a.get("href", "").strip()
            if href and not href.startswith(("#", "javascript:", "mailto:", "tel:", "data:")):
                self._a = [urllib.parse.urljoin(self.base, href).split("#")[0], "nofollow" in a.get("rel", "").lower(), []]
        elif tag == "img":
            src = a.get("src") or a.get("data-src") or ""
            self.images.append((urllib.parse.urljoin(self.base, src), "alt" in a, a.get("alt", "").strip()))
        elif tag == "script" and a.get("type", "").lower() == "application/ld+json":
            self._in_jsonld, self._buf = True, []
        if tag in self.counts:
            self.counts[tag] += 1

    def handle_endtag(self, tag):
        if tag in SKIP_TEXT and tag != "head" and self._skip:
            self._skip -= 1
        if tag == "title" and self._in_title:
            self.title = " ".join("".join(self._buf).split())
            self._in_title = False
        elif tag in ("h1", "h2", "h3") and self._hstack == tag:
            self.headings.append((int(tag[1]), " ".join("".join(self._buf).split())))
            self._hstack = None
        elif tag == "a" and self._a:
            self._a[2] = " ".join("".join(self._a[2]).split())
            self.links.append(tuple(self._a))
            self._a = None
        elif tag == "script" and self._in_jsonld:
            self.jsonld_raw.append("".join(self._buf))
            self._in_jsonld = False

    def handle_data(self, data):
        if self._in_title or self._hstack or self._in_jsonld:
            self._buf.append(data)
        if self._a is not None:
            self._a[2].append(data)
        if not self._skip and not self._in_title and not self._in_jsonld:
            self.text_parts.append(data)

    # ---- derived values
    def jsonld_types(self):
        types, errors, dates = [], 0, {}

        def walk(x):
            if isinstance(x, dict):
                t = x.get("@type")
                if isinstance(t, str):
                    types.append(t)
                elif isinstance(t, list):
                    types.extend(str(i) for i in t)
                for k in ("datePublished", "dateModified"):
                    if k in x and isinstance(x[k], str):
                        dates.setdefault(k, x[k])
                for v in x.values():
                    walk(v)
            elif isinstance(x, list):
                for v in x:
                    walk(v)
        for raw in self.jsonld_raw:
            try:
                walk(json.loads(raw))
            except Exception:
                errors += 1
        return sorted(set(types)), errors, dates

    def visible_text(self):
        return " ".join(" ".join(self.text_parts).split())

    def word_count(self):
        return len(re.findall(r"\w+", self.visible_text()))
