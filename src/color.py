"""継ぎはぎの写真: まっすぐ長く続く色の段差だけを勾配から取り除き、ポアソン方程式で画像をつなぎ直す"""
from common import *
def run1(A,r,ax):
    n=A.shape[ax];pad=[(0,0)]*2;pad[ax]=(r+1,r);C=np.cumsum(np.pad(A,pad,mode='reflect'),axis=ax,dtype='f8');return ((np.take(C,np.arange(2*r+1,2*r+1+n),ax)-np.take(C,np.arange(n),ax))/(2*r+1)).astype('f4')
def step(Dv,ax,valid):   # Dv: 軸 1-ax 方向の差分。軸 ax に沿って平均した段差
    m=0
    for r in(18,60):
        q=run1(Dv*valid,r,ax)/np.maximum(run1(valid,r,ax),.2);bg=run1(abs(q),12,1-ax);t=np.where((abs(q)>TH*(1 if r==60 else 1.8))&(abs(q)>1.6*bg),q,0);m=np.where(m==0,t,m) if r==60 else t
    return m
def poisson(gx,gy):
    h,w=gx.shape;d=np.zeros((h,w));d[:,:-1]+=gx[:,:-1];d[:,1:]-=gx[:,:-1];d[:-1]+=gy[:-1];d[1:]-=gy[:-1]
    E=np.concatenate([d,d[:,::-1]],1);E=np.concatenate([E,E[::-1]],0);F=np.fft.rfft2(E);ky=2*np.cos(np.pi*np.fft.fftfreq(2*h)*2)-2;kx=2*np.cos(2*np.pi*np.fft.rfftfreq(2*w))-2;K=ky[:,None]+kx[None];K[0,0]=1;F/=K;F[0,0]=0;return np.fft.irfft2(F,E.shape)[:h,:w]
TH=.028
def main(k):
    P=np.load(O+f'p_{k}.npy');b,_,(w,h),_=BOX[k];S=down(P.astype('f4'),2);wa=up(np.load(O+f'wa_{k}.npy').astype('f4'),S.shape[:2])>.3;bad=S.max(2)<4;v=(~(wa|bad)).astype('f4')
    L=np.log(S+10)
    def one(c):
        I=L[...,c];gx=np.zeros_like(I);gy=np.zeros_like(I);gx[:,:-1]=np.diff(I,axis=1);gy[:-1]=np.diff(I,axis=0);vx=v.copy();vx[:,:-1]*=v[:,1:];vy=v.copy();vy[:-1]*=v[1:]
        for _ in range(2): gx-=step(gx,0,vx);gy-=step(gy,1,vy)
        gx*=vx+.0;gy*=vy   # 水面の中と岸は段差なしとして通す
        N=poisson(gx,gy);return N
    with ThreadPoolExecutor(3) as ex: N=np.stack(list(ex.map(one,range(3))),2)
    H,W=S.shape[:2];x=(b[0]+(np.arange(W)+.5)*(b[2]-b[0])/W)[None];y=(b[3]-(np.arange(H)+.5)*(b[3]-b[1])/H)[:,None];r=3000;c=(abs(x)<r)&(abs(y)<r)&(v>0)
    # 大きな色の傾きをならす。中心の近くは元の写真の色、離れると共通の色へ
    px_=(b[2]-b[0])/W;r=int((1100 if k=='mid' else 1500)/px_);vb=blur(v,r)+1e-4;lp=lambda A:np.stack([blur(A[...,i]*v,r)/vb for i in range(3)],2)
    ln=lp(N.astype('f4'));dist=np.hypot(x,y);wt=np.clip((4600-dist)/2400,0,1);wt=(wt*wt*(3-2*wt))[...,None].astype('f4')
    e=N-ln;lum=e.mean(2);sd=np.sqrt(blur(lum*lum*v,r)/vb)[...,None];e*=np.clip(.30/np.maximum(sd,.05),.6,1.25)*(1-wt)+wt
    Hk=np.load(O+f'h_{k}.npy');Hk=np.nan_to_num(Hk);st=BOX[k][1];gy,gx=np.gradient(Hk,st);sl=up(np.hypot(gx,gy),S.shape[:2]);hh=up(Hk,S.shape[:2])
    base=np.log(np.array([108,111,89],'f4')+10);town=np.log(np.array([131,129,121],'f4')+10);wood=np.log(np.array([58,74,44],'f4')+10);m=np.clip((blur(sl,2)-.10)/.12,0,1)*np.clip((hh-25)/40,0,1)
    tw=up(np.load(O+'town.npy'),(1600,1600));X_,Y_=np.meshgrid((x[0]+8000)/10,(8000-y[:,0])/10);tw=np.where((abs(x)<7900)&(abs(y)<7900),bil(tw,X_,Y_),0)[...,None].astype('f4')
    m=(m*(1-wt[...,0]))[...,None];Q=wt*lp(L)+(1-wt)*((base*(1-tw)+town*tw)*(1-m)+wood*m)+e*(1-.35*m)
    C=np.exp(Q)-10;g=C.mean(2,keepdims=True);ex=np.clip((2*C[...,1:2]-C[...,:1]-C[...,2:])/(g+12)-.02,0,.3)/.3   # 緑は濃く
    C=g+(C-g)*(1+.05*(1-wt));C*=1-(1-wt)*ex*(1-.5*tw)*np.array([.20,.12,.24],'f4');cor=np.log(np.clip(C,1,255)+10)-L;cor=np.where((v>0)[...,None],cor,0).astype('f4')
    big=np.repeat(np.repeat(cor,2,0),2,1)[:h,:w];Z=np.exp(np.log(P[:big.shape[0],:big.shape[1]].astype('f4')+10)+big)-10
    ws=up(blur((~(wa|bad)).astype('f4'),0),Z.shape[:2])[...,None];Z=np.where(ws<.5,np.array([70,92,82],'f4'),Z)   # 水面は1色(反射は描画側でつける)
    Z=np.clip(Z,0,255).astype('u1');np.save(O+f'b_{k}.npy',Z);n=max(1,w//1600);write(LK+f'look_{k}.jpg',Z[::n,::n])
if __name__=='__main__': main(sys.argv[1])
