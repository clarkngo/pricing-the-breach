"""Build docs/sectors.html: a primer on CISA's 16 critical infrastructure sectors, joined to the Item 1.05 data."""
import html
import json
from datetime import date
from pathlib import Path

import pandas as pd

from sectors import CYAD_CATEGORY, SECTORS

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
CISA_URL = "https://www.cisa.gov/topics/critical-infrastructure-security-and-resilience/critical-infrastructure-sectors"
NSM_URL = ("https://www.cisa.gov/topics/critical-infrastructure-security-and-resilience/"
           "national-security-memorandum-critical-infrastructure-security-and-resilience")
CFP_URL = "https://www.ncyte.net/resources/events/cyad-summit-cybersecurity-across-disciplines/cyad-call-for-proposals"
CYAD_ORDER = ["Energy and Utilities", "Transportation, Manufacturing, and Supply Chain", "Communication and Technology",
              "Healthcare, and Public and Emergency Services", "Finance and Commercial", "Food and Agriculture"]


def slug(s):
    return "".join(c.lower() if c.isalnum() else "-" for c in s).strip("-").replace("--", "-")


def esc(s):
    return html.escape(str(s))


def ul(items):
    return "<ul>" + "".join(f"<li>{esc(i)}</li>" for i in items) + "</ul>"


def main():
    primer = {s["name"]: s for s in json.load(open(ROOT / "data" / "sector_primer.json"))["sectors"]}
    assert set(primer) == set(SECTORS), set(SECTORS) ^ set(primer)
    ev = pd.read_csv(ROOT / "data" / "processed" / "events.csv")
    er = pd.read_csv(ROOT / "results" / "event_results.csv")
    main_s = er[~er.microcap]

    counts = ev.sector.value_counts()
    zero = [s for s in SECTORS if counts.get(s, 0) == 0]

    # overview table
    trs = []
    for cat in CYAD_ORDER:
        for s in [x for x in SECTORS if CYAD_CATEGORY[x] == cat]:
            n = int(counts.get(s, 0))
            trs.append(f"<tr><td><a href='#{slug(s)}'>{esc(s)}</a></td><td>{esc(cat)}</td>"
                       f"<td>{esc(primer[s]['srma'])}</td><td class=n>{n or '—'}</td></tr>")

    # cards
    cards = []
    for cat in CYAD_ORDER:
        cards.append(f"<h2 id='{slug(cat)}'>{esc(cat)}</h2>")
        for s in [x for x in SECTORS if CYAD_CATEGORY[x] == cat]:
            p = primer[s]
            sub = ev[ev.sector == s]
            m = main_s[main_s.sector == s]
            if len(sub):
                names = ", ".join(esc(f"{r.company.title()} ({r.file_date[:7]})") for r in sub.itertuples())
                stat = ""
                if len(m) >= 3:
                    stat = (f" Mean 3-day abnormal return for the {len(m)} analyzed filers: "
                            f"<b>{m['car_-1_1'].mean():+.1f}%</b>.")
                elif len(m):
                    stat = f" {len(m)} analyzed; too few for a sector average."
                data = (f"<p class=data><b>In our data:</b> {len(sub)} Item 1.05 filing{'s' if len(sub) > 1 else ''}."
                        f"{stat}<br><span class=sub>{names}</span></p>")
            else:
                data = ("<p class=data><b>In our data:</b> no Item 1.05 filings. Most owners in this sector are "
                        "public agencies or private firms outside SEC reporting, so market data cannot see them.</p>")
            cards.append(f"""<details class=card id="{slug(s)}"><summary><span class=t>{esc(s)}</span>
<span class=tag>SRMA: {esc(p['srma'])}</span><span class=tag>{len(sub)} filing{'s' if len(sub) != 1 else ''}</span></summary>
<p>{esc(p['what'])}</p>
<p><b>Why cyber matters here:</b> {esc(p['cyber'])}</p>
<div class=cols><div><h4>Main threats</h4>{ul(p['threats'])}</div><div><h4>Rules and standards</h4>{ul(p['rules'])}</div></div>
<h4>Incidents to know</h4>{ul(p['incidents'])}
<h4>Classroom hook</h4><p>{esc(p['classroom'])}</p>
<p class=sub><b>Programs to reach:</b> {esc(', '.join(p['disciplines']))}</p>
{data}</details>""")

    page = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Cyber primer: CISA's 16 critical infrastructure sectors</title>
<style>
:root{{--ink:#0f172a;--mute:#64748b;--line:#e2e8f0;--acc:#2563eb;--bg:#fff;--card:#f8fafc}}
@media (prefers-color-scheme:dark){{:root{{--ink:#e2e8f0;--mute:#94a3b8;--line:#334155;--bg:#0b1120;--card:#111a2e}}}}
*{{box-sizing:border-box}}body{{margin:0;font:16px/1.6 system-ui,-apple-system,Segoe UI,sans-serif;color:var(--ink);background:var(--bg)}}
main{{max-width:980px;margin:0 auto;padding:40px 20px 80px}}h1{{font-size:2rem;line-height:1.2;margin:.2em 0}}
h2{{margin-top:2.2em;border-bottom:1px solid var(--line);padding-bottom:.3em}}h4{{margin:1em 0 .2em}}
.sub{{color:var(--mute);font-size:.92rem}}a{{color:var(--acc)}}
.links{{display:flex;flex-wrap:wrap;gap:10px;margin:6px 0 4px}}.links a{{border:1px solid var(--line);border-radius:999px;padding:4px 12px;font-size:.9rem;text-decoration:none}}
.links a:hover,.links a:focus-visible,summary:focus-visible{{text-decoration:underline;outline:2px solid var(--acc);outline-offset:2px}}
table{{border-collapse:collapse;width:100%;font-size:.9rem}}th,td{{padding:6px 8px;border-bottom:1px solid var(--line);text-align:left;vertical-align:top}}
td.n{{text-align:right;font-variant-numeric:tabular-nums}}.scroll{{overflow-x:auto}}
.card{{border:1px solid var(--line);border-radius:10px;padding:4px 16px;margin:10px 0;background:var(--card)}}
summary{{cursor:pointer;padding:10px 0;display:flex;flex-wrap:wrap;gap:8px;align-items:center}}
summary .t{{font-weight:650;font-size:1.08rem;margin-right:auto}}
.tag{{font-size:.78rem;border:1px solid var(--line);border-radius:999px;padding:1px 9px;color:var(--mute)}}
.cols{{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:0 24px}}
ul{{margin:.2em 0;padding-left:1.2em}}.data{{border-top:1px dashed var(--line);padding-top:8px}}
.note{{background:color-mix(in srgb,var(--acc) 8%,transparent);border-left:3px solid var(--acc);padding:10px 14px;border-radius:4px}}
.tools button{{font:inherit;font-size:.85rem;border:1px solid var(--line);background:none;color:var(--ink);border-radius:6px;padding:3px 10px;cursor:pointer}}
</style></head><body><main>
<nav class=links aria-label="Site"><a href="index.html">← Pricing the Breach (main study)</a>
<a href="{CFP_URL}" target="_blank" rel="noopener">CyAD 2027 Call for Proposals</a>
<a href="{CISA_URL}" target="_blank" rel="noopener">CISA: critical infrastructure sectors</a></nav>
<p class=sub>CyAD 2027 Summit · primer · updated {date.today().isoformat()}</p>
<h1>Cyber primer: CISA's 16 critical infrastructure sectors</h1>
<p>A one-page briefing on each sector: what it covers, who leads it federally, the main cyber threats, incidents
worth teaching, the rules that apply, and a classroom hook. Sectors are grouped by the six sector categories
in the CyAD 2027 Call for Proposals. Each card also shows what our SEC Item 1.05 dataset says about that sector.</p>

<div class=note><b>What the data can't see:</b> {len(zero)} of 16 sectors have no Item 1.05 filings
({esc(', '.join(zero))}). SEC disclosures cover publicly traded companies, but dams, water utilities, 911 centers,
and government services are mostly run by public agencies. For those sectors, sources such as CISA advisories,
state breach reports, and HHS's breach portal are needed. That gap is itself a finding worth presenting.</div>

<h2>Overview</h2>
<div class=scroll><table><thead><tr><th>CISA sector</th><th>CyAD category</th><th>Sector Risk Management Agency</th><th>Item 1.05 filings</th></tr></thead>
<tbody>{''.join(trs)}</tbody></table></div>
<p class=sub>Sector Risk Management Agencies follow National Security Memorandum 22 (April 2024), which replaced PPD-21.
Confirm against <a href="{NSM_URL}" target="_blank" rel="noopener">CISA's NSM-22 page</a> before citing. Filers are mapped to
sectors from SIC codes plus documented judgment calls (<code>src/sectors.py</code>).</p>

<p class=tools><button type=button onclick="document.querySelectorAll('details').forEach(d=>d.open=true)">Expand all</button>
<button type=button onclick="document.querySelectorAll('details').forEach(d=>d.open=false)">Collapse all</button></p>
{''.join(cards)}

<h2>Sources</h2>
<ul>
<li><a href="{CISA_URL}" target="_blank" rel="noopener">CISA: Critical Infrastructure Sectors</a></li>
<li><a href="{NSM_URL}" target="_blank" rel="noopener">CISA: National Security Memorandum on Critical Infrastructure Security and Resilience (NSM-22)</a></li>
<li><a href="{CFP_URL}" target="_blank" rel="noopener">NCyTE: CyAD 2027 Call for Proposals (sector categories)</a></li>
<li>Filing data: SEC EDGAR Form 8-K Item 1.05; see <a href="data/events.csv">events.csv</a>.</li>
</ul>
<p class=sub>Incident summaries are drawn from public reporting and company filings. This is a teaching primer, not a threat assessment.</p>
</main>
<script>const op=h=>{{const d=h&&document.querySelector(h);if(d&&d.tagName==='DETAILS')d.open=true}};op(location.hash);
document.querySelectorAll('a[href^="#"]').forEach(a=>a.addEventListener('click',()=>op(a.getAttribute('href'))));</script>
</body></html>"""
    (DOCS / "sectors.html").write_text(page)
    print("wrote", DOCS / "sectors.html", "| sectors with no filings:", zero)


if __name__ == "__main__":
    main()
