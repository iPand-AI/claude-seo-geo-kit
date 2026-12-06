#!/usr/bin/env python3
"""SEO scan of a website: crawls up to N pages (sitemap first, then links) and checks the on-page basics.

Usage:
  python3 scripts/seo_scan.py https://example.com [--max-pages 50] [--delay 0.5] [--check-links 50] [--out reports]

Writes reports/scan-<host>-<date>.json (every page, every signal) and reports/scan-<host>-<date>.md (summary and issues).
Respects robots.txt, waits between requests, reads only public pages. Python 3.9+, standard library only.
"""
import argparse
import collections
import datetime as dt
import json
import os
import re
import sys
import time
import urllib.parse
import xml.etree.ElementTree as ET

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kitlib import KIT_TOKEN, USER_AGENT, PageParser, QUESTION_WORDS, Robots, fetch, normalize_url, same_site  # noqa: E402

SEVERITY = {"critical": 0, "high": 1, "medium": 2, "low": 3}


def sitemap_urls(robots, root, ua, limit, log):
    """URLs from the sitemaps declared in robots.txt, or /sitemap.xml and /sitemap_index.xml."""
    todo = list(dict.fromkeys(robots.sitemaps)) or [urllib.parse.urljoin(root, "/sitemap.xml"), urllib.parse.urljoin(root, "/sitemap_index.xml")]
    seen, urls, read = set(), [], []
    while todo and len(seen) < 15 and len(urls) < limit * 20:
        sm = todo.pop(0)
        if sm in seen:
            continue
        seen.add(sm)
        r = fetch(sm, user_agent=ua)
        if r["status"] != 200 or not r["body"]:
            log.append(f"sitemap {sm}: {r['status'] or r['error']}")
            continue
        try:
            tree = ET.fromstring(r["body"].encode("utf-8", "ignore"))
        except ET.ParseError as e:
            log.append(f"sitemap {sm}: XML error {e}")
            continue
        tag = tree.tag.split("}")[-1]
        locs = [el.text.strip() for el in tree.iter() if el.tag.split("}")[-1] == "loc" and el.text]
        read.append({"url": sm, "type": tag, "entries": len(locs)})
        if tag == "sitemapindex":
            todo.extend(locs)
        else:
            urls.extend(locs)
    return list(dict.fromkeys(urls)), read


def analyze(url, r, robots_ok, in_sitemap):
    p = PageParser(r["final_url"])
    ctype = r["headers"].get("content-type", "")
    is_html = "html" in ctype.lower() or (r["body"] or "").lstrip()[:15].lower().startswith(("<!doctype", "<html"))
    page = {"url": url, "final_url": r["final_url"], "status": r["status"], "error": r["error"], "ms": r["ms"], "bytes": r["bytes"],
            "content_type": ctype, "redirects": r["redirects"], "in_sitemap": in_sitemap, "robots_allowed": robots_ok,
            "x_robots_tag": r["headers"].get("x-robots-tag"), "last_modified": r["headers"].get("last-modified")}
    if not (r["status"] == 200 and is_html and r["body"]):
        return page, p
    try:
        p.feed(r["body"])
    except Exception as e:  # malformed HTML: keep what was parsed
        page["parse_error"] = str(e)[:200]
    canon = next((l["href"] for l in p.links_rel if "canonical" in l["rel"].split()), None)
    hreflang = [{"lang": l["hreflang"], "href": l["href"]} for l in p.links_rel if "alternate" in l["rel"].split() and l["hreflang"]]
    types, jsonld_errors, dates = p.jsonld_types()
    h1 = [t for lvl, t in p.headings if lvl == 1]
    h2 = [t for lvl, t in p.headings if lvl == 2]
    internal = sorted({u for u, nf, _ in p.links if u.startswith("http") and same_site(u, r["final_url"])})
    external = sorted({u for u, nf, _ in p.links if u.startswith("http") and not same_site(u, r["final_url"])})
    imgs_no_alt = [src for src, has_alt, alt in p.images if not has_alt]
    page.update({
        "title": p.title, "title_len": len(p.title or ""),
        "meta_description": p.meta.get("description"), "description_len": len(p.meta.get("description") or ""),
        "meta_robots": p.meta.get("robots"), "canonical": canon, "lang": p.lang, "viewport": bool(p.meta.get("viewport")),
        "h1": h1, "h2": h2[:15], "h2_count": len(h2),
        "question_headings": [t for lvl, t in p.headings if lvl in (2, 3) and (t.endswith("?") or QUESTION_WORDS.match(t))][:10],
        "word_count": p.word_count(), "lists": p.counts["ul"] + p.counts["ol"], "tables": p.counts["table"],
        "images": len(p.images), "images_without_alt": len(imgs_no_alt), "images_without_alt_examples": imgs_no_alt[:5],
        "internal_links": len(internal), "external_links": len(external), "internal_link_targets": internal,
        "nofollow_links": sum(1 for _, nf, _ in p.links if nf),
        "jsonld_types": types, "jsonld_errors": jsonld_errors, "dates": dates,
        "og_title": p.meta.get("og:title"), "og_description": p.meta.get("og:description"), "og_image": p.meta.get("og:image"),
        "twitter_card": p.meta.get("twitter:card"), "author": p.meta.get("author"), "hreflang": hreflang,
    })
    return page, p


def issues_for(page, root):
    out = []

    def add(sev, code, msg):
        out.append({"severity": sev, "code": code, "url": page["url"], "message": msg})
    st = page["status"]
    if not page["robots_allowed"]:
        if page["in_sitemap"]:
            add("high", "sitemap_blocked", "URL in the sitemap but blocked by robots.txt")
        return out
    if page.get("error") and st is None:
        add("critical", "unreachable", f"page unreachable ({page['error']})")
        return out
    if st and st >= 500:
        add("critical", "server_error", f"HTTP {st}")
    elif st and st >= 400:
        add("critical" if page["in_sitemap"] else "high", "not_found", f"HTTP {st}" + (" for a URL listed in the sitemap" if page["in_sitemap"] else ""))
    if page["redirects"] and page["in_sitemap"]:
        add("medium", "sitemap_redirect", f"sitemap URL redirects to {page['final_url']}")
    if st != 200 or "title_len" not in page:
        return out
    robots_meta = (page.get("meta_robots") or "").lower() + " " + (page.get("x_robots_tag") or "").lower()
    if "noindex" in robots_meta:
        add("critical" if page["in_sitemap"] else "medium", "noindex", "noindex" + (" on a URL listed in the sitemap" if page["in_sitemap"] else ""))
    if not page["title"]:
        add("high", "title_missing", "no <title>")
    elif page["title_len"] > 65:
        add("low", "title_long", f"title of {page['title_len']} characters, likely cut in results")
    elif page["title_len"] < 20:
        add("low", "title_short", f"title of {page['title_len']} characters")
    if not page["meta_description"]:
        add("medium", "description_missing", "no meta description")
    elif page["description_len"] > 165:
        add("low", "description_long", f"meta description of {page['description_len']} characters")
    elif page["description_len"] < 60:
        add("low", "description_short", f"meta description of {page['description_len']} characters")
    if not page["h1"]:
        add("high", "h1_missing", "no H1")
    elif len(page["h1"]) > 1:
        add("low", "h1_multiple", f"{len(page['h1'])} H1")
    can = page.get("canonical")
    if not can:
        add("low", "canonical_missing", "no canonical tag")
    elif normalize_url(can).rstrip("/") != normalize_url(page["final_url"]).rstrip("/"):
        add("medium", "canonical_other", f"canonical points to {can}")
    if page["word_count"] < 250:
        add("medium", "thin_content", f"{page['word_count']} words of visible text (content rendered by JavaScript is not seen)")
    if page["images_without_alt"]:
        add("medium", "img_alt_missing", f"{page['images_without_alt']} image(s) without alt attribute")
    if not page["jsonld_types"]:
        add("low", "no_structured_data", "no JSON-LD structured data")
    if page["jsonld_errors"]:
        add("medium", "jsonld_invalid", f"{page['jsonld_errors']} JSON-LD block(s) that do not parse")
    if not page["lang"]:
        add("low", "lang_missing", "no lang attribute on <html>")
    if not page["viewport"]:
        add("medium", "viewport_missing", "no meta viewport (mobile)")
    if page["ms"] and page["ms"] > 2500:
        add("medium", "slow", f"HTML served in {page['ms']} ms")
    if not page.get("og_title") or not page.get("og_image"):
        add("low", "open_graph", "Open Graph title or image missing (link previews)")
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("url")
    ap.add_argument("--max-pages", type=int, default=50)
    ap.add_argument("--delay", type=float, default=0.5, help="seconds between requests")
    ap.add_argument("--check-links", type=int, default=50, help="internal link targets checked beyond the crawled pages")
    ap.add_argument("--timeout", type=int, default=15)
    ap.add_argument("--user-agent", default=USER_AGENT)
    ap.add_argument("--out", default="reports")
    a = ap.parse_args()
    a.max_pages = max(1, min(a.max_pages, 500))
    start = normalize_url(a.url)
    host = urllib.parse.urlsplit(start).netloc
    root = f"{urllib.parse.urlsplit(start).scheme}://{host}/"
    t0 = time.time()
    log = []

    rr = fetch(urllib.parse.urljoin(root, "/robots.txt"), user_agent=a.user_agent, timeout=a.timeout)
    robots = Robots(rr["body"] if rr["status"] == 200 else "", status=rr["status"] if rr["status"] else 500)
    if rr["status"] is None:
        log.append(f"robots.txt unreachable: {rr['error']}")
    token = KIT_TOKEN if robots.rules_for(KIT_TOKEN)[1] == "specific" else "*"
    sm_urls, sm_read = sitemap_urls(robots, root, a.user_agent, a.max_pages, log)
    sm_set = set(sm_urls)
    # Order: the start page, then the pages it links to (main navigation), then the sitemap, then deeper links.
    queue = [start]
    later = [u for u in sm_urls if same_site(u, start)]
    pages, parsed, seen, blocked = [], {}, set(), []
    while (queue or later) and len(pages) < a.max_pages:
        if not queue:
            queue, later = later, []
        u = queue.pop(0)
        if u in seen:
            continue
        seen.add(u)
        ok, rule, _ = robots.allowed(token, u)
        if not ok:
            blocked.append({"url": u, "rule": rule})
            if u in sm_set:
                pages.append({"url": u, "status": None, "error": "not crawled: blocked by robots.txt", "redirects": [], "in_sitemap": True,
                              "robots_allowed": False, "final_url": u, "ms": None, "bytes": 0})
            continue
        r = fetch(u, timeout=a.timeout, user_agent=a.user_agent)
        page, p = analyze(u, r, True, u in sm_set)
        pages.append(page)
        found = [t for t in page.get("internal_link_targets", []) if t not in seen and same_site(t, start)
                 and not re.search(r"\.(jpe?g|png|gif|webp|svg|pdf|zip|mp4|css|js|ico|xml)(\?|$)", t, re.I)]
        if len(pages) == 1:
            queue = found + queue          # pages linked from the start page come first
        else:
            later.extend(found)
        time.sleep(a.delay)

    # broken internal links: targets found in pages but not crawled
    crawled = {p_["url"]: p_ for p_ in pages}
    crawled.update({p_["final_url"]: p_ for p_ in pages})
    linked_from = collections.defaultdict(list)
    for p_ in pages:
        for t in p_.get("internal_link_targets", []):
            linked_from[t].append(p_["url"])
    extra = [t for t in linked_from if t not in crawled and robots.allowed(token, t)[0]
             and not re.search(r"\.(jpe?g|png|gif|webp|svg|pdf|zip|mp4|css|js|ico)(\?|$)", t, re.I)][:a.check_links]
    link_checks = []
    for t in extra:
        r = fetch(t, timeout=a.timeout, user_agent=a.user_agent, method="HEAD")
        if r["status"] in (405, 501) or r["status"] is None:
            r = fetch(t, timeout=a.timeout, user_agent=a.user_agent)
        link_checks.append({"url": t, "status": r["status"], "error": r["error"], "final_url": r["final_url"]})
        time.sleep(a.delay)

    issues = []
    for p_ in pages:
        issues += issues_for(p_, root)
    for lc in link_checks:
        if lc["status"] is None or lc["status"] >= 400:
            for src in linked_from[lc["url"]][:3]:
                issues.append({"severity": "high", "code": "broken_link", "url": src, "message": f"links to {lc['url']} ({lc['status'] or lc['error']})"})
    for p_ in pages:
        if p_.get("status") and p_["status"] >= 400:
            for src in linked_from.get(p_["url"], [])[:3]:
                issues.append({"severity": "high", "code": "broken_link", "url": src, "message": f"links to {p_['url']} (HTTP {p_['status']})"})
    ok_pages = [p_ for p_ in pages if p_.get("title_len") is not None]
    for field, code, label in (("title", "title_duplicate", "title"), ("meta_description", "description_duplicate", "meta description")):
        groups = collections.defaultdict(list)
        for p_ in ok_pages:
            if p_.get(field):
                groups[p_[field].strip().lower()].append(p_["url"])
        for v, us in groups.items():
            if len(us) > 1:
                issues.append({"severity": "medium", "code": code, "url": us[0], "message": f"same {label} on {len(us)} pages: {', '.join(us[:4])}"})
    issues.sort(key=lambda i: (SEVERITY[i["severity"]], i["code"], i["url"]))

    counts = collections.Counter(i["severity"] for i in issues)
    by_code = collections.Counter(i["code"] for i in issues)
    summary = {
        "pages_crawled": len([p_ for p_ in pages if p_.get("status")]), "pages_ok": len(ok_pages),
        "sitemap_urls": len(sm_urls), "blocked_by_robots": len(blocked), "link_targets_checked": len(link_checks),
        "issues": dict(counts), "issues_by_code": dict(by_code.most_common()),
        "pages_with_jsonld": sum(1 for p_ in ok_pages if p_["jsonld_types"]),
        "jsonld_types": dict(collections.Counter(t for p_ in ok_pages for t in p_["jsonld_types"]).most_common(15)),
        "median_ms": sorted(p_["ms"] for p_ in ok_pages)[len(ok_pages) // 2] if ok_pages else None,
        "pages_with_question_headings": sum(1 for p_ in ok_pages if p_["question_headings"]),
        "duration_s": round(time.time() - t0, 1),
    }
    stamp = dt.datetime.now().strftime("%Y-%m-%d-%H%M")
    os.makedirs(a.out, exist_ok=True)
    base = os.path.join(a.out, f"scan-{host.replace(':', '_')}-{stamp}")
    data = {"tool": "claude-seo-geo-kit/seo_scan.py", "site": root, "start_url": start, "scanned_at": dt.datetime.now().astimezone().isoformat(timespec="seconds"),
            "user_agent": a.user_agent, "robots_txt": {"status": rr["status"], "group_used": token, "sitemaps": robots.sitemaps},
            "sitemaps_read": sm_read, "summary": summary, "issues": issues, "pages": pages, "link_checks": link_checks,
            "blocked_by_robots": blocked[:100], "log": log}
    with open(base + ".json", "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)

    md = [f"# SEO scan of {root}", "", f"Scanned on {data['scanned_at']} with seo_scan.py, {summary['pages_crawled']} pages read in {summary['duration_s']} s.", "",
          "## Summary", "",
          f"- Pages read: {summary['pages_crawled']} (HTML pages analyzed: {summary['pages_ok']})",
          f"- URLs in the sitemap: {summary['sitemap_urls']}" + ("" if sm_read else " (no sitemap found)"),
          f"- Blocked by robots.txt for this crawler: {summary['blocked_by_robots']}",
          f"- Pages with structured data (JSON-LD): {summary['pages_with_jsonld']} of {summary['pages_ok']}",
          f"- Pages with question-style headings: {summary['pages_with_question_headings']} of {summary['pages_ok']}",
          f"- Median HTML response time: {summary['median_ms']} ms",
          f"- Issues: " + ", ".join(f"{k} {counts.get(k, 0)}" for k in SEVERITY), "", "## Issues by type", ""]
    for code, n in by_code.most_common():
        ex = [i for i in issues if i["code"] == code]
        md.append(f"- **{code}** ({ex[0]['severity']}): {n}. Example: {ex[0]['url']}, {ex[0]['message']}")
    md += ["", "## Pages", "", "| URL | Status | Title (chars) | H1 | Words | JSON-LD |", "|---|---|---|---|---|---|"]
    for p_ in pages[:200]:
        md.append(f"| {p_['url']} | {p_.get('status') or p_.get('error')} | {p_.get('title_len', '')} | {len(p_.get('h1', []))} | {p_.get('word_count', '')} | {', '.join(p_.get('jsonld_types', [])[:3])} |")
    md += ["", "Limits: pages built only by JavaScript are seen as their raw HTML. Speed is the HTML response time from this machine, not Core Web Vitals."]
    with open(base + ".md", "w", encoding="utf-8") as f:
        f.write("\n".join(md) + "\n")

    print(f"Scan done: {summary['pages_crawled']} pages · issues " + " · ".join(f"{k} {counts.get(k, 0)}" for k in SEVERITY))
    print(f"Top issue types: {dict(by_code.most_common(8))}")
    print(f"Report: {base}.md")
    print(f"Data: {base}.json")


if __name__ == "__main__":
    main()
