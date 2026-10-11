"""All figures. Reads tables/ and data/interim/panel.csv, writes figures/*.png."""
import geopandas as gpd
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import BoundaryNorm, ListedColormap
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

from config import EXCLUDE, FIGURES, INTERIM, MARTINEZ_T1, NE_DIR, TABLES
from replicate import SAMPLES
from zonal import countries

SURFACE, INK, INK2, MUTED = "#fcfcfb", "#0b0b0b", "#52514e", "#898781"
GRID, AXIS = "#e1e0d9", "#c3c2b7"
BLUE, ORANGE, AQUA = "#2a78d6", "#eb6834", "#1baf7a"
REGIME = {"F": (BLUE, "Free"), "PF": (AQUA, "Partly free"), "NF": (ORANGE, "Not free")}
# diverging: blue arm (below 1), grey midpoint, red arm (above 1), equal steps per arm
DIV = ["#104281", "#2a78d6", "#6da7ec", "#b7d3f6", "#f0efec", "#f6c3be", "#ee8a83", "#e34948", "#a12a2a"]
BINS = [0, 1 / 2, 1 / 1.5, 1 / 1.25, 1 / 1.1, 1.1, 1.25, 1.5, 2, 99]
BIN_LABELS = ["< 0.5", "0.5-0.67", "0.67-0.8", "0.8-0.91", "0.91-1.1", "1.1-1.25", "1.25-1.5",
              "1.5-2", "> 2"]

plt.rcParams.update({
    "font.family": ["Segoe UI", "DejaVu Sans"], "font.size": 10,
    "figure.facecolor": SURFACE, "axes.facecolor": SURFACE, "savefig.facecolor": SURFACE,
    "axes.edgecolor": AXIS, "axes.labelcolor": INK2, "xtick.color": MUTED, "ytick.color": MUTED,
    "text.color": INK, "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.8,
    "axes.spines.top": False, "axes.spines.right": False, "axes.titlelocation": "left",
    "axes.titlesize": 11, "axes.titleweight": "semibold", "legend.frameon": False,
})


def save(fig, name):
    fig.savefig(FIGURES / name, dpi=160, bbox_inches="tight")
    plt.close(fig)
    print(f"  {name}")


def world():
    g = countries().to_crs("ESRI:54030")
    ne = gpd.read_file(NE_DIR / "ne_10m_admin_0_countries.shp").to_crs("ESRI:54030")
    return g, ne


def fig_map(cf, window, title, sub, name, g, ne, col="factor"):
    t = cf[cf.window == window].set_index("iso3")
    m = g.join(t[[col, f"{col}_flag"]].rename(columns={col: "factor", f"{col}_flag": "flag"}),
               on="iso3")
    cmap, norm = ListedColormap(DIV), BoundaryNorm(BINS, len(DIV))
    fig, ax = plt.subplots(figsize=(12, 6.2))
    ne[ne.ADMIN != "Antarctica"].plot(ax=ax, color="white", edgecolor=AXIS, linewidth=0.3,
                                      hatch="////")
    has = m[m.factor.notna()]
    has.plot(ax=ax, column="factor", cmap=cmap, norm=norm, edgecolor=SURFACE, linewidth=0.4)
    flagged = has[has.flag.astype(bool)]
    flagged.boundary.plot(ax=ax, color=INK, linewidth=0.9)
    ax.set_axis_off()
    ax.set_title(title, fontsize=13, pad=22)
    ax.text(0, 1.015, sub, transform=ax.transAxes, color=INK2, fontsize=9.5, va="bottom")
    handles = [Patch(facecolor=c, edgecolor="none", label=l) for c, l in zip(DIV, BIN_LABELS)]
    handles += [Patch(facecolor="white", edgecolor=MUTED, hatch="////", label="no estimate"),
                Patch(facecolor="none", edgecolor=INK, linewidth=1.2,
                      label="excess above 9 in 10\nalways-Free countries")]
    ax.legend(handles=handles, loc="lower left", ncol=1, fontsize=8.5, title="Inflation factor",
              title_fontsize=9, bbox_to_anchor=(0.0, 0.02))
    ymin, ymax = ax.get_ylim()
    ax.set_ylim(-6.3e6, ymax)
    save(fig, name)


def fig_eta(summ):
    m = MARTINEZ_T1
    # (label, annual eta, se, long-difference eta, se, is reference)
    rows = [("Martinez (2022), published", m["col4"]["eta"], m["col4"]["eta_se"],
             m["col7"]["eta"], m["col7"]["eta_se"], True),
            ("Martinez appendix, Li et al. lights to 2018", m["d11_li"]["eta"],
             m["d11_li"]["eta_se"], np.nan, np.nan, True)]
    short = {"A": "1992-2013, DMSP, GDP as of Nov 2014", "B": "1992-2013, DMSP, GDP as revised by 2026",
             "C": "1992-2024, harmonized DMSP + VIIRS", "D": "2014-2024, VIIRS-based numbers",
             "E": "2013-2024, VIIRS radiance"}
    for r in summ.itertuples():
        # annual VIIRS radiance carries no GDP signal (elasticity about 0), so its ratio is undefined
        annual = (np.nan, np.nan) if r.sample == "E" else (r.eta, r.eta_se)
        rows.append((f"{r.sample}. {short[r.sample]}", *annual, r.eta_longdiff,
                     r.eta_longdiff_se, False))
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.4), sharey=True)
    y = np.arange(len(rows))[::-1]
    for ax, (col, se_col, ttl) in zip(axes, [(1, 2, "Year-by-year levels (Table 1, col. 4)"),
                                            (3, 4, "Long differences (Table 1, col. 7)")]):
        for yi, r in zip(y, rows):
            if pd.isna(r[col]):
                if col == 1 and r[0].startswith("E."):
                    ax.text(-0.45, yi, "not defined: elasticity is about zero", va="center",
                            fontsize=8.5, color=MUTED)
                continue
            c = MUTED if r[5] else BLUE
            lo, hi = r[col] - 1.96 * r[se_col], r[col] + 1.96 * r[se_col]
            ax.plot([max(lo, -0.5), min(hi, 3)], [yi, yi], color=c, lw=2, solid_capstyle="round")
            if hi > 3:
                ax.plot(3, yi, ">", ms=5, color=c, clip_on=False)
            ax.plot(r[col], yi, "o", ms=8, color=c, mec=SURFACE, mew=2)
            ax.text(r[col], yi - 0.2, f"{r[col]:.2f}", ha="center", va="top", fontsize=8.5,
                    color=INK2)
        ax.axvline(0, color=AXIS, lw=1)
        ax.set_xlim(-0.5, 3)
        ax.set_title(ttl)
        ax.grid(axis="y", visible=False)
        ax.set_ylim(-0.8, len(rows) - 0.5)
        ax.set_xlabel("eta: share by which reported growth exceeds true growth")
    axes[0].set_yticks(y, [r[0] for r in rows])
    fig.suptitle("Martinez's overstatement estimate, rebuilt and extended (95% intervals, clipped at 3)",
                 x=0.01, ha="left", fontsize=12, fontweight="semibold")
    fig.tight_layout()
    save(fig, "fig3_eta_by_sample.png")


def binned(p, y0, y1, ntl, ax, title):
    d = p[(p.year >= y0) & (p.year <= y1) & ~p.iso3.isin(EXCLUDE)].sort_values(["iso3", "year"])
    d = d.dropna(subset=["ln_gdp_lcu", ntl, "status"]).copy()
    gap = d.year - d.groupby("iso3").year.shift()
    d["g"] = (d.ln_gdp_lcu - d.groupby("iso3").ln_gdp_lcu.shift()).where(gap == 1)
    d["l"] = (d[ntl] - d.groupby("iso3")[ntl].shift()).where(gap == 1)
    d = d.dropna(subset=["g", "l"])
    lo, hi = d.l.quantile([.02, .98])
    d = d[(d.l > lo) & (d.l < hi) & (d.g.abs() < 0.3)]
    edges = np.quantile(d.l, np.linspace(0, 1, 16))
    for st in ["F", "NF"]:
        s = d[d.status == st]
        b = pd.cut(s.l, edges, include_lowest=True)
        gm = s.groupby(b, observed=True).agg(l=("l", "mean"), g=("g", "mean"))
        c, lab = REGIME[st]
        ax.plot(gm.l * 100, gm.g * 100, "o", ms=7, color=c, mec=SURFACE, mew=1.5, label=lab)
        k = np.polyfit(s.l, s.g, 1)
        xx = np.array([lo, hi])
        ax.plot(xx * 100, np.polyval(k, xx) * 100, color=c, lw=2)
    ax.set_title(title)
    ax.set_xlabel("growth of night lights, % per year")
    ax.set_ylabel("reported GDP growth, % per year")
    ax.legend(loc="upper left")


def fig_binned(p):
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.3))
    binned(p, 1992, 2013, "ln_ntl", axes[0], "1992-2013, DMSP lights")
    binned(p, 2014, 2024, "ln_rad", axes[1], "2014-2024, VIIRS radiance")
    fig.suptitle("Reported GDP growth against light growth, Free and Not Free country-years "
                 "(15 bins of light growth, linear fits)", x=0.01, ha="left", fontsize=12,
                 fontweight="semibold")
    fig.tight_layout()
    save(fig, "fig2_growth_binned.png")


def fig_vs_fiw(cf):
    t = cf[cf.window == "full"]
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.6), sharey=True)
    for ax, (col, ttl) in zip(axes, [("factor", "Raw: benchmark is light growth only"),
                                     ("factor_struct", "Adjusted for income, agriculture, industry")]):
        z = t.dropna(subset=[col])
        z = z.assign(v=z[col].clip(-0.5, 3.5))
        for st in ["F", "PF", "NF"]:
            q = z[z.status_mode == st]
            c, lab = REGIME[st]
            ax.scatter(q.fiw_mean, q.v, s=34, color=c, alpha=0.85, edgecolor=SURFACE, lw=1, label=lab)
        k = np.polyfit(z.fiw_mean, z[col], 1)
        xx = np.array([0, 6])
        ax.plot(xx, np.polyval(k, xx), color=INK2, lw=2)
        ax.text(5.95, np.polyval(k, 5.95) + 0.08, f"slope {k[0]:+.3f} per FiW point", ha="right",
                va="bottom", fontsize=8.5, color=INK2)
        ax.axhline(1, color=AXIS, lw=1)
        top = z.sort_values(col, ascending=False).head(7)
        for r in top.itertuples():
            ax.annotate(r.iso3, (r.fiw_mean, r.v), xytext=(4, 1), textcoords="offset points",
                        fontsize=7.5, color=INK2)
        ax.set_title(ttl)
        ax.set_xlabel("average Freedom in the World index, 0 = most free, 6 = least")
    axes[0].set_ylabel("inflation factor (values clipped to -0.5 to 3.5)")
    axes[0].legend(loc="upper left")
    fig.suptitle("Country inflation factors, 1992-2024, against how autocratic the country was",
                 x=0.01, ha="left", fontsize=12, fontweight="semibold")
    fig.tight_layout()
    save(fig, "fig7_factor_vs_fiw.png")


def fig_robust(rob):
    keys = [("A", "A. 1992-2013, DMSP\nyear-by-year levels"),
            ("C", "C. 1992-2024 harmonized\nyear-by-year levels"),
            ("D", "D. 2014-2024 VIIRS-based\nlong differences"),
            ("E", "E. 2013-2024 VIIRS radiance\nlong differences")]
    # in annual growth rates the base elasticity is about zero, so eta is undefined there
    rob = rob[~rob.variant.str.startswith("Annual growth")]
    variants = list(dict.fromkeys(rob.variant))
    fig, axes = plt.subplots(1, len(keys), figsize=(14, 7.5), sharey=True)
    y = np.arange(len(variants))[::-1]
    for ax, (k, ttl) in zip(axes, keys):
        r = rob[rob["sample"] == k].set_index("variant").reindex(variants)
        for yi, v in zip(y, variants):
            if pd.isna(r.loc[v, "eta"]):
                continue
            e, se = r.loc[v, "eta"], r.loc[v, "se"]
            c = INK2 if v.startswith("Baseline") else BLUE
            lo, hi = max(e - 1.96 * se, -1), min(e + 1.96 * se, 2)
            ax.plot([lo, hi], [yi, yi], color=c, lw=2, solid_capstyle="round")
            if hi == 2:
                ax.plot(2, yi, ">", ms=5, color=c, clip_on=False)
            if lo == -1:
                ax.plot(-1, yi, "<", ms=5, color=c, clip_on=False)
            if -1 <= e <= 2:
                ax.plot(e, yi, "o", ms=6, color=c, mec=SURFACE, mew=1.5)
        ax.axvline(0, color=AXIS, lw=1)
        ax.set_title(ttl, fontsize=10)
        ax.grid(axis="y", visible=False)
        ax.set_xlim(-1.0, 2.0)
    axes[0].set_yticks(y, variants, fontsize=8.5)
    fig.supxlabel("eta with 95% interval (Table 1, column 4 for A and C, column 7 for D and E); clipped at -1 and 2",
                  fontsize=9, color=INK2)
    fig.suptitle("Robustness: the overstatement estimate under alternative explanations",
                 x=0.01, ha="left", fontsize=12, fontweight="semibold")
    fig.tight_layout()
    save(fig, "fig5_robustness.png")


def fig_by_year():
    fig, ax = plt.subplots(figsize=(10, 4))
    t = pd.read_csv(TABLES / "eta_by_year_C.csv")
    ax.fill_between(t.year, t.eta - 1.96 * t.eta_se, t.eta + 1.96 * t.eta_se, color=BLUE, alpha=0.1,
                    lw=0)
    ax.plot(t.year, t.eta, color=BLUE, lw=2, marker="o", ms=5, mec=SURFACE, mew=1.5)
    ax.axhline(0, color=AXIS, lw=1)
    ax.axvline(2013.5, color=MUTED, lw=1)
    ax.text(2013.6, ax.get_ylim()[1], " VIIRS-based from 2014", va="top", fontsize=8.5, color=INK2)
    ax.set_title("Year-specific overstatement (eta), harmonized 1992-2024 series, 95% interval")
    ax.set_ylabel("eta")
    fig.tight_layout()
    save(fig, "fig4_eta_by_year.png")


def main():
    summ = pd.read_csv(TABLES / "eta_summary.csv")
    cf = pd.read_csv(TABLES / "country_factors.csv")
    rob = pd.read_csv(TABLES / "robustness.csv")
    p = pd.read_csv(INTERIM / "panel.csv")
    g, ne = world()
    fig_map(cf, "full", "Reported GDP growth against what night lights support, 1992-2024",
            "Reported GDP growth divided by the growth that always-Free countries with the same "
            "light growth report", "fig1_map.png", g, ne)
    fig_map(cf, "full", "The same factor after allowing for economic structure, 1992-2024",
            "Compared with what always-Free countries of the same initial income, agriculture "
            "share and industry share show", "fig6_map_structure.png", g, ne, col="factor_struct")
    fig_eta(summ)
    fig_binned(p)
    fig_vs_fiw(cf)
    fig_robust(rob)
    fig_by_year()


if __name__ == "__main__":
    main()
