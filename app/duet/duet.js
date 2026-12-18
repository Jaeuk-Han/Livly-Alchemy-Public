(function (global) {
"use strict";
const here = new URL("art/",document.currentScript.src||document.baseURI);
const I=[1,0,0,0,1,0], T=(x,y)=>[1,0,x,0,1,y], S=(k)=>[k,0,0,0,k,0], 
 R=a=>{let b=a*Math.PI/180,c=Math.cos(b),s=Math.sin(b);return [c,-s,0,s,c,0]},
 M=(a,b)=>[a[0]*b[0]+a[1]*b[3],a[0]*b[1]+a[1]*b[4],a[0]*b[2]+a[1]*b[5]+a[2],
 a[3]*b[0]+a[4]*b[3],a[3]*b[1]+a[4]*b[4],a[3]*b[2]+a[4]*b[5]+a[5]],
 mat=(...a)=>a.reduce(M,I),mset=(c,m)=>c.transform(m[0],m[3],m[1],m[4],m[2],m[5]),
 point=(m,x,y)=>[m[0]*x+m[1]*y+m[2],m[3]*x+m[4]*y+m[5]],
 clamp=x=>Math.min(1,Math.max(0,x)),ease=x=>x*x*(3-2*x),step=(t,a,b)=>ease(clamp((t-a)/(b-a))),
 pop=(t,a,b)=>{let x=clamp((t-a)/(b-a))-1;return 1+2.5*x*x*x+1.5*x*x},
 tau=2*Math.PI, sin=Math.sin,cos=Math.cos;
// While the picture is drawn the stir (7.06 s to 9.24 s of the story) is played again, lap after lap. OFF is how many seconds of
// laps have been added (the film's own clock is t+OFF and never goes back): breathing, sway, steam and dust run on that clock,
// so a new lap begins where the last one ended. LAP is how many laps have been added.
let OFF=0,LAP=0;
const LAPSEC=2.18,STIR0=7.06,STIR1=9.24;
const can=(w,h)=>{let a=document.createElement('canvas'); a.width=w;a.height=h;return a};
const load=async url=>{const i=new Image();i.src=url;await i.decode();return i};
function box(b){return {x:b[0],y:b[1],w:b[2]-b[0],h:b[3]-b[1],cx:(b[0]+b[2])/2,cy:(b[1]+b[3])/2}}
function bounds(c,compare=null,alpha=14){
 const w=c.width,h=c.height,d=c.getContext("2d").getImageData(0,0,w,h).data,alt=compare?.getContext('2d').getImageData(0,0,w,h).data;
 let x0=w,y0=h,x1=-1,y1=-1,n=0,px=0,py=0;
 for(let y=0,k=0;y<h;y++)for(let x=0;x<w;x++,k+=4){
   if(alt?(Math.abs(d[k]-alt[k])+Math.abs(d[k+1]-alt[k+1])+Math.abs(d[k+2]-alt[k+2])+Math.abs(d[k+3]-alt[k+3])<22||Math.max(d[k+3],alt[k+3])<10):d[k+3]<alpha) continue;
   if(x<x0)x0=x;if(x>x1)x1=x;if(y<y0)y0=y;if(y>y1)y1=y;n++;px+=x;py+=y;
 }
 return n?{...box([x0,y0,x1+1,y1+1]),n,px:px/n,py:py/n}:null;
}
function drawAt(c,p,m){ c.save();mset(c,m);c.drawImage(p.image,0,0);c.restore(); }
async function unpack(data){
 if(!data)return null;
 if(data.parts.every(p=>p.image))return data;
 const parts=await Promise.all(data.parts.map(async p=>({...p,image:p.image||await load(p.src)})));
 return {...data,parts};
}
function frameBox(a,b) {
 const points=[];
 for (const d of [a,b]) for(const p of d.parts){
   const m=p.world;for(const i of [0,p.image.width])for(const j of [0,p.image.height])points.push(point(m,i,j));
 }
 const x=points.map(q=>q[0]),y=points.map(q=>q[1]),left=Math.floor(Math.min(...x))-4,top=Math.floor(Math.min(...y))-4;
 const w=Math.ceil(Math.max(...x)-left)+5,h=Math.ceil(Math.max(...y)-top)+5;
 const s=Math.min(1.25,1800/Math.max(w,h));
 function render(d){const v=can(Math.ceil(w*s),Math.ceil(h*s)),g=v.getContext('2d',{willReadFrequently:true});g.scale(s,s);g.translate(-left,-top);for (const p of d.parts)drawAt(g,p,p.world);return v}
 const A=render(a),B=a===b?A:render(b),aa=bounds(A),bb=bounds(B);
 const diff=A===B?null:bounds(B,A),u=box([Math.min(aa.x,bb.x),Math.min(aa.y,bb.y),Math.max(aa.x+aa.w,bb.x+bb.w),Math.max(aa.y+aa.h,bb.y+bb.h)]);
 let nearest=null;
 if(diff){
   const d=B.getContext('2d').getImageData(0,0,B.width,B.height).data,orig=A.getContext('2d').getImageData(0,0,A.width,A.height).data;
   let best=Infinity;
   for(let j=diff.y;j<diff.y+diff.h;j++)for(let i=diff.x;i<diff.x+diff.w;i++){
     const k=4*(j*B.width+i);
     if(Math.max(d[k+3],orig[k+3])<60||Math.abs(d[k]-orig[k])+Math.abs(d[k+1]-orig[k+1])+Math.abs(d[k+2]-orig[k+2])+Math.abs(d[k+3]-orig[k+3])<36)continue;
     const score=(i-diff.px)**2+(j-diff.py)**2;
     if(score<best){best=score;nearest={x:i,y:j}}
   }
 }
 return {A,B,aa,bb,s,left,top,u,diff,hit:nearest||{x:diff?.px||u.cx,y:diff?.py||u.cy}};
}
// What some of the layers cover at rest, in the Livly's own units: its face, its head with all that grows on it or is worn there.
function partsBox(d,frame,keep){
 const v=can(frame.A.width,frame.A.height),g=v.getContext('2d',{willReadFrequently:true});g.scale(frame.s,frame.s);g.translate(-frame.left,-frame.top);
 let n=0;for(const p of d.parts)if(keep(p)){drawAt(g,p,p.world);n++}
 const b=n?bounds(v):null;
 return b?{x:b.x/frame.s+frame.left,y:b.y/frame.s+frame.top,w:b.w/frame.s,h:b.h/frame.s}:null;
}
// The least change to a camera (centre x, y and zoom k) that keeps these boxes in the picture. The camera's centre is drawn at
// (215,433) of a 430-wide picture; view is the part of the picture that is free (l, r, t, b). Never zooms in, never below kmin.
function frameOn(want,boxes,view,kmin=.5){
 let x0=1e9,y0=1e9,x1=-1e9,y1=-1e9;
 for(const b of boxes){if(!b)continue;x0=Math.min(x0,b.x);y0=Math.min(y0,b.y);x1=Math.max(x1,b.x+b.w);y1=Math.max(y1,b.y+b.h)}
 if(x1<x0)return want;
 const k=Math.max(kmin,Math.min(want.k,(view.r-view.l)/(x1-x0),(view.b-view.t)/(y1-y0)));
 const within=(v,lo,hi)=>lo>hi?(lo+hi)/2:Math.min(hi,Math.max(lo,v));
 return {k,x:within(want.x,x1-(view.r-215)/k,x0+(215-view.l)/k),y:within(want.y,y1-(view.b-433)/k,y0+(433-view.t)/k)};
}
// must: always in the picture. nice: in the picture too when that costs no more than a fifth of the zoom.
const fit2=(want,must,nice,view)=>frameOn(frameOn(want,[...must,...nice],view,want.k*.8),must,view);
const grown=(b,n)=>b&&{x:b.x-n,y:b.y-n,w:b.w+2*n,h:b.h+2*n};
const spr=(c,i,r,x,y,w,h)=>c.drawImage(i,...r,x,y,w,h);
function glow(c,x,y,r,color){const g=c.createRadialGradient(x,y,0,x,y,r);g.addColorStop(0,color);g.addColorStop(1,'rgba(255,195,90,0)');c.fillStyle=g;c.fillRect(x-r,y-r,2*r,2*r)}
function star(c,x,y,r,angle=0,color='#ffe7a2'){
 c.save();c.translate(x,y);c.rotate(angle);c.scale(r,r);c.beginPath();c.moveTo(0,-1);
 c.bezierCurveTo(.11,-.22,.15,-.12,.66,0);c.bezierCurveTo(.15,.12,.11,.22,0,1);
 c.bezierCurveTo(-.11,.22,-.15,.12,-.66,0);c.bezierCurveTo(-.15,-.12,-.11,-.22,0,-1);
 c.fillStyle=color;c.fill();c.restore();
}
const P=Math.PI,mix=(a,b,u)=>a+(b-a)*u,rad=a=>a*P/180, bell=(x,a,b,c,d)=>step(x,a,b)-step(x,c,d), bounce=(t,a,d)=>sin(P*clamp((t-a)/d));
const ell=(c,x,y,w,h,color,angle=0)=>{c.fillStyle=color;c.beginPath();c.ellipse(x,y,w,h,angle,0,tau);c.fill()};
const saved=(c,fn)=>{c.save();fn();c.restore()};
function sprite(c,im,x,y,w,a=0,rx=.5,ry=.5){
 c.save();c.translate(x,y);c.rotate(rad(a));const h=w*im.height/im.width;c.drawImage(im,-w*rx,-h*ry,w,h);c.restore();
}
function keys(t,values){
 for(let j=1;j<values.length;j++){
  const [e,v]=values[j],[s,w]=values[j-1];
  if(t<=e)return mix(w,v,step(t,s,e));
 }return values.at(-1)[1];
}
// Palette for the near sleeve in this rig. Match the shirt's cream and graphite,
 // preserving the fabric texture, the cuff shadow and the original hand colours.
const sleeveMaterials={
 arm_upper:[246,229,195,135,125,118],
 arm_cup:  [248,230,196,140,131,122],
 arm_relax:[245,226,190,137,127,119],
 arm_grip: [247,230,195,141,132,124]
};
const shirtStock=[251,245,226,141,137,135];
const clothCache=new WeakMap();
function costume(name,im){
 if(clothCache.has(im))return clothCache.get(im);
 const src=sleeveMaterials[name],w=im.width,h=im.height;
 const layer=can(w,h),c=layer.getContext('2d');
 c.drawImage(im,0,0);
 const frame=c.getImageData(0,0,w,h),d=frame.data;
 for(let j=0;j<d.length;j+=4){
   if(!d[j+3])continue;
   const x=j/4%w,y=Math.floor(j/4/w);
   if((name==='arm_relax'&&y>=292)||(name==='arm_grip'&&x>=170)||(name==='arm_cup'&&x>=153))continue;
   const cloth=1-step(d[j]-d[j+1],24,45);
   const light=clamp((d[j+1]-src[4])/(src[1]-src[4]));
   for(let q=0;q<3;q++){
     const lift=mix(shift(q+3),shift(q),light);
     d[j+q]+=lift*cloth;
   }
 }
 function shift(k){return shirtStock[k]-src[k]}
 c.putImageData(frame,0,0);clothCache.set(im,layer);return layer;
}
const pics=new Map();
function file(s){
 const url=globalThis.MixDuetArt?.[s]||globalThis.DuetLocalCloth?.[s]||new URL(s,here).href;
 if(!pics.has(url))pics.set(url,load(url));
 return pics.get(url)
}
const names='head body arm arm_grip arm_cup arm_relax arm_upper cauldron ladle bench crate mixterin bg_stage'.split(' ');
async function art(m1,m2){
 const imgs=await Promise.all([...names.map(n=>file(n+(n==='bg_stage'?'.jpg':'.png'))),file(m1),m2?file(m2):null]);
 const items=Object.fromEntries([...names,'first','second'].map((n,i)=>[n,imgs[i]]));
 for(const n of Object.keys(sleeveMaterials))items[n]=costume(n,items[n]);
 return items;
}
// All acting uses original bone pivots. Observe the nose/contact point in
// the current pose, including trunk attachments and separate forelegs.
function buildRig(d,frame,bbox){
 const rules=global.DuetPoses?.[d.archetype]||{},sp=rules.species?.[d.species]||{};
 const head=d.parts.find(p=>p.bone==='head'&&p.kind==='base');
 if(!head)throw Error('Head missing');
 const role=sp.roles?.nose||{bone:'head',uv:[.08,.66]};
 const src=d.parts.find(p=>p.bone===role.bone&&p.kind==='base')||head;
 const tip=role.uv||[.08,.66];
 const at=(p,uv)=>point(p.world,p.image.width*uv[0],p.image.height*uv[1]);
 const mouth=at(src,tip);
 const feet=d.parts.filter(p=>p.kind==='base'&&/(leg|foot|hind|fore|paw)/.test(p.bone)&&!/(upper|thigh)/.test(p.bone));
 const box= {x:bbox.x/frame.s+frame.left,y:bbox.y/frame.s+frame.top,w:bbox.w/frame.s,h:bbox.h/frame.s};
 const floor=box.y+box.h;
 const pose=(t,arr,amt=1)=>{
  const bones={},m={},ck=t+OFF;
  for(const b of d.bones){
   const delay=rules.lag?.[b.id.split('_')[0]]||0;
   let a=0;
   for(const [name,q] of arr){
    const v=typeof q==='function'?q(t-delay):q;
    if(!v)continue;
    const prop=b.id+'|rot';
    a+=(rules.species_overrides?.[d.species]?.[name]?.[prop]??rules.poses?.[name]?.[prop]??0)*v;
   }
   if(b.id==='head')a+=sin(3*ck)*1.38;
   if(b.id==='torso')a+=sin(2.1*ck)*.46;
   if(b.id.startsWith('tail'))a+=sin(4.7*ck+b.id.length)*5.5;
   if(b.id.startsWith('ear'))a+=sin(4.3*ck+(b.id.includes('near')?1:0))*(1.2+bell(t,3.4,3.65,3.9,4.37)*6);
   bones[b.id]=mat(bones[b.parent]||I,b.rel,R(amt*a));
  }
  for(const p of d.parts)m[p.id]=M(bones[p.bone],p.rel);
  const at=(p,u,v)=>point(m[p.id],p.image.width*u,p.image.height*v);
  let low=floor;
  if(feet.length)low=Math.max(...feet.map(f=>at(f,.5,.975)[1]));
  return {m,nose:at(src,...tip),face:at(head,.35,.50),low};
 };
 const rest=pose(0,[],0);
 const kids=new Set(['head']);for(let more=true;more;){more=false;for(const b of d.bones)if(b.parent&&kids.has(b.parent)&&!kids.has(b.id)){kids.add(b.id);more=true}}
 const face=partsBox(d,frame,p=>p.bone==='head'&&p.kind==='base')||box;
 const top=partsBox(d,frame,p=>kids.has(p.bone))||face;      // antlers, ears, and whatever was mixed onto them
 const inFrame=b=>{const q={x:(b.x-frame.left)*frame.s,y:(b.y-frame.top)*frame.s,w:b.w*frame.s,h:b.h*frame.s};return {...q,cx:q.x+q.w/2,cy:q.y+q.h/2}};
 return {d,box,head,pose,mouth,floor,rest,feet,face,top,faceF:inFrame(face),
    draw(c,p,x,y,k){c.save();c.translate(x,y);c.scale(k,k);for(const l of d.parts)drawAt(c,l,p.m[l.id]);c.restore()}};
}
// Body-only heights from tools/size_check.py on the unmodified species.  Do not use antlers or a long tail to size the animal.
const sizes={stella:[694,.88],lepus:[467,.4],tori:[556,.39],momori:[801,.42],rozerula:[684,.68],momoth:[419,.57],pigmy_mound:[564,.49],pygmy:[552,.41],pongu:[828,.37]};
const HOM=340;
function actorScale(a) {
 const entry=sizes[a.d.species];
 const height=a.d.bodyHeight||entry?.[0]||a.box.h;
 const ratio=a.d.bodyRatio||entry?.[1]||.50;
 return HOM*ratio/height;
}
function putActor(c,actor,t,s,x,y){
 const {pose,rest,mouth,floor,box}=actor;
 const jump=bounce(t,5.58,.61);
 const qs=[['peek',v=>.44*bell(v,.48,1.58,1.91,2.48)+.52*bell(v,7.1,7.54,8.1,8.67)+.61*bell(v,9.32,10.1,10.45,10.78)],
 ['give_ready',v=>.72*bell(v,3.23,4.02,4.18,4.54)],['give_push',v=>.96*bell(v,4.18,4.53,5.04,5.44)],
 ['startle',v=>.96*bell(v,5.48,5.67,5.84,6.39)+.6*bell(v,10.4,10.66,10.85,11.25)],
 ['look_avatar',v=>.75*bell(v,2.61,2.93,3.18,3.6)+(LAP?0:.66*bell(v,6.34,6.87,7.13,7.55))],
 ['cheer_a',v=>.56*bell(v,10.62,11.2,11.37,12.02)]];
 const p=pose(t,qs);
 const target=bell(t,3.91,4.52,5.02,5.52);
 const back=bell(t,5.49,5.77,6.32,6.94);
 const approach=bell(t,10.48,11.3,13.6,14.9);
 const xx=x+back*17-9*approach+2.5*sin(2*(t+OFF)), yy=y-18*jump-10*bounce(t,10.67,.48);
 const dx=xx-s*mouth[0],dy=yy-s*mouth[1]-s*(p.low-rest.low);
 // A contact-driven action. Without a second fruit, the Livly nudges a bubble.
 const u=step(t,4.53,4.98);
 const ax=mix(dx,335-27*u-s*p.nose[0],target);
 const ay=mix(dy,495+2*u-s*p.nose[1],target);
 const nose=[ax+p.nose[0]*s,ay+p.nose[1]*s];
 const footY=y+s*(floor-mouth[1]);
 if(c){
  const cx=x+s*(box.x+box.w*.50-mouth[0]);
  if(footY<627){
   const w=Math.max(159,Math.min(269,box.w*s+28)),h=Math.max(82,676-footY);
   c.drawImage(c.art.crate,cx-w/2,footY-11,w,h+10)
  }
  ell(c,cx,footY,box.w*s*.37,10,'#50261750');
  actor.draw(c,p,ax,ay,s);
 }
 return {nose,face:[ax+p.face[0]*s,ay+p.face[1]*s],footY};
}
// The shadow, blade, wake and hand all use this path. The grip and bowl are fixed points on the same spoon.
const SWIRL=2*Math.PI/1.09;

function ladleAt(t) {
 const angle=(t-7.06)*SWIRL+1.1;
 const roll=step(t,6.49,7.06)*(1-step(t,9.24,9.59));
 const dip=bell(t,6.36,6.86,9.33,9.68);
 const travel=bell(t,6.16,6.73,9.42,9.94);
 const immersion=bell(t,6.69,6.87,9.33,9.49);
 const x=218+roll*24*cos(angle)-14*(1-travel);
 const y=529.5+roll*6.30*sin(angle)-37*(1-dip)-15*(1-travel);
 const a=.52-.172*roll*cos(angle)+.035*roll*sin(angle)-.44*(1-dip);
 const gx=x-95*cos(a), gy=y-95*sin(a);
 return {x,y,a,gx,gy,wet:immersion,angle,roll,opacity:bell(t,6.2,6.43,9.56,9.81)};
}
function twoLink(sx,sy,hx,hy){
 const L=44, F=56, theta=Math.atan2(hy-sy,hx-sx);
 const d=Math.max(13,Math.min(99.98,Math.hypot(hx-sx,hy-sy)));
 const aa=theta+Math.acos(Math.max(-1,Math.min(1,(L*L+d*d-F*F)/(2*L*d))));
 const ex=sx+L*cos(aa),ey=sy+L*sin(aa);
 return {sx,sy,ex,ey,hx:sx+d*cos(theta),hy:sy+d*sin(theta),aa,bb:Math.atan2(sy+d*sin(theta)-ey,sx+d*cos(theta)-ex)};
}
// Interpolate rotations into the reach, so that the elbow doesn't sweep
// behind the actor while a straight hand target passes close to the shoulder.
function raiseArm(sx,sy,tx,ty,rest,u){
 const goal=twoLink(sx,sy,tx,ty);
 if(u>=1)return goal;
 const aa=mix(P*.5+rest,goal.aa,u),bb=mix(P*.5+rest,goal.bb,u);
 const ex=sx+44*cos(aa),ey=sy+44*sin(aa);
 return {sx,sy,aa,bb,ex,ey,hx:ex+56*cos(bb),hy:ey+56*sin(bb)};
}
function sleeve(c,arm){
 ell(c,arm.ex,arm.ey,11.55,11.55,'#faf4e0');
 c.save();c.translate(arm.sx,arm.sy);c.rotate(arm.aa-P*.5);
 // The source sheet has a stray island to the far right. Only the sleeve is within x=0..142.
 c.drawImage(c.art.arm_upper,0,0,142,296,-12.35,-12,25.5,55);
 c.restore();
}
function wrist(c,arm,grip){
 c.save();c.translate(arm.ex,arm.ey);c.rotate(arm.bb);
 if(grip===null){c.rotate(-P*.5);c.drawImage(c.art.arm_relax,0,0,115,393,-12.65,-12,26,82)}
 else if(grip){
  // Use the opaque palm from the same sprite to close the old through-grip.
  // The far side of the shaft sits behind the knuckles, even at oblique angles.
  const img=c.art.arm_grip;
  c.save();c.translate(56,0);c.scale(79/333,36/152);c.translate(-274,-85);
  c.drawImage(img,205,50,50,77,241,47,60,78);
  c.drawImage(img,0,0);
  c.save();c.beginPath();c.moveTo(237,66);
  c.bezierCurveTo(252,56,279,50,293,58);
  c.bezierCurveTo(281,70,284,86,297,90);
  c.quadraticCurveTo(282,98,286,112);
  c.bezierCurveTo(268,122,243,121,232,105);
  c.closePath();c.clip();c.drawImage(img,204,51,49,76,230,49,70,78);c.restore();
  c.restore()
 }
 else c.drawImage(c.art.arm_cup,-9,-16,82,30);
 c.restore()
}
function tool(c,sp){
 const aa=Math.atan2(365-63,465-90), k=95/Math.hypot(465-90,365-63);
 c.save();c.globalAlpha=sp.opacity;
 c.translate(sp.gx,sp.gy);c.rotate(sp.a);
 c.beginPath();c.rect(2,-53,139,106);c.clip();
 c.rotate(-aa);c.scale(-k,k);c.drawImage(c.art.ladle,-465,-63);
 c.restore()
}
function avatar(c,t,x,foot,k,mode=0) {
 const a=c.art;
 const g=mode?0:1;
 const first=bell(t,.8,1.93,2.36,2.86)*g;
 const shock=(bounce(t,5.52,.60)+.47*bounce(t,10.54,.62))*g;
 const stir=bell(t,6.41,7.04,9.22,9.83)*g;
 const sp=ladleAt(t),wh=sp.angle;
 const nod=v=>keys(v,[[0,0],[.67,-5],[1.61,9],[2.17,-7],[2.59,11],[3.27,-5],[4.41,6],[5.39,11],[5.7,-14],[6.33,2],[7.4,9],[9.1,5],[10.36,14],[10.89,-7],[11.84,0],[12.46,-5]]);
 const turn=(nod(t)+(LAP?(nod(STIR1)-nod(STIR0))*(1-step(t,STIR0,7.6)):0))*g;      // a new lap takes the head from where the last one left it
 const ck=t+(mode?0:OFF);
 const joy=mode?bounce(t,.1,.53)+.74*bounce(t,.69,.52):0;
 const lift=15*shock+20*joy;
 const bodyY=foot-lift;const sway=1.5*sin(ck*3.5)+4*stir*cos(wh);
 const far=(mode?32+69*joy:18+18*first+41*shock+8*stir);
 const armOff=g*bell(t,5.78,6.18,9.82,10.22);
 const palmUse=g*(1-step(t,2.48,2.87))+armOff;
 // Both elbow poses hinge at the same shoulder seam on the body sprite.
 const sx=-30,sy=-171;
 const tx=armOff>0?(sp.gx-x)/k:52+15*first+2*sin(ck*3);
 const ty=armOff>0?(sp.gy-bodyY)/k:-157-17*first+4*cos(2*ck);
 const rest=rad(mode?22+73*joy:8+33*shock-34*bell(t,10.75,11.42,12.88,13.3));
 const hand=raiseArm(sx,sy,tx,ty,rest,palmUse),hx=x+k*hand.hx,hy=bodyY+k*hand.hy;
 const arm={...hand,offset:Math.hypot(hx-sp.gx,hy-sp.gy)};
 if(c){
  ell(c,x-3,foot,46*k,8*k,'#45242155');
  c.save();c.translate(x,bodyY);c.scale(k,k);
  sprite(c,a.arm,14,-171,26,-far,.49,.105);
  c.drawImage(a.body,-48,-190,82,190);
  ell(c,-2,-190,12.6,6.4,'#ec8b96');
  c.save();c.translate(0,-196);c.rotate(rad(turn+sin(ck*2.93)*2+(mode?-5+joy*7:0)));
  c.drawImage(a.head,-75,-144,150,155);
  const smile=mode||t>10.77, close=(mode&&joy>.22)||(!mode&&[.48,2.62,5.79,8.48,11.13].some(h=>Math.abs(t-h)<.083));
  if(smile||close){
   c.translate(-75,-144);c.scale(150/402,155/415);
   if(close){
    for(const [x,y,rx,ry] of [[218,321,33.6,30],[324,323,19.6,25]]){
     c.save();c.translate(x,y);c.scale(rx/32,ry/28);c.beginPath();c.moveTo(-34,-21);c.quadraticCurveTo(-1,-25,33,-19);
     c.bezierCurveTo(37,45,-37,42,-34,-21);c.fillStyle='#f198a0';c.fill();
     c.lineWidth=6;c.lineCap='round';c.strokeStyle='#55446b';c.beginPath();c.moveTo(-26,3);c.quadraticCurveTo(0,smile?-22:16,25,4);c.stroke();c.restore();
    }
   }
   if(smile){
    ell(c,269,383,13,9,'#f197a4');
    c.lineCap='round';c.strokeStyle='#713e58';c.lineWidth=5.5;c.beginPath();c.moveTo(254,379);c.quadraticCurveTo(270,396,284,378);c.stroke();
   }
  }
  c.restore();
  sleeve(c,arm);
  if(sp.opacity<=0)wrist(c,arm,palmUse<.18?null:armOff>0);
  c.restore();
 }
 return {hand:[hx,hy],face:[x+19*k,bodyY-231*k+sway],arm,sp,
   grasp(c){c.save();c.translate(x,bodyY);c.scale(k,k);wrist(c,arm,true);c.restore()}};
}
function room(c,t,x,y,k,relight=0){
 // Distance parallax. Keep the window behind the pair, away from their faces.
 const a=c.art;
 const ground=433+(639-y)*k;
 const w=Math.max(640,643*(1+(k-.72)*.23));
 const dy=ground-.32*w-29;
 const dx=215+(215-x)*.26;
 c.fillStyle='#432122';c.fillRect(-30,-130,490,1160);
 c.drawImage(a.bg_stage,dx-w*.5,dy-w*.66,w,w*1.5);
 const top=dy-w*.66;
 if(top>0){c.drawImage(a.bg_stage,0,0,1024,12,dx-w*.5,-95,w,top+96)}
 if(dy+w*.84<980)c.drawImage(a.bg_stage,0,1522,1024,10,dx-w*.5,dy+w*.84-2,w,230);
 glow(c,dx-51,dy-w*.39,201,'rgba(255,213,133,.27)');
 for(let i=0;i<37;i++){
  const u=(i*137.33+10*sin(i+t*.83))%439,v=(i*89.071+9200-13*t)%889;
  ell(c,u,v,.7+i%4*.28,.7+i%4*.28,'rgba(255,242,186,'+(.21+.17*sin(i+t*2.9))+')');
 }
 if(relight>0){c.fillStyle='rgba(32,11,25,'+relight*.54+')';c.fillRect(-60,-130,550,1180)}
}
function camera(c,x,y,z){c.translate(215,433);c.scale(z,z);c.translate(-x,-y)}
function circleSpray(c,x,y,v,n,large=1,tint='#fff1aa'){
 if(v<=0||v>=1)return;
 c.save();c.globalAlpha=sin(P*v)**.5;
 for(let j=0;j<n;j++){
  const a=j*2.399,rr=large*(1-(1-v)**3)*(32+(j%7)*9);
  const ax=x+cos(a)*rr,ay=y+sin(a)*rr*.87-v*(1-v)*115*large;
  if(j%2)star(c,ax,ay,large*(3+(j%6)),a+v*3,tint);
  else ell(c,ax,ay,large*2.1,large*(2+j%3),tint,a);
 }
 c.restore()
}
function emote(c,x,y,tt,angle=0){
 if(tt<0||tt>1)return;
 c.save();c.translate(x,y);c.rotate(rad(angle));c.globalAlpha=1-step(tt,.62,1);
 const q=pop(tt,0,.28);c.scale(q,q);
 for(let j=-1;j<=1;j++){c.save();c.rotate(j*.61);c.fillStyle='#ffe09a';c.beginPath();c.moveTo(-1,-14);c.lineTo(-5,j===0?-44:-35);c.quadraticCurveTo(0,-43,4,j===0?-44:-35);c.lineTo(1,-14);c.closePath();c.fill();c.restore()}
 c.restore()
}
function bubble(c,x,y,r,h=1){
 c.save();c.globalAlpha*=h;c.beginPath();c.arc(x,y,r,0,tau);c.fillStyle='rgba(255,237,201,.26)';c.fill();c.strokeStyle='#ffeeb5';c.lineWidth=1.3;c.stroke();ell(c,x-r*.37,y-r*.41,.24*r,.146*r,'#fffde7',-.61);c.restore()
}
// An elliptical view of a horizontal circular pool. T is the projected point of contact, not the hand.
// Paths are sampled from earlier spoon positions so a seek, a replay and a live run give the same wake.
function pool(c,t,sp,more) {
 const x=218,y=529,squash=.257;
 const fill=(a,col)=>{if(a>0){c.globalAlpha=a;c.fillStyle=col;c.fillRect(-65,-25,130,50);c.globalAlpha=1}};
 const vx=sp.x-x,vy=sp.y-y;
 const energy=(LAP?1:step(t,6.72,7.14))*(t>9.33?Math.exp(-3.25*(t-9.33)):1);
 const spin0=(7.06-6.70)*SWIRL;
 const spin=t<6.70?0:t<7.06?spin0*.5*((t-6.70)/.36)**2:spin0*.5+SWIRL*(Math.min(t,9.33)-7.06)+(t>9.33?SWIRL*(1-Math.exp(-3.25*(t-9.33)))/3.25:0);
 const path=(fn,n,width,color)=>{
   c.beginPath();for(let i=0;i<=n;i++){const a=fn(i/n);i?c.lineTo(...a):c.moveTo(...a)}
   c.lineWidth=width;c.strokeStyle=color;c.stroke()
 };
 c.save();c.translate(x,y);c.beginPath();c.ellipse(0,0,59.7,15.45,0,0,tau);c.clip();c.lineCap='round';
 const gold=step(t,9.68,10.8);
 fill(1,'#6d4633');fill(step(t,2.48,2.91),'#98b765');fill(step(t,5.38,5.98),'#ae9adb');fill(gold,'#fbc760');
 const g=c.createLinearGradient(0,-17,0,15);g.addColorStop(0,'#4c2a4c7d');g.addColorStop(.33,'#4724530e');g.addColorStop(.82,'#fffbc92a');g.addColorStop(1,'#ffe2ab7d');fill(1,g);
 if(energy>.001){
  c.save();c.globalAlpha=energy;
  ell(c,0,1.7,15,3.9,'#4a2f7230');
  // Streaks travel with the water. The center catches up later than the spoon.
  for(let i=0;i<4;i++){
    const phase=spin*(i%2?.5:1)+i*1.612;
    path(u=>{let a=phase+u*2.36,r=48-28*u+4*sin(i*9);
        return [r*cos(a),squash*r*sin(a)+2.8*u]},32,i%2?2:3.1,i%2?'#ffefd250':'#6c487f36');
  }
  // Fine flecks float on the current. No phase advance outside the stirring beat.
  for(let j=0;j<16;j++){
    const a=spin*(j%3===0?.5:1)+j*2.4,r=23+26*(.5+.5*sin(j*2.88));
    ell(c,cos(a)*r,sin(a)*r*squash+1,1.2+j%3*.46,.64+j%2*.38,'#fff6d699');
  }
  c.restore()
 }
 function wave(u,dx,dy,amp=1) {
  if(u<=0||u>=1)return;
  const r=4+57*amp*(1-(1-u)**1.6);
  c.save();c.globalAlpha=(1-u)**1.1;
  c.beginPath();c.ellipse(dx,dy,r,r*squash,0,0,tau);c.strokeStyle='#fff8d7';c.lineWidth=1.6;c.stroke();c.restore();
 }
 for(const [dt,xx,yy] of [[2.49,0,1],[5.36,7,.5],[6.76,-9,0],[9.44,0,-1],[10.44,0,-3]]){
   wave((t-dt)/.65,xx,yy);wave((t-dt-.12)/.58,xx,yy,.86)
 }
 for(const pop of more)wave((t+OFF-pop.t)/.53,pop.x-218,0,.84);
 // Short trailing ripples, connected to the spoon. No full looping outline.
 if(t>6.77&&t<9.81){
  c.save();c.globalAlpha=energy*.95*(LAP?1:step(t,6.77,7.08))*(1-step(t,9.33,9.62));
  for(const [r,j] of [[-6,0],[7,.04],[11,.10]]){
   path(u=>{
    const w=t-u*.41-j,v=ladleAt(Math.min(9.36,Math.max(6.78,LAP&&w<STIR0?w+LAPSEC:w)));      // on a later lap the wake behind the ladle is the last lap's
    const tail=step(u,0,.9);
    return [v.x-x+r*(1+tail)*cos(v.angle),v.y-y+r*(1+tail)*sin(v.angle)*squash]
   },32,j===0?1.65:1.14,j===.1?'#70558873':'#fff6d5c7');
  }c.restore()
 }
 c.beginPath();c.ellipse(0,-1,57.5,14.45,0,3.36,4.23);c.lineWidth=1.35;c.strokeStyle='#fff5e495';c.stroke();
 if(sp.wet>.05) {
   c.globalAlpha=sp.wet;ell(c,vx+2,vy+2,17,4.6,'#59386258');
 }
 c.restore()
}
function ladlePass(c,t,av){
 const {sp}=av;if(sp.opacity<=0)return;
 const dx=sp.x,dy=sp.y,w=sp.wet;
 // The lower half of the bowl slips under the liquid. Occlusion follows its current position.
 const split=dy+21-25*w;
 c.save();
 c.beginPath();c.rect(0,0,440,split);c.clip();tool(c,sp);c.restore();
 if(w>0){
  c.save();c.beginPath();c.ellipse(218,529,59.5,15.3,0,0,tau);c.clip();
  c.beginPath();c.rect(120,split,190,40);c.clip();
  tool(c,{...sp,opacity:sp.opacity*.16});
  c.globalAlpha=w;
  ell(c,dx+2,split+4,17,5,'#ddcafa66');
  c.beginPath();c.ellipse(dx,split,16,3.5,0,.07,3.02);c.lineWidth=1.8;c.strokeStyle='#fff9d9';c.stroke();
  c.restore()
 }
 av.grasp(c);
 if(t>9.42&&t<9.83){
  const q=clamp((t-9.42)/.41);
  ell(c,dx-5+8*q,Math.min(530,dy+14+82*q*q),2.5*(1-q),4*(1-q),'#d8c9f4')
 }
}
function brew(c,t,more=[],av){
 const a=c.art, glowUp=step(t,9.67,10.85),heat=bell(t,2.54,3,10.6,11.8),bubblePower=bell(t,5.33,5.64,5.86,6.45);
 const story=step(t,10.49,11.38),x=218,y=529;
 ell(c,x,666,186,34,'rgba(44,15,15,.24)');
 sprite(c,a.bench,214,610,386,0,.5,.15);
 ell(c,323,607,72,9,'#36181854');
 sprite(c,a.crate,323,512,139,0,.5,.048);
 ell(c,222,637,111,16,'#42191477');
 sprite(c,a.cauldron,x,y-3,186,0,.5,.21);
 const v=.54+.4*sin(4*t);
 glow(c,x,y-11,115+glowUp*55,'rgba(255,209,82,'+(.09+heat*.24+glowUp*.45)+')');
 pool(c,t,av.sp,more);
 ladlePass(c,t,av);
 // Trace a curl of warm steam, then a cluster of lavender bubbles.
 for(let i=0;i<19;i++){
  const dt=((t+OFF)*.71+i*.175)%1;
  const u=Math.min(1,heat+glowUp*.4)*step(dt,0,.12)*(1-step(dt,.52,1));
  if(u<.008)continue;
  const xx=218+42*cos(i*5.1)+8*sin(dt*6+i),yy=y-dt*(50+21*(i%4));
  bubble(c,xx,yy,(2+i%5)*(1+dt*.55),u*.78);
 }
 if(t>2.46&&t<3.15)circleSpray(c,x,y,(t-2.46)/.69,12,.64,'#dbed84');
 if(t>5.36&&t<6.11)circleSpray(c,x,y,(t-5.36)/.75,19,1.1,'#e2d3ff');
 if(bubblePower>0){for(const [h,r,j] of [[0,33,0],[-35,16,-8],[37,18,-13]])bubble(c,x+h,y-28*bubblePower+j,r*bubblePower)}
 const big=bell(t,7.61,8.14,8.39,8.5);if(big>0)bubble(c,222+47*step(t,7.73,8.45),513-110*step(t,7.61,8.5),25*big);
 circleSpray(c,269,400,(t-8.41)/.48,10,.64);
 for(const m of more)circleSpray(c,m.x,m.y,(t+OFF-m.t)/.71,15,.83);
 if(t>10.35){
  const amp=pop(t,10.4,11.32), cy=526-129*amp+sin(t*3.3)*3;
  glow(c,x,cy,130*story,'rgba(255,235,154,.84)');
  for(let j=0;j<11;j++){
   const k=(j+1)*2.399;star(c,x+cos(k)*69*story,cy+sin(k)*91*story,(5+3*sin(4*t+j))*story,k*.04);
  }
  c.save(); c.globalAlpha=step(t,10.39,10.67);
  sprite(c,a.mixterin,x,cy,74*amp,(-18+21*story)*sin(3*t));c.restore();
  circleSpray(c,x,y-30,(t-10.38)/.9,27,1.76);
 }
}
function gradientOverlay(c,t){
 const g=c.createLinearGradient(0,-10,0,880);g.addColorStop(0,'#1e091945');g.addColorStop(.3,'#3c102000');g.addColorStop(.74,'#32110000');g.addColorStop(1,'#2f0b1a55');c.fillStyle=g;c.fillRect(-20,-100,470,1060);
}
// Where the Livly stands and where the camera is, worked out from this Livly as it is now: its silhouette, where its face is,
// how far its antlers, ears and decorations reach. Nothing here is written per species. Its size next to the avatar is kept.
const avatarBox=(x,foot,k)=>({x:x-80*k,y:foot-342*k,w:160*k,h:342*k}), avatarFace=(x,foot,k)=>({x:x-64*k,y:foot-342*k,w:142*k,h:158*k});
function staging(actor,vh){
 if(actor.stage?.vh===vh)return actor.stage;
 const hw=actor.box,m=actor.mouth,sc=actorScale(actor)*1.03,growth=actor.floor-m[1];
 const at=(b,x,y,k)=>({x:x+k*(b.x-m[0]),y:y+k*(b.y-m[1]),w:k*b.w,h:k*b.h});
 // The counter crate stands in front of the Livly (x 254 to 392, from y 506 down). A small body would be half behind it, so
 // its own box is made higher until the crate covers no more than a seventh of its silhouette; its feet stay behind the crate.
 let high=Math.min(484,651-sc*growth);
 const covered=y=>{const b=at(hw,351,y,sc),ox=Math.max(0,Math.min(b.x+b.w,392)-Math.max(b.x,254)),oy=Math.max(0,b.y+b.h-Math.max(b.y,506));return ox*oy/(b.w*b.h)};
 while(covered(high)>.14&&high+sc*growth>516)high-=2;
 const view={l:12,r:418,t:430-vh/2+56,b:430+vh/2-40};
 // the opening: both of them whole, the antlers too
 const right=356+(hw.x+hw.w-m[0])*sc,whole=at(hw,351,high,sc);
 const W=frameOn({k:Math.min(.812,395/(right+30)),x:(right-16)/2,y:456},[avatarBox(74,646,1.03),{...whole,h:Math.min(whole.h,664-whole.y)}],{...view,l:4,r:426});
 // the stir: the avatar's face, the pot and the Livly's face; its antlers and ears when the zoom allows
 const S=fit2({k:.936,x:219,y:464},[avatarFace(85,646,1.03),{x:150,y:498,w:136,h:56},grown(at(actor.face,351,high,sc),8)],[at(actor.top,351,high,sc)],view);
 // the bottle between the two faces
 const k2=sc*(1+.075/1.03),y2=Math.min(high,416);
 const bottle=[[avatarFace(112,652,1.105),{x:180,y:340,w:76,h:116},grown(at(actor.face,307,y2,k2),8)],[at(actor.top,307,y2,k2)],{...view,b:Math.min(view.b,724)}];
 return actor.stage={vh,sc,high,at,view,W,S,bottle};
}
function lab(c,t,actor,r,opts,more){
 const a=c.art, hw=actor.box, target=step(t,10.45,11.28);
 const {sc,high,at,view,W,S,bottle}=staging(actor,opts.vh||860);
 const stir=bell(t,5.96,6.42,9.84,10.29);
 let px=216,py=463,k=.706;
 if(t<2.94){
   k=W.k+.028*step(t,0,1.28)+(1.03-W.k)*step(t,1.29,2.44);px=mix(W.x,154,step(t,1,2.41));py=mix(W.y,486,step(t,1.58,2.59));
 }else if(t<5.52){
   // close on the Livly and the fruit it pushes; the fruit's way into the pot comes into the picture as it goes
   const power=clamp((sc*hw.h-186)/173),go=step(t,4.4,5.05);
   const f=fit2({x:346-52*step(t,4.28,5.5),y:446+47*step(t,4.25,5.47),k:1.72-.52*power+.30*step(t,3.65,4.88)},
     [grown(at(actor.face,351,high,sc),10),{x:mix(262,204,go),y:470,w:mix(80,138,go),h:mix(44,62,go)}],[at(actor.top,351,high,sc)],view);
   px=f.x;py=f.y;k=f.k;
 }else if(t<9.67){
   const steady=step(t,5.99,6.99), push=opts.waiting?0:step(t,8.48,9.27);
   k=mix(mix(W.k,S.k,steady),1.826,push);px=mix(mix(W.x,S.x,steady),219,push)-(opts.waiting?0:32)*bounce(t,8.48,1.19);py=mix(mix(W.y-5,S.y,steady),532,push);
 }else{
   const want={k:1.826+.064*step(t,9.67,10.4)-.68*step(t,10.47,11.36)+.064*step(t,11.48,12.8),x:223,y:532-83*step(t,10.31,11.19)};
   const f=fit2(want,...bottle),w=step(t,10.47,11.36);
   k=mix(want.k,f.k,w);px=mix(want.x,f.x,w);py=mix(want.y,f.y,w);
 }
 const avx=74+38*target+11*stir, avfoot=646+6*target;
 const lx=351-44*target,ly=mix(high,Math.min(high,416),target);
 room(c,t+OFF,px,py,k,target);c.save();camera(c,px,py,k);
 const ac=putActor(c,actor,t,sc*(1+target*.075/1.03),lx,ly);
 const av=avatar(c,t,avx,avfoot,1.03+target*.075);
 brew(c,t,more,av);
 if(t<2.57){
  const u=clamp((t-2.01)/.56);
  const x=mix(av.hand[0],217,u),y=mix(av.hand[1]-34,534,u)-66*4*u*(1-u);
  sprite(c,a.first,x,y,(a.first.width/a.first.height<.66?32:50)*(1-step(t,2.43,2.57)),10+94*u, .5,.56);
 }
 if(t<5.42){
  const v=clamp((t-4.965)/.455),motion=step(t,4.53,4.98);
  const x=315-27*motion-69*v, y=496-20*4*v*(1-v)+38*v*v;
  if(v===0)ell(c,x,514,19,4,'#4520164c');
  if(a.second)sprite(c,a.second,x,y,40*(1-step(t,5.3,5.42)),-17-54*motion-143*v);
  else bubble(c,x,y,18*(1-step(t,5.3,5.42)));
 }
 if(t>3.5&&t<4.26)star(c,296,476,7*sin((t-3.5)/.76*P),t*.4);
 emote(c,ac.nose[0]-19,ac.nose[1]-45,(t-5.52)/.85,-26);
 emote(c,av.face[0]+81,av.face[1]-57,(t-5.53)/.8,24);
 if(t>7.62&&t<8.44){const z=step(t,7.62,8.44);bubble(c,222+47*z,513-110*z,24*z,.39)}
 if(t>=10.4&&t<10.95){glow(c,218,496,190,'rgba(255,255,182,'+bounce(t,10.4,.55)+')')}
 c.restore();gradientOverlay(c,t);
 if(!opts.clean&&t>11.48){
  c.save();c.globalAlpha=step(t,11.48,11.86);
  c.fillStyle='rgba(65,26,29,.82)';c.beginPath();c.roundRect(89,735,252,41,22);c.fill();c.strokeStyle='#eec680';c.lineWidth=1.3;c.stroke();
  c.textAlign='center';c.fillStyle='#ffefc7';c.font='bold 15px "Malgun Gothic", sans-serif'; c.fillText('약병을 톡 눌러 보세요',215,761);
  star(c,112,755,6+sin(4*t));star(c,318,755,6+sin(4*t));c.restore();
 }
 return {arm:av.arm,sp:av.sp,nose:ac.nose,contactError:Math.abs(ac.nose[0]-(335-27*step(t,4.53,4.98)))};
}
function reveal(c,r,after,t,a){
 const u=r.u, target=r.diff||r.u, z=step(t,2.18,3.24), outro=step(t,3.62,4.35);
 // The close-up holds the changed place and the face in one picture, so it is plain whose it is and where on it; a small change
 // is not blown up past a little over twice the whole body. From there it opens to the whole Livly.
 const f=after.faceF,g=r.diff&&{x:target.x-.15*target.w-6,y:target.y-.15*target.h-6,w:target.w*1.3+12,h:target.h*1.3+12};
 const fx=g?Math.min(g.x,f.x):u.x,fy=g?Math.min(g.y,f.y):u.y,fw=g?Math.max(g.x+g.w,f.x+f.w)-fx:u.w,fh=g?Math.max(g.y+g.h,f.y+f.h)-fy:u.h;
 const full=Math.min(352/u.w,462/u.h), mag=Math.max(full,Math.min(2.3*full,336/fw,410/fh));
 const scale=actorScale(after)/r.s, pair=Math.min(.98,401/(147+u.w*scale),540/(u.h*scale));
 const k=mix(mix(mag,full,z),pair*scale,outro);
 const xx=mix(fx+fw/2,u.cx,z), yy=mix(fy+fh/2,u.cy,z);
 const homX=(430-(147+u.w*scale)*pair)*.5+85*pair;
 const center=homX+(67+u.w*scale*.5)*pair;
 const x=215-xx*k+outro*(center-215),y=mix(445-yy*k,635-(u.y+u.h)*k,outro);
 const hx=x+r.hit.x*k,hy=y+r.hit.y*k;
 room(c,t+16.5,211,482,1.48-.7*z,.38-.26*z);
 glow(c,214,430,325,'rgba(255,225,117,.35)');
 const bottom=y+(u.y+u.h)*k;
 const blink=step(t,.87,1.46);
 const hop=bounce(t,3.85,.53)+.4*bounce(t,4.46,.4);
 const shade=mix(.15,.45,z);
 ell(c,215+outro*(center-215),bottom-3,Math.min(172,u.w*k*.42),10,'rgba(51,17,8,'+shade+')');
 if(outro>0)avatar(c,t-3.7,mix(-107,homX,outro),bottom,pair,1);
 if(t<1.46){
   const px=x+r.hit.x*k,py=y+r.hit.y*k;
   c.save();c.translate(x,y);c.scale(k,k);
   if(blink>0){
    const p=new Path2D();p.rect(-1,-1,r.A.width+2,r.A.height+2);
    p.moveTo(r.hit.x+blink*(Math.hypot(u.h,u.w)+4),r.hit.y);p.arc(r.hit.x,r.hit.y,blink*(Math.hypot(u.h,u.w)+4),0,tau);
    c.save();c.clip(p,'evenodd');c.drawImage(r.A,0,0);c.restore();
    c.beginPath();c.arc(r.hit.x,r.hit.y,blink*(Math.hypot(u.h,u.w)+4),0,tau);c.clip();c.drawImage(r.B,0,0);
   }else c.drawImage(r.A,0,0);
   c.restore();
 }else{
  const amt=step(t,2.3,3.18);
  const pose=after.pose(t,[['look_self',v=>.65*bell(v,2.56,3.16,3.44,3.96)],['cheer_a',v=>.78*bell(v,3.76,4.07,4.2,4.42)],['cheer_b',v=>.45*bell(v,4.2,4.43,4.49,4.85)]],amt);
  const sc=r.s*k;
  after.draw(c,pose,x-r.left*sc,y-(r.top+pose.low-after.rest.low)*sc-23*hop,sc);
 }
 const dr=clamp((t-.20)/.67);
 const offY=hy-189+189*dr**2;
 if(t<.95){
  c.save();c.globalAlpha=1-step(t,.81,.95);
  const up=step(t,.24,.87);
  c.translate(hx-28*up,hy-201-77*up);c.rotate(-.47-up*.29);
  c.fillStyle='#fff9e29e';c.strokeStyle='#fff8d9';c.lineWidth=1.6;
  c.beginPath();c.roundRect(-7,-92,14,92,6);c.fill();c.stroke();
  c.fillStyle='#ffc756';c.beginPath();c.roundRect(-4.7,-45,9.4,43,4);c.fill();
  c.fillStyle='#fffcc9';c.fillRect(-4,-69,1.9,55);
  const bottle=a.mixterin;c.drawImage(bottle,0,0,bottle.width,bottle.height*.405,-49,-150,98,72);c.restore();
  c.save();c.translate(hx,offY);glow(c,0,0,31,'rgba(255,222,110,.92)');c.fillStyle='#ffe896';c.beginPath();
  c.moveTo(0,-18);c.bezierCurveTo(-4,-7,-10,-1,-8,4);c.bezierCurveTo(-4,14,9,10,9,1);c.lineTo(0,-18);c.fill();ell(c,-3,0,1.9,3,'#fffcf2');c.restore();
 }
 if(t>.87&&t<2.06){
  glow(c,hx,hy,90,'rgba(255,244,177,'+((2.06-t)/1.19)+')');
  circleSpray(c,hx,hy,(t-.87)/1.19,30,1.56,'#ffe88b');
  for(let i=0;i<17;i++)star(c,x+(target.cx+target.w*.47*sin(i*2.4))*k,y+(target.cy+target.h*.46*cos(i*2.4))*k,Math.max(.01,(4+i%6)*bounce(t,.91+i%6*.13,.45)),.2);
 }
 if(t>=3.82)circleSpray(c,214,361,(t-3.82)/1.01,26,1.94);
 if(t>4.28){
  const z=pop(t,4.28,4.72),float=step(t,4.28,5.87);
  c.save();c.translate(homX+84*pair+6*sin(t*3),bottom-237*pair-45*float);c.rotate(-.13);c.scale(z,z);
  glow(c,0,0,41,'#ffb97973');
  c.beginPath();c.moveTo(0,14);c.bezierCurveTo(-30,-6,-8,-23,0,-9);c.bezierCurveTo(9,-23,28,-5,0,14);
  c.fillStyle='#f68f80';c.fill();ell(c,-6,-8,3,1.6,'#ffddd0',-.7);
  star(c,18,-12,5,-.03);star(c,-18,9,3);c.restore()
 }
 gradientOverlay(c,t);
}
async function prepare(canvas,before,after,options={}){
 const [a,b,imgs]=await Promise.all([unpack(before),unpack(after),art(options.main||'fruit_cat_grass.png',options.second===null?null:options.second||'fruit_white_bellflower.png')]);
 if(a.species!==b.species)throw Error('Use one Livly for both snapshots');
 const c=canvas.getContext('2d'),r=frameBox(a,b),pets=[buildRig(a,r,r.aa),buildRig(b,r,r.bb)];
 c.art=imgs;
 const more=[];
 function draw(t,tap=12.8,waiting=false,extra=null){      // extra: {clock, lap} while the stir was repeated (see OFF)
  const w=canvas.width,h=canvas.height,s=Math.min(w/430,h/784),q=t-tap;
  LAP=extra?.lap||0;OFF=q<.33&&extra?.clock!=null?Math.max(0,extra.clock-t):0;
  c.setTransform(s,0,0,s,(w-430*s)/2,(h-860*s)/2);
  c.imageSmoothingQuality='medium';
  let metrics=null;
  if(q<.33) metrics=lab(c,t,pets[0],r,{...options,waiting,vh:h/s},more);
  else reveal(c,r,pets[1],q-.33,imgs);
  const fade=Math.max(1-step(t,0,.36),bell(q,0,.31,.34,.66));
  if(fade>0){c.fillStyle='rgba(255,245,212,'+fade+')';c.fillRect(-60,-140,560,1160)}
  return metrics;
 }
 return {draw,r,pets,pop(t){more.push({x:212+43*sin(t*5),y:507,t});if(more.length>9)more.shift()}};
}
global.MixDuet={prepare,preload:()=>Promise.all(names.map(n=>file(n+(n==='bg_stage'?'.jpg':'.png')))),LAPSEC,STIR0,STIR1};
})(globalThis);
