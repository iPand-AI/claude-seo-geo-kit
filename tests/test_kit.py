"""Tests of the kit scripts. Run from the kit folder:  python3 -m unittest discover -s tests -v

They serve tests/fixture-site on http://127.0.0.1:8765 (a fictional shop) and run both scripts against it.
No network access is needed.
"""
import functools
import glob
import http.server
import json
import os
import subprocess
import sys
import tempfile
import threading
import unittest

KIT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(KIT, "scripts"))
from kitlib import Robots  # noqa: E402

PORT = 8765
SITE = f"http://127.0.0.1:{PORT}"


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def serve():
    handler = functools.partial(Quiet, directory=os.path.join(KIT, "tests", "fixture-site"))
    httpd = http.server.ThreadingHTTPServer(("127.0.0.1", PORT), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


class RobotsRules(unittest.TestCase):
    TXT = """
User-agent: GPTBot
User-agent: ClaudeBot
Disallow: /

User-agent: OAI-SearchBot
Allow: /

User-agent: *
Disallow: /private/
Allow: /private/public-note.html
Disallow: /*.pdf$
Disallow: /search?

user-agent: googlebot
disallow: /tmp
user-agent: GoogleBot-News
disallow: /news-only
"""

    def setUp(self):
        self.r = Robots(self.TXT)

    def test_specific_groups(self):
        self.assertFalse(self.r.allowed("GPTBot", "/")[0])
        self.assertFalse(self.r.allowed("ClaudeBot", "/blog")[0])
        self.assertTrue(self.r.allowed("OAI-SearchBot", "/private/x")[0], "its own group wins over *")

    def test_star_group_and_longest_match(self):
        self.assertFalse(self.r.allowed("PerplexityBot", "/private/secret.html")[0])
        self.assertTrue(self.r.allowed("PerplexityBot", "/private/public-note.html")[0], "longer Allow wins")
        self.assertTrue(self.r.allowed("PerplexityBot", "/blog/post")[0])

    def test_wildcards_and_anchor(self):
        self.assertFalse(self.r.allowed("Claude-SearchBot", "/files/report.pdf")[0])
        self.assertTrue(self.r.allowed("Claude-SearchBot", "/files/report.pdf?x=1")[0], "$ anchors the end")
        self.assertFalse(self.r.allowed("Claude-SearchBot", "/search?q=mugs")[0])

    def test_case_and_group_lines(self):
        self.assertFalse(self.r.allowed("Googlebot", "/tmp/file")[0], "user-agent and rules are case-insensitive")
        self.assertTrue(self.r.allowed("Googlebot", "/news-only")[0], "a new user-agent after rules starts a new group")

    def test_robots_txt_always_allowed(self):
        self.assertTrue(self.r.allowed("GPTBot", "/robots.txt")[0])

    def test_status_codes(self):
        self.assertTrue(Robots("", status=404).allowed("GPTBot", "/")[0], "no robots.txt: everything allowed")
        self.assertFalse(Robots("", status=503).allowed("GPTBot", "/")[0], "server error: everything disallowed")

    def test_allow_wins_a_tie(self):
        r = Robots("User-agent: *\nDisallow: /page\nAllow: /page\n")
        self.assertTrue(r.allowed("AnyBot", "/page")[0])

    def test_empty_disallow(self):
        self.assertTrue(Robots("User-agent: *\nDisallow:\n").allowed("AnyBot", "/x")[0])


class Scripts(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.httpd = serve()
        cls.out = tempfile.mkdtemp()

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()

    def run_script(self, name, *args):
        p = subprocess.run([sys.executable, os.path.join(KIT, "scripts", name), *args, "--out", self.out],
                           capture_output=True, text=True, timeout=120)
        self.assertEqual(p.returncode, 0, p.stderr)
        return p.stdout

    def latest(self, prefix):
        files = sorted(glob.glob(os.path.join(self.out, prefix + "*.json")))
        self.assertTrue(files, "no report written")
        with open(files[-1], encoding="utf-8") as f:
            return json.load(f), files[-1].replace(".json", ".md")

    def test_seo_scan(self):
        out = self.run_script("seo_scan.py", SITE, "--max-pages", "20", "--delay", "0")
        self.assertIn("Report:", out)
        d, md = self.latest("scan-")
        self.assertTrue(os.path.exists(md))
        pages = {p["url"]: p for p in d["pages"]}
        codes = {(i["code"], i["url"]) for i in d["issues"]}
        home = pages[SITE + "/"]
        self.assertEqual(home["status"], 200)
        self.assertIn("Organization", home["jsonld_types"])
        self.assertEqual(home["h1"], ["Handmade ceramic mugs"])
        self.assertNotIn("not text", " ".join(home.get("h2", [])))
        self.assertIn("Why choose a handmade mug?", home["question_headings"])
        post = pages[SITE + "/blog/post.html"]
        self.assertEqual(set(post["jsonld_types"]), {"Article", "FAQPage"})
        self.assertEqual(post["jsonld_errors"], 1)
        self.assertEqual(post["dates"].get("dateModified"), "2026-12-01")
        self.assertEqual(post["images_without_alt"], 1, "alt=\"\" counts as present (decorative image)")
        self.assertIn(("h1_multiple", SITE + "/about.html"), codes)
        self.assertIn(("description_missing", SITE + "/about.html"), codes)
        self.assertIn(("noindex", SITE + "/noindex.html"), codes)
        self.assertIn(("not_found", SITE + "/gone.html"), codes)
        self.assertIn(("sitemap_blocked", SITE + "/private/secret.html"), codes)
        self.assertIn(("jsonld_invalid", SITE + "/blog/post.html"), codes)
        broken = [i for i in d["issues"] if i["code"] == "broken_link"]
        self.assertTrue(any("old-page.html" in i["message"] for i in broken), "link to a missing page is reported")
        self.assertTrue(any("gone.html" in i["message"] for i in broken))
        severities = [i["severity"] for i in d["issues"]]
        order = {"critical": 0, "high": 1, "medium": 2, "low": 3}
        self.assertEqual(severities, sorted(severities, key=order.get), "issues sorted by severity")

    def test_ai_robots(self):
        out = self.run_script("ai_robots.py", SITE)
        self.assertRegex(out, r"llms\.txt +found")
        d, md = self.latest("ai-robots-")
        bots = {b["bot"]: b for b in d["bots"]}
        self.assertEqual(bots["GPTBot"]["state"], "blocked")
        self.assertEqual(bots["ClaudeBot"]["state"], "blocked")
        self.assertEqual(bots["OAI-SearchBot"]["state"], "allowed")
        self.assertEqual(bots["PerplexityBot"]["state"], "partly blocked", "the * group blocks /private/")
        self.assertIn("Organization", d["page"]["jsonld_types"])
        self.assertTrue(d["page"]["has_sameAs"])
        with open(md, encoding="utf-8") as f:
            self.assertIn("| GPTBot | OpenAI | training | blocked |", f.read())


if __name__ == "__main__":
    unittest.main()
