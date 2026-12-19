"""Run the analysis on the example input only: no downloads, no account, a few seconds.

Usage (from /analysis):  uv run python run_example.py
Reads   data/sample_input/blocks_model_area.csv   (written by make_sample.py)
Writes  results/                                  (model fit, cooling effects, heat risk,
                                                   urban growth where the city has it,
                                                   three maps, summary.md)

The steps are the same functions run_pipeline.py and the notebooks use, starting from the
block table instead of the satellite rasters, so the numbers match the report and the app.
"""

from __future__ import annotations

import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap, TwoSlopeNorm

from shadela import growth
from shadela.config import REPO_ROOT, load_config
from shadela.interventions import (
    exposure_reduction_summary,
    full_adoption_deltas,
    heat_reference_c,
    plan_label,
    targeted_plan,
    targeted_plan_delta,
)
from shadela.model import fit, training_rows
from shadela.population import heat_exposure

SAMPLE = REPO_ROOT / "data" / "sample_input" / "blocks_model_area.csv"
RESULTS = REPO_ROOT / "results"

# Same diverging colours as the report and the app's "Report" scheme: blue cooler, grey typical,
# orange hotter than the typical urban block.
HEAT = LinearSegmentedColormap.from_list(
    "heat", ["#174A8B", "#2A78D6", "#F0EFEC", "#EB6834", "#9C3A14"])
RISK = LinearSegmentedColormap.from_list("risk", ["#F0EFEC", "#F4B183", "#EB6834", "#5B1A5E"])


def run() -> dict:
    """All results as one dict (also written to results/); the unit test checks it."""
    cfg = load_config()
    blocks = pd.read_csv(SAMPLE)
    RESULTS.mkdir(exist_ok=True)

    # 1. Heat model on the urban blocks of the model area, tested on hidden 1 km tiles.
    train = training_rows(blocks, cfg["min_building_coverage"])
    result = fit(train, cfg["cv_tile_size"], cfg["cv_folds"])
    (RESULTS / "model_fit.json").write_text(json.dumps(result.to_dict(), indent=2))

    # 2. Cooling per block at full adoption of each measure (within its cap).
    effects = full_adoption_deltas(cfg, result, train).describe().T
    effects.round(3).to_csv(RESULTS / "cooling_effects_per_block_degC.csv")

    # 3. Heat risk in the display district, today and after each measure / a plan.
    reference = heat_reference_c(cfg, train)
    display = blocks[blocks.in_display == 1].copy()
    measured = display.dropna(subset=["lst_c"])
    exposure = exposure_reduction_summary(cfg, result, measured, reference)
    plan = targeted_plan(cfg, result, display, reference)
    risk = {k: float(v) for k, v in exposure.items()} | {"targeted_plan": plan}
    (RESULTS / "heat_risk_district.json").write_text(json.dumps(risk, indent=2))

    # 4. Urban growth and the heat of newly built blocks (model area), where the city has it.
    grown = growth_results(cfg, blocks)
    maps(cfg, result, display, reference)
    out = {"model": result.to_dict(), "reference_c": reference, "heat_risk": risk, "growth": grown}
    write_summary(cfg, out, effects)
    return out


def growth_results(cfg: object, blocks: pd.DataFrame) -> dict | None:
    """Urban growth between the config's first and last year; None without growth columns."""
    g = cfg["growth"]
    first, last = g["first_year"], g["last_year"]
    if f"built_{first}" not in blocks or f"built_{last}" not in blocks:
        return None
    blocks = blocks.copy()
    blocks["transition"] = growth.transitions(blocks, first, last, g["built_block_min"])
    area = growth.built_area_km2(blocks, cfg.block_size)
    by_class = growth.heat_by_transition(blocks)
    by_class.round(2).to_csv(RESULTS / "urban_growth_heat_by_class.csv")
    new = blocks[blocks.transition == growth.NEWLY_BUILT]
    return {
        "built_area_km2_first": float(area[first]),
        "built_area_km2_last": float(area[last]),
        "growth_pct": float(100 * (area[last] / area[first] - 1)),
        "newly_built_blocks": int(len(new)),
        "residents_in_newly_built_blocks": float(new.population.clip(lower=0).sum()),
        "mean_lst_c": by_class.mean_lst_c.round(2).to_dict(),
    }


def grid(display: pd.DataFrame, values: pd.Series) -> np.ndarray:
    """Block values on the display grid, north up."""
    rows = display.row - display.row.min()
    cols = display.col - display.col.min()
    out = np.full((rows.max() + 1, cols.max() + 1), np.nan)
    out[rows, cols] = values
    return out[::-1] if display.y.iloc[0] < display.y.iloc[-1] else out


def sources_line(cfg: object) -> str:
    """Data credits for the maps, from the config's data switches."""
    parts = ["Landsat (USGS)", "Sentinel-2 (Copernicus)"]
    parts.append("US Census 2020" if cfg.raw.get("population_source") == "census_blocks"
                 else "WorldPop 2024")
    parts.append("LA County LARIAC" if cfg.raw.get("buildings_source") == "lariac" else "OSM")
    if cfg.raw.get("open_buildings", True):
        parts.append("Google Open Buildings")
    return " · ".join(parts)


def maps(cfg: object, result: object, display: pd.DataFrame, reference: float) -> None:
    d = display.copy()
    base = heat_exposure(d.lst_c, d.population.clip(lower=0), reference)
    delta = targeted_plan_delta(cfg, result, display, reference).reindex(d.index, fill_value=0.0)
    after = heat_exposure(d.lst_c + delta, d.population.clip(lower=0), reference)

    top = float(np.nanpercentile(base[base > 0], 95))
    panels = [
        ("district_surface_temperature.png", grid(d, d.lst_c), HEAT,
         TwoSlopeNorm(reference, d.lst_c.min(), d.lst_c.max()),
         f"Summer surface temperature (°C), grey = typical block {reference:.1f} °C"),
        ("district_heat_exposure.png", grid(d, base.where(d.lst_c.notna())), RISK,
         plt.Normalize(0, top), f"Heat exposure today: {base.sum():,.0f} person·°C"),
        ("district_after_targeted_plan.png", grid(d, after.where(d.lst_c.notna())), RISK,
         plt.Normalize(0, top), f"After {plan_label(cfg)} on the riskiest third: "
                                f"{after.sum():,.0f} person·°C"),
    ]
    name = cfg["display_aoi"]["name"]
    for file, values, cmap, norm, title in panels:
        fig, ax = plt.subplots(figsize=(6.4, 5.2), dpi=120)
        im = ax.imshow(values, cmap=cmap, norm=norm)
        ax.set_title(title, fontsize=9)
        ax.set_axis_off()
        fig.colorbar(im, ax=ax, shrink=0.8)
        fig.text(0.01, 0.01, f"{name}, 90 m blocks · {sources_line(cfg)}", fontsize=6,
                 color="#555")
        fig.savefig(RESULTS / file, bbox_inches="tight")
        plt.close(fig)


def write_summary(cfg: object, out: dict, effects: pd.DataFrame) -> None:
    m, r, g = out["model"], out["heat_risk"], out["growth"]
    t = r["targeted_plan"]
    district = cfg["display_aoi"]["name"]
    city = cfg["display_aoi"].get("city", "")
    lines = [
        "# Example results",
        "",
        "Written by `analysis/run_example.py` from `data/sample_input/blocks_model_area.csv` "
        "(offline). Surface temperature, not air temperature.",
        "",
        f"## Heat model (urban blocks of the model area around {district})",
        f"- Spatial cross-validated R² **{m['r2_spatial_cv']:.2f}**, mean error "
        f"±{m['mae_spatial_cv']:.1f} °C, {m['n_blocks']:,} blocks, {m['cv_folds']} folds of "
        f"{m['cv_tile_size_m'] // 1000} km tiles. Coefficients: `model_fit.json`.",
        "",
        "## Cooling per block at full adoption (mean °C, model area)",
        *[f"- {k.replace('_', ' ')}: {v:+.2f} °C" for k, v in effects["mean"].items()],
        "",
        f"## Heat risk, {district}{', ' + city if city else ''} (display district)",
        f"- {r['residents']:,.0f} residents, typical block {out['reference_c']:.1f} °C, "
        f"heat exposure **{r['exposure_person_degC']:,.0f} person·°C** today.",
        "- One measure in every block: " + ", ".join(
            f"{k.removesuffix('_pct').replace('_', ' ')} {v:+.0f}%"
            for k, v in r.items() if k.endswith("_pct")) + ".",
        f"- Targeted plan ({plan_label(cfg)} on the riskiest third, {t['blocks']} blocks): "
        f"{t['exposure_before']:,.0f} → {t['exposure_after']:,.0f} person·°C "
        f"(**{t['exposure_change_pct']:+.0f}%**), {t['residents_cooled']:,.0f} residents cooled.",
        "",
    ]
    if g:
        gy = cfg["growth"]
        lines += [
            f"## Urban growth {gy['first_year']}–{gy['last_year']} (model area)",
            f"- Building footprint {g['built_area_km2_first']:.1f} → "
            f"{g['built_area_km2_last']:.1f} km² ({g['growth_pct']:+.1f}%); "
            f"{g['newly_built_blocks']:,} newly built blocks, "
            f"~{g['residents_in_newly_built_blocks']:,.0f} residents.",
            "- Mean summer surface temperature: " + ", ".join(
                f"{k} {v:.1f} °C" for k, v in g["mean_lst_c"].items()) + ".",
            "",
        ]
    lines += [
        "## Files",
        "| File | What |",
        "| --- | --- |",
        "| `model_fit.json` | Heat model coefficients and validation |",
        "| `cooling_effects_per_block_degC.csv` | Per-block cooling of each measure, statistics |",
        "| `heat_risk_district.json` | Exposure today, per measure and for the targeted plan |",
        *(["| `urban_growth_heat_by_class.csv` | Blocks and surface temperature by growth class |"]
          if g else []),
        "| `district_*.png` | Maps: surface temperature, heat exposure, after the plan |",
    ]
    (RESULTS / "summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    print((lambda o: json.dumps(o, indent=2, default=float))(run()))
