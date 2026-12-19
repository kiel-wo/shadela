"""Building footprints with measured heights from LA County's LARIAC building outlines.

The Los Angeles Region Imagery Acquisition Consortium (LARIAC) maps every building in the county
from aerial imagery and LiDAR. Each outline carries HEIGHT (roof height above ground, feet) and
ELEV (roof elevation, feet). The 2020 layer (LARIAC6) is served by LA County's ArcGIS Online
FeatureServer with no login. OpenStreetMap's LA buildings were imported from an older LARIAC
release (2014), so this layer is the same source, six years newer, with a height on every building.

Source: Countywide Building Outlines (2020), LA County Enterprise GIS, public open data.
"""

from __future__ import annotations

import json
import time
import urllib.parse
import urllib.request

import geopandas as gpd
import numpy as np
import pandas as pd

from shadela.config import Config

FEET_TO_M = 0.3048
PAGE = 2000          # The service's maxRecordCount.
WAITS_S = (0, 10, 30, 90)


def _get_json(url: str) -> dict:
    last: Exception | None = None
    for wait in WAITS_S:
        if wait:
            print(f"LARIAC service busy; retrying in {wait} s")
            time.sleep(wait)
        try:
            with urllib.request.urlopen(url, timeout=120) as r:
                data = json.load(r)
            if "error" in data:
                raise RuntimeError(data["error"])
            return data
        except (OSError, RuntimeError, json.JSONDecodeError) as err:
            last = err
    raise RuntimeError(f"LARIAC building service failed: {last}")


def fetch_outlines(url: str, bbox_wgs84: list[float]) -> gpd.GeoDataFrame:
    """All outlines intersecting the bbox, in WGS 84, with HEIGHT and SOURCE/DATE_ attributes."""
    min_lon, min_lat, max_lon, max_lat = bbox_wgs84
    frames = []
    offset = 0
    while True:
        params = {
            "where": "1=1",
            "geometry": f"{min_lon},{min_lat},{max_lon},{max_lat}",
            "geometryType": "esriGeometryEnvelope",
            "inSR": 4326,
            "spatialRel": "esriSpatialRelIntersects",
            "outFields": "BLD_ID,CODE,HEIGHT,SOURCE,DATE_",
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
        print(f"LARIAC: {offset} outlines", end="\r")
        if len(feats) < PAGE and not page.get("properties", {}).get("exceededTransferLimit"):
            break
    print()
    if not frames:
        return gpd.GeoDataFrame(columns=["geometry", "BLD_ID", "CODE", "HEIGHT"], crs="EPSG:4326")
    return gpd.GeoDataFrame(pd.concat(frames, ignore_index=True), crs="EPSG:4326")


def to_buildings(raw: gpd.GeoDataFrame, cfg: Config) -> gpd.GeoDataFrame:
    """Outlines as pipeline buildings: project CRS, height_m (metres), height_source "lariac".

    Outlines without a positive HEIGHT get height_source "default" (the pipeline's height chain,
    GHSL then the config default, fills them). The same sliver rule as OSM (> 10 m2).
    """
    gdf = raw[raw.geometry.geom_type.isin(["Polygon", "MultiPolygon"])]
    if "BLD_ID" in gdf:  # Pages never overlap, but keep one outline per building id anyway.
        gdf = gdf[~gdf.BLD_ID.duplicated() | gdf.BLD_ID.isna()]
    gdf = gdf.explode(index_parts=False).to_crs(cfg.crs)
    height = pd.to_numeric(gdf.get("HEIGHT"), errors="coerce") * FEET_TO_M
    measured = height > 0
    gdf = gdf.assign(
        height_m=height.where(measured),
        height_source=np.where(measured, "lariac", "default"),
        footprint_source="lariac",
    )
    gdf = gdf[gdf.geometry.area > 10]
    return gdf[["geometry", "height_m", "height_source", "footprint_source"]].reset_index(drop=True)
