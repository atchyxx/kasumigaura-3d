"""湖全体の夜景用: 市街地の広がり(衛星写真の灰色)と幹線道路。water_far / water_wide に入れる(赤=水面, 緑=道路, 青=市街地)"""
from common import *
W=R+'/web/data/'
def lines(z,shape,b,code):
    L=np.zeros(shape,'f4');sx=shape[1]/(b[2]-b[0]);sy=shape[0]/(b[3]-b[1])
    for ty,at,rs,_,_ in features(z,'RdCL'):
        k=code(at)
        for q in rs:
            if len(q)<2: continue
            u=(q[:,0]-b[0])*sx;v=(b[3]-q[:,1])*sy
            for i in range(len(u)-1):
                n=max(1,int(max(abs(u[i+1]-u[i]),abs(v[i+1]-v[i]))+1));t=(np.arange(n)+.5)/n;c=(u[i]+(u[i+1]-u[i])*t).astype(int);r=(v[i]+(v[i+1]-v[i])*t).astype(int);m=(c>=0)&(r>=0)&(c<shape[1])&(r<shape[0]);L[r[m],c[m]]=np.maximum(L[r[m],c[m]],k)
    return L
A,V,x0,y0=mosaic(D+'photo/seamlessphoto/11','jpg')
def save(k,z,b):
    p=W+f'water_{k}.png';wet=read(p)[...,0];h,w=wet.shape;X,Y=np.meshgrid(b[0]+(np.arange(w//2)+.5)*(b[2]-b[0])/(w//2),b[3]-(np.arange(h//2)+.5)*(b[3]-b[1])/(h//2));u,v=px(X,Y,11);P=bil(A,u-x0,v-y0)
    m=down(wet.astype('f4'),2)>60;r=max(1,round(130/((b[2]-b[0])/(w//2))));land=blur((~m).astype('f4'),r)+1e-3      # 水面を除いてならす
    T=np.clip((blur(np.where(m,0,np.minimum(P[...,0],P[...,2])),r)/land-84)/42,0,1);T=up(T,(h,w));print(k,'市街地',(T>.5).mean().round(3))
    L=lines(z,(h,w),b,lambda a:{'高速自動車国道等':.5,'国道':1.,'都道府県道':.7}.get(a.get('vt_rdctg'),.45));L[wet>100]=0;L=L*(.2+.8*T)
    write(p,np.stack([wet,(L*255).round().astype('u1'),((T*31).round()*8).clip(0,255).astype('u1')],2));n=max(1,w//1500);write(LK+f'look_glow_{k}.png',(np.clip(T*.6+L,0,1)*255).astype('u1')[::n,::n])
save('far',12,BOX['far'][0]);save('wide',10,(-59000,-69000,74000,60000))
