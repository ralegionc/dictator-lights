"""Download every input. Re-running skips files that are already complete.

python fetch.py [li|chen|ne|wdi|fh|owid ...]   (no argument = all)
"""
import hashlib
import json
import sys
import time
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd
import requests

from config import (CHEN_DIR, CHEN_DOI, CHEN_YEARS, FH_DIR, FH_FILES, LI_ARTICLE, LI_DIR,
                    LI_YEARS, NE_DIR, NE_URL, OWID_DIR, OWID_SERIES, WDI_ARCHIVED, WDI_DIR,
                    WDI_SERIES, WDI_VINTAGE)

UA = {"User-Agent": "Mozilla/5.0 (research replication script)"}
S = requests.Session()
S.headers.update(UA)


def log(*a):
    print(*a, flush=True)


def md5(path, chunk=1 << 22):
    h = hashlib.md5()
    with open(path, "rb") as f:
        while b := f.read(chunk):
            h.update(b)
    return h.hexdigest()


def download(url, dest: Path, size=None, checksum=None, tries=5):
    """Stream url to dest with resume. Verifies size and md5 when given."""
    if dest.exists() and (size is None or dest.stat().st_size == size):
        if checksum is None or md5(dest) == checksum:
            return dest
    part = dest.with_suffix(dest.suffix + ".part")
    for attempt in range(tries):
        try:
            have = part.stat().st_size if part.exists() else 0
            hdr = {"Range": f"bytes={have}-"} if have else {}
            with S.get(url, headers=hdr, stream=True, timeout=120) as r:
                if r.status_code == 416:      # already complete
                    break
                r.raise_for_status()
                mode = "ab" if (have and r.status_code == 206) else "wb"
                with open(part, mode) as f:
                    for b in r.iter_content(1 << 20):
                        f.write(b)
            if size is None or part.stat().st_size == size:
                break
        except (requests.RequestException, OSError) as e:
            log(f"  retry {attempt + 1} {dest.name}: {e}")
            time.sleep(5 * (attempt + 1))
    if size is not None and part.stat().st_size != size:
        raise IOError(f"{dest.name}: got {part.stat().st_size} bytes, expected {size}")
    if checksum is not None and md5(part) != checksum:
        part.unlink()
        raise IOError(f"{dest.name}: md5 mismatch")
    part.replace(dest)
    log(f"  ok {dest.name} ({dest.stat().st_size / 1e6:.1f} MB)")
    return dest


def safe_extract(zpath: Path, outdir: Path, suffixes):
    """Extract only files with the given suffixes, flattening any folder structure."""
    outdir.mkdir(parents=True, exist_ok=True)
    out = []
    with zipfile.ZipFile(zpath) as z:
        for m in z.infolist():
            name = Path(m.filename).name
            if m.is_dir() or not name or not name.lower().endswith(tuple(suffixes)):
                continue
            target = outdir / name
            if not target.exists() or target.stat().st_size != m.file_size:
                with z.open(m) as src, open(target, "wb") as dst:
                    while b := src.read(1 << 22):
                        dst.write(b)
            out.append(target)
    return out


def li():
    meta = S.get(f"https://api.figshare.com/v2/articles/{LI_ARTICLE}", timeout=60).json()
    (LI_DIR / "figshare_meta.json").write_text(json.dumps(meta, indent=1))
    want = {f"Harmonized_DN_NTL_{y}_{'calDMSP' if y <= 2013 else 'simVIIRS'}.tif" for y in LI_YEARS}
    want.add("DN_NTL_2013_simVIIRS.tif")      # overlap year, used to check the sensor splice
    files = [f for f in meta["files"] if f["name"] in want]
    missing = want - {f["name"] for f in files}
    if missing:
        raise SystemExit(f"figshare record lacks {sorted(missing)}")
    log(f"Li et al. harmonized NTL: {len(files)} files, version {meta.get('version')}")
    with ThreadPoolExecutor(4) as ex:
        list(ex.map(lambda f: download(f["download_url"], LI_DIR / f["name"], f["size"],
                                       f.get("computed_md5") or None), files))


def chen():
    url = f"https://dataverse.harvard.edu/api/datasets/:persistentId/?persistentId={CHEN_DOI}"
    meta = S.get(url, timeout=60).json()["data"]["latestVersion"]
    (CHEN_DIR / "dataverse_meta.json").write_text(json.dumps(meta, indent=1))
    want = {f"{y}_Version2.zip" for y in CHEN_YEARS}
    # one year in both versions, to confirm Version 2 matches the VIIRS composites of Version 1
    want |= {"2015_Version1.zip", "2015_HasMask_Version1.zip"}
    files = [f["dataFile"] for f in meta["files"] if f["dataFile"]["filename"] in want]
    log(f"Chen et al. VIIRS-like: {len(files)} files, dataverse version {meta.get('versionNumber')}")
    zdir = CHEN_DIR / "zips"
    zdir.mkdir(exist_ok=True)

    # The GeoTIFFs inside are uncompressed (~6 GB each), so they stay zipped and are read
    # in place through GDAL's /vsizip/ reader.
    def one(df):
        download(f"https://dataverse.harvard.edu/api/access/datafile/{df['id']}",
                 zdir / df["filename"], df["filesize"], df.get("md5"))

    with ThreadPoolExecutor(4) as ex:
        list(ex.map(one, files))


def ne():
    z = download(NE_URL, NE_DIR / "ne_10m_admin_0_countries.zip")
    safe_extract(z, NE_DIR, (".shp", ".shx", ".dbf", ".prj", ".cpg"))


def _wb_pages(url):
    rows, page = [], 1
    while True:
        for attempt in range(5):
            try:
                r = S.get(f"{url}&page={page}", timeout=120)
                r.raise_for_status()
                d = r.json()
                break
            except (requests.RequestException, ValueError) as e:
                log(f"  retry {url} p{page}: {e}")
                time.sleep(5 * (attempt + 1))
        else:
            raise IOError(url)
        yield d
        pages = d[0]["pages"] if isinstance(d, list) else d["pages"]
        if page >= pages:
            return
        page += 1


def _archive(items):
    """Rows from the WDI Database Archives (source 57) for (series, version, name) triples."""
    out = []
    for code, ver, name in items:
        url = (f"https://api.worldbank.org/v2/sources/57/country/all/series/{code}"
               f"/version/{ver}/time/all?format=json&per_page=10000")
        n = 0
        for d in _wb_pages(url):
            for r in d["source"]["data"]:
                if r["value"] is None:
                    continue
                v = {x["concept"]: x["id"] for x in r["variable"]}
                out.append((v["Country"], int(v["Time"][2:]), name, r["value"]))
                n += 1
        log(f"  WDI archive {ver} {code}: {n} values")
    return out


def wdi():
    out = []
    for code, name in WDI_SERIES.items():
        url = (f"https://api.worldbank.org/v2/country/all/indicator/{code}"
               f"?format=json&date=1990:2025&per_page=20000")
        n = 0
        for d in _wb_pages(url):
            for r in d[1] or []:
                if r["value"] is not None and r["countryiso3code"]:
                    out.append((r["countryiso3code"], int(r["date"]), name, r["value"]))
                    n += 1
        log(f"  WDI current {code}: {n} values")
    pd.DataFrame(out, columns=["iso3", "year", "series", "value"]).to_csv(
        WDI_DIR / "wdi_current.csv", index=False)

    # The archived vintage Martinez used. Same series codes, frozen at November 2014.
    vint = [(code, WDI_VINTAGE, WDI_SERIES[code]) for code in ("NY.GDP.MKTP.KN", "NY.GDP.MKTP.KD")]
    pd.DataFrame(_archive(vint), columns=["iso3", "year", "series", "value"]).to_csv(
        WDI_DIR / f"wdi_{WDI_VINTAGE}.csv", index=False)
    arch = [(code, ver, name) for (code, ver), name in WDI_ARCHIVED.items()]
    pd.DataFrame(_archive(arch), columns=["iso3", "year", "series", "value"]).to_csv(
        WDI_DIR / "wdi_archived.csv", index=False)

    meta = []
    for d in _wb_pages("https://api.worldbank.org/v2/country?format=json&per_page=400"):
        meta += [(c["id"], c["name"], c["region"]["value"], c["incomeLevel"]["value"])
                 for c in d[1]]
    pd.DataFrame(meta, columns=["iso3", "name", "region", "income"]).to_csv(
        WDI_DIR / "countries.csv", index=False)


def fh():
    for name, url in FH_FILES.items():
        download(url, FH_DIR / name)


def owid():
    for name, slug in OWID_SERIES.items():
        download(f"https://ourworldindata.org/grapher/{slug}.csv?v=1&csvType=full"
                 f"&useColumnShortNames=true", OWID_DIR / f"{name}.csv")


STEPS = {"li": li, "chen": chen, "ne": ne, "wdi": wdi, "fh": fh, "owid": owid}

if __name__ == "__main__":
    for step in sys.argv[1:] or STEPS:
        log(f"== {step}")
        STEPS[step]()
