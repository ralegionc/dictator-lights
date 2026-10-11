"""Country-year night-light totals from the two raster series.

Each pixel is weighted by its true area on the sphere, pixels north of the Arctic circle are
dropped (Martinez 2022, Appendix B), and country membership comes from Natural Earth 1:10m
boundaries rasterized once per grid at pixel centres.

Outputs data/interim/lights_li.csv and data/interim/lights_chen.csv.
python zonal.py [li] [chen]
"""
import os
import sys
import zipfile
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
import shapely
from rasterio.features import rasterize
from rasterio.windows import Window, bounds as win_bounds, transform as win_transform

from config import ARCTIC_LAT, CHEN_DIR, CHEN_YEARS, INTERIM, LI_DIR, LI_DN_FLOOR, LI_YEARS, NE_DIR

R_EARTH = 6371.0088          # km, mean radius
BLOCK = 1024                 # rows per read
TMP = Path(os.environ.get("DICTATOR_LIGHTS_TMP", INTERIM / "tmp"))

# Natural Earth units without their own ISO code that belong to a WDI economy
NE_FIX = {"KOS": "XKX", "SOL": "SOM"}
# Northern Cyprus is outside the Republic of Cyprus GDP accounts, so it is left unassigned
NE_DROP = {"CYN", "CNM"}


def log(*a):
    print(*a, flush=True)


def ne_code(row):
    if row.ADM0_A3 in NE_DROP:
        return None
    if row.ADM0_A3 in NE_FIX:
        return NE_FIX[row.ADM0_A3]
    for c in (row.ISO_A3, row.ISO_A3_EH):
        if c and c != "-99":
            return c
    return None


def countries():
    g = gpd.read_file(NE_DIR / "ne_10m_admin_0_countries.shp")
    g["iso3"] = [ne_code(r) for r in g.itertuples()]
    g = g[g.iso3.notna()].dissolve("iso3", as_index=False)[["iso3", "geometry"]]
    g = g.sort_values("iso3").reset_index(drop=True)
    g["cid"] = np.arange(1, len(g) + 1, dtype=np.uint16)
    return g


def row_area_km2(transform, row0, nrows):
    """Spherical area of one pixel in each row."""
    top = transform.f + transform.e * np.arange(row0, row0 + nrows)
    bot = top + transform.e
    dlon = np.deg2rad(abs(transform.a))
    return R_EARTH ** 2 * dlon * np.abs(np.sin(np.deg2rad(top)) - np.sin(np.deg2rad(bot)))


def row_lat(transform, row0, nrows):
    return transform.f + transform.e * (np.arange(row0, row0 + nrows) + 0.5)


def grid_key(src):
    t = src.transform
    return f"{src.width}x{src.height}_{t.a:.9f}_{t.c:.5f}_{t.f:.5f}"


def id_raster(src, g):
    """Country-id raster (uint16, 0 = no country or Arctic) on the grid of src. Cached."""
    path = INTERIM / f"ids_{grid_key(src)}.tif"
    if path.exists():
        return path
    log(f"  rasterizing {len(g)} countries onto {src.width}x{src.height} grid")
    prof = dict(driver="GTiff", width=src.width, height=src.height, count=1, dtype="uint16",
                crs=src.crs, transform=src.transform, tiled=True, blockxsize=512,
                blockysize=512, compress="deflate")
    geoms = list(zip(g.geometry.values, g.cid.values))
    tmp = path.with_suffix(".part.tif")
    with rasterio.open(tmp, "w", **prof) as dst:
        for row0 in range(0, src.height, BLOCK):
            h = min(BLOCK, src.height - row0)
            win = Window(0, row0, src.width, h)
            left, bottom, right, top = win_bounds(win, src.transform)
            arr = np.zeros((h, src.width), np.uint16)
            if bottom < ARCTIC_LAT:
                shapes = []
                for geom, cid in geoms:
                    clip = shapely.clip_by_rect(geom, left, bottom, right, top)
                    if not clip.is_empty:
                        shapes.append((clip, int(cid)))
                if shapes:
                    arr = rasterize(shapes, out_shape=(h, src.width),
                                    transform=win_transform(win, src.transform),
                                    fill=0, dtype="uint16")
                arr[row_lat(src.transform, row0, h) > ARCTIC_LAT, :] = 0
            dst.write(arr, 1, window=win)
    tmp.replace(path)
    return path


def _stats(path, ids_path, kind, ncid):
    """Area-weighted sums per country id for one raster."""
    names = (["area", "dn_area", "dn7_area", "lit_area", "lit7_area", "top_area"] if kind == "li"
             else ["area", "rad_area", "lit_area", "nod_area"])
    acc = np.zeros((len(names), ncid + 1))
    with rasterio.open(path) as src, rasterio.open(ids_path) as ids:
        nod = src.nodata
        for row0 in range(0, src.height, BLOCK):
            h = min(BLOCK, src.height - row0)
            win = Window(0, row0, src.width, h)
            cid = ids.read(1, window=win)
            if not cid.any():
                continue
            a = np.broadcast_to(row_area_km2(src.transform, row0, h)[:, None], cid.shape)
            v = src.read(1, window=win)
            m = cid > 0
            c, a, v = cid[m].astype(np.intp), a[m], v[m]
            if kind == "li":
                v = v.astype(np.float64)
                cols = [a, v * a, np.where(v > LI_DN_FLOOR, v, 0) * a,
                        a * (v > 0), a * (v > LI_DN_FLOOR), a * (v >= 63)]
            else:
                bad = ~np.isfinite(v) | (v < -1e30) if nod is None else (v == nod) | ~np.isfinite(v)
                v = np.where(bad, 0, np.clip(v, 0, None)).astype(np.float64)
                cols = [a, v * a, a * (v > 0), a * bad]
            for k, w in enumerate(cols):
                acc[k] += np.bincount(c, weights=w, minlength=ncid + 1)
    return pd.DataFrame(acc[:, 1:].T, columns=names).assign(cid=np.arange(1, ncid + 1))


def _li_year(args):
    year, fname, ids_path, ncid = args
    df = _stats(LI_DIR / fname, ids_path, "li", ncid)
    log(f"  li {fname}")
    return df.assign(year=year, file=fname)


def li(g):
    files = [(y, f"Harmonized_DN_NTL_{y}_{'calDMSP' if y <= 2013 else 'simVIIRS'}.tif")
             for y in LI_YEARS] + [(2013, "DN_NTL_2013_simVIIRS.tif")]
    # The 2009-2011 files are georeferenced half a pixel away from the other years, so each
    # file is matched to a country raster built on its own declared grid.
    tasks = []
    for y, f in files:
        with rasterio.open(LI_DIR / f) as src:
            tasks.append((y, f, id_raster(src, g), len(g)))
    with ProcessPoolExecutor(6) as ex:
        parts = list(ex.map(_li_year, tasks))
    out = pd.concat(parts).merge(g[["cid", "iso3"]], on="cid").drop(columns="cid")
    out["series"] = np.where(out.file.str.startswith("DN_NTL_2013"), "simVIIRS_2013",
                             np.where(out.year <= 2013, "calDMSP", "simVIIRS"))
    out.to_csv(INTERIM / "lights_li.csv", index=False)
    log(f"wrote lights_li.csv: {len(out)} rows")


def _extract(zname):
    """Pull the GeoTIFF (and its sidecars) out of one Chen zip into TMP."""
    d = TMP / zname.removesuffix(".zip")
    d.mkdir(parents=True, exist_ok=True)
    tif = None
    with zipfile.ZipFile(CHEN_DIR / "zips" / zname) as z:
        for m in z.infolist():
            name = Path(m.filename).name
            if m.is_dir() or not name.lower().endswith((".tif", ".tfw", ".aux.xml")):
                continue
            target = d / name
            if not target.exists() or target.stat().st_size != m.file_size:
                with z.open(m) as s, open(target, "wb") as o:
                    while b := s.read(1 << 24):
                        o.write(b)
            if name.lower().endswith(".tif"):
                tif = target
    return d, tif


def chen(g):
    jobs = [(y, f"{y}_Version2.zip", "v2") for y in CHEN_YEARS]
    jobs += [(2015, "2015_Version1.zip", "v1"), (2015, "2015_HasMask_Version1.zip", "v1mask")]
    out_path = INTERIM / "lights_chen.csv"
    done = pd.read_csv(out_path) if out_path.exists() else pd.DataFrame(columns=["zip"])
    jobs = [j for j in jobs if j[1] not in set(done["zip"])]
    parts = [done] if len(done) else []
    log(f"  {len(jobs)} Chen rasters to process; temp dir {TMP}")
    with ThreadPoolExecutor(1) as ex:
        nxt = ex.submit(_extract, jobs[0][1]) if jobs else None
        for i, (year, zname, ver) in enumerate(jobs):
            d, tif = nxt.result()
            nxt = ex.submit(_extract, jobs[i + 1][1]) if i + 1 < len(jobs) else None
            with rasterio.open(tif) as src:
                ids_path = id_raster(src, g)
            df = _stats(tif, ids_path, "chen", len(g)).merge(g[["cid", "iso3"]], on="cid")
            parts.append(df.drop(columns="cid").assign(year=year, version=ver, zip=zname))
            pd.concat(parts).to_csv(out_path, index=False)     # checkpoint after each year
            for f in d.iterdir():
                f.unlink()
            d.rmdir()
            log(f"  chen {zname}")
    log(f"wrote lights_chen.csv")


if __name__ == "__main__":
    g = countries()
    log(f"{len(g)} Natural Earth units with an ISO code")
    for step in sys.argv[1:] or ["li", "chen"]:
        {"li": li, "chen": chen}[step](g)
