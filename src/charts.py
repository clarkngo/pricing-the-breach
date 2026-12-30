"""Inline SVG charts for the site, styled by docs/assets/site.css (dark surface #0e0c19).

Series colors are validated for the dark surface (dataviz validator): disclosure #d4801c, placebo #2f95cc.
"""
import html
import math

EVENT = "#d4801c"
PLACEBO = "#2f95cc"
SURFACE = "#171427"


def _a(s):
    return html.escape(str(s), quote=True)


def _sw(color):
    return f"<span class=sw style='background:{color}'></span>"


def caar_chart(c):
    """Cumulative abnormal return, days -10..+20: disclosure (with 95% band) vs. placebo."""
    W, H = 760, 380
    L, R, T, B = 52, 132, 18, 40
    pw, ph = W - L - R, H - T - B
    lo_band = c.caar_main - 1.96 * c.caar_main_se
    hi_band = c.caar_main + 1.96 * c.caar_main_se
    ymin = math.floor(min(lo_band.min(), c.caar_placebo.min()) / 2) * 2
    ymax = math.ceil(max(hi_band.max(), c.caar_placebo.max()) / 2) * 2
    x0, x1 = int(c.rel_day.min()), int(c.rel_day.max())

    def X(d):
        return L + (d - x0) / (x1 - x0) * pw

    def Y(v):
        return T + (ymax - v) / (ymax - ymin) * ph

    out = [f"<svg viewBox='0 0 {W} {H}' role='img' aria-labelledby='caar-t caar-d'>",
           "<title id='caar-t'>Cumulative abnormal return around Item 1.05 filings</title>",
           f"<desc id='caar-d'>Disclosure firms fall to {c.caar_main.iloc[-1]:+.1f}% by day 20; "
           f"the same firms on placebo dates end at {c.caar_placebo.iloc[-1]:+.1f}%.</desc>"]
    # grid + y axis
    out.append("<g class='grid'>")
    for v in range(ymin, ymax + 1, 2):
        out.append(f"<line x1='{L}' x2='{L + pw}' y1='{Y(v):.1f}' y2='{Y(v):.1f}'/>")
    out.append("</g><g class='axis'>")
    for v in range(ymin, ymax + 1, 2):
        out.append(f"<text x='{L - 10}' y='{Y(v) + 4:.1f}' text-anchor='end'>{v:+d}%</text>" if v else
                   f"<text x='{L - 10}' y='{Y(v) + 4:.1f}' text-anchor='end'>0%</text>")
    for d in range(x0, x1 + 1, 5):
        out.append(f"<text x='{X(d):.1f}' y='{T + ph + 24}' text-anchor='middle'>{d:+d}</text>" if d else
                   f"<text x='{X(d):.1f}' y='{T + ph + 24}' text-anchor='middle'>0</text>")
    out.append(f"<text x='{L + pw / 2:.1f}' y='{H - 2}' text-anchor='middle'>trading days from the 8-K filing</text>")
    out.append("</g>")
    # zero line slightly stronger
    out.append(f"<line x1='{L}' x2='{L + pw}' y1='{Y(0):.1f}' y2='{Y(0):.1f}' stroke='rgba(236,230,216,.22)' stroke-width='1'/>")
    # reference: day 0
    out.append(f"<line class='ref' x1='{X(0):.1f}' x2='{X(0):.1f}' y1='{T}' y2='{T + ph}'/>")
    out.append(f"<text class='ref-label' x='{X(0) + 6:.1f}' y='{T + 12}'>filing · day 0</text>")
    # band
    pts_hi = " ".join(f"{X(d):.1f},{Y(v):.1f}" for d, v in zip(c.rel_day, hi_band))
    pts_lo = " ".join(f"{X(d):.1f},{Y(v):.1f}" for d, v in zip(c.rel_day[::-1], lo_band[::-1]))
    out.append(f"<polygon points='{pts_hi} {pts_lo}' fill='{EVENT}' fill-opacity='0.12'/>")
    # lines
    for col, color in (("caar_placebo", PLACEBO), ("caar_main", EVENT)):
        pts = " ".join(f"{X(d):.1f},{Y(v):.1f}" for d, v in zip(c.rel_day, c[col]))
        out.append(f"<polyline points='{pts}' fill='none' stroke='{color}' stroke-width='2' "
                   "stroke-linejoin='round' stroke-linecap='round'/>")
    # end dots + direct labels (kept apart)
    ye, yp = Y(c.caar_main.iloc[-1]), Y(c.caar_placebo.iloc[-1])
    ly_e, ly_p = ye, yp
    if abs(ly_e - ly_p) < 30:
        mid = (ly_e + ly_p) / 2
        ly_e, ly_p = (mid + 15, mid - 15) if ye > yp else (mid - 15, mid + 15)
    for y, ly, color, name, v in ((ye, ly_e, EVENT, "Disclosure", c.caar_main.iloc[-1]),
                                  (yp, ly_p, PLACEBO, "Placebo", c.caar_placebo.iloc[-1])):
        out.append(f"<circle cx='{X(x1):.1f}' cy='{y:.1f}' r='4.5' fill='{color}' stroke='{SURFACE}' stroke-width='2'/>")
        out.append(f"<text class='lbl' x='{X(x1) + 12:.1f}' y='{ly - 2:.1f}'>{name}</text>")
        out.append(f"<text class='lbl' x='{X(x1) + 12:.1f}' y='{ly + 13:.1f}' style='font-family:var(--mono);font-size:11px;fill:var(--paper-2)'>{v:+.1f}%</text>")
    # crosshair + hit columns
    out.append(f"<line class='xhair' x1='0' x2='0' y1='{T}' y2='{T + ph}'/>")
    step = pw / (x1 - x0)
    for r in c.itertuples():
        tip = (f"<div class=tt>Day {int(r.rel_day):+d}</div>"
               f"{_sw(EVENT)}Disclosure <b>{r.caar_main:+.2f}%</b><br>"
               f"<span class=muted style='margin-left:1.05rem'>95% CI {r.caar_main - 1.96 * r.caar_main_se:+.1f} to "
               f"{r.caar_main + 1.96 * r.caar_main_se:+.1f}</span><br>"
               f"{_sw(PLACEBO)}Placebo <b>{r.caar_placebo:+.2f}%</b>")
        out.append(f"<rect class='hit' x='{X(r.rel_day) - step / 2:.1f}' y='{T}' width='{step:.1f}' height='{ph}' "
                   f"data-cx='{X(r.rel_day):.1f}' data-tip='{_a(tip)}' tabindex='-1'/>")
    out.append("</svg>")
    return "".join(out)


def vol_dumbbell(m, pl, lo=0.25, hi=5.0):
    """Per-firm volatility ratio (realized / GARCH forecast, days 0-20): placebo dot -> disclosure dot."""
    pm = pl.set_index("accession")
    rows = m.sort_values("vr_0_20").reset_index(drop=True)
    W, rh = 760, 17
    L, R, T, B = 74, 40, 30, 40
    pw = W - L - R
    H = T + B + rh * len(rows)

    def X(v):
        v = min(max(v, lo), hi)
        return L + (math.log(v) - math.log(lo)) / (math.log(hi) - math.log(lo)) * pw

    ticks = [0.25, 0.5, 1, 2, 4]
    out = [f"<svg viewBox='0 0 {W} {H}' role='img' aria-labelledby='vr-t vr-d'>",
           "<title id='vr-t'>Volatility ratio after disclosure vs. placebo, by firm</title>",
           "<desc id='vr-d'>Each row is a firm. Dots compare realized abnormal-return volatility to the GARCH forecast "
           "after the real filing and after a placebo date; values above 1 mean volatility exceeded the forecast.</desc>",
           "<g class='grid'>"]
    for t in ticks:
        out.append(f"<line x1='{X(t):.1f}' x2='{X(t):.1f}' y1='{T}' y2='{T + rh * len(rows)}'/>")
    out.append("</g><g class='axis'>")
    for t in ticks:
        out.append(f"<text x='{X(t):.1f}' y='{T - 12}' text-anchor='middle'>{t:g}×</text>")
        out.append(f"<text x='{X(t):.1f}' y='{T + rh * len(rows) + 22}' text-anchor='middle'>{t:g}×</text>")
    out.append("</g>")
    out.append(f"<line class='ref' x1='{X(1):.1f}' x2='{X(1):.1f}' y1='{T - 4}' y2='{T + rh * len(rows)}'/>")
    for i, r in enumerate(rows.itertuples()):
        y = T + rh * i + rh / 2
        pv = float(pm.loc[r.accession, "vr_0_20"]) if r.accession in pm.index else float("nan")
        ev = float(r.vr_0_20)
        tip = (f"<div class=tt>{_a(r.ticker)} · {_a(r.file_date)}</div><b>{_a(r.company.title())}</b><br>"
               f"{_sw(EVENT)}After filing <b>{ev:.2f}×</b><br>{_sw(PLACEBO)}Placebo <b>{pv:.2f}×</b><br>"
               f"<span class=muted>3-day abnormal return {rows.at[r.Index, 'car_-1_1']:+.1f}%</span>")
        out.append(f"<g class='row'><rect class='row-hit' x='0' y='{y - rh / 2:.1f}' width='{W}' height='{rh}' "
                   f"data-tip='{_a(tip)}'/>")
        out.append(f"<text x='{L - 14}' y='{y + 4:.1f}' text-anchor='end' style='font-family:var(--mono);font-size:10.5px;fill:var(--paper-2)'>{_a(r.ticker)}</text>")
        if not math.isnan(pv):
            out.append(f"<line x1='{X(pv):.1f}' x2='{X(ev):.1f}' y1='{y:.1f}' y2='{y:.1f}' stroke='rgba(236,230,216,.22)' stroke-width='1.5'/>")
            out.append(f"<circle cx='{X(pv):.1f}' cy='{y:.1f}' r='4.5' fill='{PLACEBO}' stroke='{SURFACE}' stroke-width='2'/>")
            if pv > hi:
                out.append(f"<text x='{X(hi) + 9:.1f}' y='{y + 4:.1f}' style='font-family:var(--mono);font-size:10px;fill:var(--muted)'>→ {pv:.0f}×</text>")
        out.append(f"<circle cx='{X(ev):.1f}' cy='{y:.1f}' r='4.5' fill='{EVENT}' stroke='{SURFACE}' stroke-width='2'/></g>")
    out.append(f"<text class='ref-label' x='{X(1) + 6:.1f}' y='{T + rh * len(rows) + 36}'>1× = GARCH forecast</text>")
    out.append("</svg>")
    return "".join(out)
