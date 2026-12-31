"""樹木: 写真で暗い緑に写る所(草地・田を除く)に置く"""
from common import *
rng=np.random.default_rng(5)
def feat(C): l=C.mean(2);return l,(2*C[...,1]-C[...,0]-C[...,2])/(l+12)
def place(k,P,cell,foot):
    b=BOX[k][0];sh=P.shape[:2];res=(b[2]-b[0])/sh[1];l,e=feat(P);r=max(1,int(1.6/res));lb=box(l,r);eb=box(e,r);sd=np.sqrt(np.maximum(box(l*l,2*r)-box(l,2*r)**2,0))
    wa=up(np.load(O+f'wa_{k}.npy').astype('f4'),sh)>.3
    ok=(eb>.115)&(lb<(108 if k=='core' else 88))&(sd>(7.5 if k=='core' else 5))&~wa&(box(foot.astype('f4'),1)<.25)
    ok&=box(ok.astype('f4'),4*r)>(.30 if k=='core' else .4)                       # まとまりのない点は除く
    s=box(l,r)+rng.random(sh)*8;s[~ok]=-1;h,w=sh[0]//cell,sh[1]//cell;K=s[:h*cell,:w*cell].reshape(h,cell,w,cell).transpose(0,2,1,3).reshape(h,w,-1);m=K.argmax(2);g=K.max(2)>0;i,j=np.nonzero(g);m=m[g];y=i*cell+m//cell;x=j*cell+m%cell
    dens=blur(ok.astype('f4'),int(8/res))[y,x];col=np.stack([box(P[...,c],r) for c in range(3)],2)[y,x];return b[0]+(x+.5)*res,b[3]-(y+.5)*res,dens,col
Z=np.load(O+'bld.npz');v,off=Z['v'],Z['off'];rings=[[v[off[i]:off[i+1]]] for i in range(len(off)-1)]
P=down(np.load(O+'p_core.npy',mmap_mode='r'),2);xc,yc,dc,cc=place('core',P,7,fill(rings,P.shape[:2],BOX['core'][0]))
P=np.load(O+'b_mid.npy').astype('f4');xm,ym,dm,cm=place('mid',P,6,fill(rings,P.shape[:2],BOX['mid'][0]))
k=((abs(xm)>1680)|(abs(ym)>1540))&(abs(xm)<4700)&(abs(ym)<4300);xm,ym,dm,cm=xm[k],ym[k],dm[k],cm[k];n=min(len(xm),75000);print('候補 中心',len(xc),'周辺',len(xm));p=rng.permutation(len(xm))[:n];xm,ym,dm,cm=xm[p],ym[p],dm[p],cm[p]
X=np.r_[xc,xm];Y=np.r_[yc,ym];d=np.r_[dc,dm];C=np.r_[cc,cm]/255;f=np.r_[np.ones(len(xc)),np.full(len(xm),2.0)];Hc,Hm=np.load(B+'h_core.npy'),np.load(B+'h_mid.npy');co=(abs(X)<1680)&(abs(Y)<1540)
Zz=np.where(co,bil(Hc,(X+1680)/5+.5,(1540-Y)/5+.5),bil(Hm,(X+8000)/25+.5,(8000-Y)/25+.5));rad=(1.9+2.4*d)*f*rng.uniform(.8,1.25,len(X));ht=(4.2+8*d)*rng.uniform(.8,1.25,len(X))
g=C.mean(1,keepdims=True);C=np.clip(g,.16,.36)*np.array([.86,1.10,.62])*.6+C*np.array([.92,1.,.75])*.4
np.save(B+'trees.npy',np.stack([X,Y,Zz,rad,ht,*C.T],1).astype('f4'));print('樹木',len(X))
A=np.load(O+'p_core.npy')[::5,::5].copy();s=A.shape[1]/3360;i=((1540-yc)*s).astype(int).clip(0,A.shape[0]-1);j=((xc+1680)*s).astype(int).clip(0,A.shape[1]-1);A[i,j]=(255,40,40);write(LK+'look_trees.jpg',A)
