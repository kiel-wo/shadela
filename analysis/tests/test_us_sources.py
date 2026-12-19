"""US data sources: LA County LARIAC buildings and Census 2020 blocks (offline, synthetic)."""
import geopandas as gpd
import numpy as np
import pandas as pd
import pytest
from odc.geo.geobox import GeoBox
from shapely.geometry import box

from shadela import census, lariac, quality
from shadela.config import Config

CRS = "EPSG:32611"


def _cfg() -> Config:
    return Config({"crs": CRS})


def test_lariac_heights_are_converted_from_feet_and_marked_measured():
    raw = gpd.GeoDataFrame(
        {"BLD_ID": [1, 2, 3], "HEIGHT": [15.0, 0.0, 30.0]},
        geometry=[box(0, 0, 20, 20), box(30, 0, 50, 20), box(60, 0, 61, 1)],  # last: sliver
        crs=CRS,
    )
    out = lariac.to_buildings(raw, _cfg())
    assert len(out) == 2  # the 1 m2 sliver is dropped, like OSM slivers
    assert out.height_m.iloc[0] == pytest.approx(15 * 0.3048)
    assert out.height_source.tolist() == ["lariac", "default"]  # 0 ft = no height measured
    assert np.isnan(out.height_m.iloc[1])
    assert (out.footprint_source == "lariac").all()


def test_lariac_outlines_count_as_surveyed_with_measured_heights():
    buildings = gpd.GeoDataFrame(
        {"height_source": ["lariac"], "footprint_source": ["lariac"]},
        geometry=[box(10, 10, 80, 80)], crs=CRS)
    blocks = pd.DataFrame({"x": [45.0], "y": [45.0]})
    shares = quality.height_shares(blocks, buildings, 90.0)
    assert shares.height_measured_share.iloc[0] == 1.0
    assert shares.footprint_filled_share.iloc[0] == 0.0  # not a machine-learned detection
    assert quality.POPULATION_SCORE["census_blocks"] == quality.HIGH


def _grid() -> GeoBox:
    return GeoBox.from_bbox((0, 0, 90, 90), crs=CRS, resolution=10)  # 9 x 9 pixels of 10 m


def test_census_residents_go_on_footprints_and_totals_are_kept():
    blocks = gpd.GeoDataFrame({"GEOID": ["a", "b"], "POP100": [90.0, 30.0]},
                              geometry=[box(0, 0, 45, 90), box(45, 0, 90, 90)], crs=CRS)
    fine = _grid()
    roof = np.zeros(fine.shape, dtype="uint8")
    roof[0:3, 0:3] = 1  # nine roof pixels in block a (top left); block b has no footprint
    people = census.population_on_grid(blocks, roof, fine, factor=3)
    assert people.shape == (3, 3)
    assert float(people.sum()) == pytest.approx(120.0, rel=1e-5)
    assert float(people.values[0, 0]) == pytest.approx(90.0, rel=1e-5)  # all of a on its roofs
    # b (no footprints) is spread over its own area, the right half of the grid.
    assert float(people.values[:, 2].sum()) > 0 and float(people.values[1:, 0].sum()) == 0


def test_census_block_cut_by_the_grid_keeps_only_its_inside_share():
    blocks = gpd.GeoDataFrame({"GEOID": ["edge"], "POP100": [100.0]},
                              geometry=[box(0, 0, 180, 90)], crs=CRS)  # half outside the grid
    people = census.population_on_grid(blocks, np.zeros((9, 9), dtype="uint8"), _grid(), 3)
    assert float(people.sum()) == pytest.approx(50.0, rel=1e-5)


def test_census_block_smaller_than_a_pixel_is_not_lost():
    blocks = gpd.GeoDataFrame({"GEOID": ["tiny"], "POP100": [7.0]},
                              geometry=[box(41, 41, 44, 44)], crs=CRS)  # holds no pixel centre
    people = census.population_on_grid(blocks, np.zeros((9, 9), dtype="uint8"), _grid(), 3)
    assert float(people.sum()) == pytest.approx(7.0, rel=1e-5)
    assert float(people.values[1, 1]) == pytest.approx(7.0, rel=1e-5)  # centre 30 m pixel


def test_complete_survey_footprints_pass_the_ghsl_check():
    buildings = gpd.GeoDataFrame(
        {"height_source": ["lariac"], "footprint_source": ["lariac"]},
        geometry=[box(10, 10, 40, 40)], crs=CRS)  # 11 % roof where GHSL sees 40 % built
    blocks = pd.DataFrame({"x": [45.0], "y": [45.0], "roof_frac": [0.11], "ghsl_built_frac": [0.4]})
    gappy = quality.block_quality(blocks, buildings, 90.0, "census_blocks")
    surveyed = quality.block_quality(blocks, buildings, 90.0, "census_blocks",
                                     footprints_complete=True)
    assert gappy.confidence.iloc[0] == quality.LOW
    assert surveyed.confidence.iloc[0] == quality.HIGH
    assert surveyed.footprint_completeness.iloc[0] == pytest.approx(0.275)  # still reported
