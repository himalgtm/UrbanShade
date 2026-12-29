import json
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
import rasterio as rio
from rasterio.plot import plotting_extent
from rasterio.warp import transform_geom
from shapely.geometry import shape

s=json.load(open('results/2025-07-31.json'))
with rio.open('results/2025-07-31.tif') as src:
    arr=src.read(1,masked=True)
    bounds=plotting_extent(src)
    county=shape(transform_geom('EPSG:4326',src.crs,json.load(open('results/Denton.geojson'))['geometry']))
ink='#152f38'
fig=plt.figure(figsize=(9,10.4),facecolor='#f8f7f1')
def label(x,y,text,size,bold=False,color=ink):
    fig.text(x,y,text,fontsize=size,weight='bold' if bold else 'normal',color=color)
label(.068,.947,'URBANSHADE     /     DENTON COUNTY, TX                                      01    •    PILOT',11,True,'#176d68')
label(.065,.892,'Land surface temperature',29,True)
label(.068,.856,'31 July 2025     /     12:02 PM CDT     /     Landsat 8                                      N ↑',13)
ax=fig.add_axes([.066,.203,.868,.63])
ax.axis('off')
cmap=LinearSegmentedColormap.from_list('heat',['#143e63','#198584','#a7d4b0','#ffdf88','#ed8246','#b13b3f','#581b3b'])
img=ax.imshow(arr,extent=bounds,cmap=cmap,vmin=36,vmax=60,interpolation='nearest')
ax.plot(*county.exterior.xy,color=ink,lw=.7)
ax.set_xlim(bounds[:2]);ax.set_ylim(bounds[2:])
bar=fig.colorbar(img,cax=fig.add_axes([.07,.166,.86,.018]),orientation='horizontal',extend='both',ticks=range(36,61,4))
bar.outline.set_visible(False)
bar.ax.tick_params(length=0,pad=6,colors=ink)
bar.ax.set_xticklabels([str(i)+'°C' for i in range(36,61,4)])
label(.068,.096,f"Median across retained pixels   {s['p05_median_p95_C'][1]:.1f}°C      /      {s['retained_pct']}% of county pixels retained",12,True)
label(.068,.065,'Blank areas include water and excluded pixels. This single overpass measures surfaces, not air.',10)
label(.068,.036,'USGS Landsat Collection 2 Level-2 ST_B10  •  Census 2024 county boundary  •  UTM 14N',9,False,'#47626b')
fig.savefig('results/UrbanShade.png',dpi=200)
