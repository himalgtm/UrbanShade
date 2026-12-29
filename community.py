"""Denton County tract indicators and descriptive heat comparisons."""
import csv
import json
from math import hypot, sqrt
import numpy as np
from rasterio.features import rasterize
from rasterio.warp import transform_geom
from shapely.geometry import shape, mapping
import shapefile
import rasterio
from urban import CACHE, OUT, fetch

BASE='https://www2.census.gov/programs-surveys/acs/summary_file/2024/table-based-SF/data/5YRData/'
TRACTS='https://www2.census.gov/geo/tiger/TIGER2024/TRACT/tl_2024_48_tract.zip'
DEST=OUT/'community'


def table(name):
    p=fetch(name+'.dat',BASE+'acsdt5y2024-'+name+'.dat')
    with p.open() as f:
        return {line[9:20]:list(map(int,line.strip().split('|')[1:]))
                for line in f if line.startswith('1400000US48121')}


def proportion(data,ids):
    total,moe=data[:2]
    if total<=0:
        return None,None
    n=sum(data[2*i-2] for i in ids)
    m=hypot(*(data[2*i-1] for i in ids))
    p=n/total
    variance=m*m-(p*moe)**2
    if variance<0:
        variance=m*m+(p*moe)**2
    return round(100*p,2),round(100*sqrt(variance)/total,2)


def main():
    CACHE.mkdir(exist_ok=True)
    DEST.mkdir(parents=True,exist_ok=True)
    age,poverty,income=map(table,['b01001','b17001','b19013'])
    records=[]
    with shapefile.Reader(str(fetch('tracts24.zip',TRACTS))) as src:
        for item in src.iterShapeRecords():
            r=item.record
            if r.COUNTYFP!='121':
                continue
            k=r.GEOID
            geom=shape(transform_geom('EPSG:4269','EPSG:32614',item.shape.__geo_interface__))
            pop,pm=age[k][:2]
            inc,im=income[k][:2]
            pov,pvm=proportion(poverty[k],[2])
            older,om=proportion(age[k],[*range(20,26),*range(44,50)])
            km=r.ALAND/1e6
            row=dict(geoid=k,tract=r.NAME,population=pop,population_moe=pm,
                income=inc if inc>=0 else None,income_moe=im if im>=0 else None,
                poverty=pov,poverty_moe=pvm,older=older,older_moe=om,
                density=round(pop/km),density_moe=round(pm/km))
            records.append((row,geom))
    records.sort(key=lambda pair:pair[0]['geoid'])
    assert len(records)==len(age)==len(poverty)==len(income)==193
    with rasterio.open(OUT/'summer/persistence.tif') as src:
        t=src.transform
        common=src.read(1)!=255
        codes=rasterize(((g,i) for i,(_,g) in enumerate(records,1)),out_shape=src.shape,transform=t,dtype='uint16')
    def read(file):
        with rasterio.open(OUT/file) as f:
            assert f.transform==t and f.shape==codes.shape
            return f.read(1)
    canopy=read('vegetation/canopy-2021.tif')
    a=np.stack([read(f'summer/{y}.tif') for y in range(2022,2026)])
    comparable=common & (canopy<=100)
    order=np.argsort(codes.ravel())
    offsets=np.searchsorted(codes.ravel()[order],np.arange(len(records)+2))
    data=[]
    features=[]
    for i,(row,geom) in enumerate(records,1):
        cells=order[offsets[i]:offsets[i+1]]
        ids=cells[comparable.ravel()[cells]]
        if not len(ids): raise ValueError(row)
        values=a.reshape(4,-1)[:,ids]
        annual=np.median(values,axis=1)
        row.update(cells=int(len(ids)),coverage=round(100*len(ids)/len(cells),1),
                   heat=round(float(np.median(annual)),2),canopy=round(float(canopy.ravel()[ids].mean()),2))
        for y,v in enumerate(annual,2022):
            row['summer_'+str(y)]=round(float(v),2)
        features.append(dict(type='Feature',properties=row,geometry=transform_geom(32614,4326,mapping(geom),precision=6)))
        rings=[]
        simple=geom.simplify(9)
        for poly in getattr(simple,'geoms',[simple]):
            for ring in [poly.exterior,*poly.interiors]:
                rings.append([[round(q,1) for q in ~t*(x,y)] for x,y in ring.coords])
        data.append(dict(row,rings=rings))
    rows=[r for r,g in records]
    with (DEST/'tracts.csv').open('w',newline='') as out:
        writer=csv.DictWriter(out,fieldnames=list(rows[0]),lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    (DEST/'tracts.geojson').write_text(json.dumps(dict(type='FeatureCollection',features=features),separators=(',',':')))
    stats={}
    def compare(group,field):
        ranked=sorted([r for r in group if r[field]!=None],key=lambda r:r[field])
        n=len(ranked)//4
        def summarize(part):
            return {k:round(float(np.median([r[k] for r in part])),2) for k in [field,'heat','canopy']}
        return dict(n=n,low=summarize(ranked[:n]),high=summarize(ranked[-n:]))
    for key in ['poverty','income','older','density']:
        stats[key]=compare(rows,key)
    strict=[r for r in rows if r['coverage']>=70 and r['poverty_moe']<=5]
    stats['sensitivity']=compare(strict,'poverty')
    stats['sensitivity']['eligible']=len(strict)
    (DEST/'summary.json').write_text(json.dumps(stats,indent=2))
    (OUT.parent/'docs/community.js').write_text('const community='+json.dumps(dict(stats=stats,tracts=data),separators=(',',':'),allow_nan=False)+';\n')
    print(stats)
    print('ranges',[(k,min(r[k] for r in rows),max(r[k] for r in rows)) for k in ['coverage','poverty','density','population','older']])

if __name__=='__main__':
    main()
