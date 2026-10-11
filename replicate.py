"""Martinez (2022) Table 1 on his window, then the same models on newer data.

Writes tables/table1_*.csv and tables/eta_summary.csv.
"""
import numpy as np
import pandas as pd

from config import EXCLUDE, INTERIM, MARTINEZ_T1, TABLES
from models import absorb, fe_ols, ratio

# The harmonized series switches sensor after 2013, and the size of the jump differs by country
# (and correlates with the FiW index), so the pooled sample gets one fixed effect per country
# and sensor era, and its long differences are taken inside each era.
SENSOR_ERAS = [(1992, 2013), (2014, 2024)]

# One row per sample: (key, label, GDP column, light column, first year, last year, eras)
SAMPLES = [
    ("A", "1992-2013, DMSP, GDP as published in Nov 2014 (Martinez's data)", "ln_gdp_lcu_2014", "ln_ntl", 1992, 2013, None),
    ("B", "1992-2013, DMSP, GDP as revised by 2026", "ln_gdp_lcu", "ln_ntl", 1992, 2013, None),
    ("C", "1992-2024, DMSP then VIIRS-based (harmonized)", "ln_gdp_lcu", "ln_ntl7", 1992, 2024, SENSOR_ERAS),
    ("D", "2014-2024 only, VIIRS-based (harmonized)", "ln_gdp_lcu", "ln_ntl7", 2014, 2024, None),
    ("E", "2013-2024, VIIRS radiance (Chen et al.)", "ln_gdp_lcu", "ln_rad", 2013, 2024, None),
]


def load():
    p = pd.read_csv(INTERIM / "panel.csv")
    p = p[~p.iso3.isin(EXCLUDE)].copy()
    p["fiw2"] = p.fiw ** 2
    p["pf"] = (p.status == "PF").astype(float).where(p.status.notna())
    p["nf"] = (p.status == "NF").astype(float).where(p.status.notna())
    return p


def sample(p, gdp, ntl, y0, y1, eras=None):
    """Estimation sample. `unit` is the fixed-effect group: the country, or country x sensor era."""
    d = p[(p.year >= y0) & (p.year <= y1)].dropna(subset=[gdp, ntl, "fiw"]).copy()
    d["y"], d["x"] = d[gdp], d[ntl]
    d["x_fiw"] = d.x * d.fiw
    d["x_pf"], d["x_nf"] = d.x * d.pf, d.x * d.nf
    d["era"] = 0
    for k, (a, b) in enumerate(eras or []):
        d.loc[(d.year >= a) & (d.year <= b), "era"] = k
    d["unit"] = d.iso3 + "_" + d.era.astype(str)
    return d


def long_diff(d, eras, extra=()):
    """Two observations per country and era: averages of its first two and last two years."""
    parts = []
    for k, (a, b) in enumerate(eras):
        ends = {a: "start", a + 1: "start", b - 1: "end", b: "end"}
        e = d[d.year.isin(ends) & (d.era == k)].assign(period=lambda z: z.year.map(ends))
        g = e.groupby(["iso3", "unit", "period"])[["y", "x", "fiw", *extra]].mean().reset_index()
        full = g.groupby("unit").period.nunique() == 2
        parts.append(g[g.unit.isin(full[full].index)].assign(period=lambda z: f"{k}_" + z.period))
    g = pd.concat(parts)
    g["fiw2"] = g.fiw ** 2
    g["x_fiw"] = g.x * g.fiw
    g["year"] = g.period
    return g


def table1(d, eras):
    """Columns 1-5 and 7 of Martinez's Table 1 (column 6 needs FH's electoral-democracy flag)."""
    iqr = float(np.subtract(*np.percentile(d.fiw, [75, 25])))
    specs = {
        "1": ["x"],
        "2": ["x", "fiw"],
        "3": ["x", "fiw", "x_fiw"],
        "4": ["x", "fiw", "fiw2", "x_fiw"],
        "5": ["x", "pf", "nf", "x_pf", "x_nf"],
    }
    rows = {}
    for col, xs in specs.items():
        f = fe_ols(d, "y", xs, fe=("unit", "year"))
        r = {"n": f.nobs, "countries": f.ncountries, "r2_within": f.r2_within, "iqr": iqr}
        for k in xs:
            r[f"b_{k}"], r[f"se_{k}"] = f.params[k], f.se[k]
        if "x_fiw" in xs:
            r["eta"], r["eta_se"], r["eta_p"] = ratio(f, "x_fiw", "x", iqr)
        if "x_nf" in xs:
            r["eta"], r["eta_se"], r["eta_p"] = ratio(f, "x_nf", "x")
            r["eta_pf"], r["eta_pf_se"], r["eta_pf_p"] = ratio(f, "x_pf", "x")
        rows[col] = r
    ld = long_diff(d, eras)
    f = fe_ols(ld, "y", ["x", "fiw", "fiw2", "x_fiw"], fe=("unit", "period"))
    iqr_ld = float(np.subtract(*np.percentile(ld.fiw, [75, 25])))
    r = {"n": f.nobs, "countries": f.ncountries, "r2_within": f.r2_within, "iqr": iqr_ld}
    for k in f.params.index:
        r[f"b_{k}"], r[f"se_{k}"] = f.params[k], f.se[k]
    r["eta"], r["eta_se"], r["eta_p"] = ratio(f, "x_fiw", "x", iqr_ld)
    rows["7"] = r
    return pd.DataFrame(rows).T


def within(d):
    """Gradient identified only from regime changes inside a country.

    Every country gets its own intercept and its own light elasticity, so fixed differences in
    economic structure cannot drive the interaction; only years in which a country's FiW moves can.
    """
    f = fe_ols(d, "y", ["fiw", "fiw2", "x_fiw"], fe=("unit", "year"), trend=("unit", "x"))
    fnf = fe_ols(d, "y", ["pf", "nf", "x_pf", "x_nf"], fe=("unit", "year"), trend=("unit", "x"))
    movers = d.groupby("iso3").fiw.agg(lambda s: s.max() - s.min())
    switchers = d.groupby("iso3").nf.agg(lambda s: s.nunique() > 1)
    return f, int((movers >= 1).sum()), fnf, int(switchers.sum())


def by_year(d):
    """Year-specific elasticity and gradient in one regression (Martinez, appendix figure C4)."""
    d = d.copy()
    iqr = float(d.fiw.quantile(.75) - d.fiw.quantile(.25))
    years = sorted(d.year.unique())
    xs = ["fiw", "fiw2"]
    for t in years:
        m = (d.year == t).astype(float)
        d[f"x_{t}"], d[f"xf_{t}"] = d.x * m, d.x_fiw * m
        xs += [f"x_{t}", f"xf_{t}"]
    f = fe_ols(d, "y", xs, fe=("unit", "year"))
    rows = []
    for t in years:
        e, se, pv = ratio(f, f"xf_{t}", f"x_{t}", iqr)
        rows.append((t, e, se, f.params[f"x_{t}"], f.params[f"xf_{t}"]))
    return pd.DataFrame(rows, columns=["year", "eta", "eta_se", "elasticity", "gradient"])


def sensor_diagnostics(p):
    """How the light series behave across the sensor switch and in the VIIRS years."""
    rows = []
    s = p[p.year == 2013].dropna(subset=["ln_ntl7", "ln_ntl7_sim13", "fiw"])
    jump = s.ln_ntl7_sim13 - s.ln_ntl7
    rows += [("2013 jump, VIIRS-based minus DMSP, sd (log points)", jump.std()),
             ("2013 jump, correlation with FiW", np.corrcoef(jump, s.fiw)[0, 1]),
             ("2013 jump, correlation with ln lights", np.corrcoef(jump, s.ln_ntl7)[0, 1]),
             ("2013 levels, correlation DMSP vs VIIRS-based (logs)",
              np.corrcoef(s.ln_ntl7, s.ln_ntl7_sim13)[0, 1])]
    for col, a, b in [("ln_ntl7", 2014, 2024), ("ln_rad", 2014, 2024)]:
        w = p[p.year.isin([a, b])].pivot(index="iso3", columns="year", values=col).dropna()
        g = (w[b] - w[a]).rename("g")
        base = p[p.year == a].set_index("iso3")[["fiw", col, "ln_gdppc_usd"]]
        z = base.join(g, how="inner").dropna()
        if len(z) < 10:
            continue
        rows += [(f"{col} growth {a}-{b}: median (log points)", z.g.median()),
                 (f"{col} growth {a}-{b}: correlation with FiW", z.g.corr(z.fiw)),
                 (f"{col} growth {a}-{b}: correlation with initial brightness", z.g.corr(z[col])),
                 (f"{col} growth {a}-{b}: correlation with initial income", z.g.corr(z.ln_gdppc_usd))]
    both = p.dropna(subset=["ln_ntl7", "ln_rad"])
    both = both[both.year >= 2014]
    if len(both):
        r = absorb(both[["ln_ntl7", "ln_rad"]].to_numpy(), [both.iso3.to_numpy(), both.year.to_numpy()])
        rows.append(("2014-2024 year-to-year agreement, VIIRS-based DN vs radiance "
                     "(country and year effects removed)", np.corrcoef(r[:, 0], r[:, 1])[0, 1]))
        w = both[both.year.isin([2014, 2024])].pivot(index="iso3", columns="year",
                                                      values=["ln_ntl7", "ln_rad"]).dropna()
        g1 = w["ln_ntl7"][2024] - w["ln_ntl7"][2014]
        g2 = w["ln_rad"][2024] - w["ln_rad"][2014]
        rows.append(("2014-2024 decade growth agreement across countries, VIIRS-based DN vs "
                     "radiance", np.corrcoef(g1, g2)[0, 1]))
    path = INTERIM / "lights_chen.csv"
    if path.exists():
        ch = pd.read_csv(path)
        ch = ch[(ch.year == 2015) & (ch.area > 0)].assign(rad=lambda z: z.rad_area / z.area)
        w = ch.pivot(index="iso3", columns="version", values="rad")
        if {"v1", "v2"} <= set(w.columns):
            w = w[(w > 0).all(axis=1)]
            rows += [("2015 radiance, Version 2 vs Version 1 composite, correlation (logs)",
                      np.corrcoef(np.log(w.v1), np.log(w.v2))[0, 1]),
                     ("2015 radiance, Version 2 / Version 1, median ratio", (w.v2 / w.v1).median())]
            if "v1mask" in w:
                rows.append(("2015 radiance, Version 2 vs masked Version 1, correlation (logs)",
                             np.corrcoef(np.log(w.v1mask), np.log(w.v2))[0, 1]))
    t = pd.DataFrame(rows, columns=["diagnostic", "value"])
    t.to_csv(TABLES / "sensor_diagnostics.csv", index=False)
    print(t.round(3).to_string(index=False))


def main():
    p = load()
    sensor_diagnostics(p)
    out, summ = [], []
    for key, label, gdp, ntl, y0, y1, eras in SAMPLES:
        d = sample(p, gdp, ntl, y0, y1, eras)
        if d.empty:
            print(f"[{key}] no data yet, skipped")
            continue
        t = table1(d, eras or [(y0, y1)])
        t.insert(0, "sample", key)
        t.to_csv(TABLES / f"table1_{key}.csv", index_label="column")
        out.append(t)
        fw, n_movers, fnf, n_switch = within(d)
        base = t.loc["4"]
        w_eta = d.fiw.quantile(.75) - d.fiw.quantile(.25)
        summ.append(dict(
            sample=key, label=label, n=int(base.n), countries=int(base.countries),
            elasticity_col1=t.loc["1", "b_x"], elasticity_col1_se=t.loc["1", "se_x"],
            elasticity=base.b_x, gradient=base.b_x_fiw, gradient_se=base.se_x_fiw,
            eta=base.eta, eta_se=base.eta_se, eta_p=base.eta_p,
            eta_notfree=t.loc["5", "eta"], eta_notfree_se=t.loc["5", "eta_se"],
            eta_longdiff=t.loc["7", "eta"], eta_longdiff_se=t.loc["7", "eta_se"],
            eta_longdiff_p=t.loc["7", "eta_p"], elasticity_longdiff=t.loc["7", "b_x"],
            gradient_longdiff=t.loc["7", "b_x_fiw"], gradient_longdiff_se=t.loc["7", "se_x_fiw"],
            gradient_within=fw.params["x_fiw"], gradient_within_se=fw.se["x_fiw"],
            eta_within=w_eta * fw.params["x_fiw"] / base.b_x, movers=n_movers,
            nf_gap=t.loc["5", "b_x_nf"], nf_gap_se=t.loc["5", "se_x_nf"],
            nf_gap_within=fnf.params["x_nf"], nf_gap_within_se=fnf.se["x_nf"], nf_switchers=n_switch))
        print(f"[{key}] {label}\n    N={int(base.n)} countries={int(base.countries)}  "
              f"elasticity={base.b_x:.3f}  gradient={base.b_x_fiw:.4f} ({base.se_x_fiw:.4f})  "
              f"eta={base.eta:.3f} ({base.eta_se:.3f}, p={base.eta_p:.3f})  "
              f"eta_NF={t.loc['5', 'eta']:.3f}  eta_LD={t.loc['7', 'eta']:.3f}  "
              f"within gradient={fw.params['x_fiw']:.4f} ({fw.se['x_fiw']:.4f}) from {n_movers} movers")
    for key in ["A", "C"]:
        _, label, gdp, ntl, y0, y1, eras = next(x for x in SAMPLES if x[0] == key)
        by_year(sample(p, gdp, ntl, y0, y1, eras)).assign(sample=key).to_csv(
            TABLES / f"eta_by_year_{key}.csv", index=False)
    s = pd.DataFrame(summ)
    s.to_csv(TABLES / "eta_summary.csv", index=False)
    m = MARTINEZ_T1
    print(f"Martinez published: col4 elasticity {m['col4']['b_ntl']}, gradient {m['col4']['b_int']}, "
          f"eta {m['col4']['eta']} ({m['col4']['eta_se']}); col5 eta_NF {m['col5']['eta']}; "
          f"col7 eta {m['col7']['eta']}; N={m['n_obs']}, {m['n_countries']} countries")


if __name__ == "__main__":
    main()
