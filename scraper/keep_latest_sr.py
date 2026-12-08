"""
Put the scraper's result into the repo's Complete_Jobs_Full_Data.json without losing an SR
upload that was merged while the scraper was running.

scraper/Complete_Jobs_Full_Data.json = the scraper's result (its SR part may be old)
Complete_Jobs_Full_Data.json         = the repo's newest copy (its SR part is right)

Run from repo root by scraper-fja-education.yml.
"""
import json
import shutil

MINE, REPO = "scraper/Complete_Jobs_Full_Data.json", "Complete_Jobs_Full_Data.json"


def main():
    with open(MINE, encoding="utf-8") as f:
        mine = json.load(f)
    with open(REPO, encoding="utf-8") as f:
        repo = json.load(f)
    if repo.get("sarkari_data") and repo["sarkari_data"] != mine.get("sarkari_data"):
        mine["sarkari_data"] = repo["sarkari_data"]
        counts, new = mine.get("sources") or {}, (repo.get("sources") or {}).get("sarkari_data")
        if new is not None and "total_records" in mine:
            mine["total_records"] += new - counts.get("sarkari_data", 0)
            counts["sarkari_data"] = new
        with open(MINE, "w", encoding="utf-8") as f:
            json.dump(mine, f, ensure_ascii=False, indent=2)
        print("Kept the newer SR upload")
    shutil.copyfile(MINE, REPO)


if __name__ == "__main__":
    main()
