"""Spatial validation of summer land surface temperature across Denton County."""
import csv
import json
from pathlib import Path

import numpy as np
import rasterio
from rasterio.features import rasterize
from rasterio.warp import transform_geom
from shapely.geometry import shape
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import LinearRegression
from xgboost import XGBRegressor, DMatrix

from urban import CACHE, fetch
from vegetation import align, read
from spatial import weights

OUT = Path('results/model')
URL = 'https://www.mrlc.gov/geoserver/wcs?service=WCS&version=2.0.1&request=GetCoverage&coverageId=mrlc_download__NLCD_2021_Impervious_L48&subset=X(-133000,-73000)&subset=Y(1099000,1156000)&format=image/tiff'
FEATURES = ['ndvi', 'canopy', 'impervious', 'density']
SEED = 48121


def prepare():
    CACHE.mkdir(exist_ok=True)
    fc = json.loads(Path('results/community/tracts.geojson').read_text())
    features = sorted(fc['features'], key=lambda f: f['properties']['geoid'])
    with rasterio.open('results/vegetation/canopy-2021.tif') as ref:
        grid = ref.profile
        canopy = ref.read(1)
        polys = [shape(transform_geom(4326, ref.crs, f['geometry'])) for f in features]
        codes = rasterize([(g,i) for i,g in enumerate(polys,1)], out_shape=ref.shape,
                          transform=ref.transform, dtype='uint16')
    imperv = align(fetch('impervious.tif', URL), grid, canopy=True)
    vegetation = np.stack([read(f'results/vegetation/{y}-ndvi.tif') for y in range(2022,2026)])
    ok = (canopy<=100) & (imperv<=100) & (vegetation.min(axis=0)>=-1)
    rows = []
    for i,f in enumerate(features,1):
        p = f['properties']
        mask = (codes==i) & ok
        if not mask.any():
            raise ValueError('Missing predictors for '+p['geoid'])
        rows.append(dict(geoid=p['geoid'], tract=p['tract'], observed=p['heat'],
                         ndvi=round(float(np.median(np.median(vegetation[:,mask],axis=1))),6),
                         canopy=p['canopy'], impervious=round(float(imperv[mask].mean()),4),
                         density=p['density'], cells=int(mask.sum())))
    return rows,polys


def splits(polys, adjacency, axis):
    centroids = np.array([(p.centroid.x,p.centroid.y) for p in polys])
    for test in np.array_split(np.argsort(centroids[:,axis],kind='stable'),5):
        excluded = adjacency[test].any(axis=0)
        excluded[test] = True
        yield np.flatnonzero(~excluded), test


def scores(y, pred):
    err = y-pred
    return dict(r2=round(float(1-(err@err)/np.sum((y-y.mean())**2)),5),
                mae=round(float(np.abs(err).mean()),5),
                rmse=round(float(np.sqrt(np.mean(err**2))),5))


def evaluate(rows, polys, adjacency, axis):
    x = np.array([[r[k] for k in FEATURES] for r in rows])
    y = np.array([r['observed'] for r in rows])
    pred = {name:np.full(len(y),np.nan) for name in ('mean','linear','forest','xgb')}
    contrib = np.empty((len(y),len(FEATURES)+1))
    folds = []
    for fold,(train,test) in enumerate(splits(polys,adjacency,axis),1):
        if adjacency[np.ix_(train,test)].any() or np.intersect1d(train,test).size:
            raise ValueError('Spatial leakage')
        pred['mean'][test] = y[train].mean()
        models = dict(linear=LinearRegression(),
                      forest=RandomForestRegressor(n_estimators=300,min_samples_leaf=4,
                                                   random_state=SEED,n_jobs=1),
                      xgb=XGBRegressor(n_estimators=120,max_depth=2,learning_rate=.05,
                                       min_child_weight=4,tree_method='hist',random_state=SEED,n_jobs=1))
        for key,m in models.items():
            m.fit(x[train],y[train])
            pred[key][test] = m.predict(x[test])
        contrib[test] = models['xgb'].get_booster().predict(DMatrix(x[test]),pred_contribs=True)
        folds.append(dict(fold=fold,train=len(train),test=len(test),buffer=len(rows)-len(train)-len(test),
                          metrics={k:scores(y[test],v[test]) for k,v in pred.items()}))
        for i in test:
            rows[i]['fold'] = fold
    np.testing.assert_allclose(contrib.sum(axis=1),pred['xgb'],atol=.0001)
    for i,row in enumerate(rows):
        for k,v in pred.items():
            row[k] = round(float(v[i]),6)
        for k,v in zip(FEATURES+['base'],contrib[i]):
            row['shap_'+k] = round(float(v),6)
    return dict(metrics={k:scores(y,v) for k,v in pred.items()},folds=folds,
                importance={k:round(float(v),5) for k,v in zip(FEATURES,np.abs(contrib).mean(axis=0))})


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    rows,polys = prepare()
    adj,_ = weights(polys)
    stats = {}
    predictions = {}
    for axis,name in enumerate(['west_east','south_north']):
        data = [r.copy() for r in rows]
        stats[name] = evaluate(data,polys,adj,axis)
        with (OUT/(name+'.csv')).open('w',newline='') as f:
            writer=csv.DictWriter(f,fieldnames=list(data[0]),lineterminator='\n')
            writer.writeheader()
            writer.writerows(data)
        predictions[name] = {r['geoid']:r for r in data}
        print(name,stats[name]['metrics'],stats[name]['importance'])
    (OUT/'metrics.json').write_text(json.dumps(stats,indent=2,allow_nan=False))
    payload = dict(stats=stats,byId=predictions)
    Path('docs/model-data.js').write_text('const modelData='+json.dumps(payload,separators=(',',':'),allow_nan=False)+';\n')


if __name__=='__main__':
    main()
