#!/usr/bin/env python3
"""Which AI bots can read a website? Checks robots.txt bot by bot, llms.txt, and the AI-related signals of a page.

Usage:
  python3 scripts/ai_robots.py https://example.com [--page /pricing] [--out reports]

Writes reports/ai-robots-<host>-<date>.json and .md. Python 3.9+, standard library only.
Bot names and roles come from each company's documentation (links in the report). Check them again if a report is old:
AI companies add and rename bots.
"""
import argparse
import datetime as dt
import json
import os
import re
import sys
import urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kitlib import USER_AGENT, PageParser, Robots, fetch, normalize_url  # noqa: E402

# token, company, role, what it decides, documentation
BOTS = [
    ("OAI-SearchBot", "OpenAI", "search", "being shown and cited in ChatGPT search answers", "https://developers.openai.com/api/docs/bots"),
    ("ChatGPT-User", "OpenAI", "on demand", "ChatGPT opening a page when a user asks (robots.txt may not apply)", "https://developers.openai.com/api/docs/bots"),
    ("GPTBot", "OpenAI", "training", "use of the content to train OpenAI models", "https://developers.openai.com/api/docs/bots"),
    ("Claude-SearchBot", "Anthropic", "search", "indexing for Claude's search", "https://support.claude.com/en/articles/8896518"),
    ("Claude-User", "Anthropic", "on demand", "Claude fetching a page when a user asks", "https://support.claude.com/en/articles/8896518"),
    ("ClaudeBot", "Anthropic", "training", "use of the content to train Anthropic models", "https://support.claude.com/en/articles/8896518"),
    ("PerplexityBot", "Perplexity", "search", "being surfaced and linked in Perplexity answers", "https://docs.perplexity.ai/docs/resources/perplexity-crawlers"),
    ("Perplexity-User", "Perplexity", "on demand", "Perplexity opening a page when a user asks (generally ignores robots.txt)", "https://docs.perplexity.ai/docs/resources/perplexity-crawlers"),
    ("Googlebot", "Google", "search", "Google Search, AI Overviews and AI Mode included", "https://developers.google.com/search/docs/appearance/ai-features"),
    ("Google-Extended", "Google", "training", "Gemini training and grounding outside Search (a robots.txt token, not a crawler)", "https://developers.google.com/crawling/docs/google-extended"),
    ("Bingbot", "Microsoft", "search", "Bing search, which Microsoft Copilot answers rely on (AI preferences are set in Bing Webmaster Tools)", "https://www.bing.com/webmasters/help/new-ai-preferences-2t1cc16d"),
    ("Applebot-Extended", "Apple", "training", "use of the content for Apple's AI models (a robots.txt token)", "https://support.apple.com/119829"),
    ("meta-externalagent", "Meta", "training", "Meta's crawler for AI training and product indexing", "https://developers.facebook.com/docs/sharing/webmasters/web-crawlers"),
    ("CCBot", "Common Crawl", "training", "the open Common Crawl dataset, used to train many AI models", "https://commoncrawl.org/ccbot"),
]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("url")
    ap.add_argument("--page", default=None, help="path or URL of a page to test as well (default: the URL given)")
    ap.add_argument("--timeout", type=int, default=15)
    ap.add_argument("--out", default="reports")
    a = ap.parse_args()
    start = normalize_url(a.url)
    sp = urllib.parse.urlsplit(start)
    root = f"{sp.scheme}://{sp.netloc}/"
    page_url = urllib.parse.urljoin(root, a.page) if a.page else start

    rr = fetch(urllib.parse.urljoin(root, "/robots.txt"), timeout=a.timeout)
    status = rr["status"] if rr["status"] else 500
    robots = Robots(rr["body"] if rr["status"] == 200 else "", status=status)
    if rr["status"] == 200:
        robots_state = "found"
    elif rr["status"] and 400 <= rr["status"] < 500:
        robots_state = f"none (HTTP {rr['status']}): every bot may crawl"
    else:
        robots_state = f"unreachable ({rr['status'] or rr['error']}): bots treat the whole site as blocked"

    rows = []
    for token, company, role, decides, doc in BOTS:
        ok_root, rule_root, group = robots.allowed(token, root)
        ok_page, rule_page, _ = robots.allowed(token, page_url)
        rules, _ = robots.rules_for(token)
        partial = ok_root and any(not allow and rp for allow, rp in rules)
        state = "blocked" if not ok_root else ("partly blocked" if partial else "allowed")
        rows.append({"bot": token, "company": company, "role": role, "decides": decides, "state": state,
                     "group": {"specific": f"its own group ({token})", "*": "the * group", "none": "no rule"}[group],
                     "rule": rule_root, "page_allowed": ok_page, "page_rule": rule_page, "doc": doc})

    llms = {}
    for path in ("/llms.txt", "/llms-full.txt"):
        r = fetch(urllib.parse.urljoin(root, path), timeout=a.timeout)
        body = r["body"] or ""
        is_text = r["status"] == 200 and "html" not in r["headers"].get("content-type", "").lower()
        llms[path] = {"status": r["status"], "found": bool(is_text and body.strip()), "bytes": r["bytes"] if is_text else 0,
                      "first_line": body.strip().splitlines()[0][:120] if is_text and body.strip() else None}

    pr = fetch(page_url, timeout=a.timeout)
    page = {"url": page_url, "status": pr["status"], "error": pr["error"], "x_robots_tag": pr["headers"].get("x-robots-tag")}
    if pr["status"] == 200 and pr["body"]:
        p = PageParser(pr["final_url"])
        try:
            p.feed(pr["body"])
        except Exception:
            pass
        types, errs, dates = p.jsonld_types()
        same_as = len(re.findall(r'"sameAs"', pr["body"]))
        page.update({"meta_robots": p.meta.get("robots"), "jsonld_types": types, "jsonld_errors": errs, "dates": dates,
                     "has_sameAs": same_as > 0, "title": p.title, "lang": p.lang, "word_count": p.word_count(),
                     "about_or_contact_links": sorted({u for u, _, t in p.links if re.search(r"about|a-propos|qui-sommes|contact|team|equipe", u + " " + t, re.I)})[:8]})

    stamp = dt.datetime.now().strftime("%Y-%m-%d-%H%M")
    os.makedirs(a.out, exist_ok=True)
    base = os.path.join(a.out, f"ai-robots-{sp.netloc.replace(':', '_')}-{stamp}")
    data = {"tool": "claude-seo-geo-kit/ai_robots.py", "site": root, "checked_at": dt.datetime.now().astimezone().isoformat(timespec="seconds"),
            "robots_txt": {"state": robots_state, "status": rr["status"], "sitemaps": robots.sitemaps}, "bots": rows, "llms_txt": llms, "page": page}
    with open(base + ".json", "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)

    md = [f"# Which AI bots can read {root}", "", f"Checked on {data['checked_at']} with ai_robots.py. robots.txt: {robots_state}.", "",
          "| Bot | Company | Role | robots.txt | Rule that applies | Decides |", "|---|---|---|---|---|---|"]
    for r in rows:
        md.append(f"| {r['bot']} | {r['company']} | {r['role']} | {r['state']} | {r['rule'] or 'none'} ({r['group']}) | {r['decides']} |")
    if page_url != root:
        md += ["", f"Page tested: {page_url}"] + [f"- {r['bot']}: {'allowed' if r['page_allowed'] else 'blocked'} ({r['page_rule'] or 'no rule'})" for r in rows]
    md += ["", "## llms.txt", ""] + [f"- {k}: {'found, ' + str(v['bytes']) + ' bytes' if v['found'] else 'not found (HTTP ' + str(v['status']) + ')'}" for k, v in llms.items()]
    md += ["", "## Page signals", "", f"- URL: {page_url} (HTTP {page['status'] or page['error']})",
           f"- Meta robots: {page.get('meta_robots') or 'none'}, X-Robots-Tag: {page.get('x_robots_tag') or 'none'}",
           f"- JSON-LD types: {', '.join(page.get('jsonld_types') or []) or 'none'}" + (f" ({page['jsonld_errors']} block(s) do not parse)" if page.get('jsonld_errors') else ""),
           f"- sameAs links to official profiles: {'yes' if page.get('has_sameAs') else 'no'}",
           f"- About or contact links found: {len(page.get('about_or_contact_links') or [])}", "",
           "Reminder: being readable is not being cited. Search bots decide whether a page can be cited, training bots only decide training."]
    with open(base + ".md", "w", encoding="utf-8") as f:
        f.write("\n".join(md) + "\n")

    print(f"robots.txt: {robots_state}")
    for r in rows:
        print(f"{r['bot']:<19}{r['state']:<17}{r['company']} {r['role']}")
    print(f"{'llms.txt':<19}{'found' if llms['/llms.txt']['found'] else 'not found'}")
    print(f"Report: {base}.md")
    print(f"Data: {base}.json")


if __name__ == "__main__":
    main()
