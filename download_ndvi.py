from urban import *
from concurrent.futures import ThreadPoolExecutor
import time
def get(task):
    day,key=task
    name=day+'_'+key+'.tif'
    for i in range(3):
        try:
            if not (CACHE/name).exists():
                token=requests.get(PC+'/sas/v1/token/landsateuwest/landsat-c2',timeout=30).json()['token']
                fetch(name,items[day]['assets'][key]['href']+'?'+token)
            print(name,flush=True)
            return True
        except Exception as e:
            print(name,type(e).__name__,flush=True)
            time.sleep(3)
    return False
if __name__=='__main__':
    CACHE.mkdir(exist_ok=True)
    _,items=inventory()
    years=json.loads((OUT/'summer/summary.json').read_text())['years']
    tasks=[(day,key) for y in years[::-1] for day in y['dates'] for key in ('red','nir08','qa_pixel','qa_radsat')]
    with ThreadPoolExecutor(8) as pool:
        if not all(list(pool.map(get,tasks))): sys.exit('Some bands failed. Retry the download.')
