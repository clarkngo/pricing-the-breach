"""Event study + GARCH analysis of SEC Item 1.05 cyber incident disclosures.

Per event (day 0 = first trading day on/after the 8-K filing date):
  1. Market model (SPY) on estimation window [-250, -11] -> abnormal returns (AR), CARs.
  2. GARCH(1,1)-t with market-model mean fit on [-250, -1]; forecast variance for days 0..20;
     volatility ratio VR = realized abnormal-return vol / GARCH-forecast vol.
  3. GARCH-X: variance equation with an event dummy D_t = 1 on days 0..20,
     sigma2_t = omega + alpha*e2_{t-1} + beta*sigma2_{t-1} + gamma*D_t, fit by QMLE on [-250, +60];
     likelihood-ratio test of gamma = 0.

Outputs: results/event_results.csv, results/caar.csv, results/summary.json, results/*.png
"""
import json
import warnings
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from arch import arch_model
from scipy import optimize, stats

warnings.filterwarnings("ignore")
ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "processed"
RES = ROOT / "results"
EST = (-250, -11)
POST = 20          # event window for volatility, days 0..POST
GX_END = 60        # GARCH-X sample runs to +60 (or what is available)
MIN_EST = 120
MICROCAP_PRICE = 5.0
PLACEBO_SHIFT = 60


def garch_x(e, d):
    """QMLE of GARCH(1,1) with additive event dummy in the variance. Returns (params, llf, llf_restricted)."""
    e = np.asarray(e, float)
    d = np.asarray(d, float)
    v0 = e.var()

    def nll(p, use_g=True):
        w, a, b = p[:3]
        g = p[3] if use_g else 0.0
        if w <= 0 or a < 0 or b < 0 or a + b >= 0.999 or w + g <= 0:
            return 1e10
        s2 = np.empty_like(e)
        s2[0] = v0
        for t in range(1, len(e)):
            s2[t] = w + a * e[t - 1] ** 2 + b * s2[t - 1] + g * d[t]
            if s2[t] <= 0:
                return 1e10
        return 0.5 * np.sum(np.log(2 * np.pi) + np.log(s2) + e**2 / s2)

    x0 = [v0 * 0.05, 0.05, 0.9]
    r0 = optimize.minimize(lambda p: nll(p, False), x0, method="Nelder-Mead",
                           options={"maxiter": 4000, "xatol": 1e-7, "fatol": 1e-7})
    best = None
    for g0 in (0.0, v0 * 0.5, v0 * 2):
        r1 = optimize.minimize(nll, list(r0.x) + [g0], method="Nelder-Mead",
                               options={"maxiter": 6000, "xatol": 1e-7, "fatol": 1e-7})
        if best is None or r1.fun < best.fun:
            best = r1
    return best.x, -best.fun, -r0.fun


def analyze_event(ev, px):
    t = ev.ticker
    if t not in px or px[t].notna().sum() < MIN_EST:
        return None
    p = px[[t, "SPY"]].dropna()
    r = 100 * np.log(p).diff().dropna()
    dates = r.index
    after = dates[dates >= pd.Timestamp(ev.file_date)]
    if len(after) < 6:
        return None
    i0 = dates.get_loc(after[0])
    if i0 + EST[0] < 0:
        return None
    rel = np.arange(len(r)) - i0
    r = r.assign(rel=rel)

    est = r[(r.rel >= EST[0]) & (r.rel <= EST[1])]
    if len(est) < MIN_EST:
        return None
    b, a = np.polyfit(est.SPY, est[t], 1)
    r["ar"] = r[t] - (a + b * r.SPY)
    s_est = r.loc[est.index, "ar"].std(ddof=2)

    def car(lo, hi):
        w = r[(r.rel >= lo) & (r.rel <= hi)]
        if len(w) < hi - lo + 1:
            return np.nan, np.nan
        c = w.ar.sum()
        return c, c / (s_est * np.sqrt(len(w)))

    out = {
        "accession": ev.accession, "ticker": t, "company": ev.company, "file_date": ev.file_date,
        "event_day": after[0].date().isoformat(), "sector": ev.sector, "cyad_category": ev.cyad_category,
        "post_guidance": bool(ev.post_guidance), "beta": b, "est_vol_ann": s_est * np.sqrt(252),
        "price_pre": float(p[t].iloc[i0]),
    }
    out["microcap"] = out["price_pre"] < MICROCAP_PRICE
    for lo, hi in [(-1, 1), (0, 1), (0, 5), (0, 20)]:
        out[f"car_{lo}_{hi}"], out[f"scar_{lo}_{hi}"] = car(lo, hi)

    # --- GARCH(1,1)-t forecast and volatility ratio ---
    fit_win = r[(r.rel >= EST[0]) & (r.rel <= -1)]
    post = r[(r.rel >= 0) & (r.rel <= POST)]
    am = arch_model(fit_win[t], x=fit_win[["SPY"]], mean="LS", vol="GARCH", p=1, q=1, dist="t", rescale=False)
    g = am.fit(disp="off")
    h = len(post)
    fvar = g.forecast(horizon=h, x={"SPY": np.zeros((1, h))}, reindex=False).variance.values[-1]
    resid_post = post[t] - (g.params["Const"] + g.params["SPY"] * post.SPY)
    out["garch_alpha"], out["garch_beta"] = g.params["alpha[1]"], g.params["beta[1]"]
    out["garch_persist"] = g.params["alpha[1]"] + g.params["beta[1]"]
    out["vr_0_20"] = float(np.sqrt(np.mean(resid_post.values**2) / np.mean(fvar)))
    k = min(6, h)
    out["vr_0_5"] = float(np.sqrt(np.mean(resid_post.values[:k] ** 2) / np.mean(fvar[:k])))
    out["post_days"] = h

    # --- GARCH-X with event dummy ---
    gx = r[(r.rel >= EST[0]) & (r.rel <= GX_END)]
    d = ((gx.rel >= 0) & (gx.rel <= POST)).astype(float)
    e = gx.ar - gx.ar[gx.rel <= -1].mean()
    (w, al, be, gam), ll1, ll0 = garch_x(e.values, d.values)
    uncond = w / (1 - al - be)
    lr = max(0.0, 2 * (ll1 - ll0))
    out.update({
        "gx_gamma": gam, "gx_uncond_var": uncond,
        "gx_var_increase_pct": 100 * gam / uncond,  # event-window variance uplift vs. normal
        "gx_lr": lr, "gx_p": float(stats.chi2.sf(lr, 1)),
    })
    out["ar_path"] = {int(k_): float(v) for k_, v in r[(r.rel >= -10) & (r.rel <= 20)].set_index("rel").ar.items()}
    return out


def tstat(x):
    x = pd.Series(x).dropna()
    if len(x) < 3:
        return np.nan, np.nan
    tt = stats.ttest_1samp(x, 0)
    return float(tt.statistic), float(tt.pvalue)


def group_summary(df, by):
    rows = []
    for k, g in df.groupby(by):
        rows.append({
            by: k, "n": len(g),
            "mean_car_m1_p1": g["car_-1_1"].mean(), "median_car_m1_p1": g["car_-1_1"].median(),
            "mean_car_0_20": g["car_0_20"].mean(),
            "median_vr_0_20": g.vr_0_20.median(), "share_vr_gt1": (g.vr_0_20 > 1).mean(),
            "median_gx_var_increase_pct": g.gx_var_increase_pct.median(),
            "share_gx_sig_5pct": (g.gx_p < 0.05).mean(),
        })
    return pd.DataFrame(rows)


def main():
    RES.mkdir(exist_ok=True)
    ev = pd.read_csv(DATA / "events.csv")
    px = pd.read_csv(DATA / "prices.csv", index_col=0, parse_dates=True)
    results, skipped = [], []
    for _, e in ev.iterrows():
        try:
            o = analyze_event(e, px)
        except Exception as x:
            o = None
            print("error", e.ticker, x)
        (results if o else skipped).append(o or {"ticker": e.ticker, "file_date": e.file_date})
    paths = {o["accession"]: o.pop("ar_path") for o in results}
    df = pd.DataFrame(results)
    df.to_csv(RES / "event_results.csv", index=False)

    main_s = df[~df.microcap]
    caar = pd.DataFrame(paths).T.reindex(columns=range(-10, 21))
    caar_main = caar.loc[main_s.accession].cumsum(axis=1)
    caar_all = caar.cumsum(axis=1)
    pd.DataFrame({"rel_day": caar.columns, "caar_main": caar_main.mean().values,
                  "caar_main_se": (caar_main.std() / np.sqrt(caar_main.notna().sum())).values,
                  "caar_all": caar_all.mean().values}).to_csv(RES / "caar.csv", index=False)

    summ = {"n_events": int(len(ev)), "n_analyzed": int(len(df)), "n_microcap": int(df.microcap.sum()),
            "skipped": skipped, "samples": {}}
    for name, s in [("all", df), ("main_ex_microcap", main_s)]:
        block = {"n": int(len(s))}
        for col in ["car_-1_1", "car_0_1", "car_0_5", "car_0_20"]:
            tt, pv = tstat(s[col])
            block[col] = {"mean": float(s[col].mean()), "median": float(s[col].median()), "t": tt, "p": pv,
                          "share_negative": float((s[col] < 0).mean())}
        lv = np.log(s.vr_0_20.dropna())
        tt, pv = tstat(lv)
        block["vr_0_20"] = {"median": float(s.vr_0_20.median()), "share_gt1": float((s.vr_0_20 > 1).mean()),
                            "t_logvr": tt, "p_logvr": pv}
        lv5 = np.log(s.vr_0_5.dropna())
        tt5, pv5 = tstat(lv5)
        block["vr_0_5"] = {"median": float(s.vr_0_5.median()), "share_gt1": float((s.vr_0_5 > 1).mean()),
                           "t_logvr": tt5, "p_logvr": pv5}
        block["garch_x"] = {"median_var_increase_pct": float(s.gx_var_increase_pct.median()),
                            "share_gamma_pos": float((s.gx_gamma > 0).mean()),
                            "share_sig_5pct": float((s.gx_p < 0.05).mean()),
                            "share_sig_pos_5pct": float(((s.gx_p < 0.05) & (s.gx_gamma > 0)).mean())}
        summ["samples"][name] = block
    # pre vs post SEC May-2024 guidance (main sample)
    a, b = main_s[~main_s.post_guidance], main_s[main_s.post_guidance]
    summ["guidance_split"] = {
        "pre_n": int(len(a)), "post_n": int(len(b)),
        "pre_mean_car_m1_p1": float(a["car_-1_1"].mean()), "post_mean_car_m1_p1": float(b["car_-1_1"].mean()),
        "pre_median_vr": float(a.vr_0_20.median()), "post_median_vr": float(b.vr_0_20.median()),
        "welch_car_p": float(stats.ttest_ind(a["car_-1_1"], b["car_-1_1"], equal_var=False).pvalue),
        "mannwhitney_vr_p": float(stats.mannwhitneyu(a.vr_0_20, b.vr_0_20).pvalue),
    }
    # --- placebo: same firms, pseudo-event PLACEBO_SHIFT trading days before the real filing ---
    pl, pl_paths = [], {}
    for _, e in ev.iterrows():
        if e.ticker not in px:
            continue
        idx = px[e.ticker].dropna().index
        pos = idx.searchsorted(pd.Timestamp(e.file_date)) - PLACEBO_SHIFT
        if pos < 260:
            continue
        e2 = e.copy()
        e2["file_date"] = idx[pos].date().isoformat()
        try:
            o = analyze_event(e2, px)
        except Exception:
            o = None
        if o and not o["microcap"]:
            pl_paths[o["accession"]] = o.pop("ar_path")
            pl.append(o)
    pl = pd.DataFrame(pl)
    pl.to_csv(RES / "placebo_results.csv", index=False)
    m = main_s[main_s.accession.isin(pl.accession)]
    pm = pl.set_index("accession").loc[m.accession]
    summ["placebo"] = {
        "shift_trading_days": PLACEBO_SHIFT, "n_matched": int(len(m)),
        "event_mean_car_m1_p1": float(m["car_-1_1"].mean()), "placebo_mean_car_m1_p1": float(pm["car_-1_1"].mean()),
        "placebo_car_t_p": tstat(pm["car_-1_1"]),
        "event_median_vr_0_20": float(m.vr_0_20.median()), "placebo_median_vr_0_20": float(pm.vr_0_20.median()),
        "event_median_vr_0_5": float(m.vr_0_5.median()), "placebo_median_vr_0_5": float(pm.vr_0_5.median()),
        "event_share_vr_gt1": float((m.vr_0_20 > 1).mean()), "placebo_share_vr_gt1": float((pm.vr_0_20 > 1).mean()),
        # paired test: is event-window vol ratio higher than the same firm's placebo-window ratio?
        "paired_wilcoxon_logvr_0_20_p": float(stats.wilcoxon(np.log(m.vr_0_20.values) - np.log(pm.vr_0_20.values)).pvalue),
        "paired_wilcoxon_logvr_0_5_p": float(stats.wilcoxon(np.log(m.vr_0_5.values) - np.log(pm.vr_0_5.values)).pvalue),
        "share_event_vr_above_placebo": float((m.vr_0_20.values > pm.vr_0_20.values).mean()),
        "event_median_gx_pct": float(m.gx_var_increase_pct.median()),
        "placebo_median_gx_pct": float(pm.gx_var_increase_pct.median()),
    }
    pc = pd.DataFrame(pl_paths).T.reindex(columns=range(-10, 21)).cumsum(axis=1)
    cdf = pd.read_csv(RES / "caar.csv")
    cdf["caar_placebo"] = pc.mean().values
    cdf["caar_placebo_se"] = (pc.std() / np.sqrt(pc.notna().sum())).values
    cdf.to_csv(RES / "caar.csv", index=False)
    group_summary(main_s, "sector").sort_values("n", ascending=False).to_csv(RES / "by_sector.csv", index=False)
    group_summary(main_s, "post_guidance").to_csv(RES / "by_guidance.csv", index=False)
    group_summary(main_s, "cyad_category").sort_values("n", ascending=False).to_csv(RES / "by_cyad_category.csv", index=False)
    json.dump(summ, open(RES / "summary.json", "w"), indent=1, default=str)

    # --- figures ---
    c = pd.read_csv(RES / "caar.csv")
    fig, ax = plt.subplots(figsize=(7, 4))
    ax.fill_between(c.rel_day, c.caar_main - 1.96 * c.caar_main_se, c.caar_main + 1.96 * c.caar_main_se,
                    alpha=0.2, color="#2563eb", lw=0)
    ax.plot(c.rel_day, c.caar_main, color="#2563eb", lw=2, label=f"Main sample (n={len(main_s)})")
    ax.axvline(0, color="#888", lw=1, ls="--")
    ax.axhline(0, color="#888", lw=0.8)
    ax.set_xlabel("Trading days relative to 8-K Item 1.05 filing")
    ax.set_ylabel("Cumulative abnormal return (%)")
    ax.set_title("Market reaction to SEC cyber incident disclosures")
    ax.legend(frameon=False)
    fig.tight_layout()
    fig.savefig(RES / "caar.png", dpi=160)

    fig, ax = plt.subplots(figsize=(7, 4))
    srt = main_s.sort_values("vr_0_20")
    ax.barh(srt.ticker, srt.vr_0_20, color=np.where(srt.vr_0_20 > 1, "#dc2626", "#94a3b8"))
    ax.axvline(1, color="#111", lw=1)
    ax.set_xlabel("Volatility ratio, days 0–20 (realized / GARCH forecast)")
    ax.tick_params(axis="y", labelsize=6)
    fig.set_size_inches(7, max(4, 0.16 * len(srt)))
    fig.tight_layout()
    fig.savefig(RES / "vol_ratio.png", dpi=160)

    print(json.dumps({k: v for k, v in summ.items() if k != "skipped"}, indent=1, default=str))
    print("skipped:", [(s["ticker"], s["file_date"]) for s in skipped])


if __name__ == "__main__":
    main()
