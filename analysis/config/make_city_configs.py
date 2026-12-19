"""Config for another place, written from aoi.yaml (Los Angeles / Pacoima).

Used by analyze_city.py for a place searched in the app. Only geography, CRS and the data
switches change; every threshold and literature value stays the same as for Pacoima, so
differences in the results come from the place, not the settings.

Data switches:
  buildings   LA County LARIAC outlines (measured heights) when the whole model area is inside
              LA County's extent; otherwise live OpenStreetMap, with GHSL heights.
  residents   US Census 2020 blocks for places in the United States (iso3 USA); otherwise the
              country's WorldPop 2024 file.
  no EnMAP, no Google Open Buildings 2.5D (no growth view), no weather-station check.

Importing this module writes nothing.
"""
from __future__ import annotations

from pathlib import Path

import yaml

HERE = Path(__file__).parent

# Extent of LA County (WGS 84), generous: LARIAC's service simply returns no outline outside it.
LA_COUNTY_BBOX = [-118.95, 33.70, -117.64, 34.83]

WORLDPOP_URL = ("https://data.worldpop.org/GIS/Population/Global_2015_2030/R2025A/2024/{iso}/v1/"
                "100m/constrained/{iso_lower}_pop_2024_CN_100m_R2025A_v1.tif")


def _inside(box: list[float], outer: list[float]) -> bool:
    return box[0] >= outer[0] and box[1] >= outer[1] and box[2] <= outer[2] and box[3] <= outer[3]


def city_config(city: str, district: str, epsg: int, iso: str, display: list, model: list,
                tiles: str | None = None, made_by: str = "make_city_configs.py") -> str:
    """aoi.yaml with this place's geography, CRS and data switches, as YAML text."""
    cfg = yaml.safe_load((HERE / "aoi.yaml").read_text(encoding="utf-8"))
    zone, hemisphere = epsg % 100, "N" if epsg < 32700 else "S"
    cfg["crs"] = f"EPSG:{epsg}"
    cfg["display_aoi"] = {"name": district, "city": city, "bbox_wgs84": list(display)}
    cfg["model_aoi"] = {"bbox_wgs84": list(model)}
    cfg.pop("air_check", None)  # The station is Pacoima's.

    if not _inside(model, LA_COUNTY_BBOX):
        cfg.pop("buildings_source", None)
        cfg.pop("lariac", None)
        cfg["osm_refresh"] = True
    iso = iso.upper()
    if iso == "USA":
        cfg["population_source"] = "census_blocks"
    else:
        cfg["population_source"] = "worldpop"
        cfg["worldpop"] = {"url": WORLDPOP_URL.format(iso=iso, iso_lower=iso.lower())}

    cfg["enmap"] = False
    if tiles:
        cfg["open_buildings"] = True
        cfg["open_buildings_tiles"] = tiles
    else:
        cfg["open_buildings"] = False

    header = (f"# {city} ({district}): written by {made_by} from aoi.yaml (Pacoima).\n"
              f"# WGS 84 / UTM zone {zone}{hemisphere}. Only geography, CRS and data switches\n"
              f"# differ; aoi.yaml says what each setting means and where its value comes from.\n")
    return header + yaml.safe_dump(cfg, sort_keys=False, allow_unicode=True)
