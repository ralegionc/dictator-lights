"""Paths, sources and fixed choices shared by every step."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent
RAW = ROOT / "data" / "raw"
INTERIM = ROOT / "data" / "interim"
TABLES = ROOT / "tables"
FIGURES = ROOT / "figures"

LI_DIR = RAW / "li2020"            # harmonized DMSP + simulated-DMSP-from-VIIRS, 30 arc-sec, DN 0-63
CHEN_DIR = RAW / "chen_viirs"      # NPP-VIIRS-like radiance, 15 arc-sec, nW/cm2/sr
NE_DIR = RAW / "naturalearth"
WDI_DIR = RAW / "wdi"
FH_DIR = RAW / "freedomhouse"
OWID_DIR = RAW / "owid"

# Li, Zhou, Zhao & Zhao (2020), Sci Data 7:168, figshare 9828827 (v10 runs to 2024)
LI_ARTICLE = 9828827
LI_YEARS = range(1992, 2025)
# Chen et al. NPP-VIIRS-like, Harvard Dataverse doi:10.7910/DVN/YGIVCD
CHEN_DOI = "doi:10.7910/DVN/YGIVCD"
CHEN_YEARS = range(2013, 2025)

NE_URL = "https://naciscdn.org/naturalearth/10m/cultural/ne_10m_admin_0_countries.zip"

FH_FILES = {
    "FIW_ratings_1973-2024.xlsx":
        "https://freedomhouse.org/sites/default/files/2024-02/Country_and_Territory_Ratings_and_Statuses_FIW_1973-2024.xlsx",
    "All_data_FIW_2013-2024.xlsx":
        "https://freedomhouse.org/sites/default/files/2025-02/All_data_FIW_2013-2024.xlsx",
}
OWID_SERIES = {"vdem_libdem": "liberal-democracy-index", "vdem_row": "political-regime"}

# WDI series. GDP in constant local currency is Martinez's dependent variable.
WDI_SERIES = {
    "NY.GDP.MKTP.KN": "gdp_lcu",
    "NY.GDP.MKTP.KD": "gdp_usd",
    "NY.GDP.PCAP.KD": "gdppc_usd",
    "NV.AGR.TOTL.ZS": "agr_share",
    "NV.IND.TOTL.ZS": "ind_share",
    "SP.URB.TOTL.IN.ZS": "urban_share",
    "SP.POP.TOTL": "pop",
    "NY.GDP.TOTL.RT.ZS": "resource_rents",
}
# Retired from current WDI; the last archived release that carried it.
WDI_ARCHIVED = {("IQ.SCI.OVRL", "202012"): "stat_capacity"}
WDI_VINTAGE = "201411"   # the November 2014 release Martinez used

# Martinez (2022) sample rules (his Appendix B)
ARCTIC_LAT = 66.5622     # drop pixels north of the Arctic circle
EXCLUDE = {"SGP", "BHR", "GNQ"}   # top-coded (Singapore, Bahrain) and gas flares (Equatorial Guinea)
LI_DN_FLOOR = 7          # Li et al. advise treating DN <= 7 as background in the simulated-VIIRS years

REPLICATION_YEARS = (1992, 2013)
FULL_YEARS = (1992, 2024)
NEW_YEARS = (2014, 2024)   # years Martinez never saw, all from the VIIRS sensor

# Martinez Table 1, for side-by-side comparison
MARTINEZ_T1 = {
    "col1": {"b_ntl": 0.296, "se_ntl": 0.044},
    "col3": {"b_ntl": 0.215, "b_int": 0.021, "eta": 0.342, "eta_se": 0.135},
    "col4": {"b_ntl": 0.214, "b_int": 0.022, "eta": 0.354, "eta_se": 0.142},
    "col5": {"b_ntl": 0.251, "b_pf": 0.041, "b_nf": 0.067, "eta": 0.269, "eta_se": 0.111},
    "col7": {"b_ntl": 0.288, "b_int": 0.032, "eta": 0.388, "eta_se": 0.183},
    "n_obs": 3895, "n_countries": 184,
    # his appendix Table D11, column 4: same model on the Li et al. (2020) lights, 1992-2018
    "d11_li": {"b_ntl": 0.068, "b_int": 0.013, "eta": 0.647, "eta_se": 0.395},
}

for d in (LI_DIR, CHEN_DIR, NE_DIR, WDI_DIR, FH_DIR, OWID_DIR, INTERIM, TABLES, FIGURES):
    d.mkdir(parents=True, exist_ok=True)
