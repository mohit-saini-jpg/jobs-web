#!/usr/bin/env python3
"""Checks for scripts/og_images.py. Prints a summary table, exit 1 on any failure.

  python scripts/test_og_images.py            # renders a sample into og-out/test + contact.jpg
Local only: live HTTP status, MIME and social previews need the deployed site.
"""
import asyncio, hashlib, os, re, shutil, subprocess, sys, tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import og_images as og
from PIL import Image

OUT = os.path.join(og.OUT, "test")
TAGS = ['property="og:type"', 'property="og:title"', 'property="og:description"', 'property="og:url"',
        'property="og:image"', 'property="og:image:width"', 'property="og:image:height"', 'property="og:image:alt"',
        'name="twitter:card"', 'name="twitter:title"', 'name="twitter:description"', 'name="twitter:image"',
        'name="description"', 'rel="canonical"', "<title"]
results = []


def check(name, bad):
    results.append((name, bad))


def main():
    owner = dict(l.rstrip("\n").split("\t") for l in open(os.path.join(og.ROOT, "scripts", "og_owner_urls.tsv"), encoding="utf-8"))
    records = og.collect()
    by_url = {r["url"]: r for r in records}
    check("owner URLs mapped (%d)" % len(owner),
          [u for u, t in owner.items() if by_url.get(u, {}).get("type") != t])
    check("template for every type", sorted({r["type"] for r in records} - set(og.T)))
    check("unique image per URL (%d)" % len(records),
          [] if len({r["image"] for r in records}) == len(records) else ["duplicate file names"])

    sample = {u: by_url[u] for u in owner if u in by_url}
    seen = set()
    for r in sorted(records, key=lambda r: r["url"]):
        if r["type"] not in seen:
            seen.add(r["type"])
            sample.setdefault(r["url"], r)
    pools, tmap = og.assets()
    for key, data in {
        "test-long-hindi": {"title": "उत्तर प्रदेश माध्यमिक शिक्षा सेवा चयन बोर्ड प्रशिक्षित स्नातक शिक्षक एवं प्रवक्ता भर्ती "
                                     "विज्ञापन संख्या 2026 ऑनलाइन आवेदन पत्र परीक्षा तिथि पात्रता और चयन प्रक्रिया की पूरी जानकारी",
                            "banner": "12,345 Posts", "checks": ["Application Mode: Online"], "items": [],
                            "chips": [["briefcase", "Organization", "उत्तर प्रदेश शिक्षा सेवा चयन आयोग प्रयागराज"],
                                      ["calendar", "Last Date", "31-12-2026"], ["map", "Location", "Uttar Pradesh"]]},
        "test-missing-fields": {"title": "Result 2026", "banner": "", "checks": [], "items": [], "chips": []},
    }.items():
        sample[key] = {"url": key, "type": "job_detail", "data": data, "image": key + ".jpg",
                       "presenter": og.presenter(key, "job_detail", pools, tmap)}
    every = [dict(sample[next(iter(sample))], presenter=p, image="pool-%s.jpg" % p)
             for p in sorted(set(sum(pools.values(), [])))]

    shutil.rmtree(OUT, ignore_errors=True)
    rs = list(sample.values())
    problems = asyncio.run(og.render(rs + every, OUT))
    check("layout: no overflow / overlap (%d cards + %d presenters)" % (len(rs), len(every)),
          ["%s %s" % i for i in problems.items()])
    bad, hashes = [], set()
    for r in rs:
        path = os.path.join(OUT, r["image"])
        with Image.open(path) as im:
            if im.size != (1200, 630) or im.format != "JPEG" or os.path.getsize(path) > og.MAX_BYTES:
                bad.append(r["image"])
        hashes.add(og.file_sha(path))
    check("image 1200x630 JPEG <=300KB (max %d KB)" % (max(os.path.getsize(os.path.join(OUT, r["image"])) for r in rs) // 1024), bad)
    check("no two URLs share image bytes", [] if len(hashes) == len(rs) else ["same pixels twice"])

    bad = []
    for r in [r for r in rs if r["url"] in by_url]:
        page = og.read(r["url"])
        new = og.inject(r, page)
        head = new[:new.find("</head>")]
        custom = r["type"] == "blog_article" and new == page
        if custom:  # blog cover kept, page not rewritten
            continue
        miss = [t for t in TAGS if t not in head]
        dup = [t for t in TAGS if t != "<title" and head.count(t) > 1 and page[:page.find("</head>")].count(t) <= 1]
        wrong = not custom and head.count("%s/og/%s" % (og.BASE, r["image"])) != 2
        changed_body = new[new.find("</head>"):] != page[page.find("</head>"):]
        title = lambda s: re.findall(r"<title\b.*?</title>", s, re.S)
        if miss or dup or wrong or changed_body or title(new) != title(page) or og.inject(r, new) != new:
            bad.append("%s miss=%s dup=%s wrong=%s" % (r["url"], miss, dup, wrong))
        source = (og.h1_of(page) + " " + " ".join(re.findall(r'content="([^"]*)"', page[:page.find("</head>")]))).lower()
        extra = {"result", "admit", "card", "answer", "key", "admission", "page", "-"}
        lost = [w for w in r["data"]["title"].lower().split() if w not in source and w not in extra]
        if lost and "loading" not in source:
            bad.append("title word not on page %s: %s" % (lost[:3], r["url"]))
        if 'property="og:image:type" content="image/jpeg"' not in head:
            bad.append("image type: " + r["url"])
    check("server HTML tags, idempotent, body/title untouched", bad)

    # Publish: single commit, only wanted files, deleted pages' images dropped, change => new name.
    tmp = tempfile.mkdtemp()
    remote = os.path.join(tmp, "remote.git")
    subprocess.run(["git", "init", "-q", "--bare", remote], check=True)
    subprocess.run(["git", "-C", remote, "config", "uploadpack.allowFilter", "true"], check=True)
    a, b = rs[0]["image"], rs[1]["image"]
    og.publish(remote, None, {}, [a, b], OUT)
    listing = lambda: subprocess.run(["git", "-C", remote, "ls-tree", "--name-only", og.BRANCH],
                                     capture_output=True, text=True).stdout.split()
    images = lambda: [n for n in listing() if n.endswith(".jpg")]
    first = sorted(images())
    tip = subprocess.run(["git", "-C", remote, "rev-parse", og.BRANCH], capture_output=True, text=True).stdout.strip()
    blob = subprocess.run(["git", "-C", remote, "rev-parse", og.BRANCH + ":" + a], capture_output=True, text=True).stdout.strip()
    og.publish(remote, tip, {a: blob}, [a], OUT)
    count = subprocess.run(["git", "-C", remote, "rev-list", "--count", og.BRANCH], capture_output=True, text=True).stdout.strip()
    check("publish: orphan removed, 1 commit, no-deploy guard",
          [] if first == sorted([a, b]) and images() == [a] and "vercel.json" in listing() and count == "1" else [str((first, listing(), count))])
    shutil.rmtree(tmp, ignore_errors=True)

    r = next(r for r in records if r["type"] == "job_detail")
    page = og.read(r["url"])
    d1 = og.fields(r["url"], r["type"], page)
    d2 = og.fields(r["url"], r["type"], re.sub(r"<h1([^>]*)>", r"<h1\1>Updated ", page.replace('property="og:title"', 'property="x"'), count=1))
    check("content change => new hash input", [] if d1 != d2 else ["fields unchanged"])

    cols = 4
    sheet = Image.new("RGB", (cols * 400, -(-len(rs) // cols) * 210), "white")
    for i, r in enumerate(rs):
        with Image.open(os.path.join(OUT, r["image"])) as im:
            sheet.paste(im.resize((400, 210)), (i % cols * 400, i // cols * 210))
    sheet.save(os.path.join(og.OUT, "contact.jpg"), quality=80)
    for name, bad in results:
        print("%-4s %s" % ("FAIL" if bad else "PASS", name))
        for line in bad[:6]:
            print("       ", line[:150])
    return 1 if any(b for _, b in results) else 0


if __name__ == "__main__":
    sys.exit(main())
