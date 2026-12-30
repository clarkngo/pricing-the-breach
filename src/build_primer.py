"""Build docs/sectors.html: a primer on CISA's 16 critical infrastructure sectors, joined to the Item 1.05 data."""
import html
import json
import math
from datetime import date
from pathlib import Path

import pandas as pd

from layout import CFP_URL, footer, head, nav
from sectors import CYAD_CATEGORY, SECTORS

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
CISA_URL = "https://www.cisa.gov/topics/critical-infrastructure-security-and-resilience/critical-infrastructure-sectors"
NSM_URL = ("https://www.cisa.gov/topics/critical-infrastructure-security-and-resilience/"
           "national-security-memorandum-critical-infrastructure-security-and-resilience")
CYAD_ORDER = ["Energy and Utilities", "Transportation, Manufacturing, and Supply Chain", "Communication and Technology",
              "Healthcare, and Public and Emergency Services", "Finance and Commercial", "Food and Agriculture"]
ROMAN = ["I", "II", "III", "IV", "V", "VI"]


def slug(s):
    return "".join(c.lower() if c.isalnum() else "-" for c in s).strip("-").replace("--", "-")


def e(s):
    return html.escape(str(s))


def ul(items):
    return "<ul>" + "".join(f"<li>{e(i)}</li>" for i in items) + "</ul>"


def emblem(counts):
    """Sixteen sectors on a ring: filled = has Item 1.05 filings, hollow = invisible to SEC data."""
    cx = cy = 150
    parts = []
    order = [s for cat in CYAD_ORDER for s in SECTORS if CYAD_CATEGORY[s] == cat]
    for i, s in enumerate(order):
        a = -math.pi / 2 + i * 2 * math.pi / 16
        x, y = cx + 104 * math.cos(a), cy + 104 * math.sin(a)
        n = int(counts.get(s, 0))
        r = 5 + min(n, 14) * 0.75
        parts.append(f"<line x1='{cx}' y1='{cy}' x2='{x:.1f}' y2='{y:.1f}' stroke='rgba(236,230,216,{0.16 if n else 0.06})'/>")
        if n:
            parts.append(f"<circle cx='{x:.1f}' cy='{y:.1f}' r='{r:.1f}' fill='#d4801c' stroke='#07060d' stroke-width='2'>"
                         f"<title>{e(s)}: {n} filings</title></circle>")
        else:
            parts.append(f"<circle cx='{x:.1f}' cy='{y:.1f}' r='5' fill='none' stroke='#8f88a3' stroke-dasharray='2 2'>"
                         f"<title>{e(s)}: no filings</title></circle>")
    seen = sum(1 for s in SECTORS if counts.get(s, 0))
    return f"""<div class="specimen reveal" aria-hidden="true">
<span class="label l1">Specimen · 16 sectors</span>
<span class="label l2"><b>{seen}</b> seen · {16 - seen} unseen by SEC data</span>
<span class="label l3">CISA</span><span class="label l4">CyAD 2027</span>
<svg viewBox="0 0 300 300"><circle cx="150" cy="150" r="104" fill="none" stroke="rgba(236,230,216,.08)"/>
<circle class="spec-pulse" cx="150" cy="150" r="7" fill="#ffb547"/>{''.join(parts)}</svg></div>"""


def main():
    primer = {s["name"]: s for s in json.load(open(ROOT / "data" / "sector_primer.json"))["sectors"]}
    assert set(primer) == set(SECTORS), set(SECTORS) ^ set(primer)
    ev = pd.read_csv(ROOT / "data" / "processed" / "events.csv")
    er = pd.read_csv(ROOT / "results" / "event_results.csv")
    main_s = er[~er.microcap]
    counts = ev.sector.value_counts()
    zero = [s for s in SECTORS if counts.get(s, 0) == 0]

    chips = "".join(f"<a class=chip href='#{slug(c)}'>{e(c)} <span class=ct>"
                    f"{sum(1 for s in SECTORS if CYAD_CATEGORY[s] == c)}</span></a>" for c in CYAD_ORDER)

    trs = []
    for cat in CYAD_ORDER:
        for s in [x for x in SECTORS if CYAD_CATEGORY[x] == cat]:
            n = int(counts.get(s, 0))
            trs.append(f"<tr><td><a href='#{slug(s)}'>{e(s)}</a></td><td>{e(cat)}</td>"
                       f"<td>{e(primer[s]['srma'])}</td><td class=n data-v='{n}'>{n or '—'}</td></tr>")

    sections = []
    for i, cat in enumerate(CYAD_ORDER):
        members = [x for x in SECTORS if CYAD_CATEGORY[x] == cat]
        sections.append(f"""<div class="cat-head reveal" id="{slug(cat)}"><h2><span class="num">Category {ROMAN[i]} of VI · CyAD 2027</span>{e(cat)}</h2>
<p>{e(', '.join(members))}</p></div>""")
        for s in members:
            p = primer[s]
            sub = ev[ev.sector == s]
            m = main_s[main_s.sector == s]
            n = len(sub)
            if n:
                names = ", ".join(e(f"{r.company.title()} ({r.file_date[:7]})") for r in sub.itertuples())
                stat = ""
                if len(m) >= 3:
                    v = m["car_-1_1"].mean()
                    stat = f" Average 3-day abnormal return across the {len(m)} analyzed firms: <b>{v:+.1f}%</b>.".replace("-", "−")
                elif len(m):
                    stat = f" {len(m)} analyzed, too few for a sector average."
                data = (f"<div class='note data'><div class=h>In our data</div><p>{n} Item 1.05 filing{'s' if n > 1 else ''}.{stat}"
                        f"<br><span class=muted style='font-size:.88rem'>{names}</span></p></div>")
            else:
                data = ("<div class='note rose data'><div class=h>In our data</div><p>No Item 1.05 filings. Most operators here are "
                        "public agencies or private firms outside SEC reporting, so market data cannot see this sector.</p></div>")
            sections.append(f"""<details class="sector reveal" id="{slug(s)}"><summary>
<span class="sname">{e(s)}<span class="plus" aria-hidden="true">+</span></span>
<span class="smeta">Lead agency · {e(p['srma'])}</span>
<span class="count"><b class="{'zero' if not n else ''}">{n}</b><span>filing{'s' if n != 1 else ''}</span></span>
</summary><div class="body">
<p>{e(p['what'])}</p>
<p><b>Why cyber matters here.</b> {e(p['cyber'])}</p>
<div class="cols"><div><h4>Main threats</h4>{ul(p['threats'])}</div><div><h4>Rules &amp; standards</h4>{ul(p['rules'])}</div></div>
<h4>Incidents to know</h4>{ul(p['incidents'])}
<h4>Classroom hook</h4><p class="hook">{e(p['classroom'])}</p>
<p class="muted" style="font-size:.9rem;margin-top:.8rem"><b style="color:var(--paper-2)">Programs to reach:</b> {e(', '.join(p['disciplines']))}</p>
{data}</div></details>""")

    body = f"""
<header class="hero wrap">
 <div>
  <div class="eyebrow reveal">Primer · CISA critical infrastructure</div>
  <h1 class="reveal">Sixteen sectors that keep the <em>lights</em> on</h1>
  <p class="dek reveal">A briefing on each sector: what it covers, which federal agency leads it, the main cyber threats,
  incidents worth teaching, the rules that apply, and a classroom hook. Grouped by the six sector categories in the
  CyAD 2027 Call for Proposals, with what our SEC disclosure data shows for each.</p>
  <div class="meta reveal"><span>Sectors <b>16</b></span><span>CyAD categories <b>6</b></span>
  <span>With filings <b>{16 - len(zero)}</b></span><span>Unseen <b>{len(zero)}</b></span></div>
  <div class="btns reveal"><a class="btn" href="#overview">Browse the sectors ↓</a><a class="btn ghost" href="index.html">← The study</a></div>
 </div>
 {emblem(counts)}
</header>

<main class="article">
 <p class="lead reveal">CISA names sixteen sectors whose failure would weaken national security, the economy, or public health.
 They depend on each other: water needs power, power needs communications, and nearly every sector needs IT.
 Teaching cybersecurity across disciplines starts with knowing where each program's students will work.</p>

 <div class="note rose reveal"><div class="h">What the data can't see</div><p>{len(zero)} of the 16 sectors have no Item 1.05
 filings: {e(', '.join(zero))}. SEC disclosures cover publicly traded companies, but dams, water utilities, 911 centers,
 and government services are mostly run by public agencies. For those sectors, use CISA advisories, state breach reports,
 and sector incident data. The gap is itself a finding worth presenting.</p></div>

 <h2 class="reveal" id="overview"><span class="num">Overview</span>The sixteen, <em>at a glance</em></h2>
 <div class="toc reveal">{chips}</div>
 <div class="tablewrap reveal" style="margin-top:1.4rem"><table class="sortable"><thead><tr>
 <th scope=col><button class=sortbtn type=button>CISA sector</button></th><th scope=col><button class=sortbtn type=button>CyAD category</button></th>
 <th scope=col><button class=sortbtn type=button>Lead agency</button></th><th scope=col><button class=sortbtn type=button>Filings</button></th></tr></thead>
 <tbody>{''.join(trs)}</tbody></table></div>
 <p class="muted reveal" style="font-size:.88rem">Lead agencies (Sector Risk Management Agencies) follow National Security Memorandum 22
 (April 2024), which replaced PPD-21. Confirm against <a href="{NSM_URL}" target="_blank" rel="noopener">CISA's NSM-22 page ↗</a> before citing.
 Filers are mapped from SIC codes plus documented judgment calls in <code>src/sectors.py</code>.</p>
 <div class="tools reveal"><button type=button data-expand="1">Expand all</button><button type=button data-expand="0">Collapse all</button></div>

 {''.join(sections)}

 <h2 class="reveal"><span class="num">Sources</span>Where this <em>comes from</em></h2>
 <ul class="method reveal">
  <li><b>Sectors</b><span><a href="{CISA_URL}" target="_blank" rel="noopener">CISA: Critical Infrastructure Sectors ↗</a></span></li>
  <li><b>Agencies</b><span><a href="{NSM_URL}" target="_blank" rel="noopener">CISA: NSM-22 on critical infrastructure security and resilience ↗</a></span></li>
  <li><b>Categories</b><span><a href="{CFP_URL}" target="_blank" rel="noopener">NCyTE: CyAD 2027 Call for Proposals ↗</a></span></li>
  <li><b>Filings</b><span>SEC EDGAR, Form 8-K Item 1.05 · <a href="data/events.csv">events.csv</a></span></li>
 </ul>
 <div class="note violet reveal"><div class="h">A note on the summaries</div><p>Incident and rule summaries are drawn from
 public reporting and company filings and written for teaching. They are not a threat assessment; check figures against
 primary sources before citing them.</p></div>

 <a class="next reveal" href="index.html"><div class="eyebrow">Back · The study</div>
 <div class="t">Breaches move the <em>price</em>, not the risk →</div></a>
</main>
"""
    page = head("Cyber primer: CISA's 16 critical infrastructure sectors — Pricing the Breach",
                "What each of CISA's 16 critical infrastructure sectors covers, its lead agency, cyber threats, incidents, rules, and classroom hooks.") \
        + nav("sectors") + body + footer(date.today().isoformat())
    (DOCS / "sectors.html").write_text(page)
    print("wrote", DOCS / "sectors.html", "| sectors with no filings:", zero)


if __name__ == "__main__":
    main()
