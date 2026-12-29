# UrbanShade · Denton County

[Explore the map](https://himalgtm.github.io/UrbanShade/) · [Scene inventory](results/scenes.csv) · [Analysis results](results/vegetation/summary.json)

Where do summer surfaces stay hot, and how green are those locations? Select a point to compare Landsat surface temperature and NDVI across four summers. Use the tree canopy layer to distinguish tree cover from seasonal greenness in grass and crops.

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
