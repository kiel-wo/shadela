# Cooling interventions in Los Angeles: research notes (Dec 2026)

What the model assumes for each measure, what is known about it in Los Angeles, and where the
model's assumptions may not fit Pacoima. Costs: [`unit_costs_sources.md`](unit_costs_sources.md)
(mostly US sources; costs are not yet in the app).

## Options

| Option | Effect in the model | What Los Angeles tells us |
| --- | --- | --- |
| Cool roofs | −8 °C per unit of roof albedo (Wang, Huang & Li 2020, *GRL* 47, e2020GL087853), albedo 0.12 → 0.70 for dark roofs and 0.25 → 0.70 for pale roofs (`analysis/config/aoi.yaml`) | Los Angeles has required cool roofs on new homes and on re-roofed homes since 1 Oct 2014 (Ordinance 183149, passed Dec 2013). Its minimum three-year aged solar reflectance is about **0.25 for steep-slope roofs** and about **0.65 for low-slope roofs** (coolroofs.org summary of the LA Green Building Code; later code text lists 0.28 / 0.68: check the current LAMC before quoting). Most of Pacoima's homes have pitched roofs, so **0.70 is an upper bound** there: a code-compliant cool shingle reaches ~0.25. |
| Cool pavements | Same −8 °C per unit of albedo, asphalt 0.12 → 0.40 | **Pacoima has the best-documented cool-pavement field study in the US.** About 700,000 ft² of streets, playgrounds and parking lots in Pacoima were coated with a solar-reflective coating from July 2022 (GAF Cool Community Project). Taha (2024) measured the effects: in side-by-side comparisons on hot days, mean surface-temperature reductions of about 2.6 °C and up to ~9 °C in the afternoon; air temperature up to about 1.4 °C lower; no significant effect in winter. The study was funded by GAF, which supplied the coating; the paper states the company had no role in design or interpretation. Our model's −2.24 °C per unit area coated is the same order as the measured mean. |
| Street trees | Fitted by the heat model: vegetation minus dark ground, on up to 25 % of dark ground | Fitted from San Fernando Valley blocks. In LA much of the "vegetation" the model sees is irrigated lawn and yard trees, not street trees; the effect is a block-average association, not a measured street-tree effect. |
| Pocket parks | Fitted: vegetation minus bare ground ("sand" class), on up to 50 % of it | In LA the "sand" class is bare soil, dry summer grass and gravel lots (vacant lots, rail and freeway edges, the Pacoima Wash and the Tujunga Wash spreading grounds), not desert sand. |
| Green roofs, shade structures | Not in the model | Shade structures cool people under them, but a satellite sees their hot top surface, so this model cannot credit them. |

## Sources

- Wang, Huang & Li (2020), "Where Are White Roofs More Effective in Cooling the Surface?", *Geophysical Research Letters* 47, e2020GL087853.
- City of Los Angeles Ordinance No. 183149, cool roofs for reduction of heat island effect (Adaptation Clearinghouse summary): https://www.adaptationclearinghouse.org/resources/city-of-los-angeles-ordinance-no-183149-cool-roof-for-reduction-of-heat-island-effect.html
- Los Angeles Green Building Code, cool roof requirements (Cool Roof Rating Council summary): https://coolroofs.org/resources/los-angeles-green-building-code
- Los Angeles becomes first major US city to adopt cool roof rule (Yale e360, Dec 2013): https://e360.yale.edu/digest/los_angeles_becomes_first_major_us_city_to_adopt_cool_roof_rule
- Taha, H. (2024), "Micrometeorological effects and thermal-environmental benefits of cool pavements: findings from a detailed observational field study in Pacoima, California", *Environmental Research Communications* 6, 035016, doi:10.1088/2515-7620/ad2a8e: https://doaj.org/article/9dfda6228eb04f69a16533c652ec738b
- GAF summary of the study (manufacturer): https://www.gaf.com/en-us/about-us/news-press-releases/2024/peer-reviewed-study-demonstrates-effectiveness-of-cool-pavement-coatings
- Cool pavements (LBNL Heat Island Group): https://heatisland.lbl.gov/coolscience/cool-pavements
- Hendel, "Cool Pavements" (2024): https://arxiv.org/pdf/2409.12242
- Cool pavement interventions (Bloomberg Philanthropies, 2019): https://www.bbhub.io/dotorg/sites/32/2019/08/20190516_Cool-Pavement-Research-FINAL.pdf
