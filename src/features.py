"""水面・建物・橋と高架・樹木・街灯の部品を作り、Blender が読む形にまとめる"""
from common import *
rng=np.random.default_rng(7);LAKE=.2
b0,st0,_,_=BOX['core'];b1,st1,_,_=BOX['mid']
Hs={k:np.nan_to_num(np.load(O+f'h_{k}.npy'),nan=0.) for k in BOX}
def at_(A,b,x,y): return bil(A,(np.asarray(x)-b[0])/(b[2]-b[0])*A.shape[1],(b[3]-np.asarray(y))/(b[3]-b[1])*A.shape[0])
def gridv(k,x,y): b,s,_,_=BOX[k];return bil(Hs[k],(np.asarray(x)-b[0])/s+.5,(b[3]-np.asarray(y))/s+.5)
def H(x,y): x=np.asarray(x,float);y=np.asarray(y,float);return np.where((x>b0[0])&(x<b0[2])&(y>b0[1])&(y<b0[3]),gridv('core',x,y),gridv('mid',x,y))
# --- 水面: 地形を水の高さにそろえ、水の範囲を画像にする
for k in BOX:
    b,s,(w,h),_=BOX[k];W=np.load(O+f'wa_{k}.npy').astype('f4');hh,ww=Hs[k].shape;X,Y=np.meshgrid(b[0]+np.arange(ww)*s,b[3]-np.arange(hh)*s);m=at_(blur(W,1),b,X,Y)
    wet=m>.35;E=np.where(wet,Hs[k],1e9)
    for _ in range({'core':14,'mid':6,'far':3}[k]):   # 水面は近くの一番低い水面にそろえる(岸や橋の高さを拾わない)
        P=np.pad(E,1,constant_values=1e9);E=np.where(wet,np.minimum.reduce([P[1+i:P.shape[0]-1+i,1+j:P.shape[1]-1+j] for i in(-1,0,1) for j in(-1,0,1)]),1e9)
    # 湖とつながる川・水路(標高データは堤防の高さで埋まっている)は湖面から緩やかに上げる
    di=lambda M,n:M if n==0 else di(np.logical_or.reduce([np.pad(M,1)[1+i:M.shape[0]+1+i,1+j:M.shape[1]+1+j] for i in(-1,0,1) for j in(-1,0,1)]),n-1)
    go=di(wet,2 if k=='core' else 1)&(Hs[k]<{'core':7,'mid':7,'far':5}[k]);C=wet&(Hs[k]<.4);n0=-1
    for _ in range(4000):
        C=di(C,1)&go;n1=C.sum()
        if n1==n0: break
        n0=n1
    lv=LAKE+np.maximum(0,np.hypot(X,Y)-2600)*.0006;E=np.where(C,np.minimum(E,lv),E)
    Hs[k]=np.where(wet,np.where(E<LAKE+.1,LAKE,E),np.where(Hs[k]<LAKE+.35,LAKE+.35,Hs[k])).astype('f4')
    if k=='core':   # 岸の段々をならす
        bd=di(wet,3)&~wet
        for _ in range(3): Hs[k]=np.where(bd,np.maximum(blur(Hs[k],1),LAKE+.2),Hs[k]).astype('f4');np.save(B+f'h_{k}.npy',Hs[k])
    t={'core':2048,'mid':4096,'far':3060}[k];write(B+f'water_{k}.png',(np.clip(blur(W,1) if k!='far' else blur(W,0),0,1)*255).astype('u1')) if k!='mid' else write(B+'water_mid.png',(W*255).astype('u1'))
Pc=np.load(O+'p_core.npy',mmap_mode='r');
def tone(P,w=1.):   # 草の青みを抑える
    o=np.empty(P.shape,'u1')
    def f(i):
        q=P[i:i+512].astype('f4');g=q.mean(2);e=np.clip((2*q[...,1]-q[...,0]-q[...,2])/(g+12)/.22,0,1)[...,None]*(w if np.isscalar(w) else w[i:i+512,:,None]);o[i:i+512]=np.clip(q*(1-e*np.array([.04,.13,.30],'f4')),0,255)
    with ThreadPoolExecutor(6) as ex: list(ex.map(f,range(0,P.shape[0],512)))
    return o
Pc=tone(np.asarray(Pc));np.save(O+'t_core.npy',Pc);write(B+'core.jpg',Pc,91);Pm=np.load(O+'b_mid.npy');q=(np.arange(8192)+.5)/8192*16000-8000;Pm=tone(Pm,np.clip((4600-np.hypot(q[None],q[:,None]))/2400,0,1).astype('f4'));np.save(O+'t_mid.npy',Pm);write(B+'mid.jpg',Pm,89);write(B+'far.jpg',np.load(O+'b_far.npy'),90)
c1=down(np.asarray(Pc),2);c2=down(Pm,2)
def colr(x,y):
    a=np.stack([at_(c1[...,i],b0,x,y) for i in range(3)],-1);q=np.stack([at_(c2[...,i],b1,x,y) for i in range(3)],-1);return np.where(((abs(np.asarray(x))<1670)&(abs(np.asarray(y))<1530))[...,None],a,q)
# --- 建物
Z=np.load(O+'bld.npz');v,off,cut,meta=Z['v'],Z['off'],Z['cut'],Z['meta'];RV=[];QV=[];QC=[];WV=[];WC=[];WU=[]     # 屋根(写真) 屋根(色) 壁
wallp=np.array([(.78,.75,.69),(.84,.83,.80),(.68,.63,.55),(.62,.58,.52),(.80,.76,.66),(.55,.52,.48),(.86,.85,.83),(.58,.48,.40)]);bigp=np.array([(.80,.79,.75),(.72,.70,.66),(.66,.60,.52),(.84,.83,.81),(.60,.59,.58)])
def back(T,d=.12):   # 裏面(少し離して重なりを防ぐ)
    n=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]);n/=np.linalg.norm(n,axis=1)[:,None]+1e-9;return T[:,::-1]-n[:,None]*d
def ear(p):
    n=len(p);I=list(range(n));T=[];g=0
    cr=lambda a,b_,c:(b_[0]-a[0])*(c[1]-a[1])-(b_[1]-a[1])*(c[0]-a[0])
    while len(I)>3 and g<2*n:
        ok=False
        for k in range(len(I)):
            a,b_,c=I[k-1],I[k],I[(k+1)%len(I)];A,B_,C=p[a],p[b_],p[c]
            if cr(A,B_,C)<=1e-9: continue
            q=p[[i for i in I if i not in(a,b_,c)]]
            if len(q) and ((cr(A,B_,q.T)>=0)&(cr(B_,C,q.T)>=0)&(cr(C,A,q.T)>=0)).any(): continue
            T.append((a,b_,c));I.pop(k);ok=True;break
        g+=1
        if not ok: I.pop(int(np.argmin([abs(cr(p[I[k-1]],p[I[k]],p[I[(k+1)%len(I)]])) for k in range(len(I))])))
    if len(I)==3: T.append(tuple(I))
    return T
def wall(P2,z0,z1,c,win,cutm=None,pw=2.6):   # 反時計回りの輪郭 → 外向きの壁
    n=len(P2);A=P2;Bq=np.roll(P2,-1,0);l=np.linalg.norm(Bq-A,axis=1);keep=l>.05
    if cutm is not None: keep&=~cutm
    A,Bq,l=A[keep],Bq[keep],l[keep];m=len(A)
    if not m: return
    z1=np.broadcast_to(z1,m);a0=np.c_[A,np.full(m,z0)];b_0=np.c_[Bq,np.full(m,z0)];a1=np.c_[A,z1];b_1=np.c_[Bq,z1]
    WV.append(np.stack([np.stack([a0,b_0,b_1],1),np.stack([a0,b_1,a1],1)],1).reshape(-1,3,3));WC.append(np.repeat([c],2*m,0))
    if win:
        nb=np.maximum(np.round(l/pw),1)*2.6;zo=np.zeros(m);h=z1-z0-win;U=np.stack([np.stack([np.c_[zo,zo-win],np.c_[nb,zo-win],np.c_[nb,h]],1),np.stack([np.c_[zo,zo-win],np.c_[nb,h],np.c_[zo,h]],1)],1).reshape(-1,3,2);WU.append(U+1e-3)
    else: WU.append(np.zeros((2*m,3,2)))
cen=np.array([v[off[i]:off[i+1]].mean(0) for i in range(len(meta))]);inb=(abs(cen[:,0])<4050)&(abs(cen[:,1])<3560);gz=np.full(len(meta),1e9)
inb&=~((abs(cen[:,0]-777)<14)&(abs(cen[:,1]+1437)<14))   # 風車の土台は別に作る
k_=(abs(cen[:,0]-776)<25)&(abs(cen[:,1]+1248)<25)&(meta[:,2]>1000);meta[k_,0]=8.5   # 公園の施設は低層(写真の影が短い)
hv=H(v[:,0],v[:,1]);gz=np.minimum.reduceat(hv,off[:-1]);gid=meta[:,3];CL=colr(cen[:,0],cen[:,1])/255
print('建物の数(切れ端含む)',inb.sum());ng=0
for i in np.flatnonzero(inb):
    p=v[off[i]:off[i+1]];h,kind,ar,g,code=meta[i];cm=cut[off[i]:off[i+1]];z0=gz[i]-1.;zb=gz[i];core=abs(cen[i,0])<1660 and abs(cen[i,1])<1520;rs=np.random.default_rng(int(g));jit=.88+.24*rs.random();e=np.roll(p,-1,0)-p;l=np.linalg.norm(e,axis=1);k=l.argmax();t=e[k]/l[k];n=np.array([-t[1],t[0]]);q=np.stack([p@t,p@n],1);lo,hi=q.min(0),q.max(0);d=hi-lo;fillr=abs(np.sum(p[:,0]*np.roll(p[:,1],-1)-p[:,1]*np.roll(p[:,0],-1)))/2/max(d[0]*d[1],1e-6)
    lift=0. if cm.any() else None;wc=(wallp[int(g)%8] if kind==0 else bigp[int(g)%5] if kind==1 else np.array([.52,.52,.52]))*jit;rf=np.clip(CL[i],.10,.80);rl=rf.mean()
    if not core: rf=rf*.45+np.array([(.27,.28,.31),(.36,.33,.31),(.22,.24,.28),(.40,.27,.22),(.45,.46,.47)])[int(g)%5]*.55
    if lift is None and kind==0 and ar<420 and fillr>.62 and min(d)>2.2:   # 切妻・寄棟
        if d[0]<d[1]: t,n=n,-t;q=np.stack([p@t,p@n],1);lo,hi=q.min(0),q.max(0);d=hi-lo
        c=(lo+hi)/2;a,w=d/2;pt=lambda s,r,z:np.r_[t*(c[0]+s)+n*(c[1]+r),z];ov=.45;rise=.42*w+.25;ev=zb+h-rise*.55;top=ev+rise;hip=rs.random()<.45;x=a-(w*.9 if hip and a>w*1.05 else 0);x=max(x,.2)
        rect=np.array([pt(-a,-w,0)[:2],pt(a,-w,0)[:2],pt(a,w,0)[:2],pt(-a,w,0)[:2]]);wall(rect,z0,ev+(0 if hip else .02),wc,1.,None,3.9)
        ze=ev-ov*rise/w;E_=[pt(-a-ov,-w-ov,ze),pt(a+ov,-w-ov,ze),pt(a+ov,w+ov,ze),pt(-a-ov,w+ov,ze)];xr=x if hip and x<a else a+ov;R1,R2=pt(-xr,0,top),pt(xr,0,top);T=[[E_[0],E_[1],R2],[E_[0],R2,R1],[E_[2],E_[3],R1],[E_[2],R1,R2]]
        if hip and x<a: T+=[[E_[1],E_[2],R2],[E_[3],E_[0],R1]]
        else:
            WV.append(np.array([[pt(a,-w,ev),pt(a,w,ev),pt(a,0,top)],[pt(-a,w,ev),pt(-a,-w,ev),pt(-a,0,top)]]));WC.append(np.repeat([wc],2,0));WU.append(np.zeros((2,3,2)))
        T=np.array(T);ng+=1
    else:
        T=ear(p)
        if not T: continue
        T=np.array([[np.r_[p[j],zb+h] for j in tr] for tr in T]);wall(p,z0,zb+h,wc,0. if kind==2 else 1.,cm)
        if kind==1 and core and ar>150: wall(p,zb+h,zb+h+.9,wc*.95,0.,cm);wall(p[::-1],zb+h,zb+h+.9,wc*.8,0.,None)
    if core: RV.append(T)
    else: QV.append(T);QC.append(np.repeat([rf],len(T),0))
print('切妻・寄棟',ng)
def boxy(P2,z0,z1,c,win=0.): P2=np.array(P2,float);wall(P2,z0,z1,c,win);m=[np.r_[q,z1] for q in P2];QV.append(np.array([[m[0],m[i],m[i+1]] for i in range(1,len(m)-1)]));QC.append(np.repeat([np.array(c)*.8],len(m)-2,0))
def ccw(p): p=np.array(p,float);return p if np.sum(p[:,0]*np.roll(p[:,1],-1)-p[:,1]*np.roll(p[:,0],-1))>0 else p[::-1]
# 駅前の高層棟(位置と形は写真、高さは影の長さから)
tw=ccw([(-764,334),(-722,322),(-730,284),(-773,296)]);boxy(tw,H(-745,310)-1,H(-745,310)+108,(.80,.76,.70),1.);boxy((tw-tw.mean(0))*.45+tw.mean(0),H(-745,310)+107,H(-745,310)+113,(.70,.68,.64))
# 霞ヶ浦総合公園の風車
wx,wy=775,-1435;z=float(H(wx,wy));an=np.arange(8)*np.pi/4+np.pi/8;ring=lambda r:np.c_[wx+r*np.cos(an),wy+r*np.sin(an)]
boxy(ring(7.5),z-1,z+4.5,(.62,.42,.32),1.)
for q in range(8):
    A0,A1=ring(5.2),ring(3.4);j=(q+1)%8;a=[np.r_[A0[q],z+4.5],np.r_[A0[j],z+4.5],np.r_[A1[j],z+18],np.r_[A1[q],z+18]];WV.append(np.array([[a[0],a[1],a[2]],[a[0],a[2],a[3]]]));WC.append(np.repeat([(.40,.30,.24)],2,0));WU.append(np.zeros((2,3,2)));QV.append(np.array([[np.r_[A1[q],z+18],np.r_[A1[j],z+18],[wx,wy,z+22]]]));QC.append(np.array([(.25,.17,.13)]))
hub=np.array([wx+4.6,wy,z+18.5])   # 羽根は湖(東)向き
for q in range(4):
    a=np.pi/4+q*np.pi/2+.2;u=np.array([0,np.cos(a),np.sin(a)]);w=np.array([0,-np.sin(a),np.cos(a)]);p=[hub+u*1.5-w*.2,hub+u*11.5-w*.2,hub+u*11.5+w*1.9,hub+u*1.5+w*1.9];t_=np.array([[p[0],p[1],p[2]],[p[0],p[2],p[3]]]);QV+=[t_,back(t_)];QC+=[np.repeat([(.90,.88,.84)],2,0)]*2
# 帆引き船(演出): 湖に3そう
for bx,by,a in((1130,-610,.62),(1050,-190,.55),(820,120,.6)):
    t=np.array([np.cos(a),np.sin(a)]);n=np.array([-t[1],t[0]]);hull=[np.array([bx,by])+t*x+n*y for x,y in((-6.5,-.8),(-3,-1.2),(3,-1.2),(8,0),(3,1.2),(-3,1.2),(-6.5,.8))];boxy(ccw(hull),LAKE-.2,LAKE+.9,(.45,.33,.22));S=[]
    f=lambda s,h:np.r_[np.array([bx,by])+t*((-8.5+17*s)*(1-.10*(1-h)))+n*(1.6+3.4*np.sin(np.pi*s)*np.sin(np.pi*(.2+.7*h))),LAKE+1.9+10.5*h-.9*np.sin(np.pi*s)*(1-h)]
    def bar(a,b_,w_):   # 帆柱・帆桁・綱
        a,b_=np.array(a,float),np.array(b_,float);d=(b_-a)/np.linalg.norm(b_-a);e1=np.cross(d,[.3,.2,.9]);e1/=np.linalg.norm(e1);e2=np.cross(d,e1);c_=[e1,e2,-e1,-e2]
        for q in range(4): u,w=c_[q]*w_,c_[(q+1)%4]*w_;add_q=np.array([[a+u,a+w,b_+w],[a+u,b_+w,b_+u]]);QV.append(add_q);QC.append(np.repeat([(.34,.25,.17)],2,0))
    bar([bx,by,LAKE+.5],[bx,by,LAKE+13.2],.13);bar(f(0,1),f(1,1),.12)
    for x_ in(0,1): bar(f(x_,0),np.r_[np.array([bx,by])+t*(-6.3+13.9*x_),LAKE+.9],.04);bar([bx,by,LAKE+13.1],f(x_,1),.04)
    for i in range(8):
        for j in range(5): p=[f(i/8,j/5),f((i+1)/8,j/5),f((i+1)/8,(j+1)/5),f(i/8,(j+1)/5)];S+=[[p[0],p[1],p[2]],[p[0],p[2],p[3]]]
    S=np.array(S);QV+=[S,back(S,.04)];QC+=[np.full((len(S),3),.93)]*2
# --- 橋と高架(道路・線路の「橋・高架」)
WD={'3m未満':2.6,'3m-5.5m未満':4.6,'5.5m-13m未満':9.5,'13m-19.5m未満':16.,'19.5m以上':22.};RD=features(16,'RdCL');seg=[]
for ty,a,rs,_,_ in RD:
    if a['vt_code'] in(2703,2713,2723): seg+=[(r,WD.get(a.get('vt_rnkwidth'),5)+1,0) for r in rs if len(r)>1]
for ty,a,rs,_,_ in features(16,'RailCL'):
    if a.get('vt_railstate')=='橋・高架': seg+=[(r,11,1) for r in rs if len(r)>1]
key=lambda p:(round(p[0]/1.5),round(p[1]/1.5));N={}
def node(p):
    k=key(p)
    for i in(-1,0,1):
        for j in(-1,0,1):
            if (k[0]+i,k[1]+j) in N: return N[k[0]+i,k[1]+j]
    N[k]=len(N);return N[k]
E=[(node(r[0]),node(r[-1])) for r,_,_ in seg];LN=[np.hypot(*np.diff(r,axis=0).T).sum() for r,_,_ in seg];nn=len(N);deg=np.bincount(np.array(E).ravel(),minlength=nn);pos=np.zeros((nn,2))
for (i,j),(r,_,_) in zip(E,seg): pos[i]=r[0];pos[j]=r[-1]
comp=np.arange(nn)
for _ in range(nn):
    c0=comp.copy()
    for i,j in E: m=min(comp[i],comp[j]);comp[i]=comp[j]=m
    if (c0==comp).all(): break
clen=np.zeros(nn)
for (i,j),l in zip(E,LN): clen[comp[i]]+=l
dist=np.where(deg==1,0.,1e9)
for _ in range(400):
    c0=dist.copy()
    for (i,j),l in zip(E,LN): dist[i]=min(dist[i],dist[j]+l);dist[j]=min(dist[j],dist[i]+l)
    if (c0==dist).all(): break
gh=H(pos[:,0],pos[:,1]);nd=0
def quad(a,b_,c,d): return np.array([[a,b_,c],[a,c,d]])
def add(q,c): WV.append(q);WC.append(np.repeat([c],len(q),0));WU.append(np.zeros((len(q),3,2)))
for (i,j),(r,w,rail),L in zip(E,seg,LN):
    if abs(r).max()>7900 or (w<4 and clen[comp[i]]<45): continue   # 公園の小さな渡り板は省く
    ends=np.flatnonzero((comp==comp[i])&(deg==1));s=np.r_[0,np.cumsum(np.hypot(*np.diff(r,axis=0).T))];m=max(2,int(L//12)+1);u=np.unique(np.r_[s,np.linspace(0,L,m)]);x=np.interp(u,s,r[:,0]);y=np.interp(u,s,r[:,1]);de=np.minimum(dist[i]+u,dist[j]+L-u)
    if len(ends): D_=np.hypot(x[:,None]-pos[ends,0],y[:,None]-pos[ends,1])+3;base=((gh[ends]/D_**1.5).sum(1)/(1/D_**1.5).sum(1))
    else: base=H(x,y)
    z=np.maximum(base,H(x,y)+.2)+.35+(np.minimum(7.,np.maximum(0,de-15)*.055) if clen[comp[i]]>260 and not rail else np.minimum(1.,de*.03));z=np.convolve(np.pad(z,2,mode='edge'),np.ones(5)/5,'valid') if len(z)>4 else z;t=np.gradient(np.c_[x,y],axis=0);t/=np.linalg.norm(t,axis=1)[:,None]+1e-9;n=np.c_[-t[:,1],t[:,0]]*w/2;c=(.60,.59,.56);lf=np.c_[x-n[:,0],y-n[:,1],z];rt=np.c_[x+n[:,0],y+n[:,1],z];dn=np.array([0,0,1.2]);up_=np.array([0,0,.9])
    for q in range(len(x)-1):
        top=quad(lf[q],lf[q+1],rt[q+1],rt[q])[:,::-1];QV.append(top);QC.append(np.repeat([(.42,.38,.34) if rail else (.55,.55,.55)],2,0));add(quad(lf[q]-dn,lf[q+1]-dn,rt[q+1]-dn,rt[q]-dn),c)
        for A,s_ in((rt,1),(lf,-1)): f_=quad(A[q]-dn,A[q+1]-dn,A[q+1]+up_,A[q]+up_);add(f_,c);add(back(f_,.25*s_),c)
        if q%2==1 and z[q]-H(x[q],y[q])>2.2:
            o=n[q]*.55;tt=t[q]*.8;P2=ccw([(x[q],y[q])-o-tt,(x[q],y[q])+o-tt,(x[q],y[q])+o+tt,(x[q],y[q])-o+tt]);wall(P2,float(H(x[q],y[q]))-3,z[q]-1.1,c,0.)
    nd+=1
print('橋・高架の区間',nd)
cat=lambda L:np.concatenate(L).astype('f4');np.savez(B+'mesh.npz',rv=cat(RV),qv=cat(QV),qc=cat(QC),wv=cat(WV),wc=cat(WC),wu=cat(WU));print('三角形 屋根(写真)%d 屋根(色)%d 壁%d'%(len(cat(RV)),len(cat(QV)),len(cat(WV))))
# --- 街灯: 実際の道路に沿って並べ、照らされる明るさの図も作る(8.2×7.2km, 4m)
LB=(-4096,-3584,4096,3584);G=np.zeros((1792,2048),'f4');La=[]
for ty,a,rs,_,_ in RD:
    w=WD.get(a.get('vt_rnkwidth'),4.6);cd=a['vt_code']
    if cd in(2721,2723,2731,2733): continue
    big=w>9;gap=24 if w>12 else 28 if big else 46 if w>3 else 95
    for r in rs:
        l=np.hypot(*np.diff(r,axis=0).T);s=np.r_[0,np.cumsum(l)]
        if len(r)<2 or s[-1]<3: continue
        u=np.arange(rng.random()*gap,s[-1],gap);
        if not len(u): continue
        x=np.interp(u,s,r[:,0]);y=np.interp(u,s,r[:,1]);k=np.searchsorted(s,u,'right')-1;k=k.clip(0,len(l)-1);t=(r[k+1]-r[k])/(l[k][:,None]+1e-9);sd=np.where(np.arange(len(u))%2,1,-1)*(w/2+.3);La.append(np.c_[x-t[:,1]*sd,y+t[:,0]*sd,np.full(len(u),6. if cd in(2703,2713) else 0),np.full(len(u),float(big))])
La=np.concatenate(La);La=La[(abs(La[:,0])<4080)&(abs(La[:,1])<3570)];tow=at_(np.load(O+'town.npy'),b1,La[:,0],La[:,1]);La=La[(rng.random(len(La))<.25+.75*tow)|(La[:,3]>0)]
i=((3584-La[:,1])/4).astype(int);j=((La[:,0]+4096)/4).astype(int);np.add.at(G,(i,j),np.where(La[:,3]>0,1.7,.95));Lm=blur(G,1)*9+blur(G,4)*26;print('街灯',len(La),'明るさ 50/90/99%',np.percentile(Lm,[50,90,99]).round(2))
X,Y=np.meshgrid(LB[0]+(np.arange(2048)+.5)*4,LB[3]-(np.arange(1792)+.5)*4);write(B+'night.png',np.stack([np.clip(Lm/2.2,0,1)**.5*255,np.clip(H(X,Y)/50,0,1)*255,np.zeros_like(Lm)],-1).round().astype('u1'))
np.c_[La[:,0],La[:,1],H(La[:,0],La[:,1])+La[:,2]+np.where(La[:,3]>0,8,4.8),La[:,3]].astype('<f4').tofile(B+'lamps.bin')
