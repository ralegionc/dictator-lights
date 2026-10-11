"""Merge lights, GDP, regime ratings and controls into one country-year panel.

Writes data/interim/panel.csv.
"""
import re

import numpy as np
import pandas as pd

from config import EXCLUDE, FH_DIR, INTERIM, OWID_DIR, WDI_DIR, WDI_VINTAGE

# Freedom House names that differ from WDI names. Union states are given to each successor.
FH_NAMES = {
    "Bahamas": ["BHS"], "Brunei": ["BRN"], "Congo (Brazzaville)": ["COG"],
    "Congo (Kinshasa)": ["COD"], "Czech Republic": ["CZE"], "Egypt": ["EGY"], "Iran": ["IRN"],
    "Kyrgyzstan": ["KGZ"], "Laos": ["LAO"], "Micronesia": ["FSM"], "Nauru": ["NRU"],
    "North Korea": ["PRK"], "Russia": ["RUS"], "Slovakia": ["SVK"], "Somalia": ["SOM"],
    "South Korea": ["KOR"], "Syria": ["SYR"], "Taiwan": ["TWN"], "The Gambia": ["GMB"],
    "Turkey": ["TUR"], "Venezuela": ["VEN"], "Vietnam": ["VNM"], "Yemen": ["YEM"],
    "Czechoslovakia": ["CZE", "SVK"], "Yugoslavia": ["SRB", "MNE"],
    "Serbia and Montenegro": ["SRB", "MNE"],
}


def _rating(v):
    """FH cells hold ints, '-' for not rated, and a few footnoted strings like '2(5)'."""
    if isinstance(v, (int, float)) and not pd.isna(v):
        return float(v)
    m = re.match(r"\s*(\d)", str(v))
    return float(m.group(1)) if m else np.nan


def _status(v):
    m = re.match(r"\s*(NF|PF|F)\b", str(v))
    return m.group(1) if m else None


def name_map():
    w = pd.read_csv(WDI_DIR / "countries.csv")
    m = {n: [i] for n, i in zip(w.name, w.iso3)}
    m.update(FH_NAMES)
    return m


def freedom_house():
    """PR, CL (1-7) and status by year under review, countries only (not territories)."""
    names = name_map()
    h = pd.read_excel(FH_DIR / "FIW_ratings_1973-2024.xlsx", sheet_name="Country Ratings, Statuses ",
                      header=None)
    rows = []
    for c in range(1, h.shape[1], 3):
        year = h.iat[1, c]
        if not isinstance(year, (int, np.integer)):
            continue        # the 1980s November-to-November survey periods
        for r in range(3, h.shape[0]):
            name = h.iat[r, 0]
            if not isinstance(name, str):
                continue
            pr, cl, st = _rating(h.iat[r, c]), _rating(h.iat[r, c + 1]), _status(h.iat[r, c + 2])
            if np.isnan(pr) or np.isnan(cl):
                continue
            rows.append((name.strip(), int(year), pr, cl, st, "historical"))
    a = pd.read_excel(FH_DIR / "All_data_FIW_2013-2024.xlsx", sheet_name="FIW13-25", header=1)
    a = a[a["C/T"] == "c"]
    for r in a.itertuples():
        rows.append((r[1].strip(), int(r.Edition) - 1, float(r._6), float(r._7), r.Status, "alldata"))
    fh = pd.DataFrame(rows, columns=["fh_name", "year", "pr", "cl", "status", "src"])

    # the two files overlap for 2012-2023; they must agree, then the newer file wins
    both = fh.pivot_table(index=["fh_name", "year"], columns="src", values=["pr", "cl"])
    both = both.dropna()
    n_dis = int(((both["pr"]["historical"] != both["pr"]["alldata"])
                 | (both["cl"]["historical"] != both["cl"]["alldata"])).sum())
    print(f"  FH overlap 2012-2023: {len(both)} country-years, {n_dis} disagree")
    fh = fh.sort_values("src").drop_duplicates(["fh_name", "year"], keep="first")  # alldata first

    unmatched = sorted(set(fh.fh_name) - set(names))
    out = []
    for r in fh.itertuples():
        for iso in names.get(r.fh_name, []):
            out.append((iso, r.year, r.pr, r.cl, r.status, r.fh_name))
    out = pd.DataFrame(out, columns=["iso3", "year", "pr", "cl", "status", "fh_name"])
    # a successor's own rating beats the union's (e.g. Serbia from 2006)
    out["union"] = out.fh_name.isin(["Czechoslovakia", "Yugoslavia", "Serbia and Montenegro"])
    out = out.sort_values("union").drop_duplicates(["iso3", "year"]).drop(columns="union")
    out["fiw"] = (out.pr + out.cl) / 2 - 1          # Martinez's 0-6 FiW index
    print(f"  FH: {out.iso3.nunique()} countries; unmatched names: {unmatched}")
    return out


def wdi():
    cur = pd.read_csv(WDI_DIR / "wdi_current.csv").pivot_table(
        index=["iso3", "year"], columns="series", values="value").reset_index()
    old = pd.read_csv(WDI_DIR / f"wdi_{WDI_VINTAGE}.csv").pivot_table(
        index=["iso3", "year"], columns="series", values="value")
    old.columns = [f"{c}_{WDI_VINTAGE[:4]}" for c in old.columns]
    arc = pd.read_csv(WDI_DIR / "wdi_archived.csv").pivot_table(
        index=["iso3", "year"], columns="series", values="value")
    return cur.merge(old.reset_index(), on=["iso3", "year"], how="outer").merge(
        arc.reset_index(), on=["iso3", "year"], how="left")


def lights():
    li = pd.read_csv(INTERIM / "lights_li.csv")
    main = li[li.series != "simVIIRS_2013"].copy()
    main["ntl"] = main.dn_area / main.area                 # area-weighted mean DN
    main["ntl7"] = main.dn7_area / main.area               # same, background DN <= 7 set to zero
    main["lit_share"] = main.lit7_area / main.area
    main["top_share"] = main.top_area / main.area
    out = main[["iso3", "year", "area", "ntl", "ntl7", "lit_share", "top_share", "series"]]
    out = out.rename(columns={"series": "ntl_sensor"})
    # 2013 seen through the VIIRS-based conversion, for the splice diagnostic
    s13 = li[li.series == "simVIIRS_2013"].assign(ntl7_sim13=lambda d: d.dn7_area / d.area)
    out = out.merge(s13[["iso3", "year", "ntl7_sim13"]], on=["iso3", "year"], how="left")
    path = INTERIM / "lights_chen.csv"
    if not path.exists():
        print("  lights_chen.csv not built yet; VIIRS radiance left empty")
        return out.assign(rad=np.nan)
    ch = pd.read_csv(path)
    v = ch[ch.version == "v2"].assign(rad=lambda d: d.rad_area / d.area)
    out = out.merge(v[["iso3", "year", "rad"]], on=["iso3", "year"], how="outer")
    return out


def vdem():
    lib = pd.read_csv(OWID_DIR / "vdem_libdem.csv").rename(
        columns={"code": "iso3", "libdem_vdem__estimate_best": "libdem"})
    row = pd.read_csv(OWID_DIR / "vdem_row.csv").rename(
        columns={"code": "iso3", "regime_row_owid": "row"})
    return lib[["iso3", "year", "libdem"]].merge(row[["iso3", "year", "row"]],
                                                 on=["iso3", "year"], how="outer")


def build():
    fh = freedom_house()
    p = lights().merge(wdi(), on=["iso3", "year"], how="left").merge(
        fh, on=["iso3", "year"], how="left").merge(vdem(), on=["iso3", "year"], how="left")
    meta = pd.read_csv(WDI_DIR / "countries.csv").rename(columns={"name": "country"})
    p = p.merge(meta, on="iso3", how="inner")      # drops units WDI does not treat as economies
    p = p[(p.year >= 1992) & (p.year <= 2024)]
    p["excluded"] = p.iso3.isin(EXCLUDE)
    for c in ["ntl", "ntl7", "rad"]:
        p[f"ln_{c}"] = np.log(p[c].where(p[c] > 0))
    for c in ["gdp_lcu", "gdp_lcu_2014", "gdp_usd", "gdppc_usd"]:
        p[f"ln_{c}"] = np.log(p[c].where(p[c] > 0))
    p["ln_ntl7_sim13"] = np.log(p.ntl7_sim13.where(p.ntl7_sim13 > 0))
    p = p.sort_values(["iso3", "year"]).reset_index(drop=True)
    p.to_csv(INTERIM / "panel.csv", index=False)
    core = p.dropna(subset=["ln_gdp_lcu", "ln_ntl", "fiw"])
    core = core[~core.excluded]
    print(f"  panel: {len(p)} rows; core sample {len(core)} obs, {core.iso3.nunique()} countries, "
          f"{core.year.min()}-{core.year.max()}")
    return p


if __name__ == "__main__":
    build()
