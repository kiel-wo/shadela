# ShadeLA

**Block-level urban heat decision support for Los Angeles, starting with Pacoima.**

ShadeLA maps summer heat risk block by block from free satellite and public data (how hot each 90 m block's surfaces get, what they are made of, and how many people live there) and estimates what cool roofs, street trees, cool pavements and pocket parks would change, block by block, before money is spent.

It uses the best public US data where it exists: LA County's surveyed building outlines with measured heights, and 2020 Census blocks for residents. The same pipeline runs anywhere, with OpenStreetMap buildings and WorldPop residents where those are not available.

**Status:** the analysis pipeline, example, tests and the 3D desktop app all run for Pacoima. The app's 152 built-in checks pass, including that its plan numbers match the analysis (see [The app](#the-app)).

[![ShadeLA app: the targeted plan (cool roofs, street trees, cool pavements on the riskiest third of blocks) painted on Pacoima, −81 % heat exposure, 14,254 residents in cooled blocks](docs/app/plan_targeted.jpg)](#the-app)

## 1. Use case

- **User:** City of Los Angeles and LA County heat and climate staff (for example the City's Climate Emergency Mobilization Office and StreetsLA), council district offices, and community organisations that plan cooling projects.
- **Decision:** where to cool first, and with which measure in each block, so that surface temperatures fall where people live.
- **What ShadeLA adds:** a ranked, block-level picture of where heat, the surfaces causing it and the residents exposed to it overlap, and the predicted effect of a plan before it is built.
- **In Pacoima:** cool roofs, street trees and cool pavements on only the riskiest third of blocks remove **81%** of the district's heat exposure (20,027 → 3,875 person·°C) in the model. Asphalt is Pacoima's large hot surface (34% of the district), so the street measures carry much of the plan. Cool roofs alone everywhere would remove 82%, but that assumes white roofs (see [limitations](#where-it-breaks)).

## 2. The problem

> We want to **map** summer heat risk (land surface temperature, the surface materials driving it, and the residents exposed to it) in **Los Angeles**, starting with **Pacoima** in the north-east San Fernando Valley (July–September 2023–2025), so that **city and community planners** can **decide which blocks to prioritise for cool roofs, street trees, cool pavements and pocket parks**.

- **What is wrong now:** the San Fernando Valley is among the hottest parts of Los Angeles. Pacoima's blocks average **48.8 °C** at the surface on clear summer mornings (median of 2023–2025), about 0.4 °C above the typical built-up block of the east Valley (48.3 °C), and about 18 °C above the air at Van Nuys Airport at the same time.
- **Scale:** the 13 × 13 km model area has 21,316 blocks (13,098 urban) and 510,304 residents (2020 Census). The Pacoima district (2.3 × 2.3 km, 676 blocks) has 30,713 residents and 6,514 buildings.
- **Why Pacoima:** a dense, low-canopy neighbourhood, and the site of the best-documented cool-pavement field study in the US (about 700,000 ft² coated from July 2022; Taha 2024), so the model's pavement effect can be checked against measurements made in the same streets.

## 3. Data used

| Product | Provider and access | Dates | Used for | Licence / attribution |
| --- | --- | --- | --- | --- |
| Landsat 8/9 Collection 2 Level-2, band ST_B10 | USGS, via Microsoft Planetary Computer | Jul–Sep 2023–2025, 24 scenes, cloud cover < 10% | Summer surface temperature | Public domain (USGS) |
| Sentinel-2 MSI L2A, bands B02 B03 B04 B08 B11 B12 + SCL | ESA Copernicus, via Microsoft Planetary Computer | Jul–Sep 2023–2025, 75 granules from 46 days, cloud cover < 10% | Surface materials, vegetation | Contains modified Copernicus Sentinel data [2023–2025] |
| LARIAC building outlines (Countywide Building Outlines 2020, LARIAC6) | LA County Enterprise GIS, public ArcGIS FeatureServer, no login | 2020 survey | Footprints (roofs vs ground), measured roof heights | LA County open data; Los Angeles Region Imagery Acquisition Consortium |
| 2020 Census blocks, P.L. 94-171 total population (POP100) | U.S. Census Bureau, TIGERweb Census2020 map service | 1 Apr 2020 | Residents per block, placed on building footprints | Public domain (U.S. Government) |
| GHSL R2023A GHS-BUILT-H 2018, GHS-BUILT-S 2020 | European Commission JRC | 2018–2020 | Heights for the ~1% of outlines without one; reported footprint ratio | CC BY 4.0 |
| NOAA Integrated Surface Database, station 722886-23130 Van Nuys Airport (KVNY) | NOAA NCEI, NOAA Open Data bucket | Jul–Sep 2023–2025, hourly | Air-temperature check only | Public (U.S. Government) |

No account or API key is needed. Every parameter is in [`analysis/config/aoi.yaml`](analysis/config/aoi.yaml) with its source; effects and LA-specific evidence for each measure are in [`docs/intervention_research.md`](docs/intervention_research.md), and published unit costs (mostly US) in [`docs/unit_costs_sources.md`](docs/unit_costs_sources.md).

## 4. Technical approach

In execution order (code in `analysis/src/shadela`, run by `analysis/run_pipeline.py` or notebooks 01–04):

1. **Areas and grid.** Model area: the east San Fernando Valley (118.49–118.35° W, 34.197–34.313° N; Pacoima, Arleta, Sun Valley, Sylmar, San Fernando, Mission Hills, Panorama City), where the model learns. Display district: Pacoima around Van Nuys Blvd and San Fernando Rd, the most populous 2.2 km window in Pacoima (just north of Whiteman Airport). All data on one grid in UTM 11N (EPSG:32611); **90 m blocks** = 3 × 3 Landsat pixels = 9 × 9 Sentinel-2 pixels.
2. **Surface temperature (Landsat).** Every July–September scene 2023–2025 with < 10% cloud (July–September rather than June–August: the Valley's heat runs into September, and June mornings often have the marine layer); clouds removed per pixel with QA_PIXEL; value × 0.00341802 + 149.0 − 273.15 = °C; **median per pixel**.
3. **Surface materials (Sentinel-2).** Same window, median composite at 10 m. Fixed rules: **NDVI > 0.30** → vegetation; brightness ≤ **0.14** → dark (asphalt, dark roofs); bright pixels with Bare Soil Index > **0.137** → bare ground; the rest → pale surfaces. The same threshold test on the Valley (LARIAC roofs vs open ground > 300 m from any building) picks 0.133 at 87% balanced accuracy, close enough that the default stands.
4. **Buildings** (`lariac.py`). All 143,502 LARIAC outlines in the model area (134,683 after dropping slivers and splitting multi-part outlines) split each block into roof and ground. Heights are the county's measured roof heights (feet → metres; 99% of buildings); the rest fall back to GHSL 100 m, then a default. OpenStreetMap's LA buildings were imported from an older LARIAC release, so this is the same source, newer, with a height on every building.
5. **Residents** (`census.py`). Each 2020 Census block's population is spread evenly over the building-footprint pixels inside it (dasymetric mapping); a block with residents but no footprint spreads them over its area, and blocks cut by the model-area edge keep only their inside share. Totals are preserved exactly (510,304 on the grid = 510,304 from the blocks).
6. **Block table and data confidence.** Per block: share of each surface, building cover, mean height, mean NDVI, median surface temperature, residents, and a high / medium / low confidence label from its weakest input (`quality.py`). LARIAC is a complete survey: in Pacoima, LARIAC and Overture (OpenStreetMap + Microsoft ML Buildings) agree to within 2.5% of roof area (123.6 vs 123.2 ha), while GHSL's 100 m built-up layer reads ~55% higher than either, so the GHSL footprint check is passed for LARIAC blocks (`footprints_complete`) and its ratio is still exported. 99.85% of Pacoima's blocks are high confidence.
7. **Heat model.** Linear regression: surface temperature ~ vegetation + dark roof + dark ground + bare ground + building cover + mean height, on the 13,098 urban blocks (≥ 10% building cover), tested with **spatial cross-validation** (5 folds of whole 1 km tiles). Linear on purpose: every measure's effect is one visible coefficient.
8. **Heat risk.** Heat exposure = residents × max(0, block temperature − **48.3 °C**), the median of the urban blocks (person·°C).
9. **Cooling measures** (°C per unit of block area converted):
   - **Cool roofs:** −8 °C per unit of albedo (Wang, Huang & Li 2020, *GRL* 47) × albedo 0.12 → 0.70 for dark roofs (**−4.64**) and 0.25 → 0.70 for pale roofs (**−3.60**). Published values, because the fitted dark-roof coefficient is implausible (shadow and trees over roofs read as dark roof).
   - **Cool pavements:** same physics, asphalt albedo 0.12 → 0.40 (**−2.24**). In Pacoima's own coated streets, Taha (2024) measured surfaces about 2.6 °C cooler on average in side-by-side comparisons, the same order.
   - **Street trees:** fitted, vegetation minus dark ground (**−5.99**), on up to 25% of dark ground. Cool pavements in the same plan coat the dark ground the trees leave.
   - **Pocket parks:** fitted, vegetation minus bare ground (**−1.64**), on up to 50% of bare ground.
10. **Targeted plan.** The config's plan measures (`targeted_plan.measures`: cool roofs + street trees + cool pavements for Pacoima) on the riskiest third of blocks, ranked by heat exposure, then temperature.
11. **Export.** Pacoima's 676 blocks, 6,514 buildings, the model coefficients, data sources and confidence labels go to `export/district.json`.

Code that LA does not use yet stays in the package: the EnMAP hyperspectral modules (no LA scene processed; NASA EMIT and AVIRIS cover LA), Google Open Buildings 2.5D heights and growth (no US coverage), and the Overture footprint fill (`fetch_footprints.py`; LARIAC needs none).

## 5. Installation

Requires **Python 3.12**. With [uv](https://docs.astral.sh/uv/) (recommended; installs Python 3.12 and the exact locked versions):

```bash
cd analysis
uv sync
```

With pip (versions pinned in `requirements.txt`):

```bash
python3.12 -m venv .venv
source .venv/bin/activate              # Windows: .venv\Scripts\activate
pip install -r requirements.txt
pip install --no-deps -e ./analysis
```

With conda or mamba: `conda env create -f environment.yml`, then `conda activate shadela`. No environment variables or API keys are needed.

## 6. How to run

**Start here: the quick example** (offline, about 10 seconds):

```bash
cd analysis
uv run jupyter lab notebooks/00_quick_example.ipynb   # or: uv run python run_example.py
```

It reads `data/sample_input/blocks_model_area.csv`, fits the heat model, computes the cooling effects and Pacoima's heat risk, and writes [`results/`](results/summary.md): `model_fit.json`, `heat_risk_district.json`, a CSV table, three maps and `summary.md`.

**The full pipeline from the archives** (notebooks 01–04 in order, or headless):

```bash
uv run python run_pipeline.py          # stream data, fit model, write export/district.json
uv run python make_sample.py           # rewrite data/sample_input/ from the pipeline's cache
uv run python air_check.py             # surface vs air temperature, results/air_temperature_check.*
uv run pytest                          # unit tests, including the example's numbers
```

The first run streams Landsat and Sentinel-2 composites, 143,502 LARIAC outlines and 3,155 Census blocks into `analysis/data/` (a git-ignored cache of about 150 MB), about 6 minutes on a home connection; later runs read the cache in seconds.

**Another place:** `analysis/analyze_city.py --key <key> --name <name> --lat <lat> --lon <lon> --iso3 <ISO3> --out <folder>` writes a config for a 2.2 km district around the point and runs the pipeline. Inside LA County it keeps LARIAC; elsewhere it uses live OpenStreetMap; anywhere in the US it uses Census blocks, otherwise WorldPop (`config/make_city_configs.py`).

**Where things are:**

| Path | What |
| --- | --- |
| `analysis/notebooks` | 00 quick example (offline) · 01 data · 02 classification and spot-check sheet · 03 model and heat risk · 04 export |
| `analysis/src/shadela` | Pipeline modules (`lariac.py` and `census.py` are the US sources); notebooks are thin drivers |
| `analysis/config/aoi.yaml` | Areas, dates, thresholds and every literature value, with sources |
| `data/sample_input` | Example input; `analysis/make_sample.py` recreates it |
| `results` | Example output, written by notebook 00 / `analysis/run_example.py`, plus the air-temperature check |
| `export/district.json` | Handoff from the analysis to the app |
| `docs` | LA intervention evidence, unit-cost sources, the material spot-check sheet (`m2_spot_check.xlsx`, not yet filled in) |
| `unity` | The 3D desktop app (Unity 6): globe, fly-in, Pacoima in 3D, planning tools |
| `docs/app` | App screenshots, taken by the app's own `-screenshots` and `-demoshot` modes |

## 7. Example output

| Result | Value |
| --- | --- |
| Heat model, spatial cross-validated R² | **0.40** (MAE 0.88 °C, 13,098 urban blocks) |
| Coefficients (°C for a whole block of this surface vs pale surfaces) | vegetation −3.33, dark ground +2.66, bare ground −1.69, building cover +5.05, dark roof −0.90 (not used), height −0.08 per m |
| Pacoima heat exposure today | 20,027 person·°C (30,713 residents, typical block 48.3 °C) |
| One measure in every block | cool roofs −82%, street trees −50%, cool pavements −67%, pocket parks −1% |
| Cool roofs + street trees + cool pavements on the riskiest third (225 blocks) | **−81%** (20,027 → 3,875 person·°C; 14,254 residents in treated blocks) |
| Surface vs air (23 clear summer mornings) | Pacoima surfaces 18.4 ± 1.9 °C above Van Nuys Airport air at the overpass; r = 0.90 |

![Pacoima heat exposure per 90 m block, today](results/district_heat_exposure.png)

## 8. Results and limitations

**How it was checked:**

- **Heat model:** spatial cross-validation (above), so the score reflects 1 km tiles the model never saw.
- **Buildings:** LARIAC vs Overture (OpenStreetMap + Microsoft ML Buildings) in Pacoima: 123.6 vs 123.2 ha of roof, 2.2–2.5% of area in one but not the other; Microsoft-only detections add 0.9 ha.
- **Residents:** Census totals are preserved exactly on the grid (unit tests cover edge blocks and blocks smaller than a pixel).
- **Surface vs air temperature:** on 23 clear summer mornings (Jul 2023–Aug 2025), Pacoima's median surface was **18.4 °C hotter than the air** at Van Nuys Airport (± 1.9 °C), and hotter-surface mornings were hotter-air mornings (**r = 0.90** with air at the overpass, 0.89 with the day's highest). Van Nuys is about 10 km south-west of the district; Whiteman Airport, inside Pacoima, stopped reporting to NOAA in 2005. [`results/air_temperature_check.csv`](results/air_temperature_check.csv).
- **Cool pavements:** the model's −2.24 °C per unit area coated is the same order as the ~2.6 °C mean surface reduction measured in Pacoima's coated streets (Taha 2024; that study was funded by the coating's maker).
- **Tests:** `uv run pytest` (57 tests) checks the US sources, the plan logic and the example's numbers.

**Where it breaks:**

- **Cool roofs are an upper bound in Pacoima.** The model assumes a white roof (albedo 0.70), right for flat roofs. Most Pacoima homes have pitched shingle or tile roofs, where LA's cool roof rule (Ordinance 183149, since 2014) asks for an aged solar reflectance of only ~0.25. The −82% for cool roofs everywhere, and the roofs' share of the targeted plan, are therefore too high for houses. Fixing this needs roof slope per building (from LiDAR) and a separate albedo for pitched roofs; it is the most important next step.
- **Surface, not air, temperature.** Satellites measure how hot surfaces get, about 18 °C above the air on summer mornings here; one station cannot check block-to-block air differences.
- **Block level only (90 m),** close to Landsat's 100 m thermal resolution. No per-building temperatures.
- **Modest model fit** (R² 0.40): fine for comparing measures, not for predicting one block exactly.
- **Shadow and trees read as dark roof**, so the fitted dark-roof coefficient is not used; **bare ground is rare** in the Valley's urban blocks (~2%), so its coefficient is weak and pocket parks barely register in Pacoima.
- **The tree effect** is the fitted difference between vegetated and asphalt blocks (much of it lawns and yard trees), not a measured street-tree effect.
- **Heat risk is a screening indicator** (heat × residents). Vulnerability (age, health, housing, air conditioning) is not included yet; ACS or CalEnviroScreen data could add it.
- **Residents are from April 2020** and placed evenly on all footprints in a Census block (garages and accessory buildings included).
- **No hyperspectral materials and no urban-growth view** for LA yet (no EnMAP scene processed; Google Open Buildings 2.5D does not cover the US).
- **The material spot check has not been done for LA:** `docs/m2_spot_check.xlsx` lists 20 points to check by eye against aerial imagery.
- **Plan costs are published unit costs** (US for roofs, trees and pavements; European for pocket parks), capital only, each at its source's price year (`docs/unit_costs_sources.md`). Local LA bids will differ.

## The app

`unity/` is the Unity 6 desktop app. It opens on a globe of the US Southwest (NASA Blue Marble, with a 500 m patch over California and the Southwest so the fly-in stays sharp). The loading screen re-checks every satellite scene against the archive and lists what the district has. The camera then flies in on a Sentinel-2 photo of the Valley and lands on Pacoima in 3D: 676 blocks of 90 m and 6,514 LARIAC buildings at their LiDAR heights.

| | |
| --- | --- |
| ![Globe of the US Southwest with Los Angeles live and eight cities coming soon](docs/app/globe.jpg) | ![Loading screen: Landsat and Sentinel-2 scenes confirmed in the archive, LARIAC buildings, Census 2020 residents](docs/app/loading.jpg) |
| ![Pacoima's summer surface temperature per 90 m block, in 3D](docs/app/heat_today.jpg) | ![Plan panel comparing plan A (the targeted plan, −81 %) with plan B (street trees, −37 %)](docs/app/compare.jpg) |

Switch between four views on the left: materials, surface heat, heat risk and data confidence. Paint the four measures with the tools at the bottom (left-drag paints, right-drag erases), and the cards at the top right update as you go. **P** opens the plan panel. Its one-click targeted plan puts cool roofs, street trees and cool pavements on the riskiest third of blocks: heat exposure drops from 20,027 to 3,875 person·°C (−81 %), and 14,254 residents live in cooled blocks, the same numbers as the Python analysis. **Build** makes your own plan, **Compare** saves two plans side by side with capital costs, and **Export** writes CSVs and a one-page PNG and PDF report. **ASK** answers questions from the district's own data, offline. **SEARCH** on the globe finds any place. **ANALYZE** runs the pipeline for a new place (`analysis/analyze_city.py`) when the app is run from inside this repository with `analysis/.venv` set up.

**Build and run** (Unity 6000.0; built and tested here with 6000.0.82f1 on macOS):

```bash
cd unity
UNITY=/Applications/Unity/Hub/Editor/6000.0.82f1/Unity.app/Contents/MacOS/Unity
$UNITY -batchmode -quit -projectPath . -executeMethod ShadeLA.EditorTools.ProjectSetup.Run       # import export/district.json, build both scenes
$UNITY -batchmode -quit -projectPath . -executeMethod ShadeLA.EditorTools.ProjectSetup.BuildMac  # or BuildWindows
open Builds/Mac/ShadeLA.app
```

After a new pipeline run, run `ProjectSetup.Run` again to copy the new `export/district.json` in. To refresh the app's images, run these from `analysis/`: `report/city_figures.py` redraws the analysis maps, `report/app_images.py` fetches the fly-in photo and archive previews and copies the maps into `Resources/Districts/la/`, and `globe_textures.py` rebuilds the globe patch.

**Checks:** `Builds/Mac/ShadeLA.app/Contents/MacOS/ShadeLA -selftest -screen-fullscreen 0 -logFile selftest.log` runs 152 checks inside the app and exits with code 0 when all pass. They cover the plan numbers against the analysis, the maps, the confidence labels, search, compare and export. `-screenshots <folder>` takes the screenshots above; `-demoshot <file.png>` saves the plan view at the top of this page; `-autotest` drives the whole flow in a loop.
