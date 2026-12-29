"""Co-register vegetation and canopy to the published temperature grid."""
import json
import warnings
from pathlib import Path

import numpy as np
from PIL import Image
import rasterio as rio
from rasterio.warp import reproject, Resampling

from urban import fetch, CACHE, OUT

TCC_URL = 'https://www.mrlc.gov/geoserver/wcs?service=WCS&version=2.0.1&request=GetCoverage&coverageId=mrlc_download__nlcd_tcc_conus_2021_v2021-4&subset=X(-133000,-73000)&subset=Y(1099000,1156000)&format=image/tiff'
DEST = OUT/'vegetation'
MAP = Path('docs')
SUMMER = OUT/'summer'


def ndvi(red, nir, qa, sat):
    # Landsat Collection 2 L2 SR. Reject fill, clouds, shadows, snow and water.
    valid = ((qa & 191) == 0) & ((sat & ((1 << 3) | (1 << 4) | (1 << 11))) == 0)
    for band in (red, nir):
        valid &= (band >= 7273) & (band <= 43636)
    r = red.astype('float32') * .0000275 - .2
    n = nir.astype('float32') * .0000275 - .2
    return np.divide(n-r, n+r, out=np.full_like(r,np.nan), where=valid & (n+r>0))


def align(path, grid, canopy=False):
    result = np.full((grid['height'],grid['width']),255 if canopy else 0,
                     'uint8' if canopy else 'uint16')
    with rio.open(path) as src:
        # Read TCC as an array to retain 0 percent canopy on known land.
        reproject(src.read(1) if canopy else rio.band(src,1),result,
                  src_transform=src.transform,src_crs=src.crs,
                  dst_transform=grid['transform'],dst_crs=grid['crs'],
                  dst_nodata=255 if canopy else 0,resampling=Resampling.nearest)
    return result


def export(name, data, grid, label, scale=1):
    conf=dict(grid, dtype=data.dtype, nodata=255 if data.dtype=='uint8' else -9999,
              compress='deflate',predictor=1 if data.dtype=='uint8' else 3)
    with rio.open(DEST/(name+'.tif'),'w',**conf) as dst:
        dst.write(data,1)
        dst.scales=(scale,)
        dst.set_band_description(1,label)


def read(path):
    with rio.open(path) as f:
        return f.read(1)


def process(year, grid, canopy):
    name=str(year['year'])
    stack=[]
    for day in year['dates']:
        stack.append(ndvi(*(align(CACHE/f'{day}_{key}.tif', grid)
                          for key in ('red','nir08','qa_pixel','qa_radsat'))))
    count=np.sum(np.isfinite(stack),axis=0).astype('uint8')
    count[read(SUMMER/(name+'-count.tif'))==255]=255
    valid=(count>=3)&(count!=255)
    with warnings.catch_warnings():
        warnings.simplefilter('ignore', RuntimeWarning)
        a=np.nanmedian(np.stack(stack),axis=0)
    a[~valid]=np.nan
    export(name+'-ndvi',np.nan_to_num(a,nan=-9999),grid,'Summer median NDVI')
    export(name+'-observations',count,grid,'Valid NDVI observations')
    encoded=np.where(valid,np.rint(a*100)+100,255).astype('uint8')
    Image.fromarray(np.stack([encoded,count,np.zeros_like(count)],2)).save(MAP/(name+'-ndvi.png'))
    heat=read(SUMMER/(name+'.tif'))
    paired=valid & (heat!=-9999)
    def stats(mask):
        values=heat[paired & mask]
        return {'pixels':int(values.size),'medianC':round(float(np.median(values)),2)}
    return dict(year=year['year'],ndvi=round(float(np.nanmedian(a)),3),
                valid=int(valid.sum()),paired=int(paired.sum()),
                correlation=round(float(np.corrcoef(a[paired],heat[paired])[0,1]),4),
                low=stats(canopy<10),high=stats((canopy>=40)&(canopy<=100)))


def main():
    CACHE.mkdir(exist_ok=True)
    DEST.mkdir(exist_ok=True)
    years=json.loads((SUMMER/'summary.json').read_text())['years']
    with rio.open(SUMMER/'2025.tif') as ref:
        grid=ref.profile
    canopy=align(fetch('tcc21.tif',TCC_URL),grid,True)
    canopy[(canopy>100)|(read(SUMMER/'persistence.tif')==255)]=255
    export('canopy-2021',canopy,grid,'NLCD 2021 tree canopy (%)')
    Image.fromarray(canopy).save(MAP/'canopy.png')
    meta={'meanCover':round(float(canopy[canopy<=100].mean()),2),'years':[]}
    for year in years:
        summary=process(year,grid,canopy)
        print(summary,flush=True)
        meta['years'].append(summary)
    (DEST/'summary.json').write_text(json.dumps(meta,indent=2,allow_nan=False))
    (MAP/'vegetation.js').write_text('const vegetation='+json.dumps(meta)+';\n')


if __name__=='__main__':
    main()
