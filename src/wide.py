"""いちばん外側(約130km四方)の写真と水面。色は far.jpg に合わせる → web/data/wide.jpg, water_wide.png"""
from common import *
b=(-59000,-69000,74000,60000);w=2660;h=2580;st=50.;W=R+'/web/data/'
A,V,x0,y0=mosaic(D+'photo/seamlessphoto/11','jpg');X,Y=np.meshgrid(b[0]+(np.arange(w)+.5)*st,b[3]-(np.arange(h)+.5)*st);u,v=px(X,Y,11)
P=bil(A,u-x0,v-y0).astype('f4');print('写真の欠け',1-V.mean())
M=fill([r for t,at,r,_,_ in features(10,'WA') if t==3],(h,w),b);print('水面',M.mean())
F=read(W+'far.jpg').astype('f4');fb=BOX['far'][0];ix=(X>fb[0]+500)&(X<fb[2]-500)&(Y>fb[1]+500)&(Y<fb[3]-500)&~M
G=np.stack([blur(F[...,c],2) for c in range(3)],2);q=bil(G,(X[ix]-fb[0])/(fb[2]-fb[0])*F.shape[1],(fb[3]-Y[ix])/(fb[3]-fb[1])*F.shape[0]);p=P[ix];print('元',p.mean(0),p.std(0),'目標',q.mean(0),q.std(0))
P=np.clip((P-p.mean(0))/p.std(0)*np.minimum(q.std(0),p.std(0)*1.6)+q.mean(0),0,255);P[M]=(70,92,82)
write(W+'wide.jpg',P.round().astype('u1'),88);write(W+'water_wide.png',(blur(M.astype('f4'),0)*255).round().astype('u1'));write(LK+'look_wide.jpg',P[::2,::2].astype('u1'))
