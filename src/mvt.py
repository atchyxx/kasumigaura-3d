"""ベクトルタイル(MVT)の最小の読み取り"""
import gzip,struct
def _v(b,i):
    r=s=0
    while True:
        c=b[i];i+=1;r|=(c&127)<<s;s+=7
        if c<128: return r,i
def _f(b):
    i=0
    while i<len(b):
        k,i=_v(b,i);t=k&7
        if t==0: v,i=_v(b,i)
        elif t==2: n,i=_v(b,i);v=b[i:i+n];i+=n
        elif t==5: v=b[i:i+4];i+=4
        else: v=b[i:i+8];i+=8
        yield k>>3,v
def _pk(b):
    i=0;o=[]
    while i<len(b): v,i=_v(b,i);o.append(v)
    return o
zz=lambda n:(n>>1)^-(n&1)
def _val(b):
    for k,v in _f(b):
        if k==1: return v.decode()
        if k==2: return struct.unpack('<f',v)[0]
        if k==3: return struct.unpack('<d',v)[0]
        if k==6: return zz(v)
        return v
def geom(g):
    x=y=i=0;P=[];c=[]
    while i<len(g):
        cmd=g[i]&7;n=g[i]>>3;i+=1
        if cmd==7: P.append((c,True));c=[];continue
        for _ in range(n):
            if cmd==1 and c: P.append((c,False));c=[]
            x+=zz(g[i]);y+=zz(g[i+1]);i+=2;c.append((x,y))
    if c: P.append((c,False))
    return P
def read(path,want=None):
    """{層: (extent, [(種類, 属性, [(点列, 閉じ)])])}"""
    b=open(path,'rb').read()
    if b[:2]==b'\x1f\x8b': b=gzip.decompress(b)
    out={}
    for k,l in _f(b):
        if k!=3: continue
        name='';K=[];V=[];F=[];ext=4096
        for a,v in _f(l):
            if a==1: name=v.decode()
            elif a==2: F.append(v)
            elif a==3: K.append(v.decode())
            elif a==4: V.append(_val(v))
            elif a==5: ext=v
        if want and name not in want: continue
        R=[]
        for f in F:
            t=0;tg=[];g=[]
            for a,v in _f(f):
                if a==2: tg=_pk(v)
                elif a==3: t=v
                elif a==4: g=_pk(v)
            R.append((t,{K[i]:V[j] for i,j in zip(tg[::2],tg[1::2])},geom(g)))
        out[name]=(ext,R)
    return out
