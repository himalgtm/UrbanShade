"""Permutation tests on the UrbanShade tract heat metric. Run from the project root."""
import csv
import json
from pathlib import Path

import numpy as np
from shapely.geometry import shape

ROOT = Path('results/spatial')
SEED = 48121
DRAWS = 99999


def weights(polygons):
    n = len(polygons)
    queen = np.zeros((n,n))
    rook = np.zeros_like(queen)
    for i, a in enumerate(polygons):
        if not a.is_valid:
            raise ValueError('Invalid tract geometry')
        for j, b in enumerate(polygons[:i]):
            if a.touches(b):
                queen[i,j] = queen[j,i] = 1
                if a.intersection(b).length > 0:
                    rook[i,j] = rook[j,i] = 1
            elif a.intersects(b):
                raise ValueError('Overlapping tracts')
    return queen, rook


def bh(p):
    order = np.argsort(p)
    ranked = np.asarray(p)[order] * len(p) / np.arange(1,len(p)+1)
    adjusted = np.empty_like(ranked)
    adjusted[order] = np.minimum(1, np.minimum.accumulate(ranked[::-1])[::-1])
    return adjusted


def analyze(values, w, draws=DRAWS):
    n = len(values)
    degree = w.sum(axis=1)
    if np.any(degree==0) or np.any(degree>=n-1) or np.std(values)==0:
        raise ValueError('Undefined statistic for this graph or data')
    z = np.asarray(values) - np.mean(values)
    factor = n / (w.sum() * (z @ z))
    denom = z.std() * np.sqrt((degree+1)*(n-degree-1)/(n-1))
    lag = w @ z
    moran = (z @ lag)*factor
    gi = (lag+z)/denom
    global_extreme = 0
    local_extreme = np.zeros(n,dtype=int)
    rng = np.random.default_rng(SEED)
    for start in range(0,draws,512):
        trials = rng.permuted(np.tile(z,(min(512,draws-start),1)),axis=1)
        neighbors = trials @ w.T
        simulated = np.sum(trials*neighbors,axis=1)*factor
        global_extreme += np.count_nonzero(simulated >= moran-1e-12)
        local_extreme += (np.abs(trials+neighbors) >= np.abs(z+lag)-1e-10).sum(axis=0)
    p = (1+local_extreme)/(draws+1)
    q = bh(p)
    labels = np.where(q<=.05,np.where(gi>0,'hot','cold'),'neutral')
    summary = dict(moran=round(float(moran),6),p=(global_extreme+1)/(draws+1),
                   edges=int(w.sum()/2),hot=int(sum(labels=='hot')),cold=int(sum(labels=='cold')),
                   neutral=int(sum(labels=='neutral')))
    rows = [dict(neighbors=int(degree[i]),gi_z=round(float(gi[i]),5),p=float(p[i]),
                 q=round(float(q[i]),7),cluster=str(labels[i])) for i in range(n)]
    return summary,rows


def main():
    ROOT.mkdir(parents=True,exist_ok=True)
    fc = json.loads(Path('results/community/tracts.geojson').read_text())
    features = sorted(fc['features'],key=lambda f:f['properties']['geoid'])
    values = np.array([f['properties']['heat'] for f in features])
    queen,rook = weights([shape(f['geometry']) for f in features])
    primary,rows = analyze(values,queen)
    alternative,check = analyze(values,rook)
    meta = dict(n=len(values),seed=SEED,permutations=DRAWS,queen=primary,rook=alternative,
                agreement=sum(a['cluster']==b['cluster'] for a,b in zip(rows,check)))
    import rasterio
    from rasterio.warp import transform_geom
    with rasterio.open('results/summer/persistence.tif') as ref:
        inverse = ~ref.transform
        crs = ref.crs
    lookup = {}
    for i,f in enumerate(features):
        props = f['properties']
        info = {**rows[i],'rook_cluster':check[i]['cluster'],'rook_q':check[i]['q']}
        center = shape(transform_geom(4326,crs,f['geometry'])).representative_point()
        lookup[props['geoid']] = dict(info,focus=list(inverse*(center.x,center.y)),
                                       rook_z=check[i]['gi_z'],rook_neighbors=check[i]['neighbors'])
        props.update(info)
        rows[i] = {k:props[k] for k in ['geoid','tract','heat','canopy','coverage',*info]}
    with (ROOT/'clusters.csv').open('w',newline='') as out:
        writer=csv.DictWriter(out,fieldnames=list(rows[0]),lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    (ROOT/'clusters.geojson').write_text(json.dumps(fc,separators=(',',':')))
    (ROOT/'summary.json').write_text(json.dumps(meta,indent=2))
    Path('docs/clusters.js').write_text('const clusters='+json.dumps(dict(meta=meta,byId=lookup),allow_nan=False,separators=(',',':'))+';\n')
    print(meta)


if __name__=='__main__':
    main()
