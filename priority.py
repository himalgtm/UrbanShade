"""Screen tracts for a field visit using observed heat, survey and land cover data."""
import csv
import json
from pathlib import Path
import numpy as np
import rasterio
from rasterio.features import rasterize
from rasterio.warp import transform_geom
from scipy.ndimage import label
from scipy.stats import rankdata
from urban import CACHE, fetch
from vegetation import align
from model import URL as IMPERVIOUS

OUT = Path('results/priority')
KEYS = ['heat', 'canopy_gap', 'vulnerability', 'density', 'opportunity']
WEIGHTS = {
    'balanced': [30, 25, 20, 15, 10],
    'heat': [45, 25, 10, 10, 10],
    'equity': [20, 15, 40, 15, 10],
}


def screen(cover, paved, trees):
    valid = (trees <= 100) & (paved <= 100) & (cover > 0) & (cover < 255)
    candidates = valid & np.isin(cover, [21,22]) & (paved < 30) & (trees < 10)
    groups, _ = label(candidates)  # four connected cells, across tract boundaries
    keep = candidates & (np.bincount(groups.ravel())[groups] >= 4)
    return np.where(valid, keep, 255).astype('uint8')


def percentile(values):
    return (rankdata(values,method='average')-1)/(len(values)-1)


def score(rows):
    def pct(key):
        return percentile([r[key] for r in rows])
    factors = np.column_stack([pct('heat'), 1-pct('canopy'),
                               (pct('poverty')+pct('older'))/2,
                               pct('density'), pct('opportunity_pct')])
    for r,values in zip(rows,factors):
        for k,v in zip(KEYS,values):
            r[k+'_pctile'] = round(float(v*100),4)
    for name,w in WEIGHTS.items():
        totals = factors @ w
        order = sorted(range(len(rows)),key=lambda i:(-totals[i],rows[i]['geoid']))
        for rank,i in enumerate(order,1):
            rows[i][name+'_score'] = round(float(totals[i]),4)
            rows[i][name+'_rank'] = rank
    for r in rows:
        ranks = [r[k+'_rank'] for k in WEIGHTS]
        r.update(top10_count=sum(x<=10 for x in ranks),best=min(ranks),worst=max(ranks))
    return sorted(rows,key=lambda r:r['balanced_rank'])


def main():
    CACHE.mkdir(exist_ok=True)
    OUT.mkdir(parents=True,exist_ok=True)
    fc=json.loads(Path('results/community/tracts.geojson').read_text())
    with rasterio.open('results/vegetation/canopy-2021.tif') as ref:
        grid=ref.profile
        trees=ref.read(1)
        codes=rasterize(((transform_geom(4326,ref.crs,f['geometry']),i)
                         for i,f in enumerate(fc['features'],1)),out_shape=ref.shape,
                        transform=ref.transform,dtype='uint16')
    cover=align(fetch('cover.tif',IMPERVIOUS.replace('Impervious','Land_Cover')),grid,True)
    paved=align(fetch('impervious.tif',IMPERVIOUS),grid,True)
    mask=screen(cover,paved,trees)
    mask[codes==0]=255
    with rasterio.open(OUT/'screen.tif','w',**grid) as dst:
        dst.write(mask,1)
        dst.set_band_description(1,'2021 screening proxy: 1 review, 0 excluded, 255 unknown')
    n=len(fc['features'])
    counts=np.bincount(codes[mask==1],minlength=n+1)
    totals=np.bincount(codes[mask!=255],minlength=n+1)
    rows=[]
    for i,f in enumerate(fc['features'],1):
        p=f['properties']
        if totals[i]==0:
            raise ValueError('No mapped cells for '+p['geoid'])
        rows.append({**{k:p[k] for k in ('geoid','tract','heat','canopy','poverty','poverty_moe',
                                         'older','older_moe','density','coverage')},
                     'review_cells':int(counts[i]),'mapped_cells':int(totals[i]),
                     'review_ha':round(int(counts[i])*.09,2),
                     'opportunity_pct':round(float(counts[i]/totals[i]*100),5)})
    rows=score(rows)
    lookup={r['geoid']:r for r in rows}
    for f in fc['features']:
        f['properties'].update(lookup[f['properties']['geoid']])
    (OUT/'tracts.geojson').write_text(json.dumps(fc,separators=(',',':'),allow_nan=False))
    with (OUT/'rankings.csv').open('w',newline='') as out:
        writer=csv.DictWriter(out,fieldnames=list(rows[0]),lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    payload=dict(weights=WEIGHTS,keys=KEYS,byId=lookup)
    Path('docs/priority-data.js').write_text('const priorityData='+json.dumps(payload,separators=(',',':'),allow_nan=False)+';\n')
    print('Top ten overlap:',sum(r['top10_count']==3 for r in rows))
    for r in rows[:10]:
        print(*(r[k] for k in ['tract','balanced_score','heat_rank','equity_rank','heat','canopy','review_ha','coverage','poverty_moe']))

if __name__=='__main__':
    main()
