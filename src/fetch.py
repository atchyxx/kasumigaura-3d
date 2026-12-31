"""地理院タイル（標高・写真・建物の地図）を必要範囲だけ取得する（合計 LIMIT で停止）"""
import math,os,urllib.request,urllib.error,threading
from concurrent.futures import ThreadPoolExecutor
ROOT=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'data')
CORE=(140.1930,36.0620,140.2310,36.0900); MID=(140.115,36.000,140.309,36.152); WIDE=(140.05,35.90,140.60,36.27)
OUTER=(139.54,35.44,141.05,36.63)   # 湖全体の視点で見える、いちばん外側
TOWN=(140.1665,36.0435,140.2575,36.1085)   # 建物を置く範囲(約8×7km)
LIMIT=150e6; total=0; lock=threading.Lock()
def get(url,path):
    global total
    if not os.path.exists(path):
        if total>LIMIT: raise RuntimeError('LIMIT')
        for i in range(4):
            try:
                b=urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0'}),timeout=60).read(); break
            except urllib.error.HTTPError as e:
                if e.code==404: return None
                if i==3: raise
            except Exception:
                if i==3: raise
        os.makedirs(os.path.dirname(path),exist_ok=True)
        with open(path+'.part','wb') as f: f.write(b)
        os.rename(path+'.part',path)
    with lock: total+=os.path.getsize(path)
    return path
def xy(lon,lat,z):
    n=2**z; return int((lon+180)/360*n),int((1-math.asinh(math.tan(math.radians(lat)))/math.pi)/2*n)
def run(kind,z,box,ext,sub):
    x0,y0=xy(box[0],box[3],z); x1,y1=xy(box[2],box[1],z)
    J=[(f'https://cyberjapandata.gsi.go.jp/xyz/{kind}/{z}/{x}/{y}.{ext}',f'{ROOT}/{sub}/{kind}/{z}/{x}_{y}.{ext}') for x in range(x0,x1+1) for y in range(y0,y1+1)]
    with ThreadPoolExecutor(8) as ex: r=list(ex.map(lambda j:get(*j),J))
    print(f'{kind} z{z}: {len(J)} files, missing {r.count(None)}, total {total/1e6:.1f} MB',flush=True)
if __name__=='__main__':
    run('dem5a_png',15,CORE,'png','dem'); run('dem_png',14,CORE,'png','dem'); run('dem_png',13,WIDE,'png','dem')
    run('optimal_bvmap-v1',16,TOWN,'pbf','map'); run('optimal_bvmap-v1',14,MID,'pbf','map'); run('optimal_bvmap-v1',12,WIDE,'pbf','map')
    run('seamlessphoto',18,CORE,'jpg','photo'); run('seamlessphoto',16,MID,'jpg','photo'); run('seamlessphoto',14,WIDE,'jpg','photo')
    run('optimal_bvmap-v1',10,OUTER,'pbf','map'); run('seamlessphoto',11,OUTER,'jpg','photo')
