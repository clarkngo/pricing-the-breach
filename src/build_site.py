"""Build the static GitHub Pages site in docs/ from results/ and data/processed/."""
import html
import json
import shutil
from datetime import date
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "results"
DATA = ROOT / "data" / "processed"
DOCS = ROOT / "docs"
CFP_URL = "https://www.ncyte.net/resources/events/cyad-summit-cybersecurity-across-disciplines/cyad-call-for-proposals"
SCHED_URL = "https://cfp.sched.com/speaker/jG4hhTWemC/event"


def pct(x, d=1):
    return f"{x:+.{d}f}%"


def main():
    (DOCS / "assets").mkdir(parents=True, exist_ok=True)
    (DOCS / "data").mkdir(exist_ok=True)
    for f in ["caar.png", "vol_ratio.png"]:
        shutil.copy(RES / f, DOCS / "assets" / f)
    for f in [DATA / "events.csv", RES / "event_results.csv", RES / "by_sector.csv",
              RES / "placebo_results.csv", RES / "summary.json"]:
        shutil.copy(f, DOCS / "data" / f.name)

    s = json.load(open(RES / "summary.json"))
    m = s["samples"]["main_ex_microcap"]
    pl = s["placebo"]
    g = s["guidance_split"]
    ev = pd.read_csv(DATA / "events.csv")
    er = pd.read_csv(RES / "event_results.csv")
    sec = pd.read_csv(RES / "by_sector.csv")

    rows = []
    for _, r in ev.iterrows():
        x = er[er.accession == r.accession]
        if len(x):
            x = x.iloc[0]
            car = f"{x['car_-1_1']:+.1f}"
            vr = f"{x.vr_0_20:.2f}"
            note = "microcap" if x.microcap else ""
        else:
            car = vr = "—"
            note = "no price data"
        rows.append(
            f"<tr><td>{r.file_date}</td><td>{html.escape(r.company)}</td><td>{html.escape(str(r.ticker))}</td>"
            f"<td>{html.escape(r.sector)}</td><td class=n>{car}</td><td class=n>{vr}</td><td>{note}</td>"
            f"<td><a href='{r.url}'>filing</a></td></tr>"
        )
    sec_rows = "".join(
        f"<tr><td>{html.escape(r.sector)}</td><td class=n>{r.n}</td><td class=n>{r.mean_car_m1_p1:+.1f}</td>"
        f"<td class=n>{r.median_car_m1_p1:+.1f}</td><td class=n>{r.median_vr_0_20:.2f}</td></tr>"
        for _, r in sec.iterrows()
    )
    c = m["car_-1_1"]
    page = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Pricing the Breach: SEC Item 1.05 cyber disclosures</title>
<style>
:root{{--ink:#0f172a;--mute:#64748b;--line:#e2e8f0;--acc:#2563eb;--neg:#dc2626;--bg:#fff}}
@media (prefers-color-scheme:dark){{:root{{--ink:#e2e8f0;--mute:#94a3b8;--line:#334155;--bg:#0b1120}} img{{background:#fff;border-radius:6px}}}}
*{{box-sizing:border-box}}body{{margin:0;font:16px/1.6 system-ui,-apple-system,Segoe UI,sans-serif;color:var(--ink);background:var(--bg)}}
main{{max-width:980px;margin:0 auto;padding:40px 20px 80px}}h1{{font-size:2rem;line-height:1.2;margin:.2em 0}}
h2{{margin-top:2.4em;border-bottom:1px solid var(--line);padding-bottom:.3em}}.sub{{color:var(--mute)}}
.kpis{{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:14px;margin:28px 0}}
.kpi{{border:1px solid var(--line);border-radius:10px;padding:14px 16px}}.kpi b{{display:block;font-size:1.7rem}}
.kpi span{{color:var(--mute);font-size:.88rem}}img{{max-width:100%}}
table{{border-collapse:collapse;width:100%;font-size:.88rem}}th,td{{padding:6px 8px;border-bottom:1px solid var(--line);text-align:left}}
th{{cursor:pointer;position:sticky;top:0;background:var(--bg)}}td.n{{text-align:right;font-variant-numeric:tabular-nums}}
.wrap{{max-height:560px;overflow:auto;border:1px solid var(--line);border-radius:8px}}a{{color:var(--acc)}}
.note{{background:color-mix(in srgb,var(--acc) 8%,transparent);border-left:3px solid var(--acc);padding:10px 14px;border-radius:4px}}
code{{font-size:.9em}}
.links{{display:flex;flex-wrap:wrap;gap:10px;margin:6px 0 4px}}.links a{{border:1px solid var(--line);border-radius:999px;padding:4px 12px;font-size:.9rem;text-decoration:none}}.links a:hover,.links a:focus-visible{{text-decoration:underline;outline:2px solid var(--acc);outline-offset:2px}}
</style></head><body><main>
<p class=sub>CyAD 2027 Summit · research preview · updated {date.today().isoformat()}</p>
<nav class=links aria-label="CyAD 2027 Summit links">
<a href="{CFP_URL}" target="_blank" rel="noopener">CyAD 2027 Call for Proposals (NCyTE Center)</a>
<a href="{SCHED_URL}" target="_blank" rel="noopener">Proposal submission portal (Sched)</a>
<a href="sectors.html">Primer: 16 critical infrastructure sectors</a>
</nav>
<h1>Pricing the Breach: how markets react to SEC cyber incident disclosures</h1>
<p>Since December 2023, U.S. public companies must disclose <em>material cybersecurity incidents</em> on Form 8-K
Item 1.05 within four business days. We collected every original Item 1.05 filing from SEC EDGAR
({s['n_events']} filings) and measured the stock market's response with a market-model event study and GARCH volatility models.</p>

<div class=kpis>
<div class=kpi><b>{s['n_events']}</b><span>Item 1.05 filings (Dec 2023 – Dec 2026)</span></div>
<div class=kpi><b style="color:var(--neg)">{pct(c['mean'])}</b><span>mean 3-day abnormal return, days −1 to +1 (t = {c['t']:.1f}, n = {m['n']})</span></div>
<div class=kpi><b>{c['share_negative']:.0%}</b><span>of disclosures with a negative 3-day reaction</span></div>
<div class=kpi><b>p = {pl['paired_wilcoxon_logvr_0_20_p']:.2f}</b><span>volatility after disclosure vs. placebo dates: no significant rise</span></div>
</div>

<div class=note><b>Headline:</b> disclosures move the <em>price</em>, not the <em>risk</em>. Stocks fall about
{abs(c['mean']):.1f}% around the filing, and on placebo dates for the same firms the move is {pct(pl['placebo_mean_car_m1_p1'])}
(not significant). Volatility relative to the GARCH forecast is no higher after the filing than on those placebo dates.</div>

<h2>Cumulative abnormal returns</h2>
<img src="assets/caar.png" alt="Cumulative abnormal return from day −10 to +20 around the filing, with 95% band">
<p class=sub>Market model against SPY, estimated over days −250 to −11. Shaded band = 95% CI.
Some drift before day 0 is expected: many incidents become public before the company files its 8-K.</p>

<h2>Volatility: realized vs. GARCH forecast</h2>
<img src="assets/vol_ratio.png" alt="Volatility ratio per event">
<p class=sub>For each firm, a GARCH(1,1)-t model with a market-model mean is fit on days −250 to −1 and forecasts
variance for days 0–20. Ratio = realized abnormal-return volatility / forecast. Median {m['vr_0_20']['median']:.2f}
(placebo {pl['placebo_median_vr_0_20']:.2f}); {pl['share_event_vr_above_placebo']:.0%} of firms had a higher ratio after the
real filing than after their placebo date. A GARCH-X model with an event dummy in the variance equation gives a median
variance change of {pct(pl['event_median_gx_pct'])} (placebo {pct(pl['placebo_median_gx_pct'])}).</p>

<h2>By CISA critical infrastructure sector</h2>
<div class=wrap><table><thead><tr><th>Sector</th><th>n</th><th>Mean CAR −1..+1 (%)</th><th>Median CAR (%)</th><th>Median vol ratio</th></tr></thead>
<tbody>{sec_rows}</tbody></table></div>
<p class=sub>Sectors are mapped from SIC codes plus documented judgment calls. Most cells are too small for inference. See the <a href="sectors.html">16-sector primer</a> for context on each sector.</p>

<h2>Before vs. after the SEC's May 2024 guidance</h2>
<p>After May 21, 2024 the SEC asked companies to use Item 8.01 for incidents that are not (yet) material.
Mean 3-day abnormal return: {pct(g['pre_mean_car_m1_p1'])} before (n = {g['pre_n']}) vs. {pct(g['post_mean_car_m1_p1'])} after
(n = {g['post_n']}); Welch p = {g['welch_car_p']:.2f}. The direction suggests Item 1.05 filings became more selective,
but the sample is too small to say so.</p>

<h2>All filings</h2>
<div class=wrap><table id=ev><thead><tr><th>Filed</th><th>Company</th><th>Ticker</th><th>Sector</th>
<th>CAR −1..+1 (%)</th><th>Vol ratio</th><th>Note</th><th>EDGAR</th></tr></thead><tbody>
{''.join(rows)}</tbody></table></div>

<h2>Method and data</h2>
<ul>
<li><b>Events:</b> SEC EDGAR full-text search, Form 8-K with Item 1.05, original filings only (amendments kept separately). Day 0 = first trading day on or after the filing date.</li>
<li><b>Prices:</b> Yahoo Finance daily adjusted closes; SPY as the market proxy. {s['n_analyzed']} of {s['n_events']} filings had enough price history.</li>
<li><b>Main sample</b> excludes {s['n_microcap']} microcaps (price below $5 before the event), whose volatility is dominated by other news.</li>
<li><b>Placebo:</b> the same firms, with a pseudo-event {pl['shift_trading_days']} trading days before the real filing.</li>
<li><b>Download:</b> <a href="data/events.csv">events.csv</a> · <a href="data/event_results.csv">event_results.csv</a> ·
<a href="data/by_sector.csv">by_sector.csv</a> · <a href="data/placebo_results.csv">placebo_results.csv</a> · <a href="data/summary.json">summary.json</a></li>
</ul>
<h2>About the CyAD 2027 Summit</h2>
<p>This work is prepared for the NCyTE Center's CyAD (Cybersecurity Across Disciplines) 2027 Summit, delivered in person. Proposals are due February 7, 2027 at 4:00 PM Pacific.</p>
<ul>
<li><a href="{CFP_URL}" target="_blank" rel="noopener">CyAD 2027 Call for Proposals</a> — requirements and submission guidelines (ncyte.net)</li>
<li><a href="{SCHED_URL}" target="_blank" rel="noopener">Proposal submission portal</a> — speaker sign-in on Sched (cfp.sched.com)</li>
</ul>
<p class=sub>Preliminary research for a CyAD 2027 Summit proposal. Not investment advice.</p>
</main>
<script>
document.querySelectorAll('th').forEach((th,i)=>th.addEventListener('click',()=>{{
 const tb=th.closest('table').tBodies[0],rows=[...tb.rows],asc=th.dataset.asc!=='1';th.dataset.asc=asc?'1':'0';
 rows.sort((a,b)=>{{const x=a.cells[i].innerText,y=b.cells[i].innerText,nx=parseFloat(x),ny=parseFloat(y);
  const r=(!isNaN(nx)&&!isNaN(ny))?nx-ny:x.localeCompare(y);return asc?r:-r}});rows.forEach(r=>tb.appendChild(r))}}));
</script>
</body></html>"""
    (DOCS / "index.html").write_text(page)
    (DOCS / ".nojekyll").write_text("")
    print("wrote", DOCS / "index.html")


if __name__ == "__main__":
    main()
