"""Markdown tables for the README, built from tables/*.csv. Writes tables/*.md."""
import pandas as pd
from scipy.stats import norm

from config import MARTINEZ_T1, TABLES

STATUS = {"F": "Free", "PF": "Partly free", "NF": "Not free"}


def f(x, d=3):
    return "" if pd.isna(x) else f"{x:.{d}f}"


def est(b, se, d=3):
    return "" if pd.isna(b) else f"{b:.{d}f} ({se:.{d}f})"


def md(df):
    cols = list(df.columns)
    lines = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    lines += ["| " + " | ".join(str(v) for v in r) + " |" for r in df.itertuples(index=False)]
    return "\n".join(lines) + "\n"


def table1():
    m = MARTINEZ_T1
    a = pd.read_csv(TABLES / "table1_A.csv", index_col="column")
    a.index = a.index.astype(str)
    rows = [
        ("(1) ln NTL only: elasticity", f(m["col1"]["b_ntl"]), est(a.loc["1", "b_x"], a.loc["1", "se_x"])),
        ("(3) + FiW interaction: elasticity at FiW = 0", f(m["col3"]["b_ntl"]), est(a.loc["3", "b_x"], a.loc["3", "se_x"])),
        ("(3) gradient (ln NTL x FiW)", f(m["col3"]["b_int"]), est(a.loc["3", "b_x_fiw"], a.loc["3", "se_x_fiw"], 4)),
        ("(3) eta", est(m["col3"]["eta"], m["col3"]["eta_se"]), est(a.loc["3", "eta"], a.loc["3", "eta_se"])),
        ("(4) + FiW squared: elasticity", f(m["col4"]["b_ntl"]), est(a.loc["4", "b_x"], a.loc["4", "se_x"])),
        ("(4) gradient", f(m["col4"]["b_int"]), est(a.loc["4", "b_x_fiw"], a.loc["4", "se_x_fiw"], 4)),
        ("(4) eta (preferred)", est(m["col4"]["eta"], m["col4"]["eta_se"]), est(a.loc["4", "eta"], a.loc["4", "eta_se"])),
        ("(5) Not Free x ln NTL", f(m["col5"]["b_nf"]), est(a.loc["5", "b_x_nf"], a.loc["5", "se_x_nf"])),
        ("(5) eta, Not Free vs Free", est(m["col5"]["eta"], m["col5"]["eta_se"]), est(a.loc["5", "eta"], a.loc["5", "eta_se"])),
        ("(7) long difference eta", est(m["col7"]["eta"], m["col7"]["eta_se"]), est(a.loc["7", "eta"], a.loc["7", "eta_se"])),
        ("Observations / countries", f"{m['n_obs']:,} / {m['n_countries']}",
         f"{int(a.loc['4', 'n']):,} / {int(a.loc['4', 'countries'])}"),
    ]
    t = pd.DataFrame(rows, columns=["Table 1 row", "Martinez (2022)", "This rebuild"])
    (TABLES / "table1_replication.md").write_text(md(t))
    return t


def summary():
    s = pd.read_csv(TABLES / "eta_summary.csv")
    # a ratio is meaningless when the light elasticity itself is indistinguishable from zero
    flat = (s.elasticity_col1 / s.elasticity_col1_se).abs() < 2
    s.loc[flat, ["eta", "eta_se", "eta_p", "eta_notfree", "eta_notfree_se"]] = float("nan")
    t = pd.DataFrame({
        "Sample": s["sample"] + ". " + s.label,
        "N / countries": [f"{n:,} / {c}" for n, c in zip(s.n, s.countries)],
        "Elasticity at FiW 0": s.elasticity.map(f),
        "Gradient": [est(b, se, 4) for b, se in zip(s.gradient, s.gradient_se)],
        "eta (col. 4)": [est(b, se) or "n/a" for b, se in zip(s.eta, s.eta_se)],
        "p": s.eta_p.map(lambda x: f(x, 3)),
        "eta Not Free": [est(b, se) or "n/a" for b, se in zip(s.eta_notfree, s.eta_notfree_se)],
        "Long-diff. gradient": [est(b, se, 4) for b, se in zip(s.gradient_longdiff, s.gradient_longdiff_se)],
        "eta long diff.": [est(b, se) for b, se in zip(s.eta_longdiff, s.eta_longdiff_se)],
        "Within-country gradient": [est(b, se, 4) for b, se in zip(s.gradient_within, s.gradient_within_se)],
        "Not Free gap, pooled": [est(b, se) for b, se in zip(s.nf_gap, s.nf_gap_se)],
        "Not Free gap, within country": [est(b, se) for b, se in zip(s.nf_gap_within, s.nf_gap_within_se)],
    })
    (TABLES / "eta_summary.md").write_text(md(t))
    return t


def robustness():
    r = pd.read_csv(TABLES / "robustness.csv")
    stars = lambda p: "" if p >= 0.1 else (" *" if p >= 0.05 else " **")
    r["cell"] = [est(e, s) + stars(p) for e, s, p in zip(r.eta, r.se, r.p)]
    # in annual growth rates the base elasticity is about zero, so report the gradient itself
    fd = r.variant.str.startswith("Annual growth")
    r.loc[fd, "cell"] = [f"gradient {g:.4f} ({s:.4f}){stars(2 * norm.sf(abs(g / s)))}, elasticity {e:.3f}"
                         for g, s, e in zip(r.gradient[fd], r.gradient_se[fd], r.elasticity[fd])]
    t = r.pivot(index="variant", columns="sample", values="cell").reindex(
        list(dict.fromkeys(r.variant))).fillna("")
    t = t.rename(columns={"A": "A. 1992-2013 DMSP", "C": "C. 1992-2024 harmonized",
                          "D": "D. 2014-2024 VIIRS-based (long diff.)",
                          "E": "E. 2013-2024 VIIRS radiance (long diff.)"})
    t = t.reset_index().rename(columns={"variant": "Variant"})
    (TABLES / "robustness.md").write_text(
        md(t) + "\neta with standard error; * p < 0.10, ** p < 0.05.\n")
    return t


def countries():
    c = pd.read_csv(TABLES / "country_factors.csv")
    out = {}
    for w in c.window.unique():
        t = c[c.window == w].sort_values("excess", ascending=False)
        t = pd.DataFrame({
            "Country": t.country, "Regime (most years)": t.status_mode.map(STATUS),
            "FiW": t.fiw_mean.map(lambda x: f(x, 1)),
            "Reported GDP growth": t.g_gdp.map(lambda x: f(x, 1)),
            "Light growth": t.g_light.map(lambda x: f(x, 1)),
            "Lights-supported growth": t.implied.map(lambda x: f(x, 1)),
            "Factor [90% interval]": [f"{x:.2f} [{lo:.2f}, {hi:.2f}]" if pd.notna(x) else "n/a"
                                      for x, lo, hi in zip(t.factor, t.factor_lo, t.factor_hi)],
            "Structure-adjusted": t.factor_struct.map(lambda x: f(x, 2)),
            "Flag": [("raw + adj." if a and b else "raw" if a else "adj." if b else "")
                     for a, b in zip(t.factor_flag, t.factor_struct_flag)],
        })
        (TABLES / f"country_factors_{w}.md").write_text(
            md(t) + "\nGrowth in % a year (trend over the window). Countries are sorted by excess "
            "growth (reported minus lights-supported). Flag: excess above the 90th percentile of "
            "always-Free countries, raw and/or structure-adjusted.\n")
        out[w] = t
    return out


def main():
    print(table1().to_string(index=False))
    print(summary().to_string(index=False))
    robustness()
    countries()
    print("  wrote tables/*.md")


if __name__ == "__main__":
    main()
