import * as THREE from 'three';
import {OrbitControls} from 'three/addons/controls/OrbitControls.js';
import {EffectComposer} from 'three/addons/postprocessing/EffectComposer.js';
import {RenderPass} from 'three/addons/postprocessing/RenderPass.js';
import {UnrealBloomPass} from 'three/addons/postprocessing/UnrealBloomPass.js';
import {OutputPass} from 'three/addons/postprocessing/OutputPass.js';
import {loss,setNum} from './helpers.js';
const $=id=>document.getElementById(id);
const V=(x,y,z)=>new THREE.Vector3(x,y,z);
const calm=matchMedia('(prefers-reduced-motion:reduce)').matches;
const renderer=new THREE.WebGLRenderer({antialias:true});
renderer.setPixelRatio(Math.min(devicePixelRatio,1.6));renderer.setSize(innerWidth,innerHeight);renderer.localClippingEnabled=true;
document.body.prepend(renderer.domElement);
const scene=new THREE.Scene();scene.background=new THREE.Color(0x1d1547);scene.fog=new THREE.Fog(0x1d1547,30,75);
const camera=new THREE.PerspectiveCamera(42,innerWidth/innerHeight,.1,200);
const orbit=new OrbitControls(camera,renderer.domElement);orbit.enableDamping=true;orbit.maxPolarAngle=1.4;orbit.minDistance=5;orbit.maxDistance=45;
const composer=new EffectComposer(renderer);composer.addPass(new RenderPass(scene,camera));
const bloom=new UnrealBloomPass(new THREE.Vector2(innerWidth,innerHeight),.45,.5,.86);composer.addPass(bloom);composer.addPass(new OutputPass());
scene.add(new THREE.HemisphereLight(0xcfc4ff,0x3a2350,1.5));
const moon=new THREE.DirectionalLight(0xfff0dd,1.3);moon.position.set(-5,12,9);scene.add(moon);
function point(c,i,d,x,y,z){const l=new THREE.PointLight(c,i,d,1.6);l.position.set(x,y,z);scene.add(l);return l}
const alarmLight=point(0xff4a2a,0,12,-1.5,2.4,0);point(0xffab55,4.5,8,7.2,1.9,-3.6);const phoneLight=point(0x3affe0,3,4,6.4,1.3,-1.4);point(0xff7ac8,7,7,-6,2,2.5);
const ink=new THREE.LineBasicMaterial({color:0x23123f});
const ground=new THREE.Group(),upper=new THREE.Group();scene.add(ground,upper);let root=ground;
function mesh(g,color,x,y,z,o={},parent=root){const m=new THREE.Mesh(g,new THREE.MeshStandardMaterial({color,roughness:.75,...o}));m.position.set(x,y,z);parent.add(m);return m}
function box(w,h,d,x,y,z,c,o,p){const m=mesh(new THREE.BoxGeometry(w,h,d),c,x,y,z,o,p);m.add(new THREE.LineSegments(new THREE.EdgesGeometry(m.geometry),ink));return m}
const cyl=(a,b,h,x,y,z,c,o,p)=>mesh(new THREE.CylinderGeometry(a,b,h,32),c,x,y,z,o,p);
const ball=(r,x,y,z,c,o,p)=>mesh(new THREE.SphereGeometry(r,24,20),c,x,y,z,o,p);
// a sleeper: a mound under the duvet, a head sunk into the pillow, closed eyes and drifting z's
const zs=[];
const zTex=(()=>{const c=Object.assign(document.createElement('canvas'),{width:64,height:64}),g=c.getContext('2d');g.font='800 52px sans-serif';g.textAlign='center';g.textBaseline='middle';g.fillStyle='#fff';g.fillText('z',32,32);return new THREE.CanvasTexture(c)})();
function sleeper({head:[x,y,z],r,top,legs,skin,hair,duvet,sheet}){
 const hump=(cx,sx,sy,sz,c)=>mesh(new THREE.SphereGeometry(1,32,16,0,Math.PI*2,0,Math.PI/2),c,cx,top,z,{roughness:.9}).scale.set(sx,sy,sz);
 hump(legs,r*3.5,r*.85,r*1.5,duvet);hump(x-r*2.55,r*1.1,r,r*1.75,sheet);
 ball(r,x,y,z,skin);ball(r*.98,x+r*.72,y-r*.08,z,hair).scale.set(.85,.92,1.08);
 for(const d of[-.34,.34])box(r*.1,r*.1,r*.36,x-r*.62,y+r*.8,z+d*r,0x140a26);
 for(let i=0;i<3;i++){const m=new THREE.Sprite(new THREE.SpriteMaterial({map:zTex,transparent:true,depthWrite:false}));root.add(m);zs.push({m,i,at:[x,y+r*1.3,z]})}}
// floors: one colour per room, on a wooden base
box(16.6,.4,10.6,0,-.25,0,0x6b3f55);
for(const[x0,x1,c]of[[-8,-4,0x2f8f8a],[-4,1,0xb75a63],[1,8,0x6a55b8]])box(x1-x0,.06,10,(x0+x1)/2,-.03,0,c);
const grid=new THREE.GridHelper(80,50,0x5a47a8,0x33276e);grid.position.y=-.46;scene.add(grid);
// translucent walls with a bright top rim
function wall(x,z,w,d,h=2.6,c=0x8f7bff){const m=mesh(new THREE.BoxGeometry(w,h,d),c,x,h/2,z,{transparent:true,opacity:.2,depthWrite:false});
 mesh(new THREE.BoxGeometry(w+.02,.09,d+.02),0xf0d4b0,x,h+.02,z,{emissive:0xffc98a,emissiveIntensity:.12});return m}
wall(0,-5,16,.16);wall(-8,0,.16,10);wall(8,0,.16,10);wall(0,5,16,.16,.5,0xff9ab0);
wall(1,-3,.16,4);wall(1,3,.16,4);wall(-4,-3.25,.16,3.5);wall(-4,3.25,.16,3.5);
// windows on the back wall
for(const x of[-6,4]){box(2,1.3,.06,x,1.55,-4.9,0xfff0d0);box(1.75,1.08,.08,x,1.55,-4.88,0x4a6ad8,{emissive:0x5a7cff,emissiveIntensity:.5});box(.07,1.08,.1,x,1.55,-4.86,0xfff0d0);box(1.75,.07,.1,x,1.55,-4.86,0xfff0d0)}
// door
const hinge=new THREE.Group();hinge.position.set(1,0,-1);ground.add(hinge);
const door=box(.18,2.5,2,0,1.26,1,0xd98a4e,{emissive:0xff1a3c,emissiveIntensity:0},hinge);
for(const y of[.65,1.85])box(.22,.85,1.4,0,y-1.26,0,0xc0723c,{},door);
ball(.11,.18,0,.7,0xffd166,{metalness:.7,roughness:.25},door);ball(.11,-.18,0,.7,0xffd166,{metalness:.7,roughness:.25},door);
// bedroom: bed, sleeper, phone, lamp, rug
cyl(2.3,2.3,.02,4.6,.02,.4,0xff8fb8);cyl(1.7,1.7,.02,4.6,.035,.4,0xffc2a1);
box(3.4,.45,2.5,5.7,.25,-2.1,0x8a4a5e);box(3.2,.25,2.35,5.7,.6,-2.1,0xfff1dc);box(2.2,.2,2.4,5.1,.8,-2.1,0xff7a59);box(.5,.21,2.41,6,.81,-2.1,0xffd166);
box(.75,.22,1.7,6.85,.84,-2.1,0xbdb4e6);box(.2,1.3,2.6,7.55,.65,-2.1,0x8a4a5e);
sleeper({head:[6.8,1.12,-2.4],r:.32,top:.9,legs:5,skin:0xc07a55,hair:0x3b2250,duvet:0xff7a59,sheet:0xffd166});
box(.36,.07,.62,6.6,.99,-1.38,0x14202a,{emissive:0x2fffd8,emissiveIntensity:.7});
box(.8,.7,.8,7.3,.35,-4,0xd98a4e);cyl(.06,.1,.5,7.3,.95,-4,0xffd166);cyl(.22,.42,.42,7.3,1.38,-4,0xffcf8a,{emissive:0xff9a40,emissiveIntensity:1.05});
box(1.5,.1,.8,2.5,.85,-4.4,0xd98a4e);box(.1,.85,.7,1.9,.42,-4.4,0x8a4a5e);box(.1,.85,.7,3.1,.42,-4.4,0x8a4a5e);box(.7,.45,.05,2.5,1.15,-4.6,0x7df9ff,{emissive:0x39c8ff,emissiveIntensity:.8});
// living room: sofa, table, record player, plants, rug
cyl(1.6,1.6,.02,-6,.02,-.6,0xffd166);box(3,.55,1.2,-6,.3,-3.6,0xff5f7e);box(3,.95,.4,-6,.75,-4.25,0xff5f7e);for(const x of[-7.6,-4.4])box(.3,.8,1.2,x,.45,-3.6,0xe0486a);
for(const[x,c]of[[-6.7,0xffd166],[-5.3,0x5ee0c0]])box(.8,.5,.25,x,.8,-3.95,c);
cyl(.8,.8,.1,-6,.55,-.9,0xd98a4e);cyl(.12,.2,.5,-6,.27,-.9,0x8a4a5e);cyl(.15,.13,.2,-6.2,.7,-.8,0xffffff);
box(1.2,.3,.9,-7,.18,2.6,0xb79cff);cyl(.36,.36,.04,-7.1,.36,2.6,0x1b1030);cyl(.1,.1,.05,-7.1,.37,2.6,0xff5fa2);
function plant(x,z){cyl(.3,.22,.5,x,.25,z,0xd9684e);for(const[dx,dy,dz,r]of[[0,.75,0,.36],[.22,.6,.12,.25],[-.2,.62,-.1,.26],[0,1.08,.05,.22]])ball(r,x+dx,dy,z+dz,0x4fd68a)}
plant(-4.6,3.9);plant(1.8,3.9);plant(-3.4,-4.3);
// bookshelf in hallway
box(1.3,1.8,.45,0,.9,-4.6,0x8a4a5e);for(let r=0;r<3;r++)for(let i=0;i<7;i++)box(.11,.34+(i%3)*.05,.3,-.45+i*.15,.45+r*.55,-4.45,[0xffd166,0x5ee0c0,0xff5f7e,0xb79cff][(i+r)%4]);
// alarm puck
cyl(.55,.62,.28,-1.5,2.8,0,0xfff6ea);const led=cyl(.2,.2,.08,-1.5,2.98,0,0xff5533,{emissive:0xff2200,emissiveIntensity:.4});cyl(.04,.04,2.6,-1.5,1.3,0,0xfff6ea,{transparent:true,opacity:.25});
// floor heatmap and ripples: sound reaches the bedroom only through the doorway
const U={t:{value:0},power:{value:0},open:{value:1},fade:{value:1},src:{value:new THREE.Vector2(-1.5,0)},amp:{value:1}};
const heat=new THREE.Mesh(new THREE.PlaneGeometry(16,10),new THREE.ShaderMaterial({uniforms:U,transparent:true,depthWrite:false,blending:THREE.AdditiveBlending,
vertexShader:`varying vec2 p;void main(){vec4 w=modelMatrix*vec4(position,1.);p=w.xz;gl_Position=projectionMatrix*viewMatrix*w;}`,
fragmentShader:`uniform float t,power,open,fade,amp;uniform vec2 src;varying vec2 p;
void main(){vec2 a=src,bedDoor=vec2(1.,0.),livDoor=vec2(-4.,0.);float d=distance(p,a),att=1.;vec3 c=vec3(1.,.48,.14);
if(p.x>1.){d=distance(a,bedDoor)+distance(bedDoor,p);att=mix(.13,1.5,open);c=mix(vec3(.5,.25,1.),mix(vec3(.1,1.,.55),vec3(1.,.55,.15),smoothstep(5.5,9.,d)),open);}
else if(p.x<-4.){d=distance(a,livDoor)+distance(livDoor,p);att=.7;c=vec3(1.,.3,.55);}
float glow=exp(-d*.16),ring=pow(max(0.,sin(d*3.1-t*9.)),8.);
gl_FragColor=vec4(c,power*amp*att*fade*(glow*mix(.42,.75,step(1.,p.x)*open)+ring*(.25+glow)*.8));}`}));
heat.rotation.x=-Math.PI/2;heat.position.y=.07;ground.add(heat);
// upstairs: built on its own group, lifted clear of the ground floor
root=upper;
box(16.6,.25,10.6,0,-.2,0,0x6b3f55,{transparent:true,opacity:.92});
for(const[x0,x1,c]of[[-8,-4,0x4a78c0],[-4,1,0xc07a50],[1,8,0x9a58a8]])box(x1-x0,.06,10,(x0+x1)/2,-.03,0,c);
wall(0,-5,16,.16,2);wall(-8,0,.16,10,2);wall(8,0,.16,10,2);wall(0,5,16,.16,.4,0xff9ab0);
wall(1,-3,.16,4,2);wall(1,3,.16,4,2);wall(-4,-3.25,.16,3.5,2);wall(-4,3.25,.16,3.5,2);
const hinge2=new THREE.Group();hinge2.position.set(1,0,-1);upper.add(hinge2);
const door2=box(.18,1.9,2,0,.96,1,0xd98a4e,{emissive:0xff1a3c,emissiveIntensity:0},hinge2);
cyl(1.8,1.8,.02,4.6,.02,.6,0x7fe0d0);
box(3,.4,2.1,5.9,.22,-2.2,0x4a5e9a);box(2.8,.22,1.95,5.9,.53,-2.2,0xfff1dc);box(1.9,.18,2,5.4,.72,-2.2,0x5ee0c0);box(.65,.2,1.4,6.9,.74,-2.2,0xbdb4e6);box(.2,1.1,2.2,7.5,.55,-2.2,0x4a5e9a);
sleeper({head:[6.82,1,-2.45],r:.28,top:.81,legs:5.3,skin:0xc07a55,hair:0x5a3020,duvet:0x5ee0c0,sheet:0xfff1dc});
box(.36,.06,.62,6.8,.87,-1.7,0x14202a,{emissive:0x2fffd8,emissiveIntensity:.7});
for(const[x,z,c]of[[2.4,3.4,0xff5f7e],[3.3,3.9,0xffd166],[3,2.9,0x5ab8ff]])box(.55,.55,.55,x,.28,z,c);
ball(.38,6.8,.38,3.4,0xc08a5a);ball(.26,6.8,.9,3.4,0xc08a5a);for(const d of[-.2,.2])ball(.1,6.8,1.14,3.4+d,0xc08a5a);
box(2.4,.1,1,-6,.8,-4,0xd98a4e);for(const x of[-7,-5])box(.1,.8,.9,x,.4,-4,0x8a4a5e);box(1,.65,.06,-6,1.2,-4.3,0x7df9ff,{emissive:0x39c8ff,emissiveIntensity:.8});
box(2.2,.35,3,-6.4,.2,2.4,0xb79cff);
for(let i=0;i<5;i++)box(.1,.7,.1,-3.6+i*.55,.35,2.3,0xffd166);box(2.4,.1,.12,-2.5,.72,2.3,0xffd166);
const alarm2=new THREE.Group();upper.add(alarm2);
cyl(.45,.5,.25,-1.5,2.1,0,0xfff6ea,{},alarm2);const led2=cyl(.16,.16,.08,-1.5,2.26,0,0x55ffb0,{emissive:0x18c878,emissiveIntensity:.5},alarm2);
const U2={t:U.t,power:U.power,fade:U.fade,open:{value:1},src:{value:new THREE.Vector2(-2.5,3.4)},amp:{value:.45}};
const heat2=new THREE.Mesh(heat.geometry,new THREE.ShaderMaterial({uniforms:U2,transparent:true,depthWrite:false,blending:THREE.AdditiveBlending,vertexShader:heat.material.vertexShader,fragmentShader:heat.material.fragmentShader}));
heat2.rotation.x=-Math.PI/2;heat2.position.y=.07;upper.add(heat2);
root=ground;
// stairs in the hallway
for(let i=0;i<9;i++)box(.34,.16,1.3,-3.7+i*.34,.1+i*.3,3.9,0xd9a066);
// sound climbing the stairwell
const S=260,sp=new Float32Array(S*3),sg=new THREE.BufferGeometry();sg.setAttribute('position',new THREE.BufferAttribute(sp,3));
const stream=new THREE.Points(sg,new THREE.PointsMaterial({size:.22,map:dot0(),color:0xffa040,transparent:true,opacity:0,blending:THREE.AdditiveBlending,depthWrite:false}));stream.frustumCulled=false;scene.add(stream);
function dot0(){const c=document.createElement('canvas');c.width=c.height=32;const g=c.getContext('2d'),r=g.createRadialGradient(16,16,0,16,16,16);r.addColorStop(0,'#fff');r.addColorStop(1,'transparent');g.fillStyle=r;g.fillRect(0,0,32,32);return new THREE.CanvasTexture(c)}
// 3D rings, clipped to the hallway
const clip=[new THREE.Plane(V(1,0,0),3.9),new THREE.Plane(V(-1,0,0),.92),new THREE.Plane(V(0,0,1),4.9),new THREE.Plane(V(0,0,-1),4.9)];
const rings=Array.from({length:9},()=>{const m=new THREE.Mesh(new THREE.TorusGeometry(1,.022,8,120),new THREE.MeshBasicMaterial({color:0xffb04a,transparent:true,opacity:0,clippingPlanes:clip,blending:THREE.AdditiveBlending,depthWrite:false}));m.rotation.x=Math.PI/2;m.userData.a=9;ground.add(m);return m});
let ringN=0,ringT=0;
// sound particles
const N=2200,pos=new Float32Array(N*3).fill(-99),col=new Float32Array(N*3),vel=Array.from({length:N},()=>V(0,0,0)),life=new Float32Array(N),str=new Float32Array(N);
const geo=new THREE.BufferGeometry();geo.setAttribute('position',new THREE.BufferAttribute(pos,3));geo.setAttribute('color',new THREE.BufferAttribute(col,3));
const dot=document.createElement('canvas');dot.width=dot.height=32;{const g=dot.getContext('2d'),r=g.createRadialGradient(16,16,0,16,16,16);r.addColorStop(0,'#fff');r.addColorStop(.35,'rgba(255,255,255,.7)');r.addColorStop(1,'transparent');g.fillStyle=r;g.fillRect(0,0,32,32)}
const pts=new THREE.Points(geo,new THREE.PointsMaterial({size:.2,map:new THREE.CanvasTexture(dot),vertexColors:true,transparent:true,blending:THREE.AdditiveBlending,depthWrite:false}));
pts.frustumCulled=false;ground.add(pts);
let next=0,closed=false,swing=1.75,swingV=0,shake=0,hit=true;
function emit(n){for(let k=0;k<n;k++){const i=next++%N,a=Math.random()*6.283,u=Math.random()*1.1-.9,s=2.6+Math.random()*1.8,r=Math.sqrt(1-u*u);
 pos.set([-1.5,2.6,0],i*3);vel[i].set(Math.cos(a)*r*s,u*s,Math.sin(a)*r*s);life[i]=1;str[i]=1}}
function step(dt,fade){for(let i=0;i<N;i++){const j=i*3;if(life[i]<=0){pos[j+1]=-99;continue}
 life[i]-=dt*.22;const v=vel[i],px=pos[j];let x=px+v.x*dt,y=pos[j+1]+v.y*dt,z=pos[j+2]+v.z*dt;
 if(y<.12||y>2.6){v.y*=-1;y=Math.min(2.6,Math.max(.12,y))}
 if(x<-7.9||x>7.9){v.x*=-1;x=px;str[i]*=.8}
 if(z<-4.9||z>4.9){v.z*=-1;z=pos[j+2];str[i]*=.8}
 for(const[wx,gap]of[[1,1],[-4,1.5]])if((px-wx)*(x-wx)<0){const inGap=Math.abs(z)<gap;
  if(wx===1&&closed&&inGap){if(Math.random()<.07)str[i]*=.35;else{v.x*=-1;x=px;str[i]*=.72}}else if(!inGap){v.x*=-1;x=px;str[i]*=.7}}
 pos[j]=x;pos[j+1]=y;pos[j+2]=z;
 const b=Math.max(0,life[i])*str[i]*fade,in_=x>1;col[j]=b*(in_&&!closed?.25:1);col[j+1]=b*(in_?(closed?.3:1):.55);col[j+2]=b*(in_?(closed?1:.55):.18)}
 geo.attributes.position.needsUpdate=geo.attributes.color.needsUpdate=true}
let ctx,gain,filt,soundOn=true,running=false,t0=0;
function audio(){if(ctx){ctx.resume();return}ctx=new AudioContext();const o=ctx.createOscillator();o.type='square';o.frequency.value=3100;
 filt=ctx.createBiquadFilter();filt.type='lowpass';gain=ctx.createGain();gain.gain.value=0;o.connect(filt).connect(gain).connect(ctx.destination);o.start()}
const beeping=t=>{const p=t%4;return p<3&&p%1<.5};
const age=()=>+$('age').value;
function volume(on){if(!gain)return;const v=on&&soundOn?.06*Math.pow(10,-((79-pillow(shownFloor()))*.8+loss(age())*.7)/20):0;
 gain.gain.setTargetAtTime(v,ctx.currentTime,.01);filt.frequency.setTargetAtTime(closed||age()>60?3300:12000,ctx.currentTime,.05)}
$('go').onclick=()=>{running=!running;$('go').textContent=running?'Stop alarm':'Test alarm';if(running){audio();t0=performance.now();ringT=0}else{volume(false);verdict();setNum(null)}};
$('door').onclick=()=>{closed=!closed;hit=false;$('door').textContent=closed?'Open bedroom doors':'Shut bedroom doors';$('door').classList.toggle('on',closed);if(running)verdict()};
const slider=()=>{$('ageV').textContent=age();$('age').style.setProperty('--p',(age()-20)/.6+'%');
 $('heard').textContent=loss(age())<1?'':'A typical '+age()+'-year-old loses about '+Math.round(loss(age()))+' dB at this pitch.'};
$('age').oninput=slider;slider();
$('snd').onclick=()=>{soundOn=!soundOn;$('snd').textContent=soundOn?'Sound on':'Sound off'};
let floor='ground',extra=false;
const pillow=f=>f==='ground'?(closed?63:79):extra?(closed?68:83):(closed?49:61);
const shownFloor=()=>floor==='ground'?'ground':'upper';
function verdict(){$('where').textContent=floor==='ground'?'Pillow, ground floor':floor==='upper'?'Pillow, upstairs':'Weakest pillow: upstairs';
 const level=pillow(shownFloor()),ok=level>=75,e=$('verdict');
 if(!running){e.textContent='Press Test alarm';e.style.background='';e.style.color='';$('bar').style.width='0';return}
 setNum(level);$('bar').style.width=(level-40)*2+'%';$('bar').style.background=ok?'linear-gradient(90deg,#3affc3,#b8ff6a)':'linear-gradient(90deg,#ff9f43,#ff4d6d)';
 e.textContent=ok?'Meets target':'Below target';e.style.background=ok?'#3affc3':'#ff4d6d';e.style.color=ok?'#10233a':'#fff'}
setNum(null);$('go').addEventListener('click',()=>verdict());
// callouts
const tags=[{p:V(-1.5,3,0),up:56},{p:V(1,2.6,0),up:92},{p:V(6.6,1,-1.4),up:150},{p:V(6.8,.9,-1.7),up:80},{p:V(-1.5,2.3,0),up:44}].map(t=>{t.el=document.body.appendChild(Object.assign(document.createElement('div'),{className:'tag'}));
 const ns='http://www.w3.org/2000/svg';t.line=$('lines').appendChild(document.createElementNS(ns,'line'));t.dot=$('lines').appendChild(document.createElementNS(ns,'circle'));t.dot.setAttribute('r',3.5);return t});
function callouts(){const text=[['Smoke alarm',running?'3.1 kHz beeping':'3.1 kHz'],[closed?'Door −16 dB':'Door open',closed?'most sound stays out':'sound gets through'],['Pillow '+(running?pillow('ground')+' dBA':''),'phone listening'],
 ['Upstairs pillow '+(running?pillow('upper')+' dBA':''),extra?'own alarm added':'hears only the stairs'],[extra?'Linked alarm':'No alarm up here',extra?'sounds with the one below':'try adding one']];
 const top=innerWidth<760?150:0,lift=upper.position.y;
 tags.forEach((t,i)=>{const onUp=i>2,pt=t.p.clone();if(onUp)pt.y+=lift;const q=pt.project(camera),x=(q.x+1)/2*innerWidth,y=(1-q.y)/2*innerHeight,w=t.el.offsetWidth;
  const html=`${text[i][0]}<small>${text[i][1]}</small>`;if(t.html!==html)t.el.innerHTML=t.html=html;
  const tx=Math.min(innerWidth-w-6,Math.max(6,x-w/2)),ty=Math.max(top||70,y-(top?t.up*.6:t.up)),vis=(onUp?upper.visible:ground.visible&&!(floor==='both'&&i===2&&innerWidth<760))&&q.z<1&&x>0&&x<innerWidth&&y>0&&y<innerHeight;
  t.el.style.transform=`translate(${tx}px,${ty}px)`;t.el.style.display=vis?'':'none';t.line.style.display=t.dot.style.display=vis?'':'none';
  t.line.setAttribute('x1',x);t.line.setAttribute('y1',y);t.line.setAttribute('x2',tx+w/2);t.line.setAttribute('y2',ty+t.el.offsetHeight);t.dot.setAttribute('cx',x);t.dot.setAttribute('cy',y)})}
// camera
const views={home:[[-2,13.5,15],[0,0,.6]],bed:[[9,7.5,6.5],[4.6,.7,-1.3]],hall:[[-1.5,7,9],[-1.5,1.3,0]],living:[[-10,7.5,7],[-5.6,.6,-1]],both:[[-4,17,23],[0,3,.5]],upper:[[-2,13.5,15],[0,0,.6]]};
let goal=null,current='home';
function view(n,snap){const[p,t]=views[n],tall=innerWidth<760,target=V(...t),off=V(...p).sub(target);if(tall)off.multiplyScalar(n==='home'||n==='upper'?2.25:n==='both'?1.9:1.7);
 current=n;goal={p:target.clone().add(off),t:target};if(snap){camera.position.copy(goal.p);orbit.target.copy(target);goal=null}
 document.querySelectorAll('#rooms button').forEach(b=>b.classList.toggle('on',b.dataset.v===n))}
function setFloor(f,snap){floor=f;ground.visible=f!=='upper';upper.visible=f!=='ground';upper.position.y=f==='both'?6:0;
 document.querySelectorAll('#floors button').forEach(b=>b.classList.toggle('on',b.dataset.f===f));verdict();view(f==='both'?'both':f==='upper'?'upper':'home',snap)}
document.querySelectorAll('#floors button').forEach(b=>b.onclick=()=>setFloor(b.dataset.f));
$('up').onclick=()=>{extra=!extra;$('up').textContent=extra?'Remove upstairs alarm':'Add upstairs alarm';$('up').classList.toggle('on',extra);if(floor==='ground')setFloor('both');else verdict()};
alarm2.visible=false;upper.visible=false;orbit.addEventListener('start',()=>goal=null);
setFloor('ground',true);
document.querySelectorAll('#rooms button').forEach(b=>b.onclick=()=>{if(floor!=='ground')setFloor('ground',true);view(b.dataset.v)});
let last=performance.now(),power=0;
function frame(now){const dt=Math.min((now-last)/1000,.05);last=now;
 const on=running&&beeping((now-t0)/1000),fade=1-loss(age())/52;
 if(on){emit(Math.round(420*dt));ringT-=dt;if(ringT<=0){rings[ringN++%9].userData.a=0;ringT=.17}}else ringT=0;
 volume(on);step(dt,fade);
 power+=((running?(on?1:.55):0)-power)*Math.min(1,dt*7);U.power.value=power;U.t.value=now/1000;U.fade.value=fade;
 U.open.value+=((closed?0:1)-U.open.value)*Math.min(1,dt*5);
 for(const r of rings){const a=r.userData.a+=dt;r.scale.setScalar(.6+a*3.4);r.position.set(-1.5,Math.max(.25,2.7-a*2.2),0);r.material.opacity=Math.max(0,1-a/1.3)*fade}
 // spring door with a small shake when it shuts
 swingV+=(((closed?0:1.75)-swing)*120-swingV*13)*dt;swing+=swingV*dt;
 if(closed&&swing<=0){swing=0;swingV*=-.25;if(!hit){hit=true;shake=calm?0:.16}}
 hinge.rotation.y=hinge2.rotation.y=swing;
 alarm2.visible=extra;door2.material.emissiveIntensity=closed?(running?(on?1.3:.45):.25):0;led2.material.emissiveIntensity=on&&extra?4:.5;
 U2.open.value=U.open.value;U2.src.value.set(extra?-1.5:-2.5,extra?0:3.4);U2.amp.value+=((extra?1:.45)-U2.amp.value)*Math.min(1,dt*4);
 stream.material.opacity+=((floor==='both'&&on?.9:0)-stream.material.opacity)*Math.min(1,dt*6);
 for(let i=0;i<S;i++){const k=(now/2600+i/S)%1,a=i*2.4;sp.set([-3.7+k*3+Math.cos(a)*.35*(1+k),.4+k*5.7,3.9+Math.sin(a)*.35*(1+k)],i*3)}sg.attributes.position.needsUpdate=true;
 for(const{m,i,at}of zs){const k=calm?i/3+.15:(now/2600+i/3)%1;m.position.set(at[0]+k*.35,at[1]+k*1.1,at[2]+Math.sin(k*5)*.12);m.scale.setScalar(.22+k*.3);m.material.opacity=Math.sin(k*Math.PI)*.85}
 door.material.emissiveIntensity=closed?(running?(on?1.3:.45):.25):0;
 led.material.emissiveIntensity=on?4:.4;alarmLight.intensity=on?30:0;phoneLight.intensity=1.2+Math.sin(now/400)*.4;
 if(goal){const k=1-Math.exp(-dt*3.2);camera.position.lerp(goal.p,k);orbit.target.lerp(goal.t,k);if(camera.position.distanceTo(goal.p)<.03)goal=null}
 orbit.update();
 const home=camera.position.clone(),s=now/1000;shake*=Math.exp(-dt*9);
 if(!calm)camera.position.add(V(Math.sin(s*.33)*.22,Math.sin(s*.47)*.12,0));
 camera.position.add(V(Math.sin(s*70)*shake,Math.cos(s*83)*shake,0));camera.lookAt(orbit.target);camera.updateMatrixWorld();
 composer.render();callouts();camera.position.copy(home);requestAnimationFrame(frame)}
requestAnimationFrame(frame);
addEventListener('resize',()=>{camera.aspect=innerWidth/innerHeight;camera.updateProjectionMatrix();renderer.setSize(innerWidth,innerHeight);composer.setSize(innerWidth,innerHeight);view(current,true)});

