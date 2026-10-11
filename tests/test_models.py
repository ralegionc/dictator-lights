import numpy as np
import pandas as pd
import pytest
import statsmodels.formula.api as smf

from models import country_trends, fe_ols, ratio


def panel(n=40, t=15, seed=0):
    rng = np.random.default_rng(seed)
    iso = np.repeat([f"C{i:02d}" for i in range(n)], t)
    year = np.tile(np.arange(2000, 2000 + t), n)
    a = np.repeat(rng.normal(0, 2, n), t)
    d = np.tile(rng.normal(0, 0.5, t), n)
    x = rng.normal(0, 1, n * t) + a * 0.3
    f = rng.uniform(0, 6, n * t)
    y = a + d + 0.3 * x + 0.02 * x * f - 0.01 * f + rng.normal(0, 0.1, n * t)
    df = pd.DataFrame(dict(iso3=iso, year=year, x=x, f=f, y=y))
    df["xf"] = df.x * df.f
    return df


def test_fe_ols_matches_dummy_regression():
    df = panel()
    fit = fe_ols(df, "y", ["x", "f", "xf"])
    ref = smf.ols("y ~ x + f + xf + C(iso3) + C(year)", df).fit(
        cov_type="cluster", cov_kwds={"groups": pd.factorize(df.iso3)[0]})
    for k in ["x", "f", "xf"]:
        assert fit.params[k] == pytest.approx(ref.params[k], abs=1e-8)
    # statsmodels counts the nested country dummies as used degrees of freedom; Stata's areg/reghdfe
    # convention used here does not, so the errors differ only by that small-sample factor
    n, g = len(df), df.iso3.nunique()
    k_sm = len(ref.params)
    k_us = 3 + df.year.nunique() - 1
    adj = np.sqrt((n - k_sm) / (n - k_us))
    assert fit.se["xf"] == pytest.approx(ref.bse["xf"] * adj, rel=1e-6)
    assert fit.params["xf"] == pytest.approx(0.02, abs=0.005)


def test_ratio_delta_method():
    df = panel()
    fit = fe_ols(df, "y", ["x", "f", "xf"])
    est, se, _ = ratio(fit, "xf", "x", scale=3.0)
    assert est == pytest.approx(3 * fit.params["xf"] / fit.params["x"])
    rng = np.random.default_rng(1)
    draws = rng.multivariate_normal(fit.params[["xf", "x"]], fit.vcov.loc[["xf", "x"], ["xf", "x"]], 200000)
    assert se == pytest.approx(np.std(3 * draws[:, 0] / draws[:, 1]), rel=0.05)


def test_country_trends_ignore_level_jumps_between_eras():
    rng = np.random.default_rng(5)
    rows = []
    for i, g in enumerate([0.01, 0.03, 0.08]):
        for t in range(2000, 2020):
            jump = 0.7 * i if t >= 2010 else 0.0          # sensor switch shifts the level only
            rows.append((f"C{i}", t, 1 + g * (t - 2000) + jump + rng.normal(0, 0.002),
                         f"C{i}_{int(t >= 2010)}"))
    df = pd.DataFrame(rows, columns=["iso3", "year", "v", "unit"])
    out = country_trends(df, "v", unit="unit")
    assert np.allclose(out.g, [0.01, 0.03, 0.08], atol=1e-3)
    naive = country_trends(df, "v")
    assert naive.g.iloc[2] > 0.1                          # without era intercepts the jump leaks in
    assert (out.se > 0).all() and (out.se < 1e-3).all()


def test_within_country_gradient_uses_only_regime_changes():
    """Country-specific slopes absorb fixed elasticity differences; a regime change inside a
    country is what identifies the interaction."""
    rng = np.random.default_rng(7)
    n, t = 60, 25
    iso = np.repeat([f"C{i:02d}" for i in range(n)], t)
    year = np.tile(np.arange(t), n)
    fiw_level = np.repeat(rng.uniform(0, 6, n), t)
    # fixed elasticity differences that line up with regime, as economic structure might
    base_slope = 0.1 + 0.05 * fiw_level + np.repeat(rng.normal(0, 0.05, n), t)
    switch = np.repeat(rng.random(n) < 0.5, t) & (year >= 12)
    f = fiw_level + 2.0 * switch
    x = rng.normal(0, 1, n * t)
    df = pd.DataFrame(dict(iso3=iso, year=year, x=x, fiw=f))
    df["fiw2"], df["x_fiw"] = df.fiw ** 2, df.x * df.fiw
    for true_within in (0.0, 0.05):
        df["y"] = base_slope * x + true_within * df.x_fiw + np.repeat(rng.normal(0, 1, n), t) \
            + rng.normal(0, 0.05, n * t)
        fit = fe_ols(df, "y", ["fiw", "fiw2", "x_fiw"], trend=("iso3", "x"))
        assert fit.params["x_fiw"] == pytest.approx(true_within, abs=0.01)
        pooled = fe_ols(df, "y", ["x", "fiw", "fiw2", "x_fiw"])
        assert pooled.params["x_fiw"] > true_within + 0.02     # pooled picks up the fixed part
