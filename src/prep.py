"""標高・写真・水面を平面座標の格子にそろえる"""
from common import *
def dem():
    S=[]
    for k,z in(('dem5a_png',15),('dem_png',14),('dem_png',13)):
        A,V,x,y=mosaic(D+f'dem/{k}/{z}','png');H=dec(A);H[~V]=np.nan;S.append((H,x,y,z));print(k,z,'欠測',np.isnan(H).mean().round(3),np.nanmin(H),np.nanmax(H))
    return S
def sample(S,X,Y):
    out=np.full(X.shape,np.nan,'f4')
    for H,x,y,z in S:
        u,v=px(X,Y,z);u-=x;v-=y;ok=(u>1)&(v>1)&(u<H.shape[1]-1)&(v<H.shape[0]-1);out=np.where(np.isnan(out)&ok,bil(H,u,v),out)
    return out
def photo(k):
    b,_,(w,h),z=BOX[k];A,V,x0,y0=mosaic(D+f'photo/seamlessphoto/{z}','jpg');out=np.zeros((h,w,3),'u1');x=b[0]+(np.arange(w)+.5)*(b[2]-b[0])/w;step=(b[2]-b[0])/w;res=156543.03*math.cos(math.radians(LAT0))/2**z
    if step>res*1.5: A=np.stack([box(A[...,c].astype('f4'),1) for c in range(3)],2).astype('u1')
    def row(j):
        y=b[3]-(np.arange(j,min(j+256,h))+.5)*(b[3]-b[1])/h;X,Y=np.meshgrid(x,y);u,v=px(X,Y,z);out[j:j+256]=bil(A,u-x0,v-y0).round()
    with ThreadPoolExecutor(6) as ex: list(ex.map(row,range(0,h,256)))
    np.save(O+f'p_{k}.npy',out);n=max(1,w//1600);write(LK+f'look_{k}.jpg',out[::n,::n])
if __name__=='__main__':
    if sys.argv[1]=='photo': photo(sys.argv[2]);sys.exit()
    S=dem()
    for k,z in(('core',16),('mid',14),('far',12)):
        b,st,(w,h),_=BOX[k];x=np.arange(b[0],b[2]+.1,st);y=np.arange(b[3],b[1]-.1,-st);H=sample(S if k=='core' else S[1:] if k=='mid' else S[2:],*np.meshgrid(x,y)).astype('f4');np.save(O+f'h_{k}.npy',H)
        W=fill([r for t,at,r,_,_ in features(z,'WA') if t==3],(h//2,w//2),b);np.save(O+f'wa_{k}.npy',W)
        q=bil(np.nan_to_num(W.astype('f4')),*np.meshgrid((x-b[0])/(b[2]-b[0])*W.shape[1],(b[3]-y)/(b[3]-b[1])*W.shape[0]))>.9
        print(k,H.shape,'標高 %.1f..%.1f 欠測%.3f'%(np.nanmin(H),np.nanmax(H),np.isnan(H).mean()),'水面%.3f 水面の標高'%W.mean(),np.nanpercentile(H[q],[1,10,50,90,99]).round(2),'水面の欠測',np.isnan(H[q]).mean().round(3))
        n=max(1,W.shape[1]//1200);write(LK+f'look_wa_{k}.png',(W[::n,::n]*255).astype('u1'))
    # 市街地らしさ: 10m 格子に道路の点を打ち、広がりの密度を取る
    T=np.zeros((1600,1600),'f4')
    for ty,at,rs,_,_ in features(14,'RdCL'):
        for q in rs:
            if len(q)<2: continue
            d=np.hypot(*np.diff(q,axis=0).T)
            for a_,b_,l in zip(q,q[1:],d): t=(np.arange(max(1,int(l/10)))+.5)[:,None]/max(1,int(l/10));z=a_+(b_-a_)*t;i=((8000-z[:,1])/10).astype(int);j=((z[:,0]+8000)/10).astype(int);k=(i>=0)&(j>=0)&(i<1600)&(j<1600);T[i[k],j[k]]=1
    T=blur(T,18);np.save(O+'town.npy',np.clip((T-.10)/.14,0,1));print('市街地',np.percentile(T,[10,50,90]).round(3))
