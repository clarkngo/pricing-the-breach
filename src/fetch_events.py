"""Collect SEC Form 8-K Item 1.05 (Material Cybersecurity Incidents) filings from EDGAR full-text search.

Output: data/processed/events.csv — one row per original 8-K Item 1.05 filing,
plus data/processed/amendments.csv for the 8-K/A follow-ups.
"""
import json
import time
import urllib.parse
import urllib.request
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "processed"
# SEC asks automated clients to identify themselves; replace with your own contact before heavy use.
UA = {"User-Agent": "CyAD cyber-disclosure research script research@example.org"}
QUERIES = ['"Material Cybersecurity Incidents"', '"Item 1.05"']
START = "2023-12-18"  # rule effective date for large filers


def search(q, form, frm):
    url = "https://efts.sec.gov/LATEST/search-index?" + urllib.parse.urlencode(
        {"q": q, "forms": form, "from": frm}
    )
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA)) as r:
        return json.load(r)


def collect(form):
    rows = {}
    for q in QUERIES:
        frm = 0
        while True:
            d = search(q, form, frm)
            hits = d["hits"]["hits"]
            if not hits:
                break
            for h in hits:
                s = h["_source"]
                if not any("1.05" in i for i in s.get("items", [])):
                    continue
                acc = h["_id"].split(":")[0]
                rows[acc] = {
                    "accession": acc,
                    "form": s["form"],
                    "file_date": s["file_date"],
                    "company": s["display_names"][0].split("  (")[0].strip(),
                    "display_name": s["display_names"][0],
                    "cik": s["ciks"][0],
                    "sic": (s.get("sics") or [""])[0],
                    "state": (s.get("biz_states") or [""])[0],
                    "items": ",".join(s.get("items", [])),
                }
            frm += len(hits)
            time.sleep(0.25)
            if frm >= min(d["hits"]["total"]["value"], 10000):
                break
    return rows


def ticker_from(display):
    # "AT&T INC.  (T, TBB, TBC)  (CIK 0000732717)" -> "T"
    parts = display.split("(")
    if len(parts) < 3:
        return ""
    return parts[1].split(")")[0].split(",")[0].strip()


def cisa_sector(sic: str, company: str) -> str:
    """Rough SIC -> CISA critical infrastructure sector mapping (manual overrides below)."""
    overrides = {
        "Nutex Health Inc.": "Healthcare and Public Health",
        "Astrana Health, Inc.": "Healthcare and Public Health",
        "Park Dental Partners, Inc.": "Healthcare and Public Health",
    }
    if company in overrides:
        return overrides[company]
    if not sic:
        return "Unclassified"
    s = int(sic)
    two = s // 100
    if 6000 <= s <= 6799:
        return "Financial Services"
    if two == 80 or 2830 <= s <= 2836 or 3841 <= s <= 3851 or s == 5122:
        return "Healthcare and Public Health"
    if two == 48:
        return "Communications"
    if two == 49 or two in (13, 29):
        return "Energy"
    if 3570 <= s <= 3579 or 3670 <= s <= 3679 or two == 73:
        return "Information Technology"
    if two in (1, 2, 7, 20) or s == 3523 or 2870 <= s <= 2879:
        return "Food and Agriculture"
    if 40 <= two <= 47:
        return "Transportation Systems"
    if 33 <= two <= 37 or two == 35:
        return "Critical Manufacturing"
    if 50 <= two <= 59 or two == 70 or two == 65:
        return "Commercial Facilities"
    if 20 <= two <= 39:
        return "Critical Manufacturing"
    return "Other"


def main():
    RAW.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    orig = collect("8-K")
    amend = collect("8-K/A")
    json.dump({"8-K": orig, "8-K/A": amend}, open(RAW / "edgar_item105.json", "w"), indent=1)

    df = pd.DataFrame(orig.values())
    df = df[(df.file_date >= START) & (df.form == "8-K")].copy()
    df["ticker"] = df.display_name.map(ticker_from)
    df["sector"] = [cisa_sector(s, c) for s, c in zip(df.sic, df.company)]
    df["post_guidance"] = df.file_date >= "2024-05-21"  # SEC Item 1.05 vs 8.01 guidance (May 21, 2024)
    df["url"] = df.apply(
        lambda r: f"https://www.sec.gov/Archives/edgar/data/{int(r.cik)}/{r.accession.replace('-', '')}/",
        axis=1,
    )
    df = df.sort_values("file_date").reset_index(drop=True)
    df.to_csv(OUT / "events.csv", index=False)

    da = pd.DataFrame(amend.values())
    if len(da):
        da["ticker"] = da.display_name.map(ticker_from)
        da.sort_values("file_date").to_csv(OUT / "amendments.csv", index=False)
    print(f"original 8-K Item 1.05 filings: {len(df)} ({df.cik.nunique()} companies); amendments: {len(da)}")
    print(df.sector.value_counts().to_string())


if __name__ == "__main__":
    main()
