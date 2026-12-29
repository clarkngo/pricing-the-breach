"""Map filers to CISA's 16 critical infrastructure sectors and the six CyAD 2027 sector categories.

SIC codes are a rough guide, so company-level overrides record judgment calls (reason in comment).
Run directly to re-apply the mapping to data/processed/events.csv without re-querying EDGAR.
"""
from pathlib import Path

import pandas as pd

SECTORS = [
    "Chemical", "Commercial Facilities", "Communications", "Critical Manufacturing", "Dams",
    "Defense Industrial Base", "Emergency Services", "Energy", "Financial Services", "Food and Agriculture",
    "Government Services and Facilities", "Healthcare and Public Health", "Information Technology",
    "Nuclear Reactors, Materials, and Waste", "Transportation Systems", "Water and Wastewater Systems",
]

# CyAD 2027 Call for Proposals: six sector categories built from the 16 CISA sectors
CYAD_CATEGORY = {
    "Dams": "Energy and Utilities", "Energy": "Energy and Utilities",
    "Water and Wastewater Systems": "Energy and Utilities",
    "Nuclear Reactors, Materials, and Waste": "Energy and Utilities",
    "Transportation Systems": "Transportation, Manufacturing, and Supply Chain",
    "Critical Manufacturing": "Transportation, Manufacturing, and Supply Chain",
    "Defense Industrial Base": "Transportation, Manufacturing, and Supply Chain",
    "Communications": "Communication and Technology", "Information Technology": "Communication and Technology",
    "Healthcare and Public Health": "Healthcare, and Public and Emergency Services",
    "Emergency Services": "Healthcare, and Public and Emergency Services",
    "Government Services and Facilities": "Healthcare, and Public and Emergency Services",
    "Financial Services": "Finance and Commercial", "Commercial Facilities": "Finance and Commercial",
    "Food and Agriculture": "Food and Agriculture", "Chemical": "Food and Agriculture",
}

OVERRIDES = {
    "UNITEDHEALTH GROUP INC": "Healthcare and Public Health",      # Change Healthcare; SIC 6324 is health plans
    "BRANDYWINE REALTY TRUST": "Commercial Facilities",            # office REIT
    "UNITED NATURAL FOODS INC": "Food and Agriculture",            # grocery wholesale distribution
    "Krispy Kreme, Inc.": "Food and Agriculture",                  # food production and retail
    "NATIONAL PRESTO INDUSTRIES INC": "Defense Industrial Base",   # defense segment (ammunition) is the largest
    "ENGLOBAL CORP": "Energy",                                     # engineering services for energy clients
    "Zoomcar Holdings, Inc.": "Transportation Systems",            # car-sharing
    "LEE ENTERPRISES, Inc": "Commercial Facilities",               # media (Commercial Facilities subsector)
    "V F CORP": "Commercial Facilities",                           # apparel brands and retail
    "BASSETT FURNITURE INDUSTRIES INC": "Commercial Facilities",   # furniture retail
    "Nutex Health Inc.": "Healthcare and Public Health",
    "Astrana Health, Inc.": "Healthcare and Public Health",
    "Park Dental Partners, Inc.": "Healthcare and Public Health",
    "CONDUENT Inc": "Information Technology",
}


def cisa_sector(sic, company: str) -> str:
    if company in OVERRIDES:
        return OVERRIDES[company]
    if pd.isna(sic) or sic == "":
        return "Unclassified"
    s = int(sic)
    two = s // 100
    if 6000 <= s <= 6799:
        return "Financial Services"
    if two == 80 or 2830 <= s <= 2836 or 3841 <= s <= 3851 or s == 5122:
        return "Healthcare and Public Health"
    if two == 48:
        return "Communications"
    if two == 49 and s in (4941,):
        return "Water and Wastewater Systems"
    if two == 49 or two in (13, 29):
        return "Energy"
    if 2800 <= s <= 2899:
        return "Chemical"
    if 3480 <= s <= 3489 or 3760 <= s <= 3769 or s == 3812:
        return "Defense Industrial Base"
    if 3570 <= s <= 3579 or two == 73:
        return "Information Technology"
    if two in (1, 2, 7, 20) or s == 3523:
        return "Food and Agriculture"
    if 40 <= two <= 47 or two == 75:
        return "Transportation Systems"
    if 33 <= two <= 38:
        return "Critical Manufacturing"
    if 50 <= two <= 59 or two in (65, 70, 78, 79) or 21 <= two <= 32:
        return "Commercial Facilities"
    return "Unclassified"


def apply(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["sector"] = [cisa_sector(s, c) for s, c in zip(df.sic, df.company)]
    df["cyad_category"] = df.sector.map(CYAD_CATEGORY).fillna("Unclassified")
    return df


if __name__ == "__main__":
    p = Path(__file__).resolve().parents[1] / "data" / "processed" / "events.csv"
    ev = apply(pd.read_csv(p))
    ev.to_csv(p, index=False)
    print(ev.sector.value_counts().to_string())
