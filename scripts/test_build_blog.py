#!/usr/bin/env python3
"""Tests for scripts/build_blog.py. Run: python scripts/test_build_blog.py
Sab kuch temp folder me banta hai, repo me koi sample post nahi."""
import io
import json
import os
import re
import sys
import tempfile
import unittest
from contextlib import redirect_stderr

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_blog as bb  # noqa: E402

FIXTURE = """---
title: SSC Test Recruitment 2026: apply kaise karein
meta: SSC test post ke liye apply karne ka tareeka, last date, fee, eligibility aur zaroori documents ek hi jagah par.
date: 2026-12-01
updated: 2026-12-05
schema: NewsArticle
category: How to Apply
tags: [SSC, Apply Online]
image: cover.png
image_alt: SSC test banner
sources:
  - https://ssc.gov.in/notice
  - title: Official notice
    url: https://ssc.gov.in/pdf
related_jobs:
  - test-job
---
## Apply kaise karein

**Last date** yahan dekhein. [Job page](/jobs/test-job/) aur [official](https://ssc.gov.in/).

| Step | Kaam |
|---|---|
| 1 | Register |

- Photo
- Signature
  - scanned

## FAQ

### Fee kitni hai?
General ke liye official notice dekhein.

### Age limit?
Notice me likhi hai.
"""

INDEX = ('<?xml version="1.0" encoding="UTF-8"?>\n'
         '<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
         "  <sitemap><loc>https://www.topsarkarijobs.com/sitemap-jobs.xml</loc></sitemap>\n"
         "</sitemapindex>\n")


def post(title="Post", date="2026-12-01", body="Text.", extra=""):
    return f"---\ntitle: {title}\nmeta: A short description.\ndate: {date}\n{extra}---\n{body}\n"


class BlogTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = os.path.join(tmp.name, "site")
        self.content = os.path.join(self.root, "content", "blog")
        os.makedirs(self.content)
        self.put("sitemap-index.xml", INDEX)
        self.put("jobs/test-job/index.html", "<h1>Test Job 2026</h1>")

    def put(self, rel, text):
        path = os.path.join(self.root, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)

    def md(self, name, text):
        self.put(f"content/blog/{name}", text)

    def read(self, rel):
        with open(os.path.join(self.root, rel), encoding="utf-8") as f:
            return f.read()

    def files(self):
        out = {}
        for dp, _, names in os.walk(self.root):
            for name in names:
                with open(os.path.join(dp, name), "rb") as f:
                    out[os.path.relpath(os.path.join(dp, name), self.root).replace(os.sep, "/")] = f.read()
        return out

    def build(self, moved=None):
        err = io.StringIO()
        with redirect_stderr(err):
            count = bb.build(self.root, self.content, moved)
        return count, err.getvalue()

    def schemas(self, page):
        found = re.findall(r'<script type="application/ld\+json">(.*?)</script>', page, re.S)
        return {d["@type"]: d for d in map(json.loads, found)}

    def test_full_post(self):
        self.md("ssc-test-apply.md", FIXTURE)
        with open(os.path.join(self.content, "cover.png"), "wb") as f:
            f.write(b"\x89PNG test")
        count, err = self.build()
        self.assertEqual((count, err), (1, ""))
        page = self.read("blog/ssc-test-apply/index.html")
        self.assertIn('<link rel="canonical" href="https://www.topsarkarijobs.com/blog/ssc-test-apply/"/>', page)
        self.assertIn('property="og:image" content="https://www.topsarkarijobs.com/blog/ssc-test-apply/cover.png"', page)
        self.assertIn('alt="SSC test banner"', page)
        self.assertIn('Last updated: <time datetime="2026-12-05">', page)
        self.assertIn('href="https://ssc.gov.in/pdf"', page)
        self.assertIn('<a href="/jobs/test-job/">Test Job 2026</a>', page)
        self.assertIn("<td>Register</td>", page)
        self.assertIn('id="headerPlaceholder"><nav', page)
        self.assertEqual(page.count("<h1"), 1)
        found = self.schemas(page)
        self.assertEqual(set(found), {"BreadcrumbList", "NewsArticle"})  # FAQ rich results ended: text only
        self.assertNotIn("JobPosting", page)
        self.assertTrue(os.path.isfile(os.path.join(self.root, "blog/ssc-test-apply/cover.png")))
        self.assertIn("/blog/category/how-to-apply/", self.read("sitemap-blog.xml"))
        self.assertIn("/blog/ssc-test-apply/", self.read("blog/category/how-to-apply/index.html"))
        self.assertEqual(self.read("sitemap-index.xml").count("/sitemap-blog.xml<"), 1)
        self.assertEqual(page.count('<a href="/">Top Sarkari Jobs</a></strong>'), 1)  # bold home page link

    def test_guide_head_schema_contents_and_days_left(self):
        front = ('h1: SSC Test 2026: आखिरी तारीख\nexam: SSC Test\nlast_date: 2999-01-15\nupdated: 2026-12-19\n'
                 'author: Mohit\nupdated_at: 2026-12-19T12:30:00+05:30\nchips:\n  - Fee ₹100\n'
                 'countdown: [{"date": "2999-01-15", "label": "Form पहुंचने में {n} दिन बाकी"}]\n'
                 'buttons: [["Notice PDF", "https://ssc.gov.in/a.pdf"]]\n'
                 'tools: {"age_rules": {"on": "2026-01-01", "groups": [["UR", 30]], "relax": [["दिव्यांग", 10]]}, "age_after": "तारीखें"}\n'
                 'changes:\n  - तारीख बढ़ी\nsources:\n  - title: Official notification PDF\n    url: https://ssc.gov.in/a.pdf\n')
        body = "## तारीखें\n\n### तारीखें\n\n| क्या | तारीख |\n|---|---|\n| अंत | 15 |\n\n## FAQ\n\n### कब?\n\nअभी।"
        self.md("ssc-test-2026.md", post("SSC Test 2026 Online Form: Last Date 15 Jan", body=body, extra=front))
        count, err = self.build()
        self.assertEqual((count, err), (1, ""))
        page = self.read("blog/ssc-test-2026/index.html")
        for part in ('<html lang="hi">', "<title>SSC Test 2026 Online Form: Last Date 15 Jan</title>",
                     'og:locale" content="hi_IN"', 'article:modified_time" content="2026-12-19T', '<h2 id="s1">',
                     'href="#s3"', "<caption", "Form पहुंचने में", "Fee ₹100", 'rel="noopener noreferrer">Notice PDF', "क्या बदला", "Add us on Google", "Notice PDF",
                     "preferences/source?q=topsarkarijobs.com"):
            self.assertIn(part, page)
        found = self.schemas(page)
        self.assertEqual(set(found), {"BreadcrumbList", "BlogPosting", "FAQPage"})  # guide FAQ, owner 2026-12-19
        self.assertEqual(found["FAQPage"]["mainEntity"][0]["name"], "कब?")
        self.assertIn('<th scope="col">', page)
        self.assertNotIn('href="#s2"', page)  # the contents list holds only main headings
        self.assertIn("छूट <select>", page)
        self.assertEqual(found["BlogPosting"]["author"], {"@type": "Person", "name": "Mohit"})
        self.assertEqual(found["BlogPosting"]["dateModified"], "2026-12-19T12:30:00+05:30")
        self.assertEqual(found["BlogPosting"]["headline"], "SSC Test 2026: आखिरी तारीख")
        self.assertEqual([c["name"] for c in found["BreadcrumbList"]["itemListElement"]], ["Home", "Jobs", "SSC Test"])
        self.assertEqual(page.count('<a href="/">Top Sarkari Jobs</a></strong>'), 1)  # bold home page link

    def test_second_run_changes_nothing(self):
        self.md("a-post.md", post())
        self.build()
        first = self.files()
        self.build()
        self.assertEqual(first, self.files())

    def test_no_posts_changes_nothing(self):
        before = self.files()
        self.assertEqual(self.build()[0], 0)
        self.md("broken.md", "no front matter")
        self.md("README.md", "notes")
        before = self.files()
        count, err = self.build()
        self.assertEqual(count, 0)
        self.assertIn("SKIPPED broken.md: front matter missing", err)
        self.assertEqual(before, self.files())

    def test_bad_files_do_not_stop_good_ones(self):
        self.md("good.md", post("Good"))
        self.md("no-title.md", "---\nmeta: x\ndate: 2026-01-01\n---\nbody\n")
        self.md("bad-date.md", post(date="2026-02-30"))
        self.md("Bad Name.md", post())
        self.md("page.md", post())
        with open(os.path.join(self.content, "binary.md"), "wb") as f:
            f.write(b"\xff\xfe\x00")
        count, err = self.build()
        self.assertEqual(count, 1)
        for name in ("no-title.md", "bad-date.md", "Bad Name.md", "page.md", "binary.md"):
            self.assertIn(f"SKIPPED {name}", err)
        self.assertEqual(sorted(os.listdir(os.path.join(self.root, "blog"))), ["good", "index.html"])

    def test_untrusted_text_is_escaped(self):
        body = ("<script>alert(1)</script> <img src=x onerror=alert(1)>\n\n"
                "[a](javascript:alert(1)) [b](data:text/html,x) [c](//evil.example) ![d](javascript:x)\n\n"
                '[e](https://ok.example/"onmouseover="x)\n\n## FAQ\n\n### </script><b>q</b>?\nanswer </script>')
        extra = "sources:\n  - javascript:alert(1)\nimage: ../../secret.png\n"
        self.md("evil.md", post('T "><script>x</script>', body=body, extra=extra))
        self.assertEqual(self.build()[0], 1)
        page = self.read("blog/evil/index.html")
        self.assertNotIn("<script>alert", page)
        self.assertNotIn("<script>x", page)
        self.assertNotIn("<img src=x", page)
        self.assertNotRegex(page, r'(?:href|src)="(?:javascript|data|//)')
        self.assertNotIn('"onmouseover="', page)
        self.assertNotIn("secret.png", page)
        self.assertEqual(page.count("</script>"), len(re.findall(r"<script\b", page)))
        self.schemas(page)

    def test_writes_stay_inside_blog(self):
        for bad in ("/blog/../x/", "/jobs/test-job/", "/blog/a/../../"):
            with self.assertRaises(bb.BadPost):
                bb.inside_blog(self.root, bad)

    def test_dead_and_moved_internal_links(self):
        body = "[gone](/jobs/nope/) [old](/jobs/old/) [two](/blog/two/)"
        self.md("one.md", post(body=body, extra="related_jobs: [nope]\n"))
        self.md("two.md", post())
        count, err = self.build(lambda p: "/jobs/test-job/" if p == "/jobs/old/" else None)
        page = self.read("blog/one/index.html")
        self.assertNotIn("/jobs/nope/", page)
        self.assertIn('<a href="/jobs/test-job/">old</a>', page)
        self.assertIn('<a href="/blog/two/">two</a>', page)
        self.assertNotIn("Related jobs", page)
        self.assertIn("related job dropped", err)

    def test_index_is_newest_first_and_paginated(self):
        for i in range(1, 13):
            self.md(f"post-{i:02d}.md", post(f"Number {i:02d}", f"2026-11-{i:02d}"))
        self.build()
        first, second = self.read("blog/index.html"), self.read("blog/page/2/index.html")
        self.assertLess(first.index("Number 12"), first.index("Number 03"))
        self.assertNotIn("Number 02", first)
        self.assertIn("Number 01", second)
        self.assertIn('href="/blog/page/2/"', first)

    def test_sitemap_entry_survives_the_next_sitemap_run(self):
        from unittest import mock
        import build_sitemaps as sm
        self.md("a-post.md", post())
        self.build()
        with mock.patch.object(sm, "ROOT", self.root), mock.patch.object(sm, "_MOVED", set()), \
                mock.patch("sys.stdout", io.StringIO()):
            sm.main()  # the daily run that rewrites sitemap-index.xml
        self.assertEqual(self.read("sitemap-index.xml").count("/sitemap-blog.xml<"), 1)

    def test_schema_cannot_be_jobposting(self):
        self.md("x.md", post(extra="schema: JobPosting\n"))
        self.build()
        self.assertEqual(set(self.schemas(self.read("blog/x/index.html"))), {"BreadcrumbList", "Article"})


if __name__ == "__main__":
    unittest.main(verbosity=2)
