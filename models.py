"""Fixed-effects OLS with clustered errors, the Martinez eta, country slopes and shrinkage."""
from dataclasses import dataclass

import numpy as np
import pandas as pd
from scipy import stats


def _codes(s):
    return pd.factorize(s, sort=True)[0]


def _demean(v, g, n):
    cnt = np.bincount(g, minlength=n)
    out = np.empty_like(v)
    for j in range(v.shape[1]):
        out[:, j] = v[:, j] - (np.bincount(g, weights=v[:, j], minlength=n) / cnt)[g]
    return out


def _detrend(v, g, n, t):
    """Remove a separate intercept and linear trend within each group."""
    cnt = np.bincount(g, minlength=n)
    tc = t - (np.bincount(g, weights=t, minlength=n) / cnt)[g]
    stt = np.bincount(g, weights=tc * tc, minlength=n)
    stt[stt == 0] = 1.0
    out = np.empty_like(v)
    for j in range(v.shape[1]):
        vm = v[:, j] - (np.bincount(g, weights=v[:, j], minlength=n) / cnt)[g]
        slope = np.bincount(g, weights=tc * vm, minlength=n) / stt
        out[:, j] = vm - slope[g] * tc
    return out


def absorb(m, fes, trend=None, tol=1e-11, maxit=5000):
    """Residualize the columns of m on several sets of fixed effects (alternating projections).

    fes: list of group label arrays. trend: optional (labels, t) for group-specific linear trends.
    """
    projs = [(_codes(f), None) for f in fes]
    if trend is not None:
        projs.append((_codes(trend[0]), np.asarray(trend[1], float)))
    projs = [(g, g.max() + 1, t) for g, t in projs]
    v = np.asarray(m, float).copy()
    if not projs:
        return v
    for _ in range(maxit):
        old = v
        for g, n, t in projs:
            v = _demean(v, g, n) if t is None else _detrend(v, g, n, t)
        if len(projs) == 1 or np.max(np.abs(v - old)) < tol * (1 + np.max(np.abs(v))):
            return v
    raise RuntimeError("fixed effects did not converge")


@dataclass
class Fit:
    params: pd.Series
    vcov: pd.DataFrame
    nobs: int
    nclust: int
    ncountries: int
    r2_within: float
    df_resid: int
    sample: pd.Index

    @property
    def se(self):
        return pd.Series(np.sqrt(np.diag(self.vcov)), index=self.params.index)

    def p(self, name):
        t = self.params[name] / self.se[name]
        return 2 * stats.t.sf(abs(t), self.df_resid)


def fe_ols(df, y, xs, fe=("iso3", "year"), cluster="iso3", trend=None):
    """OLS of y on xs absorbing fe, errors clustered by `cluster` (Stata-style small-sample factor).

    trend: (group, var) gives every group its own intercept and its own slope on var, e.g.
    ("iso3", "year") for country trends or ("iso3", "x") for country-specific elasticities.
    """
    cols = [y, *xs, *fe, cluster] + (list(trend) if trend else [])
    d = df.dropna(subset=list(dict.fromkeys(cols)))
    m = d[[y, *xs]].to_numpy(float)
    tr = (d[trend[0]].to_numpy(), d[trend[1]].to_numpy(float)) if trend else None
    r = absorb(m, [d[f].to_numpy() for f in fe], tr)
    yd, X = r[:, 0], r[:, 1:]
    xtx_inv = np.linalg.pinv(X.T @ X)
    b = xtx_inv @ X.T @ yd
    e = yd - X @ b
    g = _codes(d[cluster].to_numpy())
    G = g.max() + 1
    scores = np.zeros((G, X.shape[1]))
    np.add.at(scores, g, X * e[:, None])
    meat = scores.T @ scores
    # absorbed effects that are not nested inside clusters use up degrees of freedom
    k_abs = 0
    for f in fe:
        lab = d[f].to_numpy()
        nested = pd.DataFrame({"f": lab, "c": g}).groupby("f")["c"].nunique().max() == 1
        if not nested:
            k_abs += len(np.unique(lab)) - 1
    N, K = len(yd), X.shape[1] + k_abs
    c = G / (G - 1) * (N - 1) / (N - K)
    V = c * xtx_inv @ meat @ xtx_inv
    tss = (yd ** 2).sum()
    return Fit(pd.Series(b, index=xs), pd.DataFrame(V, index=xs, columns=xs), N, G,
               d.iso3.nunique(), 1 - (e ** 2).sum() / tss if tss > 0 else np.nan, G - 1, d.index)


def ratio(fit, num, den, scale=1.0):
    """scale * b[num] / b[den] with a delta-method standard error."""
    bn, bd = fit.params[num], fit.params[den]
    est = scale * bn / bd
    grad = np.array([scale / bd, -scale * bn / bd ** 2])
    V = fit.vcov.loc[[num, den], [num, den]].to_numpy()
    se = float(np.sqrt(grad @ V @ grad))
    return est, se, 2 * stats.t.sf(abs(est / se), fit.df_resid)


def country_trends(df, col, unit="iso3", maxlags=2):
    """Each country's trend growth of `col` (log points per year) with Newey-West errors.

    Intercepts are per `unit` (the country, or country x sensor era), the slope is shared within a
    country, so a level jump at a sensor switch does not register as growth.
    """
    d = df.dropna(subset=[col]).sort_values(["iso3", "year"])
    gi, gu = _codes(d.iso3.to_numpy()), _codes(d[unit].to_numpy())
    nI, nU = gi.max() + 1, gu.max() + 1
    t, v = d.year.to_numpy(float), d[col].to_numpy(float)
    cnt = np.bincount(gu, minlength=nU)
    tc = t - (np.bincount(gu, weights=t, minlength=nU) / cnt)[gu]
    vc = v - (np.bincount(gu, weights=v, minlength=nU) / cnt)[gu]
    stt = np.bincount(gi, weights=tc * tc, minlength=nI)
    g = np.bincount(gi, weights=tc * vc, minlength=nI) / np.where(stt > 0, stt, np.nan)
    e = vc - g[gi] * tc
    rows = []
    for i, iso in enumerate(pd.factorize(d.iso3.to_numpy(), sort=True)[1]):
        m = gi == i
        n, u = int(m.sum()), tc[m] * e[m]
        L = min(maxlags, n - 1)
        acc = (u * u).sum()
        for lag in range(1, L + 1):
            acc += 2 * (1 - lag / (L + 1)) * (u[lag:] * u[:-lag]).sum()
        k = len(np.unique(gu[m])) + 1
        rows.append((iso, g[i], np.sqrt(acc * n / max(n - k, 1)) / stt[i], n))
    return pd.DataFrame(rows, columns=["iso3", "g", "se", "n"])
