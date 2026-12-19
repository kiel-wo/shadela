"""analyze_city.py: the place's district box, UTM zone and config (no pipeline run)."""
import math

import yaml

import analyze_city as ac
from make_city_configs import city_config


def test_district_box_is_2_2_km():
    lon0, lat0, lon1, lat1 = ac.bbox(21.4858, 39.1925, ac.DISPLAY_HALF_KM)
    ns = (lat1 - lat0) * 111.32
    ew = (lon1 - lon0) * 111.32 * math.cos(math.radians(21.4858))
    assert abs(ns - 2.2) < 0.01 and abs(ew - 2.2) < 0.01


def test_utm_zone_matches_known_places():
    assert ac.utm_epsg(34.275, -118.413) == 32611  # Pacoima, Los Angeles (aoi.yaml)
    assert ac.utm_epsg(33.45, -112.07) == 32612    # Phoenix
    assert ac.utm_epsg(19.43, -99.13) == 32614     # Mexico City
    assert ac.utm_epsg(-33.9, 18.4) == 32734       # Cape Town: southern hemisphere


def test_config_outside_the_us_uses_osm_and_worldpop():
    cfg = yaml.safe_load(city_config("Mexico City", "Mexico City", 32614, "MEX",
                                     [-99.14, 19.42, -99.12, 19.44], [-99.19, 19.37, -99.07, 19.49],
                                     None, made_by="analyze_city.py"))
    assert cfg["crs"] == "EPSG:32614"
    assert cfg["display_aoi"]["bbox_wgs84"] == [-99.14, 19.42, -99.12, 19.44]
    assert cfg["display_aoi"]["city"] == "Mexico City"
    assert cfg["enmap"] is False and cfg["open_buildings"] is False
    assert "/MEX/" in cfg["worldpop"]["url"] and "mex_pop_2024" in cfg["worldpop"]["url"]
    assert cfg["block_size"] == 90 and cfg["max_cloud_cover"] == 10
    assert cfg["population_source"] == "worldpop" and "buildings_source" not in cfg
    assert "air_check" not in cfg  # The station is Pacoima's.


def test_config_in_la_county_keeps_lariac_and_census():
    cfg = yaml.safe_load(city_config("Los Angeles", "Boyle Heights", 32611, "USA",
                                     [-118.22, 34.03, -118.20, 34.05],
                                     [-118.28, 33.98, -118.14, 34.10]))
    assert cfg["buildings_source"] == "lariac" and cfg["lariac"]["url"].endswith("FeatureServer/0")
    assert cfg["population_source"] == "census_blocks"


def test_config_elsewhere_in_the_us_uses_osm_and_census():
    cfg = yaml.safe_load(city_config("Phoenix", "Maryvale", 32612, "USA",
                                     [-112.20, 33.49, -112.18, 33.51],
                                     [-112.26, 33.44, -112.12, 33.56]))
    assert "buildings_source" not in cfg and cfg["osm_refresh"] is True
    assert cfg["population_source"] == "census_blocks"
