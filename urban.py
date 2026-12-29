"""UrbanShade • Denton County Landsat inventory and single-date preview."""
import csv
import json
from pathlib import Path
import sys
import requests
import shapefile
from shapely.geometry import shape, mapping
import rasterio as rio
from rasterio.features import geometry_mask, geometry_window
from rasterio.warp import transform_geom
import numpy as np

CACHE = Path('cache')
OUT = Path('results')
PC = 'https://planetarycomputer.microsoft.com/api'
COUNTIES = 'https://www2.census.gov/geo/tiger/GENZ2024/shp/cb_2024_us_county_500k.zip'
BOX = '-97.42,32.97,-96.81,33.45'


def fetch(name, url):
    dest = CACHE / name
    if not dest.exists():
        temp = dest.with_suffix('.part')
        with requests.get(url, stream=True, timeout=120) as response:
            if response.status_code != 200:
                raise RuntimeError(f'{name} download failed, HTTP {response.status_code}')
            with temp.open('wb') as stream:
                for chunk in response.iter_content(1024**2):
                    stream.write(chunk)
        if name.endswith(".tif"):
            with rio.open(temp) as dataset:
                dataset.read(1,window=((0,1),(0,1)))
        temp.replace(dest)
    return dest


def inventory():
    with shapefile.Reader(str(fetch('county.zip', COUNTIES))) as counties:
        county = next(shape(s.shape.__geo_interface__) for s in counties.iterShapeRecords()
                      if s.record.GEOID == '48121')
    geom = transform_geom('EPSG:4269', 'EPSG:4326', mapping(county))
    (OUT/'Denton.geojson').write_text(json.dumps(dict(type='Feature', geometry=geom,
        properties=dict(GEOID='48121', name='Denton County, Texas'))))
    scenes = {}
    for y in range(2022, 2026):
        url = (f'{PC}/stac/v1/search?collections=landsat-c2-l2&bbox={BOX}'
               f'&datetime={y}-06-01T00:00:00Z/{y}-08-31T23:59:59Z&limit=100')
        page = json.loads(fetch(f'{y}.json', url).read_bytes())
        if any(link['rel']=='next' for link in page['links']):
            raise RuntimeError('Incomplete inventory. Extend pagination before continuing.')
        for f in page['features']:
            p = f['properties']
            if (p['platform'] in ('landsat-8','landsat-9') and
                p['landsat:collection_category']=='T1' and p['landsat:correction']=='L2SP'
                and {'lwir11','qa_pixel'} <= f['assets'].keys()
                and shape(geom).intersects(shape(f['geometry']))):
                date = p['datetime'][:10]
                if date in scenes:
                    raise ValueError('Multiple scenes on '+date)
                scenes[date] = f
    with (OUT/'scenes.csv').open('w', newline='') as stream:
        w = csv.writer(stream, lineterminator="\n")
        w.writerow(['date','id','scene_cloud_pct','cloud_le_10','ST_B10','QA_PIXEL'])
        for date, f in sorted(scenes.items()):
            cloud = f['properties']['eo:cloud_cover']
            w.writerow([date,f['id'],cloud,0<=cloud<=10,
                        f['assets']['lwir11']['href'],f['assets']['qa_pixel']['href']])
    return geom, scenes


def temperature(dn, qa, inside):
    # QA_PIXEL bits 0–5 and 7. Keep clear flag (6) and ignore confidence fields.
    valid = inside & (dn > 0) & ((qa & 191) == 0)
    return np.where(valid, dn * 0.00341802 + 149 - 273.15, np.nan).astype('float32')


def preview(date, f, geom):
    paths = []
    for key in ('qa_pixel','lwir11'):
        name = date+'_'+key+'.tif'
        href = f['assets'][key]['href']
        if not (CACHE/name).exists():
            token = requests.get(PC+'/sas/v1/token/landsateuwest/landsat-c2', timeout=30).json()['token']
            href += '?' + token
        paths.append(fetch(name, href))
    with rio.open(paths[0]) as qa, rio.open(paths[1]) as st:
        if (qa.crs,qa.transform,qa.shape) != (st.crs,st.transform,st.shape):
            raise ValueError('Pixel grids differ')
        polygon = transform_geom('EPSG:4326',st.crs,geom)
        window = geometry_window(st,[polygon],boundless=True)
        t = st.window_transform(window)
        dn = st.read(1,window=window,boundless=True,fill_value=0)
        inside = geometry_mask([polygon],dn.shape,t,invert=True)
        flags = qa.read(1,window=window,boundless=True,fill_value=1)
        arr = temperature(dn,flags,inside)
        values = arr[np.isfinite(arr)]
        if not values.size:
            raise ValueError('No valid land pixels on '+date)
        stats = dict(scene=f['id'],timestamp=f['properties']['datetime'],county_pixels=int(inside.sum()),
                     retained_pixels=int(values.size),retained_pct=round(100*values.size/int(inside.sum()),2),
                     p05_median_p95_C=np.percentile(values,[5,50,95]).round(2).tolist())
        print(stats)
        (OUT/(date+'.json')).write_text(json.dumps(stats,indent=2))
        with rio.open(OUT/(date+'.tif'),'w',driver='GTiff',crs=st.crs,transform=t,
                      height=arr.shape[0],width=arr.shape[1],count=1,dtype='float32',
                      nodata=-9999,compress='deflate',predictor=3) as dst:
            dst.write(np.nan_to_num(arr,nan=-9999),1)
            dst.set_band_description(1,'Land surface temperature (Celsius)')


if __name__ == '__main__':
    CACHE.mkdir(exist_ok=True)
    OUT.mkdir(exist_ok=True)
    geometry, items = inventory()
    print(len(items),'scenes')
    for day in sys.argv[1:]:
        preview(day,items[day],geometry)
