# Example results

Written by `analysis/run_example.py` from `data/sample_input/blocks_model_area.csv` (offline). Surface temperature, not air temperature.

## Heat model (urban blocks of the model area around Pacoima)
- Spatial cross-validated R² **0.40**, mean error ±0.9 °C, 13,098 blocks, 5 folds of 1 km tiles. Coefficients: `model_fit.json`.

## Cooling per block at full adoption (mean °C, model area)
- cool roofs: -0.98 °C
- street trees: -0.44 °C
- cool pavements: -0.66 °C
- pocket parks: -0.01 °C

## Heat risk, Pacoima, Los Angeles (display district)
- 30,713 residents, typical block 48.3 °C, heat exposure **20,027 person·°C** today.
- One measure in every block: cool roofs -82%, street trees -50%, cool pavements -67%, pocket parks -1%.
- Targeted plan (cool roofs + street trees + cool pavements on the riskiest third, 225 blocks): 20,027 → 3,875 person·°C (**-81%**), 14,254 residents cooled.

## Files
| File | What |
| --- | --- |
| `model_fit.json` | Heat model coefficients and validation |
| `cooling_effects_per_block_degC.csv` | Per-block cooling of each measure, statistics |
| `heat_risk_district.json` | Exposure today, per measure and for the targeted plan |
| `district_*.png` | Maps: surface temperature, heat exposure, after the plan |
