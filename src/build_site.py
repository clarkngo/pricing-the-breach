"""Build docs/index.html (the study, as an editorial essay) from results/ and data/processed/."""
import html
import json
import shutil
from datetime import date
from pathlib import Path

import pandas as pd

from build_primer import slug
from charts import EVENT, PLACEBO, caar_chart, vol_dumbbell
from layout import footer, head, nav

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "results"
DATA = ROOT / "data" / "processed"
DOCS = ROOT / "docs"


def e(s):
    return html.escape(str(s))


def pct(x, d=1):
    return f"{x:+.{d}f}%".replace("-", "−")


def num_cell(v, fmt="{:+.1f}", neg_red=True):
    if pd.isna(v):
        return "<td class=n data-v=''>—</td>"
    cls = "n neg" if (neg_red and v < 0) else "n"
    return f"<td class='{cls}' data-v='{v}'>{fmt.format(v).replace('-', '−')}</td>"


def th(label):
    return f"<th scope=col><button class=sortbtn type=button>{label}</button></th>"


SPECIMEN = """<div class="specimen reveal" aria-hidden="true">
<span class="label l1">Specimen · 8-K 1.05</span>
<span class="label l2">Price <b>{car}</b> · Risk flat</span>
<span class="label l3">Day −10</span><span class="label l4">Day +20</span>
<svg viewBox="0 0 300 300">
 <defs><radialGradient id="g" cx="50%" cy="50%" r="50%"><stop offset="0" stop-color="#ffb547" stop-opacity=".35"/><stop offset="1" stop-color="#ffb547" stop-opacity="0"/></radialGradient></defs>
 <g stroke="rgba(236,230,216,.07)">{grid}</g>
 <rect x="20" y="88" width="260" height="44" fill="rgba(47,149,204,.10)"/>
 <rect x="150" y="150" width="130" height="44" fill="rgba(212,128,28,.12)"/>
 <line x1="150" y1="30" x2="150" y2="270" stroke="#ffb547" stroke-dasharray="4 5" stroke-width="1.2"/>
 <circle cx="150" cy="110" r="38" fill="url(#g)"/>
 <path class="spec-line" d="{path}" fill="none" stroke="#ece6d8" stroke-width="2.2" stroke-linejoin="round" stroke-linecap="round"/>
 <circle class="spec-pulse" cx="150" cy="110" r="5" fill="#ffb547"/>
 <text x="156" y="44" fill="#ffb547" font-family="JetBrains Mono, monospace" font-size="9" letter-spacing="1.5">FILING</text>
 <text x="26" y="82" fill="#8f88a3" font-family="JetBrains Mono, monospace" font-size="8" letter-spacing="1.2">SAME SPREAD BEFORE</text>
 <text x="156" y="208" fill="#8f88a3" font-family="JetBrains Mono, monospace" font-size="8" letter-spacing="1.2">…AND AFTER, LOWER</text>
</svg></div>"""


def specimen(car):
    # A jittery price path with the same amplitude before and after a step down at the filing.
    import random
    rnd = random.Random(7)
    pts, x = [], 20
    while x <= 280:
        base = 110 if x < 150 else 172
        pts.append((x, base + rnd.uniform(-18, 18)))
        x += 10
    pts.insert(next(i for i, p in enumerate(pts) if p[0] >= 150), (150, 110))
    d = "M" + " L".join(f"{a:.0f} {b:.1f}" for a, b in pts)
    grid = "".join(f"<line x1='20' x2='280' y1='{y}' y2='{y}'/>" for y in range(40, 271, 40))
    return SPECIMEN.format(car=pct(car), path=d, grid=grid)


def main():
    (DOCS / "assets").mkdir(parents=True, exist_ok=True)
    (DOCS / "data").mkdir(exist_ok=True)
    for f in [DATA / "events.csv", RES / "event_results.csv", RES / "by_sector.csv", RES / "caar.csv",
              RES / "placebo_results.csv", RES / "summary.json"]:
        shutil.copy(f, DOCS / "data" / f.name)
    for old in ["caar.png", "vol_ratio.png"]:  # superseded by inline SVG charts
        (DOCS / "assets" / old).unlink(missing_ok=True)

    s = json.load(open(RES / "summary.json"))
    m = s["samples"]["main_ex_microcap"]
    pl, g = s["placebo"], s["guidance_split"]
    c3 = m["car_-1_1"]
    ev = pd.read_csv(DATA / "events.csv")
    er = pd.read_csv(RES / "event_results.csv")
    sec = pd.read_csv(RES / "by_sector.csv")
    caar = pd.read_csv(RES / "caar.csv")
    plr = pd.read_csv(RES / "placebo_results.csv")
    main_s = er[~er.microcap]
    no_filing = 16 - ev.sector.nunique()
    first, last = ev.file_date.min(), ev.file_date.max()
    span = f"{pd.Timestamp(first):%b %Y} – {pd.Timestamp(last):%b %Y}"

    # all-filings table
    rows = []
    for r in ev.itertuples():
        x = er[er.accession == r.accession]
        if len(x):
            x = x.iloc[0]
            car, vr = num_cell(x["car_-1_1"]), num_cell(x.vr_0_20, "{:.2f}×", neg_red=False)
            note = "microcap" if x.microcap else ""
        else:
            car = vr = "<td class=n data-v=''>—</td>"
            note = "no price data"
        rows.append(f"<tr><td data-v='{r.file_date}'>{r.file_date}</td><td>{e(r.company.title())}</td>"
                    f"<td style='font-family:var(--mono);font-size:.8rem'>{e(r.ticker) if isinstance(r.ticker, str) else '—'}</td>"
                    f"<td>{e(r.sector)}</td>{car}{vr}<td class=muted>{note}</td>"
                    f"<td><a href='{r.url}' target='_blank' rel='noopener'>EDGAR ↗</a></td></tr>")
    sec_rows = "".join(
        f"<tr><td><a href='sectors.html#{slug(r.sector)}'>{e(r.sector)}</a></td>"
        f"<td class=n data-v='{r.n}'>{r.n}</td>{num_cell(r.mean_car_m1_p1)}{num_cell(r.median_car_m1_p1)}"
        f"{num_cell(r.median_vr_0_20, '{:.2f}×', neg_red=False)}</tr>"
        for r in sec.itertuples())

    body = f"""
<header class="hero wrap">
 <div>
  <div class="eyebrow reveal">CyAD 2027 · Research preview · Finance &amp; Commercial</div>
  <h1 class="reveal">Breaches move the <em>price</em>, not the risk</h1>
  <p class="dek reveal">When a public company tells the SEC it has been hacked, its stock falls about
  {abs(c3['mean']):.1f}% in three days. What doesn't change is how much the stock swings afterward.
  A study of every Form 8-K Item 1.05 cyber disclosure since the rule took effect.</p>
  <div class="meta reveal"><span>Filings <b>{s['n_events']}</b></span><span>Analyzed <b>{s['n_analyzed']}</b></span>
  <span>Main sample <b>{m['n']}</b></span><span>Window <b>{span}</b></span></div>
  <div class="btns reveal"><a class="btn" href="#findings">Read the findings ↓</a>
  <a class="btn ghost" href="sectors.html">The 16-sector primer</a></div>
 </div>
 {specimen(c3['mean'])}
</header>

<main class="article" id="findings">
 <p class="lead reveal">Since December 18, 2023, U.S. public companies have had four business days to disclose a
 <em>material</em> cybersecurity incident, once they decide it is material, on Form 8-K under a new Item 1.05. The rule
 turned breaches into something markets rarely get: public, time-stamped events that are comparable across companies.
 We collected all {s['n_events']} original Item 1.05 filings from SEC EDGAR and asked two questions. How much does a
 disclosure cost shareholders? And does it make the stock riskier?</p>

 <div class="stats reveal">
  <div class="stat"><div class="v neg">{pct(c3['mean'])}</div><div class="k">mean abnormal return, day −1 to +1 · t = {c3['t']:.1f}</div></div>
  <div class="stat"><div class="v">{c3['share_negative']:.0%}</div><div class="k">of disclosures followed by a 3-day drop</div></div>
  <div class="stat"><div class="v">{pct(pl['placebo_mean_car_m1_p1'])}</div><div class="k">same firms on placebo dates · not significant</div></div>
  <div class="stat"><div class="v">p = {pl['paired_wilcoxon_logvr_0_20_p']:.2f}</div><div class="k">post-filing volatility vs. placebo · no rise</div></div>
 </div>

 <h2 class="reveal"><span class="num">I · The rule</span>Four business days to tell <em>the market</em></h2>
 <p class="reveal">Item 1.05 requires a company to describe the incident's nature, scope, and timing, and its material
 impact or reasonably likely impact. In May 2024 the SEC clarified that incidents a company has not yet judged material
 belong under Item 8.01 instead. {g['pre_n']} of our main-sample filings came before that guidance and {g['post_n']} after.</p>
 <div class="note sky reveal"><div class="h">Why this is a natural experiment</div><p>Before the rule, breach timing came from
 press reports and leaks, and each source dated incidents differently. Now each filing has a date and a legal standard
 behind it, so we can line up dozens of companies on the same clock.</p></div>

 <h2 class="reveal"><span class="num">II · The price</span>Investors mark it down, <em>fast</em></h2>
 <p class="reveal">We estimate each firm's normal relationship with the market (SPY) over the year before the filing, then
 measure the abnormal return: how far the stock moved beyond what the market explains. Averaged across the {m['n']}
 firms in the main sample, the drop is concentrated in the first days after filing and does not recover by day 20.</p>
 <figure class="figure wide reveal">
  <p class="ftitle">Cumulative abnormal return around the filing</p>
  <p class="fsub">Average across {m['n']} firms; shaded band is the 95% confidence interval for disclosures. Hover for daily values.</p>
  <div class="legend"><span><i style="background:{EVENT}"></i>Disclosure</span><span><i style="background:{PLACEBO}"></i>Same firms, placebo date ({pl['shift_trading_days']} trading days earlier)</span></div>
  <div class="chart"><div class="cs">{caar_chart(caar)}</div></div>
  <figcaption><span><b>Reading it</b> &nbsp;Some decline starts before day 0. Many incidents become public before the 8-K is filed.</span>
  <span><a href="data/caar.csv">caar.csv</a></span></figcaption>
 </figure>
 <blockquote class="pull reveal">A cyber disclosure is priced like a one-time bill, not like a new kind of company.</blockquote>

 <h2 class="reveal"><span class="num">III · The risk</span>Volatility <em>doesn't</em> follow</h2>
 <p class="reveal">If a breach made a company fundamentally riskier, its stock should swing more afterward. For each firm
 we fit a GARCH(1,1) model, a standard model of how volatility clusters, on the year before the filing and asked it to
 forecast the next 20 trading days. Then we compared that forecast with what actually happened, after the real filing
 and after a placebo date for the same firm.</p>
 <figure class="figure wide reveal">
  <p class="ftitle">Realized volatility ÷ GARCH forecast, days 0–20</p>
  <p class="fsub">One row per firm, sorted by the post-filing ratio. Right of the dashed line means the stock swung more than forecast. Hover a row for details.</p>
  <div class="legend"><span><i class="dot" style="background:{EVENT}"></i>After the real filing</span><span><i class="dot" style="background:{PLACEBO}"></i>After a placebo date</span></div>
  <div class="chart"><div class="cs">{vol_dumbbell(main_s, plr)}</div></div>
  <figcaption><span><b>Result</b> &nbsp;Median {m['vr_0_20']['median']:.2f}× after filing vs. {pl['placebo_median_vr_0_20']:.2f}× on placebo dates;
  {pl['share_event_vr_above_placebo']:.0%} of firms were higher after the filing (paired Wilcoxon p = {pl['paired_wilcoxon_logvr_0_20_p']:.2f}).</span>
  <span>Axis capped at 5×</span></figcaption>
 </figure>
 <div class="note violet reveal"><div class="h">A second test</div><p>A GARCH-X model adds an event-window term to the variance equation.
 The median estimated change in variance is {pct(pl['event_median_gx_pct'])} after filings and {pct(pl['placebo_median_gx_pct'])} on placebo dates:
 again, no sign of a lasting jump in risk.</p></div>

 <h2 class="reveal"><span class="num">IV · Across sectors</span>Where the bill <em>lands</em></h2>
 <p class="reveal">Filers are mapped to CISA's 16 critical infrastructure sectors. Most sectors have too few firms for inference,
 and {no_filing} of the 16 have no filings at all, because their operators are mostly public agencies that do not report to the SEC.
 The <a href="sectors.html">16-sector primer</a> covers each one.</p>
 <div class="tablewrap reveal"><table class="sortable"><thead><tr>{th('Sector')}{th('n')}{th('Mean 3-day AR')}{th('Median 3-day AR')}{th('Median vol ratio')}</tr></thead>
 <tbody>{sec_rows}</tbody></table></div>

 <h2 class="reveal"><span class="num">V · The guidance</span>Did the SEC's May 2024 memo <em>change</em> anything?</h2>
 <p class="reveal">After the SEC steered not-yet-material incidents to Item 8.01, the average 3-day reaction to Item 1.05 filings
 grew from {pct(g['pre_mean_car_m1_p1'])} (n = {g['pre_n']}) to {pct(g['post_mean_car_m1_p1'])} (n = {g['post_n']}).
 That fits the idea that 1.05 became reserved for serious incidents, but the difference is not significant (Welch p = {g['welch_car_p']:.2f}).
 Adding Item 8.01 filings is the next step.</p>

 <h2 class="reveal"><span class="num">VI · The record</span>Every filing</h2>
 <p class="reveal">Click a column to sort. "Vol ratio" is realized ÷ GARCH-forecast volatility over days 0–20.</p>
 <div class="tablewrap wide reveal"><table class="sortable"><thead><tr>{th('Filed')}{th('Company')}{th('Ticker')}{th('Sector')}{th('3-day AR')}{th('Vol ratio')}{th('Note')}<th scope=col>Filing</th></tr></thead>
 <tbody>{''.join(rows)}</tbody></table></div>

 <h2 class="reveal"><span class="num">Method</span>How it was built</h2>
 <ul class="method reveal">
  <li><b>Events</b><span>SEC EDGAR full-text search for Form 8-K with Item 1.05, original filings only (amendments kept separately). Day 0 is the first trading day on or after the filing date.</span></li>
  <li><b>Prices</b><span>Daily adjusted closes from Yahoo Finance, with SPY as the market. {s['n_analyzed']} of {s['n_events']} filings had enough history.</span></li>
  <li><b>Returns</b><span>Market model estimated on days −250 to −11; cumulative abnormal returns over [−1, +1], [0, +5], and [0, +20].</span></li>
  <li><b>Volatility</b><span>GARCH(1,1) with Student-t errors fit on days −250 to −1, forecasting days 0–20; plus a GARCH-X with an event dummy, fit by quasi-maximum likelihood.</span></li>
  <li><b>Placebo</b><span>The same firms with a pseudo-event {pl['shift_trading_days']} trading days earlier.</span></li>
  <li><b>Sample</b><span>The main sample excludes {s['n_microcap']} microcaps (price under $5 before the event).</span></li>
  <li><b>Reproduce</b><span><code>make setup &amp;&amp; make all</code> in the <a href="https://github.com/clarkngo/pricing-the-breach" target="_blank" rel="noopener">repository ↗</a>. Data:
   <a href="data/events.csv">events</a> · <a href="data/event_results.csv">results</a> · <a href="data/placebo_results.csv">placebo</a> · <a href="data/summary.json">summary</a></span></li>
 </ul>
 <div class="note rose reveal"><div class="h">Limits</div><p>The sample is small ({m['n']} firms), sector labels come from SIC codes plus judgment calls,
 and prices come from a free source. Item 1.05 also covers only incidents a company calls material, which is a selected and possibly shrinking set.</p></div>

 <section class="takeaways reveal" aria-labelledby="tk"><div class="eyebrow">Takeaways</div><h3 id="tk">What to carry into the room</h3>
 <ol>
  <li>Markets react to Item 1.05 disclosures: about {abs(c3['mean']):.1f}% lost in three days, with {c3['share_negative']:.0%} of firms falling.</li>
  <li>The reaction is a one-time repricing. Volatility after the filing looks like any other period for the same firm.</li>
  <li>Some of the drop comes before the filing, so the 8-K is often not the first news.</li>
  <li>SEC data covers only public companies. {no_filing} of the 16 critical infrastructure sectors are almost invisible to it.</li>
 </ol></section>

 <a class="next reveal" href="sectors.html"><div class="eyebrow">Next · Primer</div>
 <div class="t">Sixteen sectors, from dams to <em>data centers</em> →</div></a>
</main>
"""
    page = head("Pricing the Breach — how markets react to SEC cyber disclosures",
                "Event study and GARCH analysis of every SEC Form 8-K Item 1.05 cybersecurity incident disclosure.") \
        + nav("study") + body + footer(date.today().isoformat())
    (DOCS / "index.html").write_text(page)
    (DOCS / ".nojekyll").write_text("")
    print("wrote", DOCS / "index.html")


if __name__ == "__main__":
    main()
