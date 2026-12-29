"""Build four seasonal medians and an atlas from the low-cloud shortlist."""
from urban import *
from PIL import Image
import warnings
from rasterio.warp import reproject, Resampling
from shapely.ops import transform
from pyproj import Transformer

def export(name,a,missing):
    conf=grid.copy()
    conf.update(dtype=a.dtype,nodata=missing,compress='deflate',predictor=3 if a.dtype=='float32' else 1)
    with rio.open(dest/(name+'.tif'),'w',**conf) as dst:
        dst.write(np.nan_to_num(a,nan=missing),1)

def aligned(day):
    with rio.open(OUT/(day+'.tif')) as src:
        a=np.full(size,np.nan,'float32')
        reproject(rio.band(src,1),a,dst_crs=grid['crs'],dst_transform=grid['transform'],
                  dst_nodata=np.nan,resampling=Resampling.nearest)
        return a

dest=OUT/'summer'
dest.mkdir(exist_ok=True)
web=Path('docs')
web.mkdir(exist_ok=True)
with rio.open(OUT/'2025-07-31.tif') as s:
    grid=s.profile
    size=s.shape
    t=s.transform
county=shape(transform_geom('EPSG:4326',grid['crs'],json.loads((OUT/'Denton.geojson').read_bytes())['geometry']))
inside=geometry_mask([mapping(county)],size,t,invert=True)
def coord(x,y):
    i,j=~t*(x,y)
    return [round(i/size[1],5),round(j/size[0],5)]
places={}
path=fetch('places.zip','https://www2.census.gov/geo/tiger/GENZ2024/shp/cb_2024_48_place_500k.zip')
project=Transformer.from_crs(4269,32614,always_xy=True)
with shapefile.Reader(str(path)) as r:
    for item in r.iterShapeRecords():
        name=item.record.NAME
        if name in ['Denton','Sanger','Pilot Point','Lewisville','Justin','Aubrey','Argyle','Krum','Little Elm','The Colony','Roanoke','Corinth','Ponder','Flower Mound']:
            c=transform(project.transform,shape(item.shape.__geo_interface__)).centroid
            if county.contains(c): places[name]=coord(c.x,c.y)
meta=dict(width=size[1],height=size[0],places=places,years=[],boundary=[coord(x,y) for x,y in county.exterior.coords])
with open(OUT/'scenes.csv') as stream:
    days=[r['date'] for r in csv.DictReader(stream) if r['cloud_le_10']=='True' and r['date']!='2022-07-15']
hot=np.zeros(size,'uint8')
common=inside.copy()
for year in range(2022,2026):
    dates=[d for d in days if d.startswith(str(year))]
    stack=np.stack([aligned(d) for d in dates])
    count=np.isfinite(stack).sum(0).astype('uint8')
    with warnings.catch_warnings():
        warnings.simplefilter('ignore',RuntimeWarning)
        a=np.nanmedian(stack,axis=0)
    a[(count<3)|~inside]=np.nan
    count[~inside]=255
    export(str(year),a,-9999)
    export(str(year)+'-count',count,255)
    p50,p90=np.nanpercentile(a,[50,90])
    common &= np.isfinite(a)
    hot+=a>=p90
    meta['years'].append(dict(year=year,dates=dates,median=round(float(p50),2),p90=round(float(p90),3),
         coverage=round(100*float(np.isfinite(a).sum()/inside.sum()),2)))
    # Lossless channel packing. Red holds quarter degrees above 10 C, green count.
    red=np.where(np.isfinite(a),np.clip(np.rint((a-10)*4),1,255),0).astype('uint8')
    Image.fromarray(np.stack([red,count,np.zeros_like(red)],2)).save(web/f'{year}.png')
hot[~common]=255
export('persistence',hot,255)
Image.fromarray(hot).save(web/'repeat.png')
meta['histogram']=np.bincount(hot[common],minlength=5).tolist()
meta['common_pct']=round(100*float(common.sum()/inside.sum()),2)
(dest/'summary.json').write_text(json.dumps(meta,indent=2))
(web/'data.js').write_text('const study='+json.dumps(meta)+';')
print(meta['years'],meta['histogram'],places)
