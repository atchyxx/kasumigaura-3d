"""建物の輪郭(地図)を読み、タイルで切れた建物をつなぎ、高さを推定する → bld.npz"""
from common import *
def clip(r,ax,v,sg):
    out=[];n=len(r)
    for i in range(n):
        a,b_=r[i],r[(i+1)%n];ia=sg*(a[ax]-v)>=0;ib=sg*(b_[ax]-v)>=0
        if ia: out.append(a)
        if ia!=ib: t=(v-a[ax])/(b_[ax]-a[ax]);p=a+(b_-a)*t;p[ax]=v;out.append(p)
    return np.array(out)
def area(r): x,y=r[:,0],r[:,1];return .5*np.sum(x*np.roll(y,-1)-y*np.roll(x,-1))
P=[];edge={}
for ty,at,rs,t,ql in features(16,'BldA'):
    if ty!=3: continue
    q=ql[0].astype(float)
    if len(q)>1 and np.allclose(q[0],q[-1]): q=q[:-1]
    for ax,v,sg in((0,0.,1),(0,1.,-1),(1,0.,1),(1,1.,-1)):
        if len(q)<3: break
        q=clip(q,ax,v,sg)
    if len(q)<3: continue
    r=np.stack(ll((q[:,0]+t[0])*256,(q[:,1]+t[1])*256,16),1);ar=area(r)
    if abs(ar)<4: continue
    if ar<0: r=r[::-1];q=q[::-1]
    i=len(P);cut=np.zeros(len(r),bool)
    for k in range(len(q)):
        a,b_=q[k],q[(k+1)%len(q)]
        for ax in(0,1):
            for v in(0.,1.):
                if a[ax]==v and b_[ax]==v: cut[k]=True;edge.setdefault((ax,t[ax]+v,t[1-ax]),[]).append((min(a[1-ax],b_[1-ax]),max(a[1-ax],b_[1-ax]),i))
    P.append((r,at['vt_code'],abs(ar),cut))
par=list(range(len(P)))
def find(a):
    while par[a]!=a: par[a]=par[par[a]];a=par[a]
    return a
for L in edge.values():
    for i in range(len(L)):
        for j in range(i):
            if min(L[i][1],L[j][1])-max(L[i][0],L[j][0])>.002: par[find(L[i][2])]=find(L[j][2])
G={}
for i in range(len(P)): G.setdefault(find(i),[]).append(i)
print('建物',len(G),'切れ端',len(P))
# --- 高さ: ビルは影の長さ(中心部のみ)、ほかは種類と広さ
C=np.load(O+'p_core.npy',mmap_mode='r');lum=down(np.asarray(C),2).mean(2);res=3360/lum.shape[1]
def L_(x,y): return lum[((1540-y)/res).astype(int).clip(0,lum.shape[0]-1),((x+1680)/res).astype(int).clip(0,lum.shape[1]-1)]
foot=fill([[p[0]] for p in P if abs(p[0][:,0]).max()<1760 and abs(p[0][:,1]).max()<1620],lum.shape,BOX['core'][0])
def northpts(r,d):   # 影の側を向いた辺の点
    e=np.roll(r,-1,0)-r;n=np.stack([e[:,1],-e[:,0]],1);l=np.linalg.norm(e,axis=1)+1e-9;ok=(n@d)/l>.45;o=[]
    for a,v,k in zip(r[ok],e[ok],l[ok]): m=max(2,int(k/1.2));o.append(a+v*((np.arange(m)+.5)/m)[:,None])
    return np.concatenate(o) if o else np.zeros((0,2))
big=[g for g in G.values() if P[g[0]][1]==3102 and sum(P[i][2] for i in g)>180 and abs(np.mean(P[g[0]][0],0)[0])<1580 and abs(np.mean(P[g[0]][0],0)[1])<1440]
best=None
for az in range(-60,61,6):
    d=np.array([math.sin(math.radians(az)),math.cos(math.radians(az))]);v=[]
    for g in big[:400]:
        q=np.concatenate([northpts(P[i][0],d) for i in g])
        if len(q): v.append(L_(*(q+d*2.5).T).mean())
    m=np.mean(v)
    if best is None or m<best[0]: best=(m,az,d)
print('影の向き(北から東へ)',best[1],'明るさ %.0f'%best[0]);d=best[2]
TAN=2.6;hs={}
for g in big:
    q=np.concatenate([northpts(P[i][0],d) for i in g])
    if len(q)<5: continue
    n=0;miss=0
    for k in range(1,60):
        p=q+d*k*.8;f=foot[((1540-p[:,1])/res).astype(int).clip(0,foot.shape[0]-1),((p[:,0]+1680)/res).astype(int).clip(0,foot.shape[1]-1)];p=p[~f]
        if len(p)<4: break
        if (L_(*p.T)<82).mean()>.5: n=k;miss=0
        else:
            miss+=1
            if miss>2: break
    hs[g[0]]=n*.8*TAN
v=np.array(list(hs.values()));print('ビル',len(v),'影からの高さ 10/50/90/最大',np.percentile(v,[10,50,90,100]).round(1))
rng=np.random.default_rng(4);X=[];off=[0];cut=[];meta=[]
for g in G.values():
    ar=sum(P[i][2] for i in g);c=P[g[0]][1];sq=math.sqrt(ar);u=rng.random()
    if c in(3111,3112): h=3.2+.03*sq+u;kind=2
    elif c==3102:
        base=min(6.5+.22*sq,16)*(.8+.5*u);s_=hs.get(g[0],0);h=float(np.clip(s_,base*.75,115)) if s_>0 else base;kind=1
    else: h=(2.6+u*.6) if ar<28 else (4.2+2.6*u if ar<60 else 5.8+1.6*u if ar<260 else min(7+.10*sq,11));kind=0
    for i in g: X.append(P[i][0]);cut.append(P[i][3]);off.append(off[-1]+len(P[i][0]));meta.append((h,kind,ar,g[0]%65521,c))
np.savez(O+'bld.npz',v=np.concatenate(X),off=np.array(off),cut=np.concatenate(cut),meta=np.array(meta))
m=np.array(meta);o=np.argsort(-m[:,0])[:14];print('高い建物',[(round(m[i,0]),*np.round(X[i].mean(0)).astype(int).tolist()) for i in o])
