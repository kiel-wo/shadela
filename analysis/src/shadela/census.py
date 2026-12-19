"""Residents per pixel from US Census 2020 blocks, placed on building footprints.

A Census block in Los Angeles is usually one street block, so its 2020 count (P1 total
population, POP100) is already finer than WorldPop's 100 m model. Each block's residents are
spread evenly over the building-footprint pixels inside it (dasymetric mapping); a block with
residents but no footprint pixel spreads them over its whole area. Totals are kept: a block cut
by the edge of the model area keeps only the share of its residents that falls inside.

Source: U.S. Census Bureau, 2020 Census Redistricting Data (P.L. 94-171), POP100, via the
TIGERweb Census2020 map service (public domain, no key).
"""

from __future__ import annotations

import json
import time
import urllib.parse
import urllib.request

import geopandas as gpd
import numpy as np
import pandas as pd
import shapely
import xarray as xr
from odc.geo.geobox import GeoBox
from rasterio.features import rasterize

TIGERWEB_BLOCKS = ("https://tigerweb.geo.census.gov/arcgis/rest/services/"
                   "Census2020/Tracts_Blocks/MapServer/2")
PAGE = 5000
WAITS_S = (0, 10, 30, 90)
ATTRIBUTION = "U.S. Census Bureau, 2020 Census P.L. 94-171 (POP100), Census blocks"


def _get_json(url: str) -> dict:
    last: Exception | None = None
    for wait in WAITS_S:
        if wait:
            print(f"TIGERweb busy; retrying in {wait} s")
            time.sleep(wait)
        try:
            with urllib.request.urlopen(url, timeout=180) as r:
                data = json.load(r)
            if "error" in data:
                raise RuntimeError(data["error"])
            return data
        except (OSError, RuntimeError, json.JSONDecodeError) as err:
            last = err
    raise RuntimeError(f"Census TIGERweb service failed: {last}")


def fetch_blocks(bbox_wgs84: list[float], url: str = TIGERWEB_BLOCKS) -> gpd.GeoDataFrame:
    """2020 Census blocks intersecting the bbox: GEOID, POP100, HU100 and geometry (WGS 84)."""
    min_lon, min_lat, max_lon, max_lat = bbox_wgs84
    frames, offset = [], 0
    while True:
        params = {
            "where": "1=1",
            "geometry": f"{min_lon},{min_lat},{max_lon},{max_lat}",
            "geometryType": "esriGeometryEnvelope",
            "inSR": 4326,
            "spatialRel": "esriSpatialRelIntersects",
            "outFields": "GEOID,POP100,HU100",
            "outSR": 4326,
            "orderByFields": "OBJECTID",
            "resultOffset": offset,
            "resultRecordCount": PAGE,
            "f": "geojson",
        }
        page = _get_json(f"{url}/query?{urllib.parse.urlencode(params)}")
        feats = page.get("features", [])
        if feats:
            frames.append(gpd.GeoDataFrame.from_features(feats, crs="EPSG:4326"))
        offset += len(feats)
        if len(feats) < PAGE and not page.get("properties", {}).get("exceededTransferLimit"):
            break
    gdf = gpd.GeoDataFrame(pd.concat(frames, ignore_index=True), crs="EPSG:4326")
    gdf["POP100"] = pd.to_numeric(gdf.POP100, errors="coerce").fillna(0)
    return gdf.drop_duplicates(subset="GEOID").reset_index(drop=True)


def population_on_grid(
    census_blocks: gpd.GeoDataFrame, roof: np.ndarray, fine: GeoBox, factor: int
) -> xr.DataArray:
    """Residents per coarse pixel (fine pixels summed `factor` x `factor`).

    `roof` is the 0/1 footprint mask on the `fine` grid (buildings.footprint_mask).
    """
    blocks = census_blocks.to_crs(fine.crs.to_wkt())
    blocks = blocks[blocks.POP100 > 0].reset_index(drop=True)
    ids = rasterize(
        ((geom, i + 1) for i, geom in enumerate(blocks.geometry)),
        out_shape=fine.shape, transform=fine.affine, fill=0, dtype="int32",
    )
    n = len(blocks) + 1
    roof = np.asarray(roof).astype(bool)
    n_all = np.bincount(ids.ravel(), minlength=n).astype(float)
    n_roof = np.bincount(ids[roof], minlength=n).astype(float)

    # Residents inside the grid: each block's count times the share of its area inside (edge
    # blocks), from the geometry, so totals do not depend on how pixel centres fall.
    grid_box = shapely.box(*fine.boundingbox)
    inside = (shapely.area(shapely.intersection(blocks.geometry.to_numpy(), grid_box))
              / blocks.geometry.area.to_numpy())
    pop = np.zeros(n)
    pop[1:] = blocks.POP100.to_numpy() * inside

    on_roofs = n_roof > 0
    per_pixel = np.where(on_roofs, pop / np.maximum(n_roof, 1), pop / np.maximum(n_all, 1))
    per_pixel[0] = 0.0
    use = np.where(on_roofs[ids], roof, True)
    people = np.where(use, per_pixel[ids], 0.0)

    # Blocks too small to hold a pixel centre: residents go to the pixel of their interior point.
    tiny = np.flatnonzero((n_all[1:] == 0) & (pop[1:] > 0))
    if len(tiny):
        pts = blocks.geometry.iloc[tiny].representative_point()
        inv = ~fine.affine
        for k, pt in zip(tiny, pts, strict=True):
            col, row = (int(np.floor(v)) for v in inv * (pt.x, pt.y))
            if 0 <= row < fine.shape[0] and 0 <= col < fine.shape[1]:
                people[row, col] += pop[k + 1]

    h, w = people.shape
    coarse = people.reshape(h // factor, factor, w // factor, factor).sum(axis=(1, 3))
    y = fine.coordinates["y"].values.reshape(-1, factor).mean(axis=1)
    x = fine.coordinates["x"].values.reshape(-1, factor).mean(axis=1)
    return xr.DataArray(coarse.astype("float32"), dims=("y", "x"), coords={"y": y, "x": x},
                        name="population")
