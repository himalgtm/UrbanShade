# UrbanShade

[Explore the map](https://himalgtm.github.io/UrbanShade/) · [Scene inventory](results/scenes.csv) · [Analysis results](results/vegetation/summary.json)

Where do summer surfaces stay hot, and how green are those locations? Select a point to compare Landsat surface temperature and NDVI across four summers. Use the tree canopy layer to distinguish tree cover from seasonal greenness in grass and crops.

![Summer heat and six tracts for field review in Denton County](docs/urban-shade.png)

[Print map](docs/urban-shade.pdf) · [Tract comparison CSV](results/priority/recurrence.csv) · [Release guide](RELEASE.md)

## Findings from Denton County, 2022–2025

Across 20 summer scenes, 21,472 of 2,528,710 cells with four summer estimates (0.85%) fell in the hottest tenth every summer. That threshold is recalculated each summer.

Six of 193 census tracts ranked in the top ten for planting review under all three scenarios. Only tracts 216.41 and 216.13 contained any four-summer hot cells, with 17 and 3 respectively. Across the six tracts that is 20 of 7,672 mapped cells (0.26%). The highest-ranked tract under balanced weights, 216.35, had none.

A tract can have consistently warm surfaces, low tree cover and high population density without any individual cell crossing the county threshold every year. Use recurrence to locate repeated surface extremes and the tract rankings to plan field visits. Check current canopy, land access and local needs before proposing sites.

The overlay assigns 30 m cell centers to tract polygons in UTM zone 14N. The county total includes 169 valid cells outside the rasterized tracts, including one four-summer hot cell. The tract totals exclude them. These are descriptive counts of grid cells. The thermal sensor has coarser native resolution and neighboring cells are correlated.

## What we observed

Median surface temperature by 2021 tree canopy class and pixel-level Pearson correlation between summer NDVI and surface temperature.

| Summer | Under 10% canopy | At least 40% canopy | NDVI vs. temperature |
|---|---:|---:|---:|
| 2022 | 49.69 °C | 40.62 °C | −0.722 |
| 2023 | 52.62 °C | 44.14 °C | −0.659 |
| 2024 | 48.34 °C | 39.32 °C | −0.687 |
| 2025 | 47.12 °C | 39.07 °C | −0.726 |

The classes are exploratory. This comparison includes agricultural and developed land. Irrigation, soil moisture, buildings and land use can affect both measures. Spatially adjacent cells are correlated. These results describe surfaces and cannot estimate the cooling from future planting.

## Run locally

Serve the same directory used by GitHub Pages from the project root.

```powershell
py -m http.server 8000 --bind 127.0.0.1 --directory docs
```

Open [localhost](http://127.0.0.1:8000). No API keys or additional packages are required for the viewer. Use the GeoTIFFs in results/vegetation and results/summer in ArcGIS Pro or QGIS.

## Reproduce the analysis

Use Python 3.12 in a virtual environment. The inputs take several GB. To rebuild vegetation only, retain the included summer rasters and skip acquire.py and compose.py.

```powershell
python -m pip install -r requirements.txt
python acquire.py
python compose.py
python download_ndvi.py
python vegetation.py
python -m unittest -v
```

The [USGS surface reflectance](https://www.usgs.gov/landsat-missions/landsat-collection-2-surface-reflectance) bands use reflectance = DN × 0.0000275 − 0.2. NDVI = (near infrared − red) / (near infrared + red). For each of the same 20 overpasses, filter DN to 7273–43636, exclude QA_PIXEL bits 0–5 and 7, and reject red or NIR saturation and terrain occlusion. Keep summer medians with at least three observations. Heat and vegetation masks are applied separately. Correlations use all cells with both estimates for that year.

The [USFS canopy layer](https://data.fs.usda.gov/geodata/rastergateway/treecanopycover/) is NLCD 2021 v2021-4 via MRLC WCS. Use nearest-neighbor alignment to the 30 m UTM 14N grid. Retain percentages 0–100 on cells with heat estimates in every summer. The service flags zero as NoData, so this analysis interprets zero on that land mask as 0% canopy. Unrecognized gaps could bias the low-canopy comparison. Tree cover may have changed since 2021. The viewer rounds NDVI to 0.01. NDVI GeoTIFFs use −9999 for missing values and counts and canopy use 255.

See [pilot methods](PILOT.md) for thermal scaling. The pilot's older viewer instructions are superseded by this README.
## Interpretation
Of 43 Tier 1 summer scenes, 21 had at most 10% scene cloud. One QA file returned HTML (2022-07-15), leaving 20. Dates and thresholds are in results/summer/summary.json. All grids use nearest-neighbor alignment to July 31, 2025. Annual rasters are pixel medians of 3+ valid samples in Celsius, missing -9999. Counts include zero and use 255 outside. Persistence counts summers at or above each summer's countywide 90th percentile, missing 255 unless all four medians exist. The histogram is ordered from zero to four. This is a descriptive rank across all land uses, not a significance test. The map uses quarter-degree display encoding and saturates the palette at 32 and 60 degrees. Use GeoTIFFs for analysis.

June to August sampling varies across years. No August 2022 or June 2024 observations met the selection criteria. Cloud adjacency, emissivity, changing surface cover, and missing dates can bias comparisons. Test sensitivity to dates and thresholds before drawing conclusions about neighborhoods.

## Community comparisons · v0.4

Choose a Census layer to compare poverty, household income, population density or the share of residents aged 65 and up. Select a tract to inspect 90% survey margins and mapped coverage. The [tract CSV](results/community/tracts.csv) and [GeoJSON](results/community/tracts.geojson) use 11-digit GEOIDs. Rebuild with `python community.py` after the heat and vegetation runs. The script downloads public summary tables and boundaries, about 370 MB in total.

Data come from the [2020–24 ACS five-year summary files](https://www2.census.gov/programs-surveys/acs/summary_file/2024/table-based-SF/data/5YRData/) and [2024 TIGER/Line tracts](https://www2.census.gov/geo/tiger/TIGER2024/TRACT/). B17001 divides people below poverty by the population with known poverty status. B19013 reports median household income in 2024 dollars. The code displays 250001 as $250,000+ with no margin. B01001 provides population and age counts (20–25 and 44–49). Density divides population by ALAND in km². Rates use approximate 90% margins in percentage points. Sum margins in quadrature, then subtract the squared rate times squared denominator margin before taking the square root and dividing by the denominator. When that radicand is negative use addition. No survey margin represents uncertainty in satellite values or group differences.

Each tract counts once. We assign 30 m pixel centers to tracts using full boundaries. On cells with four summer estimates and a canopy value, compute the tract median each summer and take the median of those four values. Canopy is the mean 2021 percentage over these same cells. Coverage includes water in its denominator. Only the viewer simplifies boundaries (9 m). The panel compares the lowest and highest 48 tracts by each estimate. It does not weight by population or combine the indicators into a risk score.

The highest-poverty group had a median surface temperature of 49.23 °C and canopy of 6.58%, compared with 48.68 °C and 7.50% for the lowest-poverty group. Poverty margins exceed five points in 70 tracts. Re-ranking the 119 tracts with margins no greater than five points and at least 70% mapped coverage gave 49.31 °C versus 48.72 °C (29 per group). This sensitivity check changes the sample. Geography, land use and survey uncertainty limit interpretation. The differences describe tracts and cannot establish residents’ personal exposure or a causal effect.

## Heat clusters · v0.5

Select **Heat clusters** and use **Find the hot spot** to inspect tract 216.37. Switch between shared borders or corners (queen) and shared borders only (rook). The map shows relative clusters of nearby tract temperatures. Recurring heat answers a different question about repeated high temperatures at individual pixels.

| Neighbors | Moran’s I | Hot | Cold | Inconclusive |
|---|---:|---:|---:|---:|
| Border or corner | 0.4413 | 1 | 16 | 176 |
| Border only | 0.4431 | 1 | 10 | 182 |

Tract 216.37 had a median surface temperature of 51.31 °C and mean baseline canopy of 3.6%. Its neighborhood ranked hot under both rules (adjusted p = 0.0365 and 0.0468 respectively). These tests use the same data, so the second result is a sensitivity check. The border-only result is close to the cutoff. Six cold-spot classifications changed. Gray areas can still have high temperatures.

Run `python spatial.py` after community.py to rebuild the [CSV](results/spatial/clusters.csv), [GeoJSON](results/spatial/clusters.geojson), [summary](results/spatial/summary.json) and browser data. No additional downloads are needed.

- Input is the existing 2022–25 heat measure rounded to 0.01 °C for each of 193 tracts. The graph uses the exported tract polygons, with equal binary weights for each link. Only neighbors inside Denton County count.
- Global Moran’s I excludes self-links. Test positive autocorrelation against 99,999 random permutations of the temperature labels with seed 48121. No simulated value reached the observed statistic under either rule. The plus-one p-value is 0.00001.
- Getis–Ord Gi* includes the focal tract. Standardize its neighborhood sum against the county distribution. Use two-sided absolute permutation tails with the same plus-one correction, then Benjamini–Hochberg adjustment across the 193 local tests separately per rule. Positive and negative z-scores with adjusted p at most 0.05 are flagged hot and cold. Other results are inconclusive.
- Tracts differ in size, land use and mapped coverage. Adjacent tests share observations. These exploratory results depend on the boundaries, the weight rule and the exchangeability assumption. They describe surface temperatures, not human exposure, causes or planting priorities.

## Heat model · v0.6

Can we estimate observed summer land surface temperature in a part of Denton County that was excluded from training? Choose **Heat model** in the viewer. Switch between the signed error (observed minus predicted) and predicted temperature. Red errors mean the model underestimated heat. Select a tract to see its fold and values. With XGBoost selected, the panel also shows local SHAP contributions. Clear the selection to see mean absolute contributions.

### Validation on 193 tracts

| Model | West–east R² | MAE °C | RMSE °C | South–north R² | MAE °C | RMSE °C |
|---|---:|---:|---:|---:|---:|---:|
| Training mean | −0.120 | 1.508 | 1.997 | −0.070 | 1.497 | 1.951 |
| Linear regression | 0.739 | 0.754 | 0.965 | 0.796 | 0.635 | 0.852 |
| Random Forest | 0.650 | 0.849 | 1.116 | 0.796 | 0.646 | 0.853 |
| XGBoost | 0.684 | 0.786 | 1.061 | 0.816 | 0.620 | 0.809 |

Linear regression had the lowest west–east error. XGBoost led south–north. Neither direction is an independent replication. Both use the same tracts. The viewer defaults to the west–east linear model. Compare [fold metrics](results/model/metrics.json), [west–east predictions](results/model/west_east.csv) and [south–north predictions](results/model/south_north.csv). Join either CSV to the tract polygons by geoid.

We sorted projected tract centroids along each axis and split them into five bands of 38–39 tracts. In each run, all tracts in the test band and any tract touching that band at an edge or corner were excluded from training. The remaining 115–142 tracts trained each model with fixed settings. Pooled metrics count each held-out tract once per direction. This design reduces spatial dependence but cannot eliminate it. Boundaries and tract size affect the assessment.

The outcome is the existing 2022–25 tract heat metric. Inputs are the median of the four summer tract NDVI medians, 2021 canopy percentage, 2021 impervious surface percentage and ACS population density. The [MRLC](https://www.mrlc.gov/) WCS source is NLCD_2021_Impervious_L48. Its 30 m values use nearest-neighbor alignment and retain zeros as 0% on mapped land. NDVI and imperviousness use cells with canopy data and valid NDVI in all four summers. Canopy retains the v0.4 mask. Greenness is measured over the same period as heat. This is a retrospective spatial estimate, with no evidence of future forecasting skill or causal cooling effects.

XGBoost computes native TreeSHAP values for held-out tracts only. The fold-specific baseline plus four signed contributions reconstructs each prediction. Average absolute contributions rank greenness first and canopy second in both splits. Correlated inputs can share attribution.

### Reproduce

The static viewer includes results. To refit, use Python 3.12 and run the following from the repository root. The first run downloads the county-area impervious surface raster. Training was tested with the CPU build of XGBoost 3.1.3.

```powershell
python -m pip install -r requirements.txt
python model.py
python -m unittest -v
```

## Tree planting priorities · v0.7

Select **Tree planting priority** and choose a weighting scheme. Pick a top-ten tract or click the map to inspect its score and rank range. The [CSV](results/priority/rankings.csv) and [GeoJSON](results/priority/tracts.geojson) contain all three rankings.

| Scenario | Summer surface heat | Low canopy | Vulnerability | Population density | Land flagged for review |
| --- | ---: | ---: | ---: | ---: | ---: |
| Balanced | 30% | 25% | 20% | 15% | 10% |
| Heat first | 45% | 25% | 10% | 10% | 10% |
| Equity first | 20% | 15% | 40% | 15% | 10% |

Each factor uses countywide percentile ranks across 193 tracts, scaled from 0 to 100 with average ranks for ties. Heat uses observed summer 2022–25 surface temperatures. Canopy percentiles are reversed. Vulnerability averages the poverty and age 65+ percentiles. The weighted sum gives the score, with GEOID breaking exact ties. These weights are illustrative choices. Six tracts appear in all three top tens. Tract 216.35 ranks first under balanced weights and second under both alternatives.

The land factor uses the share of mapped cells in each tract passing a 2021 screen. We retain groups of at least four edge-connected 30 m cells in NLCD developed open space or low intensity development (21 or 22), with under 30% impervious surface and under 10% tree canopy. Groups can cross tract boundaries. In [screen.tif](results/priority/screen.tif), 1 means review, 0 excluded and 255 unknown or outside the county. Each retained cell contributes 0.09 ha.

The screen may include private yards and road edges. Check recent imagery, ownership, utilities and field conditions before selecting sites. Rankings do not predict cooling or establish land availability. The scenarios vary weights only and do not propagate survey uncertainty.

Run `python priority.py` from the repository root with the project dependencies installed. It uses the existing community GeoJSON and canopy grid, downloads and caches the 2021 MRLC land cover and impervious layers, and rebuilds the GIS files and browser data.

## Sharing a comparison · v0.9

Open **Tree planting priority**, select a tract, choose **Compare with another tract**, then select a second tract. **Copy link** preserves the two GEOIDs, weighting and temperature unit. Copy from the published site when sharing externally. A localhost URL points to the recipient's own computer. Links resolve against the data currently hosted at that address.

**Download PDF** creates a one-page report locally with county locator maps, all three rankings, survey margins and source years. Green and rust markers locate the two tracts. Nearby locations share a split marker. Each detail map has its own scale bar. Numbered citations identify the data sources and link to the UrbanShade repository. The report uses the active weighting and temperature unit. No upload or additional service is required.
