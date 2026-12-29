# UrbanShade v0.2 | Denton County
From this directory run "py -m http.server 8000 --bind 127.0.0.1 --directory web" and visit http://127.0.0.1:8000. No install needed beyond Python. Open results/summer GeoTIFFs directly in ArcGIS Pro or QGIS.

## Reproduce
Use Python 3.12 and pip install -r requirements.txt. Run python acquire.py (about 2 GB downloads), then python compose.py and python -m unittest -v. The cache and separate daily rasters except the original pilot are omitted. See PILOT.md for input sources, quality flags and temperature conversion. Place labels use projected centroids from Census 2024 cartographic place boundaries. No survey precision implied.

## Interpretation
Of 43 Tier 1 summer scenes, 21 had at most 10% scene cloud. One QA file returned HTML (2022-07-15), leaving 20. Dates and thresholds are in results/summer/summary.json. All grids use nearest-neighbor alignment to July 31, 2025. Annual rasters are pixel medians of 3+ valid samples in Celsius, missing -9999. Counts include zero and use 255 outside. Persistence counts summers at or above each summer's countywide 90th percentile, missing 255 unless all four medians exist. The histogram is ordered from zero to four. This is a descriptive rank across all land uses, not a significance test. The map uses quarter-degree display encoding and saturates the palette at 32 and 60 degrees. Use GeoTIFFs for analysis.

June to August sampling varies across years. No August 2022 or June 2024 observations met the selection criteria. Cloud adjacency, emissivity, changing surface cover, and missing dates can bias comparisons. Test sensitivity to dates and thresholds before drawing conclusions about neighborhoods.
