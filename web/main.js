import * as THREE from 'three';
import {OrbitControls} from 'three/addons/controls/OrbitControls.js';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {DRACOLoader} from 'three/addons/loaders/DRACOLoader.js';
import {Sky} from 'three/addons/objects/Sky.js';
import * as Night from './night.js';

const $=s=>document.querySelector(s), V=(x,y,z)=>new THREE.Vector3(x,z,-y); // 東, 北, 高さ(m) → three
// かすみは色調変換の前に、距離に応じて重ねる
THREE.ShaderChunk.fog_fragment='';
THREE.ShaderChunk.tonemapping_fragment=`#ifdef USE_FOG
 gl_FragColor.rgb=mix(gl_FragColor.rgb,fogColor,1.-exp(-vFogDepth*fogDensity-pow(vFogDepth/68000.,3.)/(1.+max(0.,cameraPosition.y-10000.)/5000.)));
#endif
`+THREE.ShaderChunk.tonemapping_fragment;

const R=new THREE.WebGLRenderer({antialias:true,logarithmicDepthBuffer:false,powerPreference:'high-performance'});
R.setPixelRatio(Math.min(devicePixelRatio,1.5));R.toneMapping=THREE.ACESFilmicToneMapping;R.toneMappingExposure=.34;R.shadowMap.enabled=true;R.shadowMap.type=THREE.PCFShadowMap;R.shadowMap.autoUpdate=false;
document.body.prepend(R.domElement);
const scene=new THREE.Scene(),cam=new THREE.PerspectiveCamera(42,1,8,150000);scene.fog=new THREE.FogExp2(0xaab4c0,1/27000);
const ctl=new OrbitControls(cam,R.domElement);Object.assign(ctl,{enableDamping:true,dampingFactor:.06,maxPolarAngle:1.53,minDistance:60,maxDistance:60000,zoomToCursor:true});

// ---- 光と空
const sun=new THREE.DirectionalLight(0xffffff,3),amb=new THREE.HemisphereLight(0xbfd4ee,0x5a5a48,.6);scene.add(sun,sun.target,amb);
sun.castShadow=true;sun.shadow.mapSize.setScalar(Math.min(8192,R.capabilities.maxTextureSize));Object.assign(sun.shadow.camera,{left:-2300,right:2300,top:1750,bottom:-1750,near:100,far:9000});sun.shadow.bias=-.0004;sun.shadow.normalBias=1.2;
const sky=new Sky();sky.scale.setScalar(60000);scene.add(sky,Night.dome);const su=sky.material.uniforms;su.cloudCoverage.value=.26;su.cloudDensity.value=.35;
const pm=new THREE.PMREMGenerator(R),envScene=new THREE.Scene(),probe=new THREE.WebGLRenderTarget(16,4,{type:THREE.FloatType}),pcam=new THREE.PerspectiveCamera(4,4,1,40000);let envRT;
const night={value:0},clock={value:0},dark={value:0},dir=new THREE.Vector3();
function setTime(h){
  const D=Math.PI/180,dec=16.3*D,lat=36.08*D,H=(h+.407-12)*15*D; // 5月上旬の太陽
  const el=Math.asin(Math.sin(lat)*Math.sin(dec)+Math.cos(lat)*Math.cos(dec)*Math.cos(H)),az=Math.atan2(Math.sin(H),Math.cos(H)*Math.sin(lat)-Math.tan(dec)*Math.cos(lat))+Math.PI;
  dir.set(Math.sin(az)*Math.cos(el),Math.sin(el),-Math.cos(az)*Math.cos(el));su.sunPosition.value.copy(dir);
  const e=el/D,up=THREE.MathUtils.smoothstep(e,-1,9),low=1-THREE.MathUtils.smoothstep(e,2,26);
  sun.position.copy(dir).multiplyScalar(4500);sun.position.y=Math.max(sun.position.y,150);sun.intensity=13.5*up;sun.color.setRGB(1,.90-.36*low,.78-.56*low);
  night.value=1-THREE.MathUtils.smoothstep(e,-3,5);scene.environmentIntensity=.6;amb.intensity=.25*night.value+.05;amb.color.setRGB(.62+.1*low,.76-.08*low,1);
  // 空の色から環境光と、かすみの色を作る
  sky.position.set(0,0,0);sky.visible=true;const old=R.getRenderTarget(),tm=R.toneMapping;R.toneMapping=THREE.NoToneMapping;su.showSunDisc.value=0;envScene.add(sky);
  envRT?.dispose();envRT=pm.fromScene(envScene,0,1,40000);scene.environment=envRT.texture;
  const buf=new Float32Array(16*4*4),c=[0,0,0],g=[0,0,0];let n=0;for(const a of[.4,2.,3.5,5.1]){pcam.position.set(0,0,0);pcam.lookAt(Math.sin(a),.05,Math.cos(a));R.setRenderTarget(probe);R.render(envScene,pcam);R.readRenderTargetPixels(probe,0,0,16,4,buf);const m=[0,0,0];for(let i=0;i<buf.length;i+=4){m[0]+=buf[i]/64;m[1]+=buf[i+1]/64;m[2]+=buf[i+2]/64;c[0]+=buf[i];c[1]+=buf[i+1];c[2]+=buf[i+2];n++;}for(let k=0;k<3;k++)g[k]+=Math.log(Math.max(m[k],1e-5));}
  // 高い所から見渡すとき用: 方角ごとの地平線の色(夕日の側と反対側で大きく違うため)
  const ring=[];for(let q=0;q<12;q++){const a=q*Math.PI/6;pcam.position.set(0,0,0);pcam.lookAt(Math.sin(a),.05,Math.cos(a));R.setRenderTarget(probe);R.render(envScene,pcam);R.readRenderTargetPixels(probe,0,0,16,4,buf);const m=[0,0,0];for(let i=0;i<buf.length;i+=4)for(let k=0;k<3;k++)m[k]+=Math.min(buf[i+k],40)/64;ring.push(new THREE.Color(...m));}
  R.setRenderTarget(old);R.toneMapping=tm;su.showSunDisc.value=1;scene.add(sky);scene.fog.color.setRGB(c[0]/n,c[1]/n,c[2]/n).multiplyScalar(.7);
  scene.fog.color.setRGB(...g.map(v=>Math.exp(v/4))).multiplyScalar(.7);
  const L=Math.exp((g[0]+g[1]+g[2])/12),ex=.34*Math.min(4+10*THREE.MathUtils.smoothstep(e,-3,.5),Math.max(1,Math.pow(2.0/Math.max(L,1e-3),.8)))*(1-.42*THREE.MathUtils.smoothstep(e,-2.5,1)*(1-THREE.MathUtils.smoothstep(e,5,16)))*(1-.14*THREE.MathUtils.smoothstep(e,35,60));R.toneMappingExposure=ex;night.value*=.34/ex*2.2;
  // 日没後: 太陽の代わりに弱い月明かり、空の残照を足す。画面上の明るさをそろえるため露出で割る
  const S=THREE.MathUtils.smoothstep,moon=1-S(e,-9,-3),tw=S(e,-14,-1)*(1-S(e,-1,3)),dk=1-S(e,-6,1);dark.value=dk;lampsOn=Night.update(e,ex,dir)>.02;if(lamps)lamps.visible=lampsOn;
  if(e<-1.5){sun.position.set(2600,3300,2300);sun.intensity=.55*moon/ex;sun.color.setRGB(.55,.70,1);}
  amb.intensity=amb.intensity*(1-dk)+dk*(.30+.55*tw)/ex;amb.color.lerp(new THREE.Color(.42,.52,.95),dk);amb.groundColor.set(0x5a5a48).lerp(new THREE.Color(.16,.13,.12),dk);
  scene.fog.color.lerp(new THREE.Color(.0065+.075*tw,.0078+.050*tw,.0140+.075*tw).multiplyScalar(1/ex),dk);
  setTime.fog=scene.fog.color.clone();setTime.ring=ring;setTime.L=L;setTime.ex=ex;
  setTime.horizon=c.map(v=>v/n);setTime.el=e;shadowDirty=true;
  $('#tout').textContent=`${Math.floor(h)}:${String(Math.floor(h%1*60+1e-6)).padStart(2,'0')}`;
}
const small=Math.min(screen.width,screen.height)<700||R.capabilities.maxTextureSize<8192; // 画面の小さい機器では写真を半分の大きさにする
let shadowDirty=false,lamps=null,lampsOn=false;

// ---- 読み込み
const base='./data/',files={'core.jpg':14.8,'mid.jpg':22.1,'far.jpg':10.9,'water_core.png':.4,'water_mid.png':.2,'water_far.png':1.4,'city.glb':5.9,'crowns.glb':.1,'trees.bin':3.6,'night.png':1.9,'lamps.bin':.2,'wide.jpg':1.9,'water_wide.png':2.1},got={};
const total=Object.values(files).reduce((a,b)=>a+b);const tick=()=>$('#prog').value=Object.values(got).reduce((a,b)=>a+b,0)/total*.95;
async function fetchBuf(f){const r=await fetch(base+f);if(!r.ok)throw Error(f+' '+r.status);const rd=r.body.getReader(),ch=[];let n=0;for(;;){const{done,value}=await rd.read();if(done)break;ch.push(value);n+=value.length;got[f]=n/1e6;tick();}return new Blob(ch);}
async function tex(f,srgb=true){const raw=await fetchBuf(f),o={colorSpaceConversion:'none'};let b=await createImageBitmap(raw,o);if(small&&b.width>5000){const w=b.width>>1,h=b.height>>1;b.close();b=await createImageBitmap(raw,{...o,resizeWidth:w,resizeHeight:h,resizeQuality:'high'});}const t=new THREE.Texture(b);t.flipY=false;t.generateMipmaps=true;t.minFilter=THREE.LinearMipmapLinearFilter;t.anisotropy=8;if(srgb)t.colorSpace=THREE.SRGBColorSpace;t.needsUpdate=true;return t;}
const draco=new DRACOLoader().setDecoderPath('./vendor/three/examples/jsm/libs/draco/gltf/'),gl=new GLTFLoader().setDRACOLoader(draco);
const glb=async f=>gl.parseAsync(await(await fetchBuf(f)).arrayBuffer(),'');
let ground=null;const gW=673,gH=617;
const heightAt=(x,y)=>{if(!ground)return 0;const u=THREE.MathUtils.clamp((x+1680)/5,0,gW-1.01),v=THREE.MathUtils.clamp((1540-y)/5,0,gH-1.01),i=u|0,j=v|0,a=u-i,b=v-j,g=ground;return(g[j*gW+i]*(1-a)+g[j*gW+i+1]*a)*(1-b)+(g[(j+1)*gW+i]*(1-a)+g[(j+1)*gW+i+1]*a)*b;};

async function build(){
  const [core,mid,far,wc,wm,wf,city,crowns,tb,nm,lb,wide,ww]=await Promise.all([tex('core.jpg'),tex('mid.jpg'),tex('far.jpg'),tex('water_core.png',false),tex('water_mid.png',false),tex('water_far.png',false),glb('city.glb'),glb('crowns.glb'),fetchBuf('trees.bin').then(b=>b.arrayBuffer()),tex('night.png',false),fetchBuf('lamps.bin').then(b=>b.arrayBuffer()),tex('wide.jpg'),tex('water_wide.png',false)]);
  Night.U.map.value=nm;lamps=Night.lampPoints(lb);scene.add(lamps);
  const std=o=>new THREE.MeshStandardMaterial({roughness:.92,metalness:0,...o});
  const mCore=std({map:core,color:0xcfcfcf}),mMid=std({map:mid,color:0xcfcfcf}),mFar=std({map:far,color:0xc4c4c4}),mWide=std({map:wide,color:0xc4c4c4}),mRoof=std({map:core,color:0xc8c8c8,flatShading:true,roughness:.75}),mCol=std({vertexColors:true,flatShading:true,roughness:.75}),mWall=std({vertexColors:true,flatShading:true,color:0xdcdcdc});
  // 湖と川の水面: 3枚の地形に同じ見た目で
  // 高い所から見たときと縁では、ひとつ外側の写真になじませて四角い継ぎ目をなくす。box=外側の写真の[西,北,幅,高さ], half=自分の範囲
  const FB=new THREE.Vector4(-14400,21120,48960,40320),WB=new THREE.Vector4(-59000,60000,133000,129000),OUT=new Map([[mCore,[far,FB,[0,0,1680,1540],1]],[mMid,[far,FB,[0,0,8000,8000],1200]],[mFar,[wide,WB,[10080,960,24480,20160],3000]]]);
  for(const [m,wmap] of [[mCore,wc],[mMid,wm],[mFar,wf],[mWide,ww]]){const o=OUT.get(m);m.defines={...m.defines,WATER:''};m.onBeforeCompile=s=>{s.uniforms.waterMap={value:wmap};s.uniforms.uT=clock;s.uniforms.uDk=dark;s.uniforms.gMap={value:m===mWide?ww:wf};s.uniforms.gBox={value:m===mWide?WB:FB};if(o)Object.assign(s.uniforms,{oMap:{value:o[0]},oBox:{value:o[1]},oSelf:{value:new THREE.Vector4(...o[2])},oW:{value:o[3]}});
    s.vertexShader=s.vertexShader.replace('#include <common>','#include <common>\nvarying vec3 vW,vO;').replace('#include <begin_vertex>','#include <begin_vertex>\nvW=position;vO=(modelMatrix*vec4(position,1.)).xyz;');
    s.fragmentShader=s.fragmentShader.replace('#include <common>',`#include <common>
varying vec3 vW,vO;uniform sampler2D waterMap;uniform float uT,uDk;${o?'uniform sampler2D oMap;uniform vec4 oBox,oSelf;uniform float oW;':''}
float h2(vec2 p){return fract(sin(dot(p,vec2(12.9898,78.233)))*43758.5453);}
float ns(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h2(i),h2(i+vec2(1,0)),f.x),mix(h2(i+vec2(0,1)),h2(i+1.),f.x),f.y);}
float wv(vec2 p){return ns(p*.42+vec2(uT*.45,-uT*.3))+.5*ns(p*1.1+vec2(.6*uT,uT*.35))+1.2*ns(p*.11+vec2(-uT*.12,uT*.16));}`)
    .replace('#include <map_fragment>',`#include <map_fragment>
${o?`{vec2 od=oSelf.zw-abs(vec2(vO.x,-vO.z)-oSelf.xy);float ok=1.-smoothstep(0.,oW,min(od.x,od.y));${m===mFar?'':'ok=max(ok,smoothstep(4500.,9000.,cameraPosition.y));'}
diffuseColor.rgb=mix(diffuseColor.rgb,texture2D(oMap,vec2(vO.x-oBox.x,oBox.y+vO.z)/oBox.zw).rgb*.552,ok);}`:''}
float wet=smoothstep(.35,.65,texture2D(waterMap,vMapUv).r);diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.011,.024,.023),wet);`)
    .replace('#include <roughnessmap_fragment>','#include <roughnessmap_fragment>\nroughnessFactor=mix(roughnessFactor,.12+.3*uDk,wet);')
    .replace('#include <normal_fragment_maps>',`#include <normal_fragment_maps>
if(wet>.01){vec2 p=vW.xz;float k=.042*exp(-vFogDepth/420.)+.004,a=wv(p),dx=wv(p+vec2(.4,0))-a,dz=wv(p+vec2(0,.4))-a;normal=normalize(mix(normal,(viewMatrix*vec4(normalize(vec3(-dx*k*4.,1.,-dz*k*4.)),0.)).xyz,wet));}`);};}
  // 壁の窓(夕方から灯る)
  mWall.onBeforeCompile=s=>{s.uniforms.uN=night;s.vertexShader=s.vertexShader.replace('#include <common>','#include <common>\nvarying vec2 vQ;').replace('#include <begin_vertex>','#include <begin_vertex>\nvQ=vec2(uv.x,1.-uv.y);');
    s.fragmentShader=s.fragmentShader.replace('#include <common>','#include <common>\nvarying vec2 vQ;uniform float uN;').replace('#include <color_fragment>',`#include <color_fragment>
vec2 q=vQ/vec2(2.6,3.1),c=fract(q),w=fwidth(q);float plain=step(abs(vQ.x)+abs(vQ.y),.02);
vec2 e=smoothstep(vec2(.22)-w,vec2(.22)+w,c)*(1.-smoothstep(vec2(.78)-w,vec2(.78)+w,c));float win=e.x*e.y*(1.-plain)*(1.-smoothstep(.35,.9,max(w.x,w.y)));win=mix(win,.31*(1.-plain),smoothstep(.35,.9,max(w.x,w.y)));
win*=smoothstep(.10,.24,vColor.g)*.85+.15;diffuseColor.rgb*=mix(.5,1.,smoothstep(.07,.14,vColor.g));float r=fract(sin(dot(floor(q),vec2(41.3,289.1)))*4375.5);diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.04,.055,.07)*(1.+r),win);`)
    .replace('#include <emissivemap_fragment>','#include <emissivemap_fragment>\ntotalEmissiveRadiance+=win*step(.55,r)*smoothstep(.10,.24,vColor.g)*uN*vec3(1.,.62,.28)*.9;');};
  Night.lit(mCore);Night.lit(mMid,{far:true});Night.lit(mFar,{far:true,lamps:false});Night.lit(mWide,{far:true,lamps:false,wide:true});Night.lit(mRoof,{level:.7});Night.lit(mCol,{level:.7});Night.lit(mWall);
  const M={terrain:mCore,mid:mMid,far:mFar,roofs:mRoof,roofcol:mCol,walls:mWall},T3=['terrain','mid','far'];
  city.scene.updateMatrixWorld(true);
  for(const o of [...city.scene.children]){o.material=M[o.name];if(o.name==='mid'||o.name==='far'){const p=o.geometry.attributes.position,[e,y]=o.name==='mid'?[.45,.17]:[.9,.12],my=o.position.y,sy=o.scale.y;for(let i=0;i<p.count;i++)if(Math.abs(p.getY(i)*sy+my-.2)<e)p.setY(i,(y-my)/sy);p.needsUpdate=true;} // 圧縮の誤差で湖面に段がつくのを防ぐ
    if(o.name!=='far'&&T3.includes(o.name)){const p=o.geometry.attributes.position;for(let i=0;i<p.count;i++)if(Math.abs(p.getY(i)+24.8)<.3)p.setY(i,.18);} // 湖の上では地形の縁の壁をなくす(遠くで線に見えるため)
    if(T3.includes(o.name))o.geometry.computeVertexNormals();o.receiveShadow=o.name!=='far';o.castShadow=o.name!=='far'&&o.name!=='mid';scene.add(o);
    if(o.name==='terrain'){const p=o.geometry.attributes.position,v=new THREE.Vector3();ground=new Float32Array(gW*gH).fill(-1e3);for(let i=0;i<p.count;i++){v.fromBufferAttribute(p,i).applyMatrix4(o.matrixWorld);const a=Math.round((v.x+1680)/5),b=Math.round((v.z+1540)/5);if(a>=0&&b>=0&&a<gW&&b<gH){const k=b*gW+a;ground[k]=Math.max(ground[k],v.y);}}}}
  // 果ての大地
  const g=new THREE.Mesh(new THREE.CircleGeometry(125000,96).rotateX(-Math.PI/2),std({color:0x59604c}));g.position.y=-60;scene.add(g);
  const wg=new THREE.PlaneGeometry(133000,129000).rotateX(-Math.PI/2),wu=wg.attributes.uv;for(let i=0;i<4;i++)wu.setY(i,1-wu.getY(i));const wp=new THREE.Mesh(wg,mWide);wp.position.set(7500,-25,4500);scene.add(wp);
  // ---- 樹木: 400m 区画ごとに詳しさを切り替え
  const T=new Float32Array(tb),n=T.length/8,cells=new Map(),geo={};crowns.scene.traverse(o=>{if(o.isMesh)geo[o.name]=o.geometry;});
  for(let i=0;i<n;i++){const x=T[i*8],y=T[i*8+1],inn=Math.abs(x)<1680&&Math.abs(y)<1540,w=inn?400:1200,k=(inn?0:30000)+Math.floor((x+4800)/w)*90+Math.floor((y+4800)/w)*3+(inn?i%3:0);(cells.get(k)||cells.set(k,[]).get(k)).push(i);}
  const mTree=new THREE.MeshStandardMaterial({roughness:.95});mTree.onBeforeCompile=s=>{s.vertexShader=s.vertexShader.replace('#include <common>','#include <common>\nvarying vec3 vL;varying float vS;').replace('#include <begin_vertex>','#include <begin_vertex>\nvL=position;vS=instanceMatrix[3].x;');
    s.fragmentShader=s.fragmentShader.replace('#include <common>',`#include <common>
varying vec3 vL;varying float vS;float h3(vec3 p){return fract(sin(dot(p,vec3(12.9,78.2,37.7)))*43758.5);}
float n3(vec3 p){vec3 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(mix(h3(i),h3(i+vec3(1,0,0)),f.x),mix(h3(i+vec3(0,1,0)),h3(i+vec3(1,1,0)),f.x),f.y),mix(mix(h3(i+vec3(0,0,1)),h3(i+vec3(1,0,1)),f.x),mix(h3(i+vec3(0,1,1)),h3(i+vec3(1,1,1)),f.x),f.y),f.z);}`)
    .replace('#include <color_fragment>',`#include <color_fragment>
vec3 lp=vL*6.+vS;float leaf=n3(lp)*.6+n3(lp*2.7)*.4;leaf=mix(leaf,.5,smoothstep(500.,2200.,vFogDepth));diffuseColor.rgb*=(.28+.8*leaf)*mix(.35,1.15,smoothstep(.35,.95,vL.y));`);};
  Night.lit(mTree,{level:.55});
  const d=new THREE.Object3D(),col=new THREE.Color();
  for(const [k,ids] of cells){const kind=k%3,mk=t=>new THREE.InstancedMesh(geo[`crown_${t}_${kind}`],mTree,ids.length),a=mk('near'),b=mk('far'),cc=new THREE.Vector3();
    ids.forEach((i,j)=>{const [x,y,z,r,h]=T.subarray(i*8,i*8+5);d.position.set(x,z-.4,-y);d.scale.set(r,h,r);d.rotation.y=i*2.4;d.updateMatrix();a.setMatrixAt(j,d.matrix);col.setRGB(T[i*8+5],T[i*8+6],T[i*8+7],THREE.SRGBColorSpace);a.setColorAt(j,col);cc.add(d.position);});
    b.instanceMatrix=a.instanceMatrix;b.instanceColor=a.instanceColor;a.receiveShadow=b.receiveShadow=true;b.castShadow=k<30000;a.computeBoundingSphere();b.computeBoundingSphere();cc.divideScalar(ids.length);trees.push({a,b,c:cc});scene.add(a,b);}
}
const trees=[];

// ---- 視点
const LAKE={'霞ヶ浦全景':[V(-9000,-14500,9800),V(13500,-5200,0)],'南東から筑波山':[V(31500,-19500,5200),V(15500,-5200,0)],'湖の中央':[V(20500,-9500,1500),V(10500,-900,0)],'高浜入り':[V(4500,13500,3600),V(15200,900,0)],'湖の真上':[V(13600,-6600,41000),V(13600,-6400,0)]};
const TOWN={'土浦全景':[V(-1750,520,330),V(-150,170,40)],'湖と筑波山':[V(1290,-880,62),V(560,20,50)],'土浦港':[V(560,820,120),V(60,330,10)],'土浦駅':[V(-1090,-60,130),V(-620,270,35)],'桜川':[V(860,-330,70),V(-60,-130,15)],'風車':[V(858,-1512,24),V(748,-1408,17)],'街の真上':[V(0,-60,3600),V(0,0,5)]};
const VIEWS={...LAKE,...TOWN};
const LABELS=[['土浦駅',-510,290,30],['土浦港',60,330,14],['亀城公園',-1341,1035,22],['川口運動公園',-19,626,18],['オランダ型風車',775,-1435,36],['霞ヶ浦総合公園',600,-1130,26],['桜川',-250,-120,14],['帆引き船',1130,-610,24],['霞ヶ浦',2600,-900,30,9000,0,1200],['筑波山',-9500,16600,900,75000],
 // 高い所から見たときだけ出す地名
 ['土浦',-300,250,60,60000,1200],['霞ヶ浦（西浦）',19000,-5200,10,60000,1200],['土浦入り',6200,-2300,10,30000,1200],['高浜入り',13400,6000,10,45000,1200],['歩崎',14180,-1590,30,24000,1200],['北浦',29450,700,10,60000,1200],['鹿島灘',37500,12000,10,75000,1200],['利根川',22700,-17400,10,60000,1200],['牛久沼',-7440,-14100,10,45000,1200],['茨城空港',18400,11730,40,45000,1200]];
let move=null,flying=false,showNames=true;
for(const [id,set] of [['#lake',LAKE],['#town',TOWN]])for(const k in set){const b=document.createElement('button');b.textContent=k;b.onclick=()=>{setFly(false);go(k);};$(id).append(b);}
const mark=k=>[...document.querySelectorAll('.views button')].forEach(b=>b.setAttribute('aria-pressed',b.textContent===k));
function go(k,instant){let[p,t]=VIEWS[k];mark(k);if(LAKE[k]&&cam.aspect<1)p=p.clone().sub(t).multiplyScalar(1.35).add(t);if(instant||matchMedia('(prefers-reduced-motion:reduce)').matches){move=null;cam.position.copy(p);ctl.target.copy(t);return;}move={p0:cam.position.clone(),t0:ctl.target.clone(),p,t,s:0};}
const path=new THREE.CatmullRomCurve3([V(-1650,420,300),V(-1100,-500,230),V(-150,-620,170),V(700,-1050,130),V(1350,-900,95),V(1300,-150,90),V(900,700,150),V(100,1150,220),V(-900,1150,270)],true),look=new THREE.CatmullRomCurve3([V(-300,250,40),V(-150,60,30),V(560,-600,20),V(780,-1420,15),V(500,100,40),V(100,400,30),V(-100,350,20),V(-500,300,40),V(-650,300,50)],true);let ft=0;
// 湖の上空を一周する道すじ(高い所で自動飛行を押したとき)
const path2=new THREE.CatmullRomCurve3([V(-6000,-7000,5200),V(6000,-15500,4200),V(20000,-19000,3600),V(30500,-14500,3400),V(29500,-2000,3000),V(22500,8500,3000),V(11500,12500,3600),V(-3500,7500,4200)],true),look2=new THREE.CatmullRomCurve3([V(9000,-3000,0),V(14500,-4500,0),V(16000,-3500,0),V(16500,-3500,0),V(16500,-3000,0),V(14500,-2000,0),V(14000,-3500,0),V(11000,-3500,0)],true);let fp=path,fl=look;
function setFly(v){flying=v;$('#fly').setAttribute('aria-pressed',v);if(v){move=null;mark(null);const s=cam.position;[fp,fl]=s.y>1200?[path2,look2]:[path,look];let bd=1e9;for(let i=0;i<200;i++){const q=fp.getPoint(i/200).distanceTo(s);if(q<bd){bd=q;ft=i/200;}}}}
$('#fly').onclick=()=>setFly(!flying);$('#names').onclick=e=>{showNames=!showNames;e.target.setAttribute('aria-pressed',showNames);};
ctl.addEventListener('start',()=>{move=null;setFly(false);mark(null);});
let pend=null;$('#time').oninput=e=>{pend=+e.target.value;};
const lbs=LABELS.map(([t,x,y,h,m,lo=0,hi=1e9])=>{const e=document.createElement('div');e.className='lb';e.textContent=t;$('#labels').append(e);return{e,x,y,h,lo,hi,m:m||4200,p:new THREE.Vector3()};});
function resize(){R.setSize(innerWidth,innerHeight);cam.aspect=innerWidth/innerHeight;cam.fov=cam.aspect<1?58:42;cam.updateProjectionMatrix();Night.U.px.value=R.domElement.height/(2*Math.tan(cam.fov*Math.PI/360));}addEventListener('resize',resize);resize();
function labels(){const used=[],barTop=$('#bar').offsetTop;for(const l of lbs){l.p.set(l.x,(l.m>5000?0:heightAt(l.x,l.y))+l.h,-l.y);const d=l.p.distanceTo(cam.position);l.p.project(cam);const x=(l.p.x*.5+.5)*innerWidth,y=(-l.p.y*.5+.5)*innerHeight-28;let v=showNames&&cam.position.y>=l.lo&&cam.position.y<l.hi&&l.p.z<1&&d<l.m&&x>30&&x<innerWidth-30&&y>50&&y<barTop-34;if(v&&used.some(u=>Math.abs(u[0]-x)<92&&Math.abs(u[1]-y)<26))v=false;l.e.style.visibility=v?'visible':'hidden';if(v){used.push([x,y]);l.e.style.transform=`translate(${x.toFixed(1)}px,${y.toFixed(1)}px) translate(-50%,-100%)`;}}}
const fwd=new THREE.Vector3(),fogC=new THREE.Color(),enc_=new THREE.Color();let last=0,slow=0;const ease=s=>s*s*(3-2*s);
function frame(t){const real=Math.min((t-last)/1000,.6),dt=Math.min(real,.1);last=t;clock.value=t/1000%1000;su.time.value=t/1000;Night.tick(t/1000%1000);
  if(pend!==null){setTime(pend);pend=null;}
  if(flying){ft=(ft+dt/(fp===path?130:180))%1;const k=1-Math.exp(-dt*1.2);cam.position.lerp(fp.getPoint(ft),k);ctl.target.lerp(fl.getPoint(ft),k);}
  if(move){move.s=Math.min(1,move.s+real/2.6);const e=ease(move.s);cam.position.lerpVectors(move.p0,move.p,e);cam.position.y+=Math.sin(Math.PI*e)*move.p0.distanceTo(move.p)*.12;ctl.target.lerpVectors(move.t0,move.t,e);if(move.s===1)move=null;}
  ctl.update();const inside=Math.abs(cam.position.x)<1680&&Math.abs(cam.position.z)<1540,gy=(inside?heightAt(cam.position.x,-cam.position.z):30)+8;if(cam.position.y<gy){cam.position.y=gy;cam.lookAt(ctl.target);}
  const sh=shadowDirty;for(const c of trees){const near=!sh&&c.c.distanceTo(cam.position)<750;c.a.visible=near;c.b.visible=!near;}
  if(sh){R.shadowMap.needsUpdate=true;shadowDirty=false;}
  // 高く上がるほど、かすみを薄くし、手前の切り取り位置を遠くする
  const alt=cam.position.y;scene.fog.density=1/27000/(1+Math.max(0,alt-600)/1600);const nr=THREE.MathUtils.clamp((alt-1000)*.4,8,6000);if(Math.abs(nr-cam.near)>.5){cam.near=nr;cam.updateProjectionMatrix();}
  const hi=THREE.MathUtils.smoothstep(alt,900,4000);if(setTime.fog){const f=cam.getWorldDirection(fwd),a=(Math.atan2(f.x,f.z)/(Math.PI/6)+12)%12,i=a|0,flat=Math.min(1,Math.hypot(f.x,f.z)*3);
   fogC.copy(setTime.ring[i%12]).lerp(setTime.ring[(i+1)%12],a-i).multiplyScalar(.85);const top=setTime.fog,enc=enc_.copy(top).convertLinearToSRGB();   // three.js は、かすみの色を画面用の値に変換して渡すので、先に逆の変換をしておく
   const l=Math.max(fogC.r,fogC.g,fogC.b),lim=1.5*Math.max(enc.r,enc.g,enc.b);if(l>lim)fogC.multiplyScalar(lim/l);fogC.convertSRGBToLinear();   // 太陽の側が明るくなりすぎないように抑える
   scene.fog.color.copy(top).lerp(fogC,hi*flat*(1-dark.value)).multiplyScalar(1-.5*hi*dark.value);}sky.position.copy(cam.position);Night.dome.position.copy(cam.position);
  R.render(scene,cam);labels();
  if(dt>.034&&dt<.1)slow++;else slow=Math.max(0,slow-2);if(slow>60&&R.getPixelRatio()>1){R.setPixelRatio(1);resize();slow=0;}}
const q=new URLSearchParams(location.search);
build().then(()=>{if(q.has('time'))$('#time').value=q.get('time');setTime(+$('#time').value);go(VIEWS[q.get('view')]?q.get('view'):'霞ヶ浦全景',true);R.setAnimationLoop(frame);$('#prog').value=1;$('#load').classList.add('done');window.__app={R,scene,cam,ctl,setTime,go,VIEWS,trees,sun,amb,sky};})
 .catch(e=>{console.error(e);if(location.protocol!=='file:')$('#msg').textContent='読み込みに失敗しました。ページを開き直してください。';});
