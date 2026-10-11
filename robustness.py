"""Does the autocracy gradient survive the usual alternative explanations?

Runs Martinez's preferred specification (Table 1, column 4) under many variants on the
replication window and on the new-data samples. Writes tables/robustness.csv.
"""
import numpy as np
import pandas as pd

from config import TABLES
from models import fe_ols, ratio
from replicate import SAMPLES, load, long_diff, sample

BASE = ["x", "fiw", "fiw2", "x_fiw"]
LONG_DIFF_ONLY = {"D", "E"}


def iqr(s):
    return float(s.quantile(.75) - s.quantile(.25))


def eta_fit(d, xs=BASE, gradient="x_fiw", scale_col="fiw", fe=("unit", "year"), **kw):
    f = fe_ols(d, "y", xs, fe=fe, **kw)
    e, se, p = ratio(f, gradient, "x", iqr(d.loc[f.sample, scale_col]))
    return dict(eta=e, se=se, p=p, n=f.nobs, countries=f.ncountries,
                gradient=f.params[gradient], gradient_se=f.se[gradient], elasticity=f.params["x"])


def with_interactions(d, cols):
    """Add x * (control - mean) for each country-level control; centring keeps b_x interpretable."""
    d = d.dropna(subset=cols).copy()
    names = []
    for c in cols:
        d[f"x_{c}"] = d.x * (d[c] - d[c].mean())
        names.append(f"x_{c}")
    return d, names


def variants(p, key, gdp, ntl, y0, y1, eras):
    d = sample(p, gdp, ntl, y0, y1, eras)
    # country-level controls, averaged over the window (initial income from the first year seen)
    cm = d.groupby("iso3")[["agr_share", "ind_share", "urban_share", "resource_rents"]].mean()
    cm.columns = ["agr", "ind", "urban", "rents"]
    first = d.dropna(subset=["ln_gdppc_usd"]).sort_values("year").groupby("iso3").ln_gdppc_usd.first()
    sc = p[(p.year >= 2004) & (p.year <= 2020)].groupby("iso3").stat_capacity.mean()
    ctrl = cm.join(first.rename("init_income")).join(sc.rename("stat_cap"))
    d = d.join(ctrl, on="iso3")
    d["region_year"] = d.region + "_" + d.year.astype(str)

    out = {"Baseline": eta_fit(d)}
    for label, cols in [("x initial income", ["init_income"]),
                        ("x agriculture share", ["agr"]),
                        ("x industry share", ["ind"]),
                        ("x urban share", ["urban"]),
                        ("x resource rents", ["rents"]),
                        ("x statistical capacity", ["stat_cap"]),
                        ("x saturation and lit area", ["top_share", "lit_share"]),
                        ("All of the above", ["init_income", "agr", "ind", "urban", "rents",
                                              "stat_cap"])]:
        if ntl == "ln_rad" and "top_share" in cols:
            continue        # radiance does not saturate
        dd, names = with_interactions(d, cols)
        out[f"Elasticity varies {label}" if label != "All of the above" else
            "Elasticity varies with all six controls"] = eta_fit(dd, BASE + names)
    # the statistical-capacity index only covers 2004-2020, so separate its sample from its effect
    sc_sample = d.dropna(subset=["stat_cap"])
    out["Baseline on the statistical-capacity sample"] = eta_fit(sc_sample)
    dd, names = with_interactions(d, ["init_income", "agr", "ind"])
    out["Elasticity varies with income, agriculture and industry"] = eta_fit(dd, BASE + names)
    dd, names = with_interactions(d, ["init_income", "agr", "ind", "urban", "rents"])
    out["Elasticity varies with all controls except statistical capacity"] = eta_fit(dd, BASE + names)
    out["Region x year fixed effects"] = eta_fit(d, fe=("unit", "region_year"))
    out["Country linear trends"] = eta_fit(d, trend=("unit", "year"))

    g = d.sort_values(["unit", "year"]).copy()
    lag = g.groupby("unit")[["y", "x"]].shift()
    gap = g.year - g.groupby("unit").year.shift()
    g["dy"], g["dx"] = (g.y - lag.y).where(gap == 1), (g.x - lag.x).where(gap == 1)
    g = g.dropna(subset=["dy", "dx"])
    g["dx_fiw"] = g.dx * g.fiw
    f = fe_ols(g.assign(y=g.dy, x=g.dx, x_fiw=g.dx_fiw), "y", BASE, fe=("year",))
    e, se, pv = ratio(f, "x_fiw", "x", iqr(g.fiw))
    out["Annual growth rates (first differences)"] = dict(
        eta=e, se=se, p=pv, n=f.nobs, countries=f.ncountries, gradient=f.params["x_fiw"],
        gradient_se=f.se["x_fiw"], elasticity=f.params["x"])

    out["Drop China"] = eta_fit(d[d.iso3 != "CHN"])
    out["Drop high-income countries"] = eta_fit(d[d.income != "High income"])
    rich = ctrl.rents > 10
    out["Drop resource-rich (rents > 10% of GDP)"] = eta_fit(d[~d.iso3.isin(rich[rich].index)])
    n_years = y1 - y0 + 1
    bal = d.groupby("iso3").year.nunique() == n_years
    out["Balanced panel"] = eta_fit(d[d.iso3.isin(bal[bal].index)])

    v = d.dropna(subset=["libdem"]).copy()
    v["aut"] = 1 - v.libdem
    v["aut2"], v["x_aut"] = v.aut ** 2, v.x * v.aut
    out["V-Dem liberal democracy instead of Freedom House"] = eta_fit(
        v, ["x", "aut", "aut2", "x_aut"], gradient="x_aut", scale_col="aut")

    if gdp != "ln_gdp_lcu":
        # same country-years, GDP as revised in later WDI releases
        dd = d.assign(y=d.ln_gdp_lcu).dropna(subset=["y"])
        out["GDP as revised by 2026 (same country-years)"] = eta_fit(dd)
    if ntl in ("ln_ntl", "ln_ntl7"):
        alt = "ln_ntl7" if ntl == "ln_ntl" else "ln_ntl"
        out["Lights " + ("without" if alt == "ln_ntl7" else "with") + " background pixels (DN <= 7)"] = \
            eta_fit(sample(p, gdp, alt, y0, y1, eras))
    if eras:
        out["One country fixed effect across the sensor switch"] = eta_fit(d, fe=("iso3", "year"))

    f = fe_ols(d, "y", ["fiw", "fiw2", "x_fiw"], fe=("unit", "year"), trend=("unit", "x"))
    b0 = out["Baseline"]["elasticity"]
    e = iqr(d.fiw) * f.params["x_fiw"] / b0
    out["Each country its own elasticity (within-country changes only)"] = dict(
        eta=e, se=iqr(d.fiw) * f.se["x_fiw"] / b0, p=f.p("x_fiw"), n=f.nobs,
        countries=f.ncountries, gradient=f.params["x_fiw"], gradient_se=f.se["x_fiw"],
        elasticity=np.nan)
    rows = [dict(sample=key, variant=k, **v) for k, v in out.items()]
    return pd.DataFrame(rows)


def ld_variants(p, key, gdp, ntl, y0, y1, eras):
    """The same checks on long differences (Table 1, column 7).

    In the VIIRS years, year-to-year changes in country lights carry almost no GDP signal and the
    two VIIRS products barely agree on them, while their decade-long changes agree well. So the
    VIIRS-only samples are judged on long differences.
    """
    d = sample(p, gdp, ntl, y0, y1, eras)
    d["aut"] = 1 - d.libdem
    ld = long_diff(d, eras or [(y0, y1)], extra=("aut",))
    first = d.dropna(subset=["ln_gdppc_usd"]).sort_values("year").groupby("iso3").ln_gdppc_usd.first()
    cm = d.groupby("iso3")[["agr_share", "ind_share", "resource_rents"]].mean()
    cm.columns = ["agr", "ind", "rents"]
    meta = d.drop_duplicates("iso3").set_index("iso3")[["income"]]
    ld = ld.join(cm.join(first.rename("init_income")).join(meta), on="iso3")
    fe = ("unit", "period")
    out = {"Baseline": eta_fit(ld, fe=fe)}
    for label, cols in [("Elasticity varies x initial income", ["init_income"]),
                        ("Elasticity varies with income, agriculture and industry",
                         ["init_income", "agr", "ind"]),
                        ("Elasticity varies x resource rents", ["rents"])]:
        dd, names = with_interactions(ld, cols)
        out[label] = eta_fit(dd, BASE + names, fe=fe)
    out["Drop China"] = eta_fit(ld[ld.iso3 != "CHN"], fe=fe)
    out["Drop high-income countries"] = eta_fit(ld[ld.income != "High income"], fe=fe)
    out["Drop resource-rich (rents > 10% of GDP)"] = eta_fit(ld[~(ld.rents > 10)], fe=fe)
    v = ld.dropna(subset=["aut"]).copy()
    v["aut2"], v["x_aut"] = v.aut ** 2, v.x * v.aut
    out["V-Dem liberal democracy instead of Freedom House"] = eta_fit(
        v, ["x", "aut", "aut2", "x_aut"], gradient="x_aut", scale_col="aut", fe=fe)
    return pd.DataFrame([dict(sample=key, variant=k, **v) for k, v in out.items()])


def main():
    p = load()
    res = []
    for key, label, gdp, ntl, y0, y1, eras in SAMPLES:
        if key == "B" or sample(p, gdp, ntl, y0, y1, eras).empty:
            continue
        if key in LONG_DIFF_ONLY:
            r = ld_variants(p, key, gdp, ntl, y0, y1, eras)
        else:
            r = variants(p, key, gdp, ntl, y0, y1, eras)
        res.append(r)
        print(f"[{key}] {label}")
        for x in r.itertuples():
            print(f"    {x.variant:<66} eta={x.eta:6.3f} ({x.se:.3f}) p={x.p:.3f}  N={x.n}")
    pd.concat(res).to_csv(TABLES / "robustness.csv", index=False)


if __name__ == "__main__":
    main()
