# UrbanShade • Denton County, Texas
Version 0.1 | Summer Landsat inventory and a single-date surface temperature pilot

Which populated areas are repeatedly hot, have limited tree canopy and warrant closer investigation for shade investment?

## Inspect the pilot
Open results/UrbanShade.png or load results/2025-07-31.tif and results/Denton.geojson into QGIS or ArcGIS Pro. The raster uses WGS 84 / UTM zone 14N, Celsius, NoData −9999. Use a 36–60 °C stretch. The exported 30 m grid samples thermal measurements with a native 100 m resolution. Avoid parcel-level interpretation.

On July 31, 2025 at 12:02 CDT, the median was 49.92 °C among 2,538,724 retained pixels. The middle 90% spanned 40.68–56.21 °C. The 92.7% retention rate includes water in the county denominator. This is one clear daytime snapshot. It cannot establish air temperature, human exposure, a trend or the causal effect of planting trees.

## Reproduce from the extracted UrbanShade directory (Windows PowerShell, Python 3.12)
Run the tests directly after installation to check the included snapshot. Rebuilding requires internet and downloads imagery into an ignored cache. Remove cache to force a refresh. The live catalog may change.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m unittest -v
.\.venv\Scripts\python.exe urban.py 2025-07-31
.\.venv\Scripts\python.exe draw.py
```

Running urban.py without dates refreshes the inventory from cached or downloaded metadata. Pass one or more dates from results/scenes.csv to process other scenes. draw.py renders only the July 31 pilot. The source imagery is excluded from this release.

## Audit trail
- [Census cartographic boundaries](https://www2.census.gov/geo/tiger/GENZ2024/shp/cb_2024_us_county_500k.zip), 2024, 1:500,000, GEOID 48121. Generalized outline, pixel-center inclusion.
- [Microsoft Planetary Computer STAC](https://planetarycomputer.microsoft.com/api/stac/v1/collections/landsat-c2-l2), June through August, 2022–2025. Retain intersecting USGS Landsat 8/9 Collection 2 Tier 1 L2SP scenes with ST_B10 and QA_PIXEL. The CSV contains source URLs. The script obtains temporary access at runtime.
- 43 scenes (9, 11, 12, 11 by year). 21 with whole-scene cloud cover at most 10% (5, 5, 5, 6). This flag is for triage only. July 31 had the lowest reported cloud fraction of summer 2025.
- [USGS temperature product](https://www.usgs.gov/landsat-missions/landsat-collection-2-surface-temperature). Convert nonzero DN using DN × 0.00341802 + 149 − 273.15. Exclude QA_PIXEL bits 0 through 5 and 7 (fill, dilated cloud, cirrus, cloud, shadow, snow, water). Residual haze, shoreline mixing, cloud adjacency and missing emissivity can affect results.

## Next analysis
Audit county coverage across all dates, inspect ST_QA and cloud distance, and compare seasonal medians with valid observation counts on a common grid. Flag sparsely observed locations. Check sensitivity to month and mask choice before comparing summers. Separate built-up areas from agricultural land before ranking neighborhoods. Add canopy, imperviousness and ACS estimates with margins of error. Evaluate predictive models on geographically separated blocks against a simple baseline. No planting recommendations have been inferred from the pilot.
