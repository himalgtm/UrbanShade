"""Rebuild the v1.0 figure and descriptive cross-tabulation from saved GIS outputs."""
import csv
import json
from pathlib import Path
import numpy as np
import rasterio
from rasterio.features import rasterize
from rasterio.warp import transform_geom

RESULT = Path('results')
DOCS = Path('docs')


def calculate():
    meta = json.loads((RESULT/'summer/summary.json').read_text())
    features = json.loads((RESULT/'priority/tracts.geojson').read_text())['features']
    with rasterio.open(RESULT/'summer/persistence.tif') as src:
        heat = src.read(1)
        shapes = [transform_geom(4326, src.crs, f['geometry']) for f in features]
        zones = rasterize(((g,i) for i,g in enumerate(shapes,1)),
                          out_shape=src.shape, transform=src.transform)
        assert src.res == (30,30) and src.nodata == 255
    valid = heat <= 4
    assert np.bincount(heat[valid]).tolist() == meta['histogram']
    mapped = np.bincount(zones[valid], minlength=len(features)+1)
    hot = np.bincount(zones[heat == 4], minlength=len(features)+1)
    rows = []
    for i,f in enumerate(features,1):
        p = f['properties']
        rows.append(dict(geoid=p['geoid'], tract=p['tract'], balanced=p['balanced_rank'],
                         heat=p['heat_rank'], equity=p['equity_rank'], stable=int(p['top10_count']==3),
                         mapped=int(mapped[i]), recurring=int(hot[i]),
                         recurring_pct=round(100*int(hot[i])/int(mapped[i]),3)))
    return meta, heat, zones, rows


def figure(meta, heat, zones, rows):
    import matplotlib.pyplot as plt
    import matplotlib.patheffects as pe
    from matplotlib.colors import ListedColormap
    from matplotlib.patches import Rectangle
    ink = '#182e29'
    green = '#145a48'
    warm = ['#e8ece6','#e6d199','#e59a53','#c95228','#781c25']
    fig = plt.figure(figsize=(12,8.6), facecolor='white')
    def note(x,y,s,size=10,color=ink,serif=False):
        fig.text(x,y,s,fontsize=size,color=color,family='serif' if serif else 'sans-serif')
    note(.045,.946,'UrbanShade',15,green,True)
    note(.698,.947,'Denton County, Texas    /    2022–2025',10)
    note(.045,.881,'Recurring summer heat and tree planting priorities',23,ink,True)
    note(.045,.816,'Summers in the hottest 10%',14,ink,True)
    note(.537,.816,'Six tracts in all three top tens',14,ink,True)
    for i,c in enumerate(warm):
        x=.045+i*.058
        fig.add_artist(Rectangle((x,.773),.023,.017,transform=fig.transFigure,color=c))
        note(x+.029,.773,str(i),9)
    note(.344,.773,'White = no estimate',9)
    note(.537,.773,'Southeast detail. Numbers show rank under balanced weights.',10)
    left=fig.add_axes([.045,.174,.42,.578])
    right=fig.add_axes([.537,.174,.42,.578])
    left.imshow(np.ma.masked_equal(heat,255),cmap=ListedColormap(warm),vmin=0,vmax=4,interpolation='nearest')
    left.add_patch(Rectangle((1160,1090),580,580,fill=False,lw=1,ec=green,ls='--'))
    left.set(xlim=(-20,1760),ylim=(1690,-20))
    for name in ['Denton','Sanger','Pilot Point','Justin','Lewisville','Little Elm']:
        u,v=meta['places'][name]
        x,y=u*heat.shape[1],v*heat.shape[0]
        left.plot(x,y,'o',ms=3,color=ink)
        left.text(x,y-18,name,ha='center',color=ink,fontsize=8.5,
                  path_effects=[pe.withStroke(linewidth=2.5,foreground='white')])
    colors=['white']+[green if r['stable'] else '#e7ede8' for r in rows]
    right.imshow(zones,cmap=ListedColormap(colors),vmin=0,vmax=len(rows),interpolation='nearest')
    edge=np.zeros_like(zones,dtype=bool)
    edge[1:,:]|=zones[1:,:]!=zones[:-1,:]
    edge[:,1:]|=zones[:,1:]!=zones[:,:-1]
    right.imshow(np.ma.masked_equal(edge,False),cmap=ListedColormap(['#a6b8ad']),interpolation='nearest')
    right.set(xlim=(1160,1740),ylim=(1670,1090))
    for i,r in enumerate(rows,1):
        if r['stable']:
            y,x=np.where(zones==i)
            j=np.argmin((x-x.mean())**2+(y-y.mean())**2)
            right.text(x[j],y[j],str(r['balanced']),ha='center',va='center',color='white',weight='bold',
                       fontsize=8,path_effects=[pe.withStroke(linewidth=2,foreground=green)])
    for ax,length,span in [(left,10,1780),(right,3,580)]:
        ax.axis('off')
        end=.01+length*1000/30/span
        ax.plot([.01,end],[.019,.019],lw=1.3,color=ink,transform=ax.transAxes)
        ax.text(end+.012,.012,str(length)+' km',fontsize=8,transform=ax.transAxes,color=ink)
    note(.045,.137,'Each summer uses its own countywide surface temperature threshold.',9)
    note(.045,.113,'Only cells observed in all four summers enter the comparison.',9)
    stable=sorted((r for r in rows if r['stable']),key=lambda r:r['balanced'])
    for i in range(2):
        note(.537,.137-.024*i,'       '.join(f"#{r['balanced']}   Tract {r['tract']}" for r in stable[i*3:i*3+3]),9)
    note(.045,.054,'Landsat 8–9   /   NLCD and USFS canopy 2021   /   ACS 2020–24   /   TIGER/Line 2024',8.5)
    note(.753,.054,'North up   ·   UTM zone 14N',8.5)
    for ext in ['png','pdf']:
        fig.savefig(DOCS/('urban-shade.'+ext),dpi=300,metadata={'Creator':'UrbanShade'})
    plt.close(fig)


if __name__=='__main__':
    data=calculate()
    with (RESULT/'priority/recurrence.csv').open('w',newline='') as out:
        writer=csv.DictWriter(out,fieldnames=list(data[-1][0]),lineterminator='\n')
        writer.writeheader()
        writer.writerows(sorted(data[-1],key=lambda r:r['balanced']))
    figure(*data)
