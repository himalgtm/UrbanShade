# UrbanShade 1.0

## Explore the study

1. Open [UrbanShade](https://himalgtm.github.io/UrbanShade/) and choose **Findings**. Open the PDF to inspect the county and southeast detail at full size.
2. Choose **Locate tract 216.35**. Compare its balanced rank with the heat-first and equity-first ranks. Select **Compare with another tract** and choose 216.41.
3. Download the comparison or copy its link. Use the public site for links that others can open.

## Portfolio summary

I built UrbanShade to explore where summer heat recurs in Denton County and where a field visit could help identify opportunities for more shade. I combined Landsat imagery, tree canopy estimates and Census data across 193 tracts. Six tracts stayed in the top ten when I changed the scoring weights. Only two included locations that reached the hottest tenth every summer. That distinction shaped the map, which lets readers explore persistent heat separately from planting priorities.

## Reproduce the findings

From the repository root, use Python 3.12 and the dependencies in requirements.txt. The viewer already includes the results. The commands below rebuild the figure and tract table from the saved GIS outputs without downloading imagery.

```powershell
python -m pip install -r requirements.txt
python findings.py
python -m unittest -q
```

The inputs are results/summer/persistence.tif, results/summer/summary.json and results/priority/tracts.geojson. The outputs are docs/urban-shade.pdf, docs/urban-shade.png and results/priority/recurrence.csv. The CSV columns balanced, heat and equity are ranks. Stable equals 1 for a top-ten tract under every weighting. Mapped counts cells observed in all four summers. Recurring counts the subset in the hottest tenth each summer. Recurring_pct uses mapped as its denominator.

For a full rebuild, run acquire.py, compose.py, download_ndvi.py, vegetation.py, community.py, spatial.py, model.py, priority.py and findings.py in order. Refer to README.md for source availability and processing assumptions. When changing years or inputs, review the published narrative, map extent and tests before releasing revised data.

## Release check

Serve docs on localhost. Check the three Findings shortcuts, download the map and open a copied comparison link in a second tab. GitHub Pages serves docs on main. A local update alone leaves the public site unchanged.
