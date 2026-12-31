// 夜景: 日没後の空・星、街灯に照らされた地面と壁、窓明かり、遠くの街の灯り
import * as THREE from 'three';
export const U={lamp:{value:0},map:{value:null},px:{value:1}};   // lamp: 灯りの強さ(露出で割った値)
const domeU={uN:{value:0},uTw:{value:0},uSun:{value:new THREE.Vector3()},uT:{value:0}};
export const dome=new THREE.Mesh(new THREE.SphereGeometry(30000,48,24),new THREE.ShaderMaterial({uniforms:domeU,side:THREE.BackSide,transparent:true,blending:THREE.AdditiveBlending,depthWrite:false,toneMapped:false,fog:false,
 vertexShader:'varying vec3 vD;void main(){vD=position;vec4 p=projectionMatrix*mat4(mat3(viewMatrix))*vec4(position,1.);gl_Position=p.xyww;gl_Position.z*=.99999;}',
 fragmentShader:`varying vec3 vD;uniform float uN,uTw,uT;uniform vec3 uSun;
float h(vec3 p){return fract(sin(dot(p,vec3(127.1,311.7,74.7)))*43758.5453);}
void main(){vec3 d=normalize(vD);float y=max(d.y,0.);
 vec3 c=uN*mix(vec3(.030,.034,.052),vec3(.0045,.008,.021),pow(min(y*2.2,1.),.6));
 float a=.5+.5*dot(normalize(d.xz+1e-5),normalize(uSun.xz+1e-5));
 c+=uTw*(vec3(.62,.23,.075)*exp(-y*8.)*a*a+vec3(.16,.07,.10)*exp(-y*5.)*(.35+.65*a)+vec3(.022,.052,.145)*exp(-y*1.5));
 vec3 g=d*230.,i=floor(g);float r=h(i),s=smoothstep(.46,.0,length(fract(g)-.5))*step(.9925,r);
 c+=s*s*uN*(1.-uTw)*smoothstep(.04,.3,d.y)*(.35+.9*h(i+7.))*(.85+.15*sin(uT*2.+r*900.))*mix(vec3(1.,.86,.7),vec3(.75,.86,1.),h(i+3.));
 gl_FragColor=vec4(c,1.);
 #include <colorspace_fragment>
 gl_FragColor.rgb+=(fract(sin(dot(gl_FragCoord.xy,vec2(12.9898,78.233)))*43758.5453)-.5)/160.;
}`}));dome.frustumCulled=false;dome.renderOrder=-1;
// 材質に夜の光を足す。windows: 写真つきの壁にも窓明かり / far: 遠景の街の灯り
export function lit(m,{far=false,lamps=true,level=1,wide=false}={}){
 const old=m.onBeforeCompile,key=`night|${far}|${lamps}|${level}|${wide}|${old}`;m.customProgramCacheKey=()=>key;   // 設定が違う材質だけ、別の描画プログラムにする
 m.onBeforeCompile=(s,r)=>{old?.call(m,s,r);s.uniforms.uLamp=U.lamp;s.uniforms.lampMap=U.map;
  s.vertexShader=s.vertexShader.replace('#include <common>','#include <common>\nvarying vec3 vNW;').replace('#include <project_vertex>',`vec4 nw=vec4(transformed,1.);
#ifdef USE_INSTANCING
 nw=instanceMatrix*nw;
#endif
vNW=(modelMatrix*nw).xyz;
#include <project_vertex>`);
  s.fragmentShader=s.fragmentShader.replace('#include <common>',`#include <common>
varying vec3 vNW;uniform float uLamp;uniform sampler2D lampMap;${far?'uniform sampler2D gMap;uniform vec4 gBox;':''}
float nh(vec2 p){return fract(sin(dot(p,vec2(12.9898,78.233)))*43758.5453);}
float lampAt(vec2 p,out float g){vec2 u=vec2((p.x+4096.)/8192.,(p.y+3584.)/7168.);vec4 m=texture2D(lampMap,u);vec2 e=smoothstep(vec2(.5),vec2(.47),abs(u-.5));g=m.g*50.;return m.r*m.r*2.2*e.x*e.y;}`).replace('#include <emissivemap_fragment>',`#include <emissivemap_fragment>
if(uLamp>.0005){`+(far?`
 float ob=max(abs(vNW.x)/4096.,abs(vNW.z)/3584.),dry=1.;
#ifdef WATER
 dry=1.-wet;
#endif
 vec2 gp=vNW.xz/19.+vec2(nh(floor(vNW.zz/19.)),0.)*.8,gi=floor(gp),gf=fract(gp)-vec2(nh(gi)*.7+.15,nh(gi+9.)*.7+.15);float fw=max(length(fwidth(gp)),.02),gr=dot(diffuseColor.rgb,vec3(1./3.)),
urb=smoothstep(.02,.055,gr)*smoothstep(.035,-.005,diffuseColor.g-max(diffuseColor.r,diffuseColor.b));
 // 街の灯り: 市街地の広がり(青)と幹線道路(緑)に沿って置く
 vec2 gu=vec2(vNW.x-gBox.x,gBox.y+vNW.z)/gBox.zw;vec3 gl=texture2D(gMap,gu).rgb;float tw=smoothstep(.08,.9,gl.b);
 float hi=smoothstep(600.,1500.,cameraPosition.y);urb=mix(urb*(.25+.75*tw),1.,hi);
 float pt=smoothstep(.10+fw*.6,.0,length(gf))/(1.+fw*fw*9.)*2.6*pow(nh(gi+17.),3.)*(1.-hi)+.075*(1.-hi);
 vec2 hp=vNW.xz/95.,hi2=floor(hp),hf=fract(hp)-vec2(nh(hi2)*.6+.2,nh(hi2+5.)*.6+.2);float hw=max(length(fwidth(hp)),.02),r1=nh(hi2+31.);
 float spark=smoothstep(.16+hw*.55,.0,length(hf))/(1.+hw*hw*1.6)*pow(r1,2.5)*step(1.-(.05+.75*tw),nh(hi2+3.));
 pt+=hi*(spark*(.25+1.5*tw)+tw*tw*.05+gl.g*.55);
 totalEmissiveRadiance+=dry*(1.-(1.-smoothstep(.93,1.,ob))*${wide?'0.':'1.'})*uLamp*urb*pt*step(.25,max(nh(gi+4.),hi))*smoothstep(135.,95.,vNW.y)*mix(vec3(1.,.62,.32),vec3(1.,.86,.66),step(.75,nh(mix(gi,hi2,step(.5,hi))+2.)));`:'')+(lamps?`
 float gz,li=lampAt(vNW.xz,gz),hg=max(0.,vNW.y-gz);
 totalEmissiveRadiance+=diffuseColor.rgb*vec3(1.,.66,.36)*li*exp(-max(0.,hg-3.)/5.5)*uLamp*${level.toFixed(2)};
#ifdef WATER
 if(wet>.01){vec2 rd=normalize(vNW.xz-cameraPosition.xz);float gr=clamp((cameraPosition.y-vNW.y)/max(length(vNW.xz-cameraPosition.xz),1.),.02,3.),sum=0.,q0,dd=7.5/gr,n0=.55+.9*ns(vNW.xz*vec2(.35)+uT*.6);   // 岸の灯りが水面に伸びる
  for(int i=0;i<7;i++){float f=.35+float(i)*.28;vec2 pj=vNW.xz+rd*dd*f;sum+=lampAt(pj,q0);}
  totalEmissiveRadiance+=wet*vec3(1.,.66,.36)*sum/7.*n0*n0*uLamp*.55*pow(1.-gr/(1.+gr),3.);}
#endif
`:'')+`
}`);};return m;}
export function lampPoints(buf){const a=new Float32Array(buf),n=a.length/4,p=new Float32Array(n*3),k=new Float32Array(n);for(let i=0;i<n;i++){p[i*3]=a[i*4];p[i*3+1]=a[i*4+2];p[i*3+2]=-a[i*4+1];k[i]=a[i*4+3];}
 const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.BufferAttribute(p,3));g.setAttribute('big',new THREE.BufferAttribute(k,1));
 const o=new THREE.Points(g,new THREE.ShaderMaterial({uniforms:{uL:domeU.uL={value:0},px:U.px},transparent:true,blending:THREE.AdditiveBlending,depthWrite:false,toneMapped:false,
 vertexShader:'attribute float big;uniform float px;varying float vB,vF;void main(){vec4 m=modelViewMatrix*vec4(position,1.);gl_Position=projectionMatrix*m;float s=px*(big>.5?3.4:2.3)/-m.z;gl_PointSize=clamp(s,1.6,46.);vF=min(1.,s/1.6);vF/=1.+pow(-m.z/7000.,3.);vB=big;}',
 fragmentShader:`uniform float uL;varying float vB,vF;void main(){float r=length(gl_PointCoord-.5)*2.;float a=exp(-r*r*5.)*.55+smoothstep(.32,.1,r);a*=smoothstep(1.,.75,r)*sqrt(vF);
 gl_FragColor=vec4(mix(vec3(1.,.60,.27),vec3(1.,.80,.55),vB)*a*uL*.85,1.);
 #include <colorspace_fragment>
}`}));o.visible=false;return o;}
export function update(e,ex,sun,t){const S=THREE.MathUtils.smoothstep,on=1-S(e,-5,.5);domeU.uN.value=1-S(e,-9,-1);domeU.uTw.value=S(e,-17,-2)*(1-S(e,-1,3));domeU.uSun.value.copy(sun);U.lamp.value=on*1.15/ex;if(domeU.uL)domeU.uL.value=on;dome.visible=e<3;return on;}
export const tick=t=>domeU.uT.value=t;
