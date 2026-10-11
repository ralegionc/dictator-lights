"""An inflation factor for every country.

For each country, its trend growth of reported GDP and of night lights over the window. The
countries Freedom House rated Free in every year of the window give the benchmark: a line
relating GDP growth to light growth among them. A country's lights-supported growth is what
that line predicts from its own light growth, and

    inflation factor = reported GDP growth / lights-supported growth.

This is the per-country version of Martinez's long-run adjustment (his section 7), except that
the benchmark comes from the data instead of from the FiW score. A factor of 1.5 means the
country reports 50% more growth than free countries with the same light growth report.

A second, structure-adjusted factor adds initial income, the agriculture share and the industry
share to the benchmark, because those explain most of the regime gradient in the pooled
regressions. Writes tables/country_factors.csv and tables/country_factors_meta.csv.
"""
import numpy as np
import pandas as pd

from config import TABLES
from models import country_trends
from replicate import SENSOR_ERAS, load, sample

# window: (GDP column, light column, first year, last year, minimum years per country, eras)
WINDOWS = {
    "full": ("ln_gdp_lcu", "ln_ntl7", 1992, 2024, 15, SENSOR_ERAS),
    "dmsp": ("ln_gdp_lcu", "ln_ntl", 1992, 2013, 12, None),
    "viirs": ("ln_gdp_lcu", "ln_rad", 2013, 2024, 8, None),
}
STRUCTURE = ["init_income", "agr", "ind"]
MIN_IMPLIED = 0.5      # % a year; below this the ratio is not meaningful
Z90 = 1.6449


def structure(d):
    first = d.dropna(subset=["ln_gdppc_usd"]).sort_values("year").groupby("iso3").ln_gdppc_usd.first()
    z = d.groupby("iso3")[["agr_share", "ind_share"]].mean()
    z.columns = ["agr", "ind"]
    return z.join(first.rename("init_income"))[STRUCTURE]


def benchmark(s, cols, tag):
    """Fit GDP growth on the given columns among always-Free countries; predict for everyone."""
    have = s.dropna(subset=cols)
    fr = have[have.always_free]
    X = np.column_stack([np.ones(len(fr)), fr[cols].to_numpy()])
    coef, *_ = np.linalg.lstsq(X, fr.g_gdp.to_numpy(), rcond=None)
    resid = fr.g_gdp.to_numpy() - X @ coef
    sigma2 = resid @ resid / (len(fr) - X.shape[1])
    V = sigma2 * np.linalg.inv(X.T @ X)
    Xa = np.column_stack([np.ones(len(have)), have[cols].to_numpy()])
    implied = Xa @ coef
    # uncertainty in the benchmark line and in the country's own trends (not the spread between
    # free countries, which the percentile flag handles)
    var = (np.einsum("ij,jk,ik->i", Xa, V, Xa) + (coef[1] * have.se_light) ** 2
           + have.se_gdp ** 2).to_numpy()
    out = pd.DataFrame(index=have.index)
    out[f"implied{tag}"] = implied
    out[f"excess{tag}"] = have.g_gdp - implied
    ok = implied >= MIN_IMPLIED
    sd = np.sqrt(var)
    g = have.g_gdp.to_numpy()
    out[f"factor{tag}"] = np.where(ok, g / implied, np.nan)
    out[f"factor{tag}_lo"] = np.where(ok, (g - Z90 * sd) / implied, np.nan)
    out[f"factor{tag}_hi"] = np.where(ok, (g + Z90 * sd) / implied, np.nan)
    meta = dict(zip([f"b0{tag}", *[f"b_{c}{tag}" for c in cols]], coef))
    meta[f"sd_free{tag}"] = np.sqrt(sigma2)
    return out, meta


def window(p, gdp, ntl, y0, y1, min_n, eras):
    d = sample(p, gdp, ntl, y0, y1, eras)
    keep = d.groupby("iso3").year.nunique()
    d = d[d.iso3.isin(keep[keep >= min_n].index)]
    tg = country_trends(d, gdp, unit="unit").rename(columns={"g": "g_gdp", "se": "se_gdp"})
    tl = country_trends(d, ntl, unit="unit").rename(columns={"g": "g_light", "se": "se_light"})
    s = tg.merge(tl[["iso3", "g_light", "se_light"]], on="iso3")
    for c in ["g_gdp", "se_gdp", "g_light", "se_light"]:
        s[c] *= 100                          # % per year
    reg = d.groupby("iso3").agg(fiw_mean=("fiw", "mean"),
                                always_free=("status", lambda z: (z == "F").all()),
                                share_nf=("status", lambda z: (z == "NF").mean()),
                                status_mode=("status", lambda z: z.mode().iat[0]))
    s = s.set_index("iso3").join(reg).join(structure(d))
    a, meta_a = benchmark(s, ["g_light"], "")
    b, meta_b = benchmark(s, ["g_light", *STRUCTURE], "_struct")
    s = s.join(a).join(b)
    meta = dict(n=len(s), n_free=int(s.always_free.sum())) | meta_a | meta_b
    # Free countries differ a lot among themselves, so a country is flagged only when its excess
    # growth is above the 90th percentile of the consistently free countries, not merely above 0.
    for tag in ["", "_struct"]:
        free = s.loc[s.always_free, f"excess{tag}"].dropna().to_numpy()
        meta[f"excess{tag}_free_p90"] = float(np.percentile(free, 90))
        s[f"excess{tag}_pct_free"] = [(free < e).mean() * 100 if np.isfinite(e) else np.nan
                                      for e in s[f"excess{tag}"]]
        s[f"factor{tag}_flag"] = s[f"excess{tag}"] > meta[f"excess{tag}_free_p90"]
    return s.reset_index(), meta


def main():
    p = load()
    names = p.drop_duplicates("iso3").set_index("iso3")[["country", "region", "income"]]
    tabs, metas = [], {}
    for w, args in WINDOWS.items():
        s, meta = window(p, *args)
        metas[w] = meta
        tabs.append(s.assign(window=w))
        print(f"[{w}] {meta['n']} countries ({meta['n_free']} always Free). Free benchmark: "
              f"GDP growth = {meta['b0']:.2f} + {meta['b_g_light']:.3f} x light growth "
              f"(residual sd {meta['sd_free']:.2f} pp)")
        for tag, lab in [("", "raw"), ("_struct", "structure-adjusted")]:
            med = s.groupby("status_mode")[f"factor{tag}"].median()
            ok = s.dropna(subset=[f"excess{tag}"])
            slope = np.polyfit(ok.fiw_mean, ok[f"excess{tag}"], 1)[0]
            print(f"    {lab}: median factor Free {med.get('F', np.nan):.2f}, Partly free "
                  f"{med.get('PF', np.nan):.2f}, Not free {med.get('NF', np.nan):.2f}; excess growth "
                  f"rises {slope:+.2f} pp per FiW point; flagged {int(s[f'factor{tag}_flag'].sum())}")
    t = pd.concat(tabs).join(names, on="iso3")
    t.to_csv(TABLES / "country_factors.csv", index=False)
    pd.DataFrame(metas).T.to_csv(TABLES / "country_factors_meta.csv", index_label="window")

    wide = t.pivot(index="iso3", columns="window", values="excess").dropna(subset=["dmsp", "viirs"])
    reg = t[t.window == "full"].set_index("iso3")
    for grp, idx in [("all", wide.index),
                     ("always Free", wide.index.intersection(reg.index[reg.always_free])),
                     ("mostly Not free", wide.index.intersection(reg.index[reg.status_mode == "NF"]))]:
        r = wide.loc[idx, ["dmsp", "viirs"]].corr(method="spearman").iloc[0, 1]
        print(f"    excess growth, DMSP era vs VIIRS era, Spearman ({grp}, n={len(idx)}): {r:.2f}")
    show = t[t.window == "full"].sort_values("factor", ascending=False)
    cols = ["iso3", "country", "status_mode", "fiw_mean", "g_gdp", "g_light", "implied", "factor",
            "factor_lo", "factor_hi", "factor_struct", "factor_flag", "factor_struct_flag"]
    print(show[cols].head(25).round(2).to_string(index=False))


if __name__ == "__main__":
    main()
