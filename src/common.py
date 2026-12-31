"""共通: 座標変換、画像の読み書き、地図の図形。原点は土浦港の近く、x=東 y=北 (m)"""
import numpy as np,json,os,math,sys,glob
from concurrent.futures import ThreadPoolExecutor
import OpenImageIO as oiio
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import mvt
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));D=R+'/data/';O=D+'conv/';B=D+'build/';LK=R+'/build/'
for q in(O,B,LK): os.makedirs(q,exist_ok=True)
LON0,LAT0=140.212,36.076;a=6378137.;f=1/298.257222101;e2=f*(2-f);s=math.sin(math.radians(LAT0))
N0=a/math.sqrt(1-e2*s*s);M0=a*(1-e2)/(1-e2*s*s)**1.5
#       範囲(m)                    標高の間隔  写真の大きさ(幅,高さ) 写真のズーム
BOX={'core':((-1680,-1540,1680,1540),5,(8192,7510),18),'mid':((-8000,-8000,8000,8000),25,(8192,8192),16),'far':((-14400,-19200,34560,21120),80,(6120,5040),14)}
def read(p): return oiio.ImageBuf(p).get_pixels(oiio.UINT8)[...,:3]
def write(p,A,q=92):
    A=np.ascontiguousarray(A);A=A if A.ndim>2 else A[...,None].repeat(3,2);sp=oiio.ImageSpec(A.shape[1],A.shape[0],A.shape[2],oiio.UINT8);sp.attribute('CompressionQuality',q)
    o=oiio.ImageOutput.create(p);o.open(p,sp);o.write_image(A);o.close()
def px(x,y,z):
    lon=LON0+np.degrees(x/(N0*math.cos(math.radians(LAT0))));lat=np.radians(LAT0+np.degrees(y/M0));n=256*2**z
    return (lon+180)/360*n,(1-np.arcsinh(np.tan(lat))/np.pi)/2*n
def ll(px_,py_,z):   # タイル画素 → 平面座標
    n=256*2**z;lon=px_/n*360-180;lat=np.degrees(np.arctan(np.sinh(np.pi*(1-2*py_/n))));return np.radians(lon-LON0)*N0*math.cos(math.radians(LAT0)),np.radians(lat-LAT0)*M0
def mosaic(folder,ext):
    F=[q for q in os.listdir(folder) if q.endswith(ext)];T=[tuple(map(int,q[:-4].split('_'))) for q in F]
    x0=min(t[0] for t in T);y0=min(t[1] for t in T);w=max(t[0] for t in T)-x0+1;h=max(t[1] for t in T)-y0+1
    A=np.zeros((h*256,w*256,3),'u1');V=np.zeros((h*256,w*256),bool)
    def one(k): t=T[k];r=(t[1]-y0)*256;c=(t[0]-x0)*256;A[r:r+256,c:c+256]=read(folder+'/'+F[k]);V[r:r+256,c:c+256]=True
    with ThreadPoolExecutor(8) as ex: list(ex.map(one,range(len(F))))
    return A,V,x0*256,y0*256
def bil(A,u,v):
    u=np.clip(u-.5,0,A.shape[1]-1.001);v=np.clip(v-.5,0,A.shape[0]-1.001);i=u.astype(int);j=v.astype(int);fu=u-i;fv=v-j
    if A.ndim>2: fu=fu[...,None];fv=fv[...,None]
    return (A[j,i]*(1-fu)+A[j,i+1]*fu)*(1-fv)+(A[j+1,i]*(1-fu)+A[j+1,i+1]*fu)*fv
def dec(A):
    q=A[...,0].astype('i4')*65536+A[...,1].astype('i4')*256+A[...,2];h=np.where(q<2**23,q*.01,(q-2**24)*.01).astype('f4');h[q==2**23]=np.nan;return h
def box(A,r):
    for ax in(0,1):
        n=A.shape[ax];pad=[(0,0)]*A.ndim;pad[ax]=(r+1,r);C=np.cumsum(np.pad(A,pad,mode='edge'),axis=ax,dtype='f8');A=(np.take(C,np.arange(2*r+1,2*r+1+n),ax)-np.take(C,np.arange(n),ax))/(2*r+1)
    return A.astype('f4')
blur=lambda A,r:box(box(A,r),r)
def down(A,k): h,w=A.shape[0]//k*k,A.shape[1]//k*k;return A[:h,:w].reshape(h//k,k,w//k,k,*A.shape[2:]).mean((1,3),dtype='f4')
def up(A,shape):
    y=(np.arange(shape[0])+.5)*A.shape[0]/shape[0];x=(np.arange(shape[1])+.5)*A.shape[1]/shape[1];X,Y=np.meshgrid(x,y);return bil(A,X,Y).astype('f4')
def fill(polys,shape,b):
    """多角形をまとめて塗る(環ごとに偶奇)。polys=[[環(N,2),..],..] 平面座標"""
    M=np.zeros(shape,bool);sx=shape[1]/(b[2]-b[0]);sy=shape[0]/(b[3]-b[1])
    for rings in polys:
        E=[]
        for p in rings: q=np.c_[(p[:,0]-b[0])*sx,(b[3]-p[:,1])*sy];E.append(np.c_[q,np.roll(q,-1,0)])
        E=np.concatenate(E);y0=max(0,math.ceil(min(E[:,1].min(),E[:,3].min())-.5));y1=min(shape[0]-1,math.floor(max(E[:,1].max(),E[:,3].max())-.5))
        if E[:,0].max()<0 or E[:,0].min()>shape[1]: continue
        for r in range(y0,y1+1):
            y=r+.5;m=(E[:,1]<=y)!=(E[:,3]<=y)
            if not m.any(): continue
            e=E[m];c=np.sort(e[:,0]+(y-e[:,1])/(e[:,3]-e[:,1])*(e[:,2]-e[:,0]))
            for l,h in zip(c[::2],c[1::2]): M[r,max(0,math.ceil(l-.5)):max(0,math.floor(h-.5)+1)]=True
    return M
def features(z,layer):
    """[(種類, 属性, [環(N,2) 平面座標], タイル, [環 タイル内座標 0..1])]"""
    out=[]
    for p in glob.glob(D+f'map/optimal_bvmap-v1/{z}/*.pbf'):
        t=tuple(map(int,os.path.basename(p)[:-4].split('_')));e,F=mvt.read(p,{layer}).get(layer,(4096,[]))
        for ty,at,g in F:
            q=[np.array(c,float)/e for c,_ in g];out.append((ty,at,[np.stack(ll((r[:,0]+t[0])*256,(r[:,1]+t[1])*256,z),1) for r in q],t,q))
    return out
