"""The example data in data/sample_input/ reproduces the published numbers, offline."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # run_example.py lives in analysis/
import run_example  # noqa: E402

pytestmark = pytest.mark.skipif(not run_example.SAMPLE.exists(), reason="no example data")


@pytest.fixture(scope="module")
def out():
    return run_example.run()


def test_heat_model_matches_readme(out):
    assert out["model"]["n_blocks"] == 13098
    assert out["model"]["r2_spatial_cv"] == pytest.approx(0.40, abs=0.005)
    assert out["model"]["mae_spatial_cv"] == pytest.approx(0.88, abs=0.01)


def test_heat_risk_in_pacoima_matches_readme(out):
    r = out["heat_risk"]
    assert r["residents"] == pytest.approx(30713, abs=1)
    assert r["exposure_person_degC"] == pytest.approx(20027, abs=1)
    assert round(r["cool_roofs_pct"]) == -82
    assert round(r["street_trees_pct"]) == -50
    assert round(r["cool_pavements_pct"]) == -67
    t = r["targeted_plan"]
    assert t["measures"] == ["cool_roofs", "street_trees", "cool_pavements"]
    assert t["exposure_after"] == pytest.approx(3875, abs=1)
    assert round(t["exposure_change_pct"]) == -81


def test_no_growth_without_open_buildings(out):
    assert out["growth"] is None  # Google Open Buildings 2.5D does not cover the US


def test_results_written(out):
    for name in ("model_fit.json", "heat_risk_district.json", "summary.md",
                 "district_heat_exposure.png"):
        assert (run_example.RESULTS / name).exists(), name
