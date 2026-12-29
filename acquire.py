from concurrent.futures import ThreadPoolExecutor
from urban import *
from time import sleep
def process(day):
    for i in range(3):
        try:
            preview(day,items[day],geometry)
            return
        except Exception as e:
            print(day,type(e).__name__,str(e)[:65],flush=True)
            sleep(2)
if __name__=='__main__':
    CACHE.mkdir(exist_ok=True)
    OUT.mkdir(exist_ok=True)
    geometry,items=inventory()
    with ThreadPoolExecutor(6) as pool:
        list(pool.map(process,sorted([d for d in items if d!='2022-07-15' and 0<=items[d]['properties']['eo:cloud_cover']<=10],key=lambda k:items[k]['properties']['eo:cloud_cover'])))
