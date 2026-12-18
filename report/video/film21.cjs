// MIXTERIN · 영상 렌더러 | 에셋 없이 이동 검증: node film21.cjs --check-motion
const {createCanvas,loadImage,GlobalFonts,Path2D}=process.argv[2]==='--check-motion'?{}:require('@napi-rs/canvas'), fs=require('fs'), {spawn}=require('child_process'),{once}=require('events');
const checking=process.argv[2]==='--check-motion',rigs=checking?{}:require('./assets/rig.json'),story=checking?[]:require('./story21.json')
const W=1920,H=1080,pi=Math.PI,T=2*pi,cos=Math.cos,sin=Math.sin,abs=Math.abs,clamp=x=>Math.max(0,Math.min(x,1)),lerp=(a,b,t)=>a+(b-a)*t,unit=(x,a,b)=>clamp((x-a)/(b-a)),s=(x,a,b)=>{let k=unit(x,a,b);return k*k*(3-2*k)},ease=(x,a,b)=>1-(1-unit(x,a,b))**3,over=(x,a,b)=>{let p=unit(x,a,b)-1;return 1+2.05*p**3+1.05*p**2},rand=x=>{let t=sin(316.56*x+5.24)*37641.65;return t-Math.floor(t)}
const col={ink:'#23243b',green:'#14685f',red:'#b4472e',gold:'#edaa32',blue:'#2f6379',lime:'#9ab94c',sheet:'#fff9e9',white:'#fffdf4'}
const {ink,green,red,gold,blue,lime,sheet,white}=col,imgs={},rec={},D={}
let t=0,g,V=1,screen,grain;const C=(w,h)=>createCanvas(Math.round(w),Math.round(h))
function local(x,y,ang,scale,fn){g.save();g.translate(x,y);g.rotate(ang||0);g.scale(scale,scale);fn();g.restore()}
function make(w,h,fn){let m=C(w,h),old=g;g=m.getContext('2d');g.imageSmoothingEnabled=true;g.lineJoin='round';g.lineCap='round';fn();g=old;return m}
function protect(fn){g.save();fn();g.restore()}
function alpha(a,f){if(a<=0)return;protect(()=>{g.globalAlpha*=clamp(a);f()})}
function rect(x,y,w,h,c,r=0){g.fillStyle=c;if(r){g.beginPath();g.roundRect(x,y,w,h,r);g.fill()}else g.fillRect(x,y,w,h)}
function border(x,y,w,h,c,d=2,r=0){g.beginPath();g.roundRect(x,y,w,h,r);g.lineWidth=d;g.strokeStyle=c;g.stroke()}
function ellipse(x,y,a,b,color,rot=0){g.fillStyle=color;g.beginPath();g.ellipse(x,y,Math.max(0,a),Math.max(0,b),rot,0,T);g.fill()}
function poly(p,color,stroke=0){let q=typeof p=='string'?new Path2D(p):p;if(stroke){g.strokeStyle=color;g.lineWidth=stroke;g.stroke(q)}else{g.fillStyle=color;g.fill(q)}}
function curve(x,y,x1,y1,xx,yy,color,w=4,p=1){if(p<=0)return;g.beginPath();g.moveTo(x,y);const u=clamp(p),a=lerp(x,x1,u),b=lerp(y,y1,u);g.quadraticCurveTo(a,b,lerp(a,lerp(x1,xx,u),u),lerp(b,lerp(y1,yy,u),u));g.lineWidth=w;g.strokeStyle=color;g.stroke()}
function line(x,y,X,Y,c,w=2,p=1){curve(x,y,(x+X)/2,(y+Y)/2,X,Y,c,w,p)}
function arrow(x,y,a,b,X,Y,c,p=1){curve(x,y,a,b,X,Y,c,4,p);if(p>.93)local(X,Y,Math.atan2(Y-b,X-a),1,()=>poly('M-15 -8 L0 0 -16 7',c,4))}
function ring(x,y,w,h,k=1,c=red,a=0){if(k<=0)return;g.strokeStyle=c;g.lineWidth=5;g.beginPath();g.ellipse(x,y,w,h,a,-1.35,-1.35+6.63*clamp(k));g.stroke()}
function clip(x,y,w,h,r,fn){protect(()=>{g.beginPath();g.roundRect(x,y,w,h,r);g.clip();fn()})}
function light(x,y,r,c,p=1){if(p<=0)return;alpha(p,()=>{let q=g.createRadialGradient(x,y,0,x,y,r);q.addColorStop(0,c);q.addColorStop(1,c+'00');rect(x-r,y-r,r*2,r*2,q)})}
function glowStar(x,y,r,c='#ffe88a',a=0){if(r<=0)return;local(x,y,a,r,()=>poly('M0 -1 C.12 -.21 .2 -.13 .83 0 C.19 .11 .13 .25 0 1 C-.1 .27 -.2 .11 -.83 0 C-.2 -.13 -.12 -.24 0 -1Z',c))}
function note(x,y,v,z=45,c=ink,font='Note',align='left',max=1800){g.fillStyle=c;g.textAlign=align;g.textBaseline='middle';g.font=z+'px "'+font+'"';if(font=='Pen'){g.strokeStyle=c;g.lineWidth=.8;g.strokeText(v,x,y,max)}g.fillText(v,x,y,max)}
function mid(x,y,v,z,c,font,max){note(x,y,v,z,c,font,'center',max)}
function hand(x,y,v,z,c,k=1,ang=0,font='Pen'){if(k<=0)return;local(x,y,ang,1,()=>{g.font=z+'px "'+font+'"';let w=g.measureText(v).width;clip(-8,-z,10+w*k,z*2,0,()=>note(0,0,v,z,c,font))})}
function shadow(x=4,y=9,b=20,c='#39291540'){g.shadowColor=c;g.shadowOffsetX=x;g.shadowOffsetY=y;g.shadowBlur=b}
function off(){g.shadowColor='#0000';g.shadowBlur=0;g.shadowOffsetX=g.shadowOffsetY=0}
function squareImg(im,x,y,w,h=w,ang=0){if(typeof im=='string')im=imgs[im];if(w<=0||h<=0)return;local(x,y,ang,1,()=>{g.drawImage(im,-w/2,-h/2,w,h)})}
function raw(im,x,y,w,ang=0){if(typeof im=='string')im=imgs[im];squareImg(im,x,y,w,w*im.height/im.width,ang)}
function part(id,x,y,w,ang=0){raw(D[id],x,y,w,ang)}
function dots(x,y,w,c,n,tau){for(let i=0;i<n;i++){const r=rand(i+2),u=(tau*.1+rand(i+20))%1;alpha(s(u,0,.18)*s(u,1,.72)*.85,()=>ellipse(x+(r-.5)*w+sin(i+tau)*12,y-u*560,rand(i)*4+1,rand(i)*4+1,c))}}
function tile(p,w,h,al=1){alpha(al,()=>{g.fillStyle=g.createPattern(p,'repeat');g.fillRect(0,0,w,h)})}
function paperTexture(w,h){tile(grain,w,h,.38)}
function tape(x,y,len,ang,col='#efb64c',p=1){if(p<=0)return;local(x,y,ang,1,()=>clip(-len/2,-23,len*p,46,0,()=>{alpha(.86,()=>{let shape=new Path2D();let r=len/2;shape.moveTo(-r,-20);shape.lineTo(r,-20);for(let i=1;i<=10;i++)shape.lineTo(r-5*(i%2),i*4-20);shape.lineTo(-r,20);for(let i=1;i<=10;i++)shape.lineTo(-r+5*(i%2),20-i*4);g.clip(shape);rect(-r,-21,len,42,col);for(let i=-r;i<r+40;i+=21)line(i,-20,i-30,21,'#fffce76b',7)})}))}
function leaf(x,y,l,a,c){local(x,y,a,l/100,()=>{poly('M0 0 Q-45 -60 0 -100 Q50 -50 0 0',c);curve(0,-2,-4,-33,1,-72,'#fff6d782',2)})}
function plant(x,y,h,ang,colour=green){local(x,y,ang,h/150,()=>{curve(0,0,25,-70,-3,-149,colour,3);for(let i=0;i<5;i++){leaf(i>3?6:11,-20-i*21,67-i*7,(i%2?-.95:1.2)-i*.04,colour)}leaf(0,-131,41,-.18,colour)})}
function flower(x,y,r,c='#fffbe9',angle=0){local(x,y,angle,r/25,()=>{for(let i=0;i<5;i++)local(0,0,T*i/5,1,()=>ellipse(0,-12,9,14,c));ellipse(1,0,5,5,'#e6ad34')})}
function setRig(key,x,y,w,clock,clip='idle',flip=false,ctx=g){
 const r=rigs[key],f=r.clips[clip],bounds=rec[key],idx=((clock%1+1)%1)*f.length,m=f[Math.floor(idx)%f.length],b=f[(Math.floor(idx)+1)%f.length],weight=idx%1;
 ctx.save();ctx.translate(x,y);let k=w/bounds.w;ctx.scale(flip?-k:k,k);ctx.translate(-bounds.x,-bounds.y)
 for(let i=0;i<m.length;i++){const a=m[i].map((item,j)=>lerp(item,b[i][j],weight));ctx.save()
 const id=r.imgs[i]
 if(nod&&/-(head|antler)/.test(id)){ctx.translate(-159,-70);ctx.rotate(-nod);ctx.translate(159,70)}
 if(wind&&/-tail/.test(id)){ctx.translate(163,-51);ctx.rotate(wind);ctx.translate(-163,51)}
 if(key==='pigmy_mound'&&clip==='walk'&&/(ear_|head)/.test(id)){
    // Lift the head and both flower ears together at the shoulder as it crawls.
    const look=.21+.075*sin(T*clock*2+.4)
    ctx.translate(-210,60);ctx.rotate(look);ctx.translate(210,-60)
  }
  ctx.transform(...a);if(false){let an=.094*sin(clock*T*3.7+i);ctx.rotate(an)}
  if(key==='pigmy_mound'&&clip==='walk'&&id.endsWith('ear_far.png')){
    // Let the far flower bob at its attachment.
    ctx.translate(82,112);ctx.rotate(-.18+.13*sin(clock*T*2));ctx.scale(1.04,1.31);ctx.translate(-82,-112)
  }
  ctx.drawImage(imgs[r.imgs[i]],0,0)
  if(frostArt && /-antler_(near|far)/.test(id)){
   const a=id.includes('_far')?[[46,18,125],[134,72,74]]:[[218,15,129],[85,73,79],[18,179,57]];
   for(const [px,py,span] of a) {
     const h=span*imgs.fruit_snow_crystal.height/imgs.fruit_snow_crystal.width;
     ctx.drawImage(imgs.fruit_snow_crystal,px-span/2,py-h/2,span,h)
   }
  }
  ctx.restore()}
 ctx.restore()
}
function measureRigs(){for(const key in rigs){rec[key]={x:0,y:0,w:1};let im=make(1800,1500,()=>setRig(key,890,700,1,0));let {data:p}=im.getContext('2d').getImageData(0,0,1800,1500),left=1800,top=1500,right=0,bottom=0;for(let j=0;j<1500;j++)for(let i=0;i<1800;i++){if(p[4*(1800*j+i)+3]>85){left=Math.min(left,i);right=Math.max(right,i);top=Math.min(top,j);bottom=Math.max(bottom,j)}}
 rec[key]={x:(left+right)/2-890,y:bottom-700,w:right-left,h:bottom-top}}}
function tall(key,x,y,h,clock,k='idle',flip=false){setRig(key,x,y,h*rec[key].w/rec[key].h,clock,k,flip)}
async function setup(){
 for(let [name,file] of Object.entries({Note:'gaegu-Gaegu-Bold',Soft:'gaegu-Gaegu-Regular',Pen:'nanumpenscript-NanumPenScript-Regular',Serif:'gowunbatang-GowunBatang-Bold'}))GlobalFonts.registerFromPath('./assets/'+file+'.ttf',name);
 const list=['fruit_dry_twig','fruit_star_ornament','fruit_wreath_ribbon','fruit_snow_crystal','objects','medicine','title_mixterin','plant_bed_purple','plant_bed_orange','folio','study','fruit_cat_grass','fruit_white_bellflower','tree_plain','plant_tuft','plant_fern','plant_bed_white','plant_clover']
 await Promise.all([...new Set([...list,...Object.values(rigs).flatMap(r=>r.imgs)])].map(async k=>{imgs[k]=await loadImage('./assets/'+k+(k.endsWith('.png')?'':'.png'))}))
 for(let i=0;i<6;i++)D[['unused','mail','twig','grass','bell','old'][i]]=make(512,512,()=>g.drawImage(imgs.folio,512*(i%3),512*Math.floor(i/3),512,512,0,0,512,512));
 measureRigs()
 grain=make(420,420,()=>{let d=g.createImageData(420,420);for(let i=0;i<d.data.length;i+=4){let v=rand(i);d.data[i]=d.data[i+1]=d.data[i+2]=v<.48?33:255;d.data[i+3]=abs(v-.5)*65}g.putImageData(d,0,0)})
 if(process.argv[2]=='check'){
 console.log(rec);let m=make(1600,940,()=>{rect(0,0,1600,940,sheet);let i=0;for(let key in rigs){let x=200+(i%4)*390,y=320+Math.floor(i/4)*360;tall(key,x,y,268,.2);mid(x,y+38,key,34,green);i++}
 mid(800,779,'믹스테린  우리 아이의 뿔이 나뭇가지처럼 자라면 어떨까요?',60,ink,'Note');mid(800,851,'믹스테린  박사님, 풀밭에 흰 꽃이 피면 참 좋겠어요.',65,green,'Pen');mid(800,906,'어느 집사의 편지',44,ink,'Serif')});fs.writeFileSync('proof/rig.jpg',m.toBuffer('image/jpeg',90));return}
 await run()
}
// 렌더링은 아래에서 장면별로 시작합니다.
const bw=1450,bh=836,bd='#16548a',clay='#ca5c3f',walnut='#99725c'
function buildAssets(){
 const sz=imgs.objects.width/2
 for(let i=0;i<4;i++)D[['lp','pie','pen','ink'][i]]=make(sz,sz,()=>g.drawImage(imgs.objects,sz*(i%2),sz*Math.floor(i/2),sz,sz,0,0,sz,sz))
 D.table=make(2240,1300,()=>{
 rect(0,0,2240,1300,'#d7aa75')
 for(let j=0;j<6;j++){
 let y=30+j*240
 curve(-20,y,800,y-23,2270,y+8,'#a16a432e',3)
 for(let i=1;i<16;i++){let yy=y+i*14,x=-310+rand(j*16+i)*2260;curve(x,yy,x+290,yy-14+rand(i)*28,x+600,yy-2,'#9360311b',1+rand(i)*2)}
 }
 poly('M0 0 L1240 0 L100 1300 L0 1300Z','#ffecad37')
 poly('M1350 0 L1700 0 L560 1300 L210 1300Z','#ffecad2b')
 tile(grain,2240,1300,.3)
 })
 dyePaper()
 D.frame=make(1900,1270,()=>{
 let oldx=225,oldy=170;g.translate(oldx,oldy)
 shadow(9,17,36,'#6337185c');rect(-12,5,bw+21,bh+24,'#61783b',18);off()
 for(let i=4;i>=1;i--){rect(0,i*5,bw+2,bh,'#fff3d0',13);border(0,i*5,bw+2,bh,'#c8ac85',1.5,13)}
 ;['#cb7855','#83a68a','#e6bc4b'].forEach((c,i)=>{rect(bw-18,150+i*120,55,93,c,10);line(bw+21,166+i*120,bw+21,207+i*120,'#fff5de',3)})
 })
}
function deskExtras(tau,pen=true){
 squareImg(D.table,960,540,2240,1300)
 local(66,193,-.18,1,()=>{
 shadow(0,5,9);part('lp',0,0,434);off()
 local(-25,54,1.9*tau,1,()=>{ellipse(-24,3,8,6,'#fae2b9');curve(-73,-42,-51,-90,6,-92,'#fff8de49',3)})
 })
 part('pie',-3,926,447,.15)
 part('ink',1807,212,221,-.13); branches(1860,31,1.17,.28); branches(61,641,.85,-.9)
 if(pen)part('pen',1815,706,450,-.61)
}
function atBook(fn,scale=1,x=957,y=493,a=-.009){local(x,y,a,scale,()=>{g.translate(-bw/2,-bh/2);fn()})}
function bookBase(){g.drawImage(D.frame,-225,-170)}
function coil(){g.drawImage(D.coils,-53,0)}
function printPage(tau,fn,id){g.drawImage(D.paper,0,0);if(id){mid(1361,66,'0'+id,38,'#637668','Note');line(1328,91,1396,91,'#809386',2)}fn(tau)}
function pageTurn(canvas,p,back=false){
 if(p<=0){g.drawImage(canvas,0,0);return}
 if(p>=1)return
 let f=p*pi,amp=sin(f),q=back?1:-1;
 let xAt=u=>u*bw*cos(f)+amp*85*sin(u*pi),ya=u=>u*57*amp,hs=u=>bh+2*ya(u);
 let strips=102,st=bw/strips
 if(p<.49)alpha(amp*.40,()=>{let xend=Math.max(0,xAt(1));let grd=g.createLinearGradient(xend-20,0,xend+144*amp+20,0);grd.addColorStop(0,'#2e201b');grd.addColorStop(1,'#2e201b00');rect(xend-30,0,amp*166+50,bh,grd)})
 for(let i=0;i<strips;i++){let u=i/strips,v=(i+1)/strips,x0=xAt(u),x1=xAt(v),x=Math.min(x0,x1),w=abs(x1-x0)+1.22,y=-ya(u),h=hs(u)
 if(x<-500)continue
 if(p<.5)g.drawImage(canvas,st*i,0,st,bh,x,y,w,h)
 else rect(x,y,w,h,'#fbf1d7')
 alpha(.22*amp*(1+.66*cos(u*4+f)),()=>rect(x,y,w,h,'#6d4e35'))
 }
}
function outline(tau,title,num){
 let k=ease(tau,0,.56)
 if(k>0){line(104,43,104,105,ink,7,k);hand(126,75,title,60,ink,k,-.012,'Note')}
}
function printSticker(what,x,y,w,ta,rot=.04){
 const u=s(ta,0,.47);if(!u)return;alpha(u,()=>local(x+14*(1-u),y-64*(1-u),rot-.07*(1-u),.98+.02*u,()=>{
 let im=D[what]||imgs[what];if(im){shadow(3,6-4*u,8-6*u,'#52452b39');raw(im,0,0,w);off()}}))
}
function penStroke(x,y,a,b,X,Y,tau){
 let u=s(tau,.04,.96),h=s(tau,-.31,.04)*s(tau,1.43,1.01);if(u>0)curve(x,y,a,b,X,Y,bd,5,u)
 if(!h)return
 let dx=lerp(lerp(x,a,u),lerp(a,X,u),u),dy=lerp(lerp(y,b,u),lerp(b,Y,u),u)
 local(dx+660*(1-h),dy+635*(1-h),1.51-.08*u,1,()=>{shadow(9,10,10,'#55392253');part('pen',274,-313,682);off()})
}
function paperPhoto(x,y,w,h,ang,prog,fn,c='#eca863'){
 if(prog<=0)return
 local(x,y,ang,1,()=>{
 g.translate(-w/2,-h/2);rect(5,5,w,h,'#f4d184',3)
 let q=clamp(prog),d=(w+h+120)*q-60;
 protect(()=>{
 if(q<1){g.beginPath();g.moveTo(-80,-80);g.lineTo(d+80,-80);g.lineTo(-80,d+80);g.closePath();g.clip()}
 shadow(2,6,8,'#46341645');rect(0,0,w,h,'#fffefa');off()
 clip(13,13,w-26,h-35,0,fn)
 tape(w-49,9,169,.29,'#75a789')
 tape(44,h-14,159,.30,'#75a789')
 })
 if(q<1)protect(()=>{
 let rad=105*sin(q*pi)**.62,xx=Math.max(0,d-h),yy=d-xx,X=Math.min(d,w),Y=d-X
 if(d<0||d>=w+h)return
 let shade=g.createLinearGradient(d*.5,d*.5,d*.5+35,d*.5+35);shade.addColorStop(0,'#7e522744');shade.addColorStop(1,'#7e522700')
 let grad=g.createLinearGradient(d*.5,d*.5,d*.5-rad/2,d*.5-rad/2);grad.addColorStop(0,'#d5c29e');grad.addColorStop(.33,'#fffdf1');grad.addColorStop(1,'#efe6d3')
 let qpath=new Path2D();qpath.moveTo(xx,yy);qpath.lineTo(X,Y);qpath.quadraticCurveTo(X-rad*.9,Y-rad*.12,X-rad,Y-rad);qpath.lineTo(xx-rad,yy-rad);qpath.quadraticCurveTo(xx-rad*.25,yy-rad,xx,yy)
 shadow(-7,8,14,'#53372348');poly(qpath,grad);off()
 })
 })
}
// Project the three independent animated silhouettes onto the cover.
// Work in screen space so their apparent speed is independent of the slow camera move.
// V6 motion. Keep contact in stage coordinates; sprites use their individual rig pivots.
function inPlaceBlend(key,u,walk,weight,x,y,h,mirror,roll=0,bow=0){
 const info=rec[key],r=rigs[key],scale=h/info.h
 const bone=(clip,p,i)=>{
  const f=r.clips[clip],pos=(p-Math.floor(p))*f.length,j=Math.floor(pos)
  return f[j%f.length][i].map((x,k)=>lerp(x,f[(j+1)%f.length][i][k],pos-j))
 }
 local(x,y,roll,scale,()=>{
   if(mirror)g.scale(-1,1)
   g.translate(-info.x,-info.y)
   for(let i=0;i<r.imgs.length;i++){
    const id=r.imgs[i],im=imgs[id],a=bone('idle',u,i),b=bone('walk',walk,i)
    const tr=a.map((v,j)=>lerp(v,b[j],weight))
    protect(()=>{
     if(key==='momoth'){
       if(/leg_/.test(id)){
        const bottom=tr[5]+tr[1]*im.width*.52+tr[3]*im.height
        const contact=/near/.test(id)?195:169
        tr[5]+= (contact-bottom)*(1-weight)
       }else if(bow && /(trunk|head|ear)/.test(id)){
        g.translate(-69,16);g.rotate(-bow);g.translate(69,-16)
       }
     }
     g.transform(...tr)
     g.drawImage(im,0,0)
    })
   }
 })
}
function frontAnimal(key,x,y,h,u,walk,wt,flip=false,bow=0){
 ellipse(x,y+(key==='momoth'?-h*.035:0),h*(key==='momoth'?.476:.32),h*.053,'#61442636')
 inPlaceBlend(key,u,walk,wt,x,y,h,flip,0,bow)
}
function pauseIsland(t){
 // Braking blends into idle before the trunk reaches either the tree or the small friend's ears.
 let tt=Math.max(0,t),k=clamp(tt/2.27),q=1-(1-k)**1.75
 let w=1-s(tt,1.14,2.18),settle=s(t,1.77,2.29)-s(t,2.3,2.76)
 let nose=.056*settle-.116*s(t,2.42,3.43)+.056*s(t,3.56,4.32)
 frontAnimal('momoth',1258-113*q-3*settle,733+2*settle,328,.29*t+.22,q*1.18+.44,w,false,nose)
 let l=s(t,.75,2.45)
 frontAnimal('lepus',548+162*l,739,266,t*.37+.51,l*1.69+.19,s(t,.84,1.16)*s(t,2.38,2.04),true)
 firstGreeting(t)
}
// Rig space in the opening is relative to the ground beneath the hips.
// Foot targets stay on the lawn until lift-off. Head and ears have separate follow-through.
function firstGreeting(t){
 const rig=rigs.pygmy,rest=rig.clips.idle[0],k=218/620
 const beat=(a,b)=>sin(pi*unit(t,a,b))
 const up=(a,b,c,d)=>s(t,a,b)*s(t,d,c)
 const hop=unit(t,2.46,2.91),air=4*hop*(1-hop)
 const pivot=s(t,2.555,2.809),side=pivot<.5?-1:1
 const approach=s(t,.12,1.47),turnX=14*s(t,2.46,2.91)
 const x=786+93*approach-turnX,y=761
 const greet=up(1.08,1.38,1.98,2.24)
 const crouch=beat(2.263,2.475),land=beat(2.906,3.15)
 const listen=up(2.94,3.34,3.87,4.18),peek=beat(3.84,4.38)
 const breath=sin(5.31*t)
 const skips=[[.15,.55,1],[.49,.872,-1],[.806,1.181,1],[1.117,1.486,-1]]
 let bounce=0,elbow=0
 for(const [a,b,d] of skips){
   const rise=beat(a,b)
   bounce+=rise*rise
   elbow+=d*rise
 }
 const spring=42*crouch-18*air+36*land-24*bounce+3*breath+11*peek
 const shoulder=.05*elbow+.085*greet-.12*listen+.086*peek
 const headTilt=.075*elbow-.163*up(.455,.99,1.05,1.43)
         +greet*(.104-.048*sin((t-1.38)*T*2.4))-.166*up(2.02,2.36,2.52,2.71)
         +.116*air-.173*listen+.068*land+.153*peek+.025*breath
 const flick=(tt)=>.24*sin(T*unit(tt,.38,.79))-.19*sin(T*unit(tt,1.29,1.79))
        +.36*sin(pi*unit(tt,2.05,2.39))-.26*sin(pi*unit(tt,2.41,2.68))
        +.265*sin(T*unit(tt,2.866,3.37))+.14*sin(T*unit(tt,3.61,4.08))
 const blink=Math.max(up(.63,.705,.757,.847),up(1.49,1.605,1.856,1.98),
                      up(2.365,2.439,2.482,2.56),up(3.692,3.758,3.813,3.902))
 const happy=up(1.35,1.557,1.889,2.061)
 const face=(i,ear)=>{
   protect(()=>{
    g.translate(0,276);g.transform(...rest[i])
    if(ear){
      const ex=ear===1?108:126,ey=ear===1?229:205
      g.translate(ex,ey);g.rotate(ear*(flick(t-(ear===1?.057:0))+.09*elbow+.23*air+.09*listen));g.translate(-ex,-ey)
    }
    g.drawImage(imgs[rig.imgs[i]],0,0)
    if(i===6){
      if(blink>.01)for(const [cx,cy,rx,ry] of [[89,300,79,92],[341,328,92,94]]){
       local(cx,cy,.103,1,()=>{
        const lid=lerp(-ry-9,ry+6,blink)
        protect(()=>{
         g.beginPath();g.ellipse(0,0,rx+5,ry+1,0,0,T);g.clip()
         const color=g.createLinearGradient(0,-ry,0,ry)
         color.addColorStop(0,'#ffefcd');color.addColorStop(1,'#fee9c6')
         g.fillStyle=color; g.beginPath();g.moveTo(-rx-6,-ry-4);g.lineTo(rx+6,-ry-4);g.lineTo(rx+6,lid);g.quadraticCurveTo(0,lid-22, -rx-6,lid);g.fill()
        })
        const amount=s(blink,.31,.96),bend=28+29*happy
        if(amount>.04)alpha(amount,()=>curve(-rx*.71,13,0,13-bend,rx*.71,13,'#853c42',13))
       })
      }
      if(happy>.01)alpha(happy,()=>{
        ellipse(225,429,32,24,'#fee9c6',.23)
        curve(195,412,216,461,260,429,'#0d89a3',11)
      })
    }
   })
 }
 const leg=(near)=>{
  // Each paw travels from one ground mark to the next on its own stride.
  const d=near?1:-1,events=near?[[.15,.55,824],[.806,1.181,871]]:[[.49,.872,861],[1.117,1.486,888]]
  let target=786-6*d,z=0
  for(const [a,b,mark] of events){target=lerp(target,mark,s(t,a,b));z+=beat(a,b)}
  const ankle=lerp(target-turnX-x,d*9,pivot)/k
  const ay=-7-11*(near?0:1)-43*z-20*air
  const hip=d*19*side,hy=-113+spring*.74
  const angle=Math.atan2(ankle-hip,ay-hy)
  const len=Math.hypot(ankle-hip,ay-hy)
  const part=imgs[rig.imgs[near?4:1]]
  local(ankle,ay,-angle,1,()=>{
    g.scale(side,1);g.drawImage(part,-25,-len-14,50,len+22)
  })
 }
 const arm=near=>{
   const wave=1.726+.31*cos((t-1.37)*T*2.57)
   const a=near?-.18-.55*elbow-.37*greet-.91*air-.27*listen-.14*peek:
                    lerp(.45+.8*elbow+.87*air+.42*listen+.36*peek,wave,greet)
   const ax=(near?36:-56-13*greet)-8*elbow
   local(ax*side,-222+spring+9*greet,side*a,1,()=>{
     g.scale(side,1);g.drawImage(imgs[rig.imgs[near?8:2]],-26,-20,52,138)
   })
 }
 ellipse(x,y,62-23*air,11-3*air,'rgba(91,60,36,'+(.205-.109*air)+')')
 local(x,y-46*air,0,k,()=>{
   local(77*side,-96+spring,.51*sin(t*9),1,()=>g.drawImage(imgs[rig.imgs[0]],-28,-20,56,43))
   leg(false)
   arm(false)
   local(0,-191+spring,pi/2+shoulder,1,()=>g.drawImage(imgs[rig.imgs[3]],-116,-85,232,170))
   leg(true)
   local(7*side*greet-13*side*listen+8*elbow,-401+spring+4*sin(5*t-.4),headTilt,1,()=>{
     g.scale(side*(1-.135*sin(pi*pivot)),1)
     face(5,-1);face(6,0);face(7,1)
   })
   arm(true)
 })
 const mark=over(t,2.53,2.79)*s(t,3.92,3.53)
 if(mark>.001)alertMark(x+16,515-42*air,mark)
}
function rabbitAt(t){
 const u=t-8.31,hop=sin(pi*unit(u,.015,.512)),again=sin(pi*unit(t,10.27,10.73)),run=clamp((t-10.58)/1.33)
 let x=500-21*s(u,.08,.37)-20*s(t,10.27,10.58)-1180*run*run
 const stand=778, jump=52*hop+59*again,blink=s(t,10.46,10.65)
 const squash=.063*sin(pi*unit(u,-.14,.04))+.049*sin(pi*unit(u,.518,.72))
 const h=332*(1-squash)
 let lean=-.089*hop-.11*again
 if(x>-260){
   ellipse(x,stand,108-jump*.42,17-jump*.039,'#51392238')
   local(x,stand-jump,lean,1,()=>{
    g.scale(1-.24*sin(pi*blink),1)
    inPlaceBlend('lepus',t*.53,.26+run*run*5,s(t,10.59,10.77),0,0,h,blink<.5)
   })
 }
 return {x:x+lean*h*.88,y:stand-jump-h}
}
function rabbitBurst(t,point){
 if(t<8.31||t>11.24)return
 let second=t>9.92,rel=t-(second?10.27:8.325),len=second?.69:1.04
 if(rel<0||rel>len)return
 let k=over(rel,0,.18)*s(rel,len,len-.20),a=s(rel,.22,.78)
 if(k<.01)return
 local(point.x+(second?-64:52),point.y+21-13*a,(second?-.44:.38)+.09*sin(rel*28)*s(rel,.5,0),k,()=>{
   for(let j=-1;j<=1;j++){
     let lag=(j+1)*.029,v=over(rel,lag,.134+lag)
     if(v>.001)local(0,0,(second?.63:.56)*j,v,()=>{
       const h=j===0?93:72
       line(0,-25,0,-h,'#78432a',29)
       line(0,-25,0,-h,'#fffde8',24)
       line(0,-25,0,-h,'#f69a22',12)
     })
   }
   if(rel>.14&&rel<len-.1){
     const sc=Math.max(.02,sin(pi*unit(rel,.14,len-.1)))
     smallStar(59,-24,sc*15,.1+rel*.62);smallStar(-56,-32,sc*11,-.38)
   }
 })
}
// Use the original head/ear pivots. Hold the envelope, then balance it between
// the two ears on a short toss. The hands stay within a foreleg's reach.
function collectMail(u){
 if(u<3.18)return
 const release=s(u,7.68,9.15)
 if(release===1){g.drawImage(D.paper,0,0);oldTuft(725,436,802,-.014,7);return}
 const z=unit(u,3.19,7.0),acc=.115
 const r=(z<acc?z*z/(2*acc):z>1-acc?(1-acc)-(1-z)*(1-z)/(2*acc):z-.5*acc)/(1-acc)
 const x=1655-564*r,y=768,k=.567
 const step=s(z,0,.105)*s(z,1,.84),clock=r*5.5
 const pose=rigs.pygmy, base=pose.clips.idle[0]
 const take=n=>imgs['rig/pygmy-'+n+'.png']
 const phase=T*clock
 const lift=s(u,4.55,4.98), land=s(u,4.98,5.30)
 const poise=sin(pi*unit(u,4.44,4.76))
 const catchBounce=sin(pi*unit(u,5.32,5.64))
 const nod=sin(pi*unit(u,7.53,8.18))
 const look=s(u,6.95,7.41)*s(u,7.84,7.48)
 const rise=step*12*Math.pow(sin(phase),2)+13*sin(pi*unit(u,4.73,5.14))
 const dip=24*poise+12*catchBounce+12*nod-rise+3*sin(5*u)
 const tilt=.032*sin(phase)*step+.011*cos(4*u)
 const headA=tilt-.091*lift+.056*land-.103*look-.095*nod+.047*poise
 const headX=-6-6*step+6*sin(phase)*step, headY=-386+dip+7*poise
 function draw(im,x,y,a,w,h,ox=.5,oy=.5){
   local(x,y,a,1,()=>g.drawImage(take(im),-w*ox,-h*oy,w,h))
 }
 const hpose=fn=>local(headX,headY,headA,1,fn)
 function neck(i,angle=0){
  g.save();g.translate(-8,276);g.transform(...base[i])
  if(angle){g.translate(119,155);g.rotate(angle);g.translate(-119,-155)}
  g.drawImage(imgs[pose.imgs[i]],0,0);g.restore()
 }
 const air=lift-land
 const letterX=lerp(-22+3*sin(phase),headX+headA*225,lift)-31*air
 const letterY=lerp(-158+dip-46*s(u,4.40,4.72),headY-243+16*catchBounce,lift)-99*air+3*step*sin(phase*2-.7)
 const paperWidth=438+27*air
 const flat=.73+.19*lift+.08*release
 const letterAngle=lerp(-.103+.034*sin(phase)*step,headA*.88+.019*sin(u*3.8),lift)+.1*air
 const liftPaw=s(u,4.41,4.73)*s(u,5.69,5.09)
 const arms=[]
 local(x,y,0,k,()=>{
  ellipse(0,3,139-12*step,18,'#65432d20')
  draw('tail',84,-104+dip,.18+.3*sin(phase+.54)*step,58,44)
  for(let j of [-1,1]){
    const p=(clock+(j<0?.5:0))%1
    const fly=p>.5?sin(2*pi*(p-.5)):0
    const progress=p<.5?2*p:1-s(p,.5,1)
    const fx=j*45+step*90*(progress-.5),fy=-step*(40*fly+(j<0?3:0))
    ellipse(fx,0,33-15*fly*step,8-3*fly*step,'#61442e34')
    draw('leg_'+(j<0?'far':'near'),fx,fy,Math.atan2(j*38-fx,119-dip),53,133,.5,.97)
  }
  local(-4,-186+dip,tilt+pi/2,1,()=>g.drawImage(take('torso'),-116,-86,232,172))
  for(let j of [-1,1]){
    let x0=j*73-9,y0=-216+dip
    const opening=s(u,4.96,5.56)
    const away=sin(phase+.4)*step*.34
    const a=lerp(j<0?1.17:-.98,-away-j*(.4+.76*look+1.17*nod),opening)-.09+j*(-1.08*liftPaw)
    const len=100
    const px=x0-len*sin(a),py=y0+len*cos(a)
    draw('arm_'+(j===-1?'far':'near'),x0,y0,a,52,133,.5,.12)
    arms.push([px,py,j])
  }
  hpose(()=>{
    const flick=.105*step*sin(phase*2-.4)+.18*catchBounce+.09*look
    neck(5,-flick);neck(6);neck(7,flick)
  })
 })
 const X=x+k*letterX,Y=y+k*letterY
 if(release>.13)alpha(s(release,.13,.99),()=>g.drawImage(D.paper,0,0))
 shadow(1,6*(1-release),10*(1-release),'#35445922')
 local(lerp(X,725,release)-18*sin(pi*release),lerp(Y,436,release)-69*sin(pi*release),lerp(letterAngle,-.014,release),1,()=>{
    g.scale(1,flat);oldTuft(0,0,lerp(k*paperWidth,802,release),0,lerp(u,7,release))
 })
 off()
 if(u<4.72)local(x,y,0,k,()=>alpha(s(u,4.72,4.63),()=>{
   for(const [px,py,j] of arms){
     const arm=take('arm_'+(j<0?'far':'near'))
     local(px,py,-j*.91,1,()=>g.drawImage(arm,0,arm.height-119,arm.width,119,-24,-27,50,52))
   }
 }))
}

const stamps=['#527e73','#c57051','#8199aa','#b28c49','#977889','#ad5a51'],envs=[],sky=['#fdf1cc','#edc8b0','#c7e2d7','#f9eacb','#dbe5f1','#faf5e9']
function preparePost(){
 for(let i=0;i<6;i++){
 const c=stamps[i]
 envs[i]=make(466,330,()=>{
 g.translate(234,161)
 shadow(3,9,10,'#4832294a');rect(-208,-131,416,262,sky[i],5);off()
 clip(-208,-131,416,262,5,()=>{
 poly('M-209 132 L-5 -8 L212 132 Z','#ffffff67')
 line(-210,130,-10,-4,'#b587645f',2);line(206,131,9,-5,'#b587645f',2)
 poly('M-213 -126 L-5 42 Q2 49 12 37 L215 -125 Z','#583c2619')
 poly('M-224 -143 L-9 24 Q-2 32 11 22 L222 -143 Z','#ffffff80')
 for(let k=0;k<17;k++){rect(-196+24*k,-126,14,5,k%2?c:'#bc6958');rect(-196+24*k,120,14,5,k%2?c:'#bc6958')}
 tile(grain,211,141,.24)
 })
 ellipse(2,24,35,35,'#8047212b');ellipse(0,20,34,34,c);ring(0,20,27,27,.994,'#fff5db98',.2)
 if(i===0)smallStar(0,20,18,.12);else flower(0,19,17,'#fffae2',.13*i)
 })
 }
 D.shade=C(560,460)
}
function mail(x,y,w,a,i=0){raw(envs[i%6],x,y,w,a)}
function animal(key,x,y,h,u,k='idle',flip=false,r=0){
 ellipse(x,y,h*(key==='momoth'?.56:.34),h*.052,'#61442636')
 local(x,y,r,1,()=>tall(key,0,0,h,u,k,flip))
}
function islandCast(t){pauseIsland(t)}
function alertMark(x,y,k){
 if(k>0)local(x,y,.034,k,()=>{for(let i=0;i<3;i++)local(0,0,i*.56-.56,1,()=>{line(0,-14,1,i===1?-53:-40,'#fff4cc',14);line(0,-14,1,i===1?-53:-40,'#bf7731',7)})})
}
function projCast(key,x,y,height,phase,flip){
 if(x< -560||x>2480)return
 const pre=g;g=D.shade.getContext('2d');g.clearRect(0,0,560,460);g.save()
 tall(key,280,429,395,phase,'walk',flip);g.globalCompositeOperation='source-in';rect(0,0,560,460,'#402636');g.restore()
 g=pre;protect(()=>{g.translate(x,y);g.transform(1,0,-.098,1,0,0);g.scale(height/395,height/395);g.filter='blur(3.2px)';g.globalAlpha*=.35;g.globalCompositeOperation='multiply';g.drawImage(D.shade,-280,-429)})
}
function coverParade(time,returning=false){
 const u=time-(returning?160.4:5.86),d=returning?1:-1
 const x=940+d*900*u
 projCast('momoth',x+540*d,1230,552,u*.85,returning)
 projCast('lepus',x-21*d,1268,718,u*1.43+.24,returning)
 projCast('pygmy',x-442*d,1164,491,u*1.67+.65,returning)
}
function fly(x,y,u,w,i,r=0){
 if(u<0)return
 let q=clamp(u),a=1-q,h=sin(pi*q),b=u>1?sin((u-1)*pi*4)*Math.max(0,1-(u-1)*4):0
 let xx=x+a*(rand(i*71+12)-.5)*1180+h*115*sin(q*6.18+i*12)
 let yy=-300+q*q*(y+300)-b*23
 if(u<1)yy+=h*93*sin(q*9+i*.77)
 local(xx,yy,r+a*(rand(i+17)-.5)*3.1+h*.55*sin(q*8+i*.6),1,()=>{g.scale(1,1-.55*h*(.5+.5*sin(8*q+i)));mail(0,0,w,0,i)})
}
function tableClosed(time){
 deskExtras(time);atBook(()=>{bookBase();g.drawImage(D.cover,0,0);coil()},1,960,494,-.02)
}
function shower(t){
 tableClosed(t)
 for(let j=1;j<=3;j++)fly([0,567,1376,392][j],[0,633,487,353][j],(t-9.52-.34*j)/.78,316,j,.15*j-.48)
 for(let i=0;i<29;i++){
 let u=(t-10.68-i*.059)/(.73+.44*rand(i+72))
 let w=257+rand(i+31)*176
 fly(200+rand(i+14)*1570,244+rand(i+52)*611,u,w,i+4,1.54*(rand(i+4)-.5))
 }
 const rabbit=rabbitAt(t)
 const distance=s(t,7.21,11.2),mx=1596-148*distance
 frontAnimal('momoth',mx,856,376,.3*t+.05,distance*1.39+.3,s(t,7.25,7.90)*s(t,11.07,10.08),false,.07*sin(pi*unit(t,11.30,11.85)))
 for(let i=0;i<4;i++)fly(mx+36+sin(i*31)*58,511-22*i+2.1*sin(t*T*.32)+5.6*sin(distance*T*2.78),(t-10.51-i*.448)/.86,276,i+2,[.21,-.22,.04,-.13][i])
 const roll=s(t,10.8,11.27)*1.37-.165*s(t,11.28,11.49)-.92*s(t,12.94,13.91)-.275*s(t,13.91,14.55)
 const jump=77*sin(pi*unit(t,10.63,11.03)),dx=958+26*s(t,8.21,9.6)-103*s(t,10.7,11.4)
 const y=771-jump+35*s(t,11.06,11.31)-35*s(t,12.81,14.44)
 animal('pygmy',dx,y,287,t*.53,'idle',false,roll+.07*sin(5*t)*s(t,11.04,11.65))
 alertMark(dx-85,418-jump,s(t,10.38,10.65)*s(t,11.14,10.91))
 for(let i=0;i<14;i++)fly(124+rand(i+888)*1620,854+rand(i+88)*132,(t-11.11-i*.124)/.67,285+rand(i+141)*189,i+2,.86*(rand(i+48)-.5))
 let p=unit(t,7.01,8.54)
 let x=lerp(1408,752,p)+sin(p*T)*117,yy=lerp(-253,788,p)+sin(p*4*pi)*56,raise=s(t,14.77,15.93)
 mail(x+raise*206,yy-raise*261,317+551*raise,(1-p)*2.7+.43*sin(5*pi*p)*(1-p)-.17*(1-raise),0)
 rabbitBurst(t,rabbit)
}
function opening(t){
 if(t<4.8){
  grove(t)
  if(t>4.2){let k=s(t,4.2,4.8);protect(()=>{g.translate(0,H*(1-k));clip(0,0,W,H,0,()=>coverScene(t))})}
 }else if(t<7.16){coverScene(t);alpha(s(t,6.76,7.16),()=>shower(t))}
 else shower(t)
 alpha(s(t,15.67,16),()=>rect(0,0,W,H,'#fff9eb'))
}




// Four illustrated letters. All drawings have their own moving components.
const postSet=[
 ['화관은 많은데요.','이번엔 꽃을 목에 걸어 주고 싶어요.','꽃목걸이','Reddit  ·  2025. 9. 4.','#fff8e9','#537c66','Pen','꽃을 좋아하는 집사'],
 ['예쁜 장식이 이렇게 많은데,','머리에만 달긴 아쉬워요.','리본','Reddit  ·  2025. 9. 26.','#ffefdc','#b55441','Note','리본을 좋아하는 집사'],
 ['다들 뭐가 달라졌냐는데,','전 그 작은 차이가 제일 좋아요.','작은 차이','Reddit  ·  2026. 5. 14.','#edf5fa','#155887','Pen','작은 변화를 좋아하는 집사'],
 ['꼬리가 크고 둥글어지니까…','왠지 우리 아이답지 않더라고요.','예전의 꼬리','みつ花  ·  note  ·  2021. 11. 19.','#fff0e9','#ab573e','Pen','모네코의 집사']
]
function featherMark(x,y,z,angle,fc='#fff3d5',vc='#69bdd4'){
 local(x,y,angle,z,()=>{
   poly('M-27 26 Q-37 -22 27 -44 C35 -27 28 -11 24 -7 L12 -4 L23 -2 Q19 8 8 13 L-2 12 L6 17 Q-8 23 -27 26Z',fc)
   curve(-38,40,-9,5,17,-30,vc,4.3)
 })
}
function postStamp(i,x,y,ss=1,angle=.05){
 local(x,y,angle,ss,()=>{
  const color=postSet[i][5]
  shadow(2,3,4,'#89684430');rect(-69,-69,138,138,white);off()
  for(let j=0;j<4;j++)local(0,0,j*pi*.5,1,()=>{for(let k=-5;k<6;k++)ellipse(12*k,-68,4.4,4.4,postSet[i][4])})
  rect(-60,-60,120,120,color);border(-51,-51,102,102,'#fffdeb',2.2)
  if(!i){flower(1,0,38);leaf(-20,35,26,-.85,'#bddd9a')}
  if(i===1)raw('fruit_wreath_ribbon',0,0,75,.08)
  if(i===2){featherMark(1,1,1.09,.04);glowStar(-29,-25,10);glowStar(29,23,8)}
  if(i===3){poly('M1 33 C-72 -7 -19 -57 0 -22 C30 -54 62 -5 1 33Z','#ffeaca')}
 })
}
function popBlink(t,u=1.87){
 return 1-.94*sin(pi*unit(t,u,u+.195))**1.4-.94*sin(pi*unit(t,u+2.03,u+2.23))**1.4
}
function blossomSketch(v){
 const d=s(v,1.15,2.72),turn=.063*sin(3*v),q=2*sin(4*v)
 ellipse(0,144,108,9,'#7085503a')
 for(let i of [-1,1])ellipse(i*38,126,29,20,'#b68955',i*.22)
 ellipse(0,73,82,67,'#ca995c');ellipse(0,93,54,43,'#f6dbae')
 local(0,-23+q,turn,1,()=>{
  for (let k of [-1,1])local(k*74,-43,k*(.54+.08*sin(v*3-.5)),1,()=>{
   ellipse(0,-22,33,45,'#a06d3a')
   ellipse(0,-24,21,30,'#faac87')
  })
  ellipse(0,-2,106,88,'#ca995c')
  for (let k of [-1,1])ellipse(k*35,12,61,57,'#ffedc5')
  for(let k of [-1,1]){
    ellipse(k*54,6,8,11*popBlink(v,.65),'#432b2f')
    ellipse(k*69,25,14,8,'#f5ae7e')
  }
  ellipse(0,18,10,6,'#643e30');curve(0,21,-3,34,-13,29,'#643e30',2.9);curve(0,21,6,34,13,29,'#643e30',2.9)
 })
 let y=-119+180*d,x=91+48*sin(pi*d)
 curve(-x,y,x*-0.25,y+78,x,y,'#547653',4)
 for(let k=0;k<11;k++){
  let h=(k-5)*.196
  let xx=x*h,yy=y+39*(1-h*h)
  if(k%2)leaf(xx,yy+3,30,k%3?1:-1,'#719050')
  else flower(xx,yy,17,[white,'#eb8f72','#779fca'][k%3],-.16*k+turn)
 }
 flower(0,y+38,28,'#fff9dd',-.17)
 if(v>2.59&&v<3.61)smallStar(113,55,20*sin(pi*(v-2.59)/1.02))
}
function tangerineSketch(v){
 const a=s(v,1.02,3.05),blink=popBlink(v,.52)
 ellipse(0,137,105,11,'#9a623728')
 for(let i of [-1,1]){
  ellipse(i*53,118,33,20,'#e57723',i*.22)
  local(i*92,-12,i*(.3+.08*cos(4*v)),1,()=>ellipse(0,0,48,32,'#f18a32'))
 }
 const body=new Path2D('M-111 29 Q-116 -23 -88 -48 Q-88 -87 -59 -84 Q-47 -124 -8 -113 Q24 -137 48 -99 Q91 -107 91 -57 Q130 -28 112 24 Q120 106 30 117 Q-102 141 -111 29 Z')
 poly(body,'#ffa338')
 const whiteFur=new Path2D('M-92 25 Q-115 -4 -86 -37 Q-102 -75 -59 -53 Q-71 -93 -19 -74 Q11 -110 41 -65 Q85 -87 79 -38 Q114 -18 93 15 Q109 64 57 87 Q0 119 -58 90 Q-106 69 -92 25Z')
 poly(whiteFur,'#fffbea')
 let n=a*10
 const xx=i=>i%2?120:-120, yy=i=>-97+22*i
 protect(()=>{
   g.clip(whiteFur)
   for(let i=0;i<n;i++){
     const x=xx(i),y=yy(i),k=clamp(n-i)
     line(x,y-13,-x,y+13,i%4?'#f48b27':'#f89730',34,k)
     line(x,y-12,-x,y+13,'#ffb55e76',1.5,k)
   }
 })
 for(let k of [-1,1]){
  ellipse(46*k,3,8,12*blink,'#41252b')
  ellipse(60*k,24,14,6,'#ef7746')
 }
 curve(-12,24,1,38,13,23,'#6d3626',3.5)
 local(0,-101,.17*cos(v*3),1,()=>{leaf(0,0,65,.92,'#6c9a51');leaf(0,0,47,-1.05,'#487859')})
 if(a>0&&a<1){
  let b=Math.floor(n),p=xx(b)*(1-2*(n-b)),y=yy(b)-13+26*(n-b)
  local(p*.94,y,-.66+.08*sin(n*2.4),1,()=>{
    poly('M0 0 L30 -16 L31 16 Z','#ffe2b0');poly('M0 0 L13 -7 L13 7 Z','#cb671b')
    rect(29,-16,245,32,'#dc7124');rect(29,-12,245,10,'#ffac37')
  })
 }
 if(v>3&&v<4)smallStar(-105,-78,25*sin(pi*(v-3)))
}
function fanBird(v,extra=true){
 let puff=sin(v*4),ready=extra?over(v,.86,2.35):0
 ellipse(-37,127,103,10,'#40677627')
 // Fan grows feather by feather behind the body.
 for(let j=4;j>=0;j--){
   let p=j<2?1:extra?over(v,.84+.26*(j-2),1.61+.26*(j-2)):0
   if(p<.01)continue
   local(-13,74,[.58,1.07,1.46,.22,.87][j]+.028*sin(3.1*v+j)+.08*(ready-1),1,()=>{
    let l=[116,125,158,199,181][j]*p,w=(j<2?27:31)*p
    const c=['#508299','#375e78','#479a98','#488b99','#275575'][j]
    poly('M0 0 Q'+(-w*1.88)+' '+(-l)+' 0 '+(-l)+' Q'+(w*1.8)+' '+(-l)+' 0 0Z',c)
    curve(0,-3,-5,-l*.54,0,-l*.9,'#c6e2cf',2.2)
    ellipse(0,-.826*l,w*.63,w*.84,'#e8c572')
    ellipse(0,-.83*l,w*.435,w*.59,'#175077')
    ellipse(1,-.85*l,w*.235,w*.32,'#71c5ba')
   })
 }
 for(let i of [-1,1]){
  line(-48+i*18,87,-48+i*18,123,'#a3632e',6);line(-48+i*18,124,-67+i*18,124,'#a3632e',6)
 }
 ellipse(-45,51+2*puff,76,59,'#c46136',.13)
 ellipse(-63,55+2*puff,55,51,'#ffe7aa')
 local(-20,55,.09*sin(v*3),1,()=>{
   poly('M-31 -11 Q-4 -53 50 -15 Q49 4 24 18 Q-20 37 -31 -11Z','#a64b31')
   for(let i=0;i<3;i++)curve(i*17-9,-15,i*17-5,2,i*17+2,-3,'#ffc37d',4)
 })
 local(-78,-18+3*puff,.079*sin(v*3),1,()=>{
   poly('M-37 -38 Q-41 -67 -17 -82 Q-11 -53 3 -52 Q-1 -73 19 -80 Q30 -56 34 -35Z','#af5135')
   poly('M-51 0 L-82 15 -40 31 Z','#e9a62a')
   ellipse(1,0,62,60,'#d86d40')
   ellipse(-14,11,46,41,'#fff2c8')
   ellipse(-25,3,9,12*popBlink(v,.89),'#2a3341')
   if(popBlink(v,.89)>.59)ellipse(-28,0,2.6,3,'#fffdf4')
   ellipse(-7,23,14,7,'#f7b380')
 })
 for(let i=0;i<2;i++){let a=sin(pi*unit(v,2.19+i*.32,3.22+i*.32));if(a>.01)smallStar(99+38*i,-105+54*i,16*a)}
}
function moSketch(v,shrink=true){
 let k=shrink?1-s(v,1,2.06):1
 let h=4*sin(3.3*v)
 curve(-70,134,18,166,41,101+h,'#e87c18',28)
 local(35+10*k,102+h,-.13,.39+.61*k,()=>{
   ellipse(0,2,69,61,'#f28a26');ellipse(1,-7,67,57,'#ffb336')
   poly('M-53 -39 Q-36 -72 -5 -64 Q-15 -72 -13 -80 Q1 -68 17 -66 Q45 -64 59 -33 Q75 0 62 26 Q56 13 38 10 Q26 28 10 12 Q-8 25 -22 8 Q-52 17 -64 -2 Q-64 -24 -53 -39Z','#fff5d7')
 })
 tall('pygmy',-100,267,534,v*.33)
}
function cameo(i,v,w=332,h=362){
 clip(-w/2,-h/2,w,h,0,()=>{
  rect(-w/2,-h/2,w,h,['#d7e6ce','#f7dfb6','#cce4ed','#f4dacc'][i])
  if(i===0)blossomSketch(v)
  if(i===1)ribbons(v)
  if(i===2)fanBird(v)
  if(i===3)moSketch(v,false)
  protect(()=>{g.translate(-w/2,-h/2);tile(grain,w,h,.44)})
 })
}
function oldTuft(x,y,w,ang,u){
 local(x,y,ang,w/300,()=>{
  for(let i=0;i<3;i++)leaf(-28+17*i,-53,67+19*i,(i-1)*.38+.05*cos(u*5),'#749546')
  mail(0,0,300,0,0);raw('fruit_wreath_ribbon',0,-70,77,-.063)
 })
}

function ribbonForWrist(v){
  const h=272,x=12,y=131,clock=.31*v
  const r=rigs.pygmy,m=r.clips.idle
  const f=((clock%1+1)%1)*m.length, j=Math.floor(f),w=f-j
  const near=r.imgs.findIndex(id=>id.endsWith('arm_near.png'))
  const im=imgs[r.imgs[near]],info=rec.pygmy,k=h/info.h
  const stage=s(v,.08,.85),sway=.085*sin(5.6*(v-.85))*s(v,.62,1.1)
  const a=1.10*stage+1.8*sway,stretch=1+.45*stage,reach=43*stage
  const px=im.width*.5,py=im.height*.12
  const wrist=im.height*.61
  const u=px-reach-Math.sin(a)*(wrist-py)*stretch,vv=py+Math.cos(a)*(wrist-py)*stretch
  const pose=m[j].map((tr,i)=>tr.map((n,k)=>lerp(n,m[(j+1)%m.length][i][k],w)))
  const b=pose[near]
  const X=x+k*(b[0]*u+b[2]*vv+b[4]-info.x),Y=y+k*(b[1]*u+b[3]*vv+b[5]-info.y)
  ellipse(x-4,y+2,101,10,'#a2584329')
  local(x,y,0,k,()=>{
    g.translate(-info.x,-info.y)
    pose.forEach((p,i)=>protect(()=>{
      g.transform(...p)
      if(i===near){
       g.translate(px-reach,py);g.rotate(a);g.scale(1,stretch);g.translate(-px,-py)
      }
      g.drawImage(imgs[r.imgs[i]],0,0)
    }))
  })
  const step=s(v,.49,1.39),t=1-step
  const bx=lerp(-113,X,step)-34*sin(step*pi),by=lerp(-94,Y,step)+16*sin(step*pi)
  const scale=lerp(78,36,step)+6*sin(pi*unit(v,1.39,1.66))
  shadow(2,4,5,'#53483133')
  local(bx,by,-.18*t+.14*step-.22*sin(pi*step)+sway*step,1,()=>{
   raw('fruit_wreath_ribbon',0,.038*scale,scale)
  });off()
  const z=sin(pi*unit(v,1.38,2.03))
  if(z>0){glowStar(X-45,Y-16,15*z,'#fffef4');glowStar(X-26,Y+29,10*z,'#fffce2')}
}



function twoRequests(u){
 outline(u,'집사들에게서 온 편지')
 const progress=s(u,2.24,2.66)
 const sealed=s(u,.17,.58)*s(u,2.41,2.16)
 if(sealed>0)alpha(sealed,()=>local(1041,434+45*(1-sealed),.094-.13*s(u,1.41,2.05),.97+.05*s(u,1.58,2.01),()=>{
   mail(0,0,523,0,1)
   shadow(1,4,6,'#6c331834')
   raw('fruit_wreath_ribbon',8,-18,113,-.19)
   off()
 }))
 const paper21=(i,x,y,a)=>{
   const tau=u-(i?1.99:.015)
   if(tau<=0)return
   const f=over(tau,0,.52)
   const v=postSet[i],greenInk=i?'#a84231':'#316850'
   const r=i?-1:1
   alpha(s(tau,0,.23),()=>local(x-30*r*(1-f),y+(i?58:140)*(1-f)-(i?progress:1-progress)*6,a+.085*r*(1-f),1-(i?.38:.12)*(1-f),()=>{
     shadow(4,10,16,'#61412d40')
     rect(-294,-279,588,558,v[4],5);off()
     for(let j=0;j<12;j++)line(-261,-234+j*42,260,-234+j*42,'#88634721',1.4)
     line(-248,-277,-248,277,'#c4584527',2)
     protect(()=>{g.translate(-294,-279);tile(grain,588,558,.40)})
     local(-7,-74,i?-.029:.028,1,()=>{
       shadow(0,4,7,'#6139252b');rect(-201,-172,402,352,'#fffefa');off()
       clip(-190,-161,380,321,1,()=>{
         rect(-190,-161,380,321,i?'#f1d7ad':'#d7e6ce')
         local(0,-1,0,.95,()=>{
           if(i)ribbonForWrist(tau-.30)
           else blossomSketch(Math.min(4.6,tau*1.42+.11))
         })
         protect(()=>{g.translate(-190,-161);tile(grain,380,321,.41)})
       })
     })
     postStamp(i,214,-193,.74,i?.076:-.11)
     tape(-105,-267,158,-.098,i?'#da9881':'#92bca5',s(tau,.29,.62))
     const text=i?['저는','손목에 리본이요!']:['저는 화관을','목에 걸고 싶어요.']
     mid(0,148,text[0],61,ink,'Pen',511)
     const scale=i?72:69
     mid(0,220,text[1],scale,greenInk,'Pen',509)
     g.font=scale+'px "Pen"'
     const lineWidth=g.measureText(text[1]).width,ratio=Math.min(1,509/lineWidth)
     const start=-lineWidth*ratio/2,stop=start+ratio*g.measureText(i?'손목에':'목에').width
     curve(start,254,(start+stop)/2,261,stop,252,greenInk,3.3,s(tau,i?1.14:1.06,i?1.57:1.45))
   }))
 }
 paper21(0,398,427,-.036)
 paper21(1,1048,426,.032)
 alpha(s(u,.33,.71),()=>{
    note(113,784,'집사들의 공개 후기에서 각색',32,'#655847','Serif')
    note(1348,784,'Reddit  ·  2025. 9. 4.  /  9. 26.',31,'#655847','Serif','right',620)
 })
}


function prepLetters(){
 D.tickets=[]
 for(let i=0;i<4;i++){
   let v=postSet[i]
   D.tickets.push(make(1100,478,()=>{
    rect(0,0,1100,478,v[4],4)
    for(let j=0;j<11;j++)line(48,61+36*j,1056,61+j*36,'#8883831d',1.8)
    line(78,3,78,475,'#dc7e602e',2)
    postStamp(i,929,89,.99,.077)
    hand(110,75,'연구소장님께',49,v[5],1,-.02,'Pen')
    line(108,107,337,103,v[5],2)
    note(112,212,v[0],72,ink,v[6],'left',888)
    note(112,312,v[1],72,ink,v[6],'left',891)
    note(960,415,v[7],44,v[5],'Pen','right')
    tile(grain,1100,478,.42)
   }))
 }
 D.letter =pageStatic(firstPage,19.81)
 D.mag=pageStatic(magicPage,8.52)
 D.envelope=make(bw,bh,()=>{g.drawImage(D.paper,0,0);oldTuft(725,436,802,-.014,7)})
}
function noteSource(i){
 note(116,786,'집사들의 공개 후기에서 각색',32,'#655847','Serif')
 note(1360,786,postSet[i][3],31,'#655847','Serif','right',635)
}
function reader(u,i){
 if(i===0)return twoRequests(u)
 outline(u,i===3?'박사가 떠올린 편지  ·  모네코의 집사':'집사들에게서 온 편지')
 alpha(s(u,.72,1.06),()=>noteSource(i))
 let p=over(u,.02,.71)
 if(u>0)local(593,424+767*(1-p),[-.04,.013,-.027,-.032][i]+.11*(1-p),.9,()=>{
  shadow(4,11,17,'#50301243');raw(D.tickets[i],0,0,1100);off()
  tape(-172,-240,183,-.08,'#e6b865',s(u,.68,1.06));tape(359,224,161,-.09,'#91b7a6',s(u,.90,1.34))
  if(i===0)penStroke(-234,112,-141,119,-69,109,u-2.29)
  if(i===1)penStroke(-437,110,-329,122,-204,109,u-1.80)
  if(i===2)penStroke(-317,111,-226,115,-134,107,u-1.71)
  if(i===3)penStroke(-314,112,-195,121,-44,112,u-3.06)
 })
 let a=s(u,.42,1.08)
 if(a>.0001)local(1212,425-96*(1-a),[.071,-.058,.072,.063][i],a,()=>{
   shadow(2,7,13,'#4b3c3044');rect(-181,-197,362,409,'#fffefa');off()
   cameo(i,u-.58)
   if(i===3)ring(43,96,88,84,s(u,1.42,2.25),clay,-.06)
   tape(6,-194,135,.01,'#8dbda6',s(u,1.13,1.62))
 })
 if(i===2){
  let k=sin(pi*unit(u,2.91,3.86))
  if(k>.03)smallStar(984,223,k*23,.06)
 }
}
function reflection(u){
 outline(u,'집사들이 그려 보낸 소원')
 const compact=s(u,2.85,4.21)
 for(let j=0;j<3;j++){
  const q=over(u,.06+.275*j,.81+.275*j)
  if(q>.001)local(304+441*j-(60+178*j)*compact,273-326*(1-q)-15*compact,[.045,-.058,.046][j],q*(1-.394*compact),()=>{
    shadow(3,8,10,'#54412943');rect(-185,-137,374,294,white);off()
    local(-44,4,0,.615,()=>cameo(j,u+2.3,401,411))
    postStamp(j,120,-75,.73,.062)
    mid(0,202,postSet[j][2],53,postSet[j][5],'Note')
    ring(0,203,[131,107,178][j],48,s(u,1.15+j*.49,1.77+j*.49),bd,-.066)
  })
 }
 if(u>2.37)local(201,616,.024,.81,()=>{
  let k=s(u,2.37,3.28)
  if(k>0)alpha(k,()=>{
    poly('M-108 -71 Q-32 -91 1 -59 Q55 -86 110 -67 L110 83 Q48 65 0 89 Q-45 64 -108 84Z','#fffaea')
    poly('M-108 -71 Q-32 -91 1 -59 Q55 -86 110 -67 L110 83 Q48 65 0 89 Q-45 64 -108 84Z',bd,4)
    line(0,-59,0,86,bd,3,k)
    local(-54,4,.05,.37,()=>{flower(-14,-31,58,'#ffb585');plant(12,98,96,-.2,green)})
    for(let i=0;i<3;i++)line(23,-30+i*31,86-i*10,-35+i*31,bd,4,s(u,2.82+i*.2,3.13+i*.2))
  })
 })
 hand(340,551,'꾸미고 싶은 곳도,',57,ink,s(u,2.42,4.27),-.018)
 hand(360,636,'남기고 싶은 곳도',57,ink,s(u,4.24,5.72),-.015);hand(358,718,'집사마다 다르군.',66,bd,s(u,5.66,7.17),-.032)
 collectMail(u)
}
function letters(t){
 if(t<30.72){
   let i=t<20.86?0:t<25.76?1:2,u=t-[16,20.86,25.76][i]
   folderPrint(t,z=>reader(z,i),u,null,1,u<1.45||u>3.62,1+.045*s(u,0,4.78),960,492,[.005,-.012,-.007][i])
   alpha(1-s(t,16,16.34),()=>rect(0,0,W,H,'#fff9eb'))
 }else if(t<39.92){
   let u=t-30.72;folderPrint(t,reflection,u,null,1,true,1+.055*s(u,4.1,9.18),960-7*s(u,6.8,9.18),492,-.012)
 }else if(t<53.03){
   const u=(t-40.48)*.78
   folderPrint(t,firstPage,u,D.envelope,2,u<2.43,1.055-.039*s(u,.18,2.85),953,492,-.012+.022*s(u,1,8))
 }else{
   const u=(t-53.55)*.73, q=s(u,.04,2.1),b=s(u,4.88,6.12)*s(u,8.89,8.13)
   folderPrint(t,magicPage,u,D.classic11,6,true,1.03-.037*q+.456*b,973-13*q-425*b,493+27*b,.011-.02*q)
   alpha(s(t,64.42,65),()=>rect(0,0,W,H,'#fff9eb'))
 }
}

// Game frames and comparison crops always use the same source. CSS coordinates, 430px wide.
const shots={}
async function prepDemo(){
 const base='./assets/capture/'
 await Promise.all(fs.readdirSync(base).filter(n=>n.endsWith('.png')).map(async n=>{
   shots[/^\d/.test(n)?+n.slice(0,2):n.slice(0,-4)]=await loadImage(base+n)
 }))
 Object.assign(shots,{1:shots.reef,4:shots.ripple,5:shots.menuNew,6:shots.bag,7:shots.trayNew,8:shots.plantedNew,14:shots.meadowNew,15:shots.meadowFull});D.field =make(bw,bh,()=>printPage(5.22,fieldStart,null))
}
function detailPic(id,xy,X,Y,width,height){
 const im=shots[id],a=im.width/430
 let [x,y,w]=xy,h=xy[3]||w*height/width
 g.drawImage(im,x*a,y*a,w*a,h*a,X,Y,width,height)
}
function expFrame(x,y,w,h,a,u,fn){
 let q=s(u,0,.50)
 if(!q)return
 alpha(q,()=>paperPhoto(x+6*(1-q),y-33*(1-q),w,h,a+.024*(1-q),q,fn))
}
function pane(key,x,y,w,touch,walk){
 let z=w/430
 local(x,y,0,z,()=>{
   shadow(5,9,17,'#48231566');rect(-9,-9,448,950,'#fdfaf1',21);off()
   clip(0,0,430,932,14,()=>{
     g.drawImage(shots[key],0,0,430,932)
     if(walk)g.drawImage(shots[walk],0,0,430,466)
     if(touch)for(let [xx,yy,r,u] of touch){
       if(u>0&&u<1)alpha(s(u,1,.52),()=>{
         ellipse(xx,yy,r*.48,r*.48,'#fffef5ba')
         ring(xx,yy,r*(.36+ease(u,0,.89)),r*(.36+ease(u,0,.89)),1,white)
         ring(xx,yy,r*(.24+ease(u,0,.89)),r*(.24+ease(u,0,.89)),1,clay)
       })
     }
   })
   border(0,0,430,932,'#68482f56',1.6,13)
 })
}
function fieldStart(u){
 outline(u,'눈꽃으로 만든 뿔에 빨간 리본을 묶었다')
 expFrame(414,435,547,545,-.038,u-.1,()=>{
  rect(0,0,547,545,'#e7eff5');ellipse(273,448,203,18,'#bcd9de')
  tall('stella',270,455,378,u*.42)
 })
 arrow(672,458,725,419,777,449,bd,s(u,.81,1.39))
 expFrame(1056,424,575,548,.028,u-1.11,()=>{
  let sky=g.createLinearGradient(0,0,0,548);sky.addColorStop(0,'#49647d');sky.addColorStop(.73,'#8bb5c4');sky.addColorStop(1,'#cbe2de');rect(0,0,575,548,sky);ellipse(281,448,210,20,'#4a6e878c')
  for(let k=0;k<32;k++){let r=1.2+rand(k)*2.1;ellipse(15+538*rand(k+7),36+356*rand(k+90),r,r,'#fff9dda6')}
  tall('fir',293,459,407,u*.42)
 })
 hand(290,765,'평소의 스텔라',50,ink,s(u,.45,1.36),.014)
 hand(822,759,'눈꽃 뿔에 리본 하나',54,bd,s(u,1.46,2.97),-.022)
 for(let i=0;i<3;i++){
  let a=s(u,1.67+.27*i,2.01+.27*i)
  if(a)smallStar(1076+44*i,261-i%2*34,(19-i*3+3*sin(u*5.2+i))*a)
 }
}
function columnHeader(u,n,txt){
 line(545,50,545,109,bd,6,s(u,-.1,.32));hand(569,80,txt,61,ink,s(u,.0,.72),-.008,'Note')
 if(n)hand(1353,747,'0'+n,37,green,s(u,.34,.74),.05,'Note')
}
function oldBench(t){
 let u=t-70.6
 let key=t<72.05?1:t<73.87?4:t<75.36?5:t<76.61?6:t<79.51?7:t<87.87?8:t<95.08?9:t<97.1?10:t<110.83?11:t<112.49?12:t<113.53?13:t<115.58?14:15
 const walking=t>=115.58?'walk'+String(Math.floor(((t-115.58)*24)%24)).padStart(2,'0'):null
 const taps=[[215,411,52,t-71.53],[97,819,29,t-75.0],[43,135,31,t-76.23],[53,870,38,t-79.02],[340,246,28,t-87.51],[207,747,47,t-94.69],[223,413,65,t-112.04],[169,411,36,t-115.24]].filter(it=>it[3]>=0&&it[3]<.65)
 pane(key,113,30,356,taps,walking)
 if(t<76.61){
   columnHeader(u,0,'오늘 섬에서 수확한 열매')
   const what=t<73.87?key:4
   expFrame(960,377,742,436,.012,u-.12,()=>{
    detailPic(what,[73,274,289],0,0,742,436)
    if(t<72.05)ring(364,341,83,72,s(u,.61,1.23),clay,-.13)
   })
   printSticker('fruit_white_bellflower',677,693,156,t-72.09,-.16)
   hand(786,673,'흰 도라지꽃 열매  × 5',59,bd,s(t,72.1,73.39),-.02)
   hand(795,741,'인벤토리에 쏙!',44,green,s(t,73.96,74.86),.009,'Note')
 }else if(t<85.76){
   const v=t-76.61
   columnHeader(v,0,'연금 공방에서 만난 두 열매')
   if(t<79.51){
     expFrame(960,387,753,398,-.012,v-.04,()=>{
      detailPic(7,[0,718,430],0,0,753,398)
      ring(93,272,68,64,s(v,.60,1.22),clay)
     })
     hand(621,686,'오늘 수확한 열매를 덧열매로',60,bd,s(v,.65,2.11),-.027)
   }else{
     expFrame(960,385,780,390,.015,t-79.5,()=>{
      detailPic(8,[45,472,344],0,0,780,390)
     })
     printSticker('fruit_cat_grass',625,681,95,t-80.27,-.11)
     hand(707,659,'고양이풀',54,ink,s(t,80.47,81.38))
     hand(714,719,'주 열매',39,green,s(t,81.13,81.91),0,'Note')
     hand(911,690,'+',59,ink,s(t,81.36,81.72))
     printSticker('fruit_white_bellflower',1014,688,125,t-81.95,.19)
     hand(1086,661,'흰 도라지꽃',54,ink,s(t,82.28,83.44),-.019)
     hand(1092,719,'덧열매',39,green,s(t,82.95,83.66),-.02,'Note')
     curve(1086,751,1175,763,1253,742,bd,4,s(t,84,84.65))
   }
 }else if(t<95.08){
   let v=t-85.76
   columnHeader(v,0,'어디에 꽃을 피울까?')
   expFrame(961,386,805,453,-.013,v-.15,()=>{
    detailPic(8,[93,199,246],0,0,805,453)
    if(t>87.87){
     let k=s(t,87.87,89.73);clip(166,104,167*k+5,247,1,()=>detailPic(9,[93,199,246],0,0,805,453))
     if(k<1){let x=174+148*k,y=213+50*sin(4.8*pi*k);ellipse(x,y,23,23,'#fefbeba8');ring(x,y,24,24,1,white)}
    }
   })
   arrow(752,657,707,604,785,502,bd,s(t,89.51,90.16))
   hand(596,710,'왼쪽에만 조금!',56,bd,s(t,90,91.51),-.072)
   arrow(1228,644,1262,582,1154,483,green,s(t,91.58,92.3))
   hand(1023,709,'이 풀은 그대로',56,green,s(t,92.14,93.38),.014)
 }else if(t<104.01){
   let v=t-95.08
   columnHeader(v,0,'AI가 꽃과 자리를 제안해요')
   let q=s(t,98.71,99.15)
   expFrame(906,397,557,438,-.026,v-.20,()=>{
    g.drawImage(shots.base,8,86,1015,799,0,0,557,438)
    alpha(q,()=>g.drawImage(shots.marks,8,86,1015,799,0,0,557,438))
   })
   printSticker('fruit_cat_grass',1280,250,79,v-.65,.08)
   hand(1228,383,'주 열매',39,green,s(v,1,1.57),-.03,'Note')
   printSticker('fruit_white_bellflower',1280,498,134,v-1.25,-.08)
   hand(1227,613,'덧열매',39,bd,s(v,1.73,2.31),-.03,'Note')
   hand(620,703,t<98.75?'풀밭의 모양을 살피고…':'꽃이 어울릴 다섯 자리',55,bd,t<98.75?s(v,.7,2):s(t,98.83,100.66),-.025)
   note(609,775,'실제 배치 요청과 응답을 확대했습니다',29,walnut,'Note')
 }else if(t<113.53){
   let v=t-104.01
   columnHeader(v,0,'코드가 붙을 자리를 다듬어요')
   expFrame(770,363,392,370,-.035,v-.06,()=>{
    g.drawImage(shots.marks,4,43,1019,961,0,0,392,370)
   })
   arrow(915,555,979,593,1045,543,bd,s(v,.81,1.45))
   expFrame(1174,371,396,367,.037,v-1.12,()=>{
    detailPic(14,[134,211,133],0,0,396,367)
   })
   hand(644,606,'AI의 제안',50,bd,s(v,.25,1.23),-.021)
   hand(1020,606,'위치와 크기 보정',50,green,s(v,1.88,3.26),.025)
   hand(597,702,'다섯 곳 모두 조정해 꽃 다섯 송이를 심었다.',46,ink,s(v,3.24,5.49),-.015)
   alpha(s(v,.31,.81),()=>note(601,774,'이번 시연에서 36.1초 소요  ·  대기 구간 단축',33,walnut,'Note'))
   if(t>111)for(let i=0;i<4;i++){
     let z=sin(pi*unit(t,111.3+i*.27,112.29+i*.27));if(z>.01)smallStar(271+(i%2)*97,302+49*i,24*z)
   }
 }else{
   let v=t-113.53
   columnHeader(v,0,'등 위에서 살랑이는 꽃밭')
   expFrame(958,406,765,502,.012,v-.01,()=>{
    if(!walking)detailPic(14,[89,202,237],0,0,765,502)
    else detailPic(walking,[88,218,264],0,0,765,502)
    for(let i=0;i<5;i++){
      let p=sin(pi*unit(v,.3+.23*i,1.17+.23*i))
      if(p>.01)smallStar(204+88*i,155-i%2*71,23*p,.14*i)
    }
   })
   if(t<120.24){
    hand(659,733,'걸어도 등 위에 꼭 붙어 있네.',54,bd,s(v,2.01,3.85),-.024)
   }else{
    let k=s(t,120.24,120.85)
    hand(574,729,'오른쪽 잔디 그대로',48,green,s(t,120.21,121.32),-.026)
    hand(1023,730,'선택 밖 변화 0픽셀',46,bd,s(t,121.24,122.56),.02)
    hand(1077,782,'같은 자세에서 비교',33,walnut,s(t,122.35,123.13),0,'Note')
    arrow(1272,680,1272,436,1063,359,green,k)
   }
 }
}
function demo(t){
 if(t<70.14){
  folderPrint(t,fieldStart,t-65,null,null,true,1+.05*s(t,65,69.8),958,494,-.008)
  alpha(1-s(t,65,65.47),()=>rect(0,0,W,H,'#fff9eb'))
 }else{
  let z=1.044+.019*sin((t-70.14)*.57),p=s(t,70.14,70.8)
  folderPrint(t,()=>benchDemo(t),t-70.6,D.field,null,true,z,954,491,-.007+.01*sin(t*.31))
 }
}


function prepEnd(){
 D.lastGame=make(bw,bh,()=>printPage(8,()=>benchDemo(124.992)))
 D.failedScene=make(bw,bh,()=>printPage(6.65,failedScene,7))
 D.newScene=make(bw,bh,()=>printPage(6.55,newScene,8))
 D.secondTicket=make(bw,bh,()=>printPage(5.92,letterTwo,3))
 D.finaleNote=make(bw,bh,()=>printPage(11.5,lastFlower,9))
}
function trialPic(x,y,w,h,u,area,rot=0){
 expFrame(x,y,w,h,rot,u,()=>{
  g.drawImage(shots.sheet_crowded_bellflower,...area,0,0,w,h)
 })
}
function olderNewScene(u){
 outline(u,'꽃 한 송이마다 모양과 자리를 기록했다')
 let p=[[10,581,678,500],[698,581,678,500],[1387,581,678,500]]
 for(let i=0;i<3;i++){
   const v=u-.97*i
   trialPic(319+411*i,350,404,326,v-.23,p[i],[-.026,.034,-.017][i])
   hand(184+411*i,565,['풀 사이에 핀 꽃','따로 기록한 모양','한 송이만 선택'][i],43,i===2?bd:ink,s(v,.56,1.52),-.018,'Note')
 }
 ring(1077,323,67,60,s(u,3.16,3.83),clay)
 hand(188,689,'아직 어려운 점',45,red,s(u,2.30,3.11),-.027,'Note')
 hand(515,686,'꽃이 겹치면 뒤에 숨은 송이를 고르기 어렵다.',48,ink,s(u,2.73,4.30),-.008)
 curve(187,727,301,735,424,728,clay,4,s(u,3.11,3.99))
}
function lastFlower(u){
 let v=u
 const id=v<2.42?'bud0':v<4.38?'bud1':v<6.98?'bud2':'bud3'
 pane(id,108,28,358,[[193.45,266.71,25,v-2.14],[285,729,47,v-6.58]])
 columnHeader(v,0,'이 한 송이만 바꿀 수 있을까요?')
 let k=s(v,6.98,7.29)
 expFrame(957,393,802,457,-.015,v-.15,()=>{
  const a=[145,238,111]
  detailPic(v<2.42||v>=6.98?'bud0':id,a,0,0,802,457)
  alpha(k,()=>detailPic('bud3',a,0,0,802,457))
  if(v>1.16&&v<6.91){
   alpha(s(v,6.91,6.51),()=>ring(350,211,95,99,s(v,1.26,2.07),bd,-.073))
  }
  if(k>0)for(let i=0;i<7;i++){
   let r=sin(pi*unit(v,6.95+.109*i,7.92+.14*i))
   if(r>.003)smallStar(354+138*cos(T*i/7),211+127*sin(T*i/7),23*r,.2*i)
  }
 })
 if(v<6.98){
   hand(615,696,'흰 도라지꽃',57,bd,s(v,.71,1.88),-.024)
   hand(893,697,'+',55,ink,s(v,3.0,3.44))
   hand(981,692,'들꽃의 분홍빛',54,clay,s(v,4.03,5.63),.026)
 }else{
   hand(608,688,'고른 한 송이만 분홍빛으로',59,bd,s(v,7.02,8.29),-.022)
   hand(626,770,'이번 비교에서 선택 밖 변화 0픽셀',38,green,s(v,7.89,9.01),-.018,'Note')
   curve(940,795,1083,804,1183,780,green,3,s(v,8.97,9.74))
 }
}

// First we read Moneko's letter alone. Then the blue postcard comes back.
function mounting(x,y,i,p,v){
 if(p<=.002)return
 let col=postSet[i][5]
 local(x,y,[0,0,-.047,.034][i]+(1-p)*(i===2?-.26:.10),1,()=>{
  shadow(3,8+32*(1-p),9+28*(1-p),'#53422442')
  rect(-280,-219,560,435,postSet[i][4],3);off()
  for(let j=0;j<11;j++)line(-275,-189+j*37,275,-189+j*37,'#876d5a13',1.4)
  border(-268,-207,536,411,col+'32',2)
  local(-50,-31,-.013,1,()=>{
   rect(-177,-163,354,332,white)
   clip(-166,-152,332,304,0,()=>{
      if(i===2){
        rect(-166,-152,332,304,'#cce4ed')
        local(-6,0,0,1.01,()=>fanBird((v-1.55)*1.35))
      }else{
        rect(-166,-152,332,304,'#f4dacc')
        local(0,-19,0,1,()=>moSketch(v-3.46,true))
      }
      protect(()=>{g.translate(-168,-155);tile(grain,343,315,.41)})
   })
   tape(-58,-157,141,-.10,i===2?'#66999d':'#d8af65')
  })
  postStamp(i,193,-132,1.02,i===2?.08:-.06)
  for(let k=0;k<3;k++)curve(159,26+k*13,188,17+k*13,228,22+k*13,col+'4d',2)
  const name=i===2?'작은 차이가 좋아요':'꼬리는 예전처럼'
  hand(i===2?-213:-164,172,name,48,col,s(v,i===2?2.19:3.91,i===2?3.48:5.26),-.012,'Note')
 })
}
function oppositeWishes(v){
 outline(v,'두 집사가 좋아하는 모습')
 const a=over(v,.56,1.68),b=over(v,-.17,.62)
 mounting(1064+260*(1-b),374-550*(1-b),3,b,v)
 mounting(416-903*(1-a),371-213*(1-a),2,a,v)
 let m=s(v,5.94,6.38)
 if(m>.001)alpha(m,()=>{
   local(413,689,-.020,1,()=>{
     mid(0,0,'전 그 작은 차이가…',53,ink,'Pen')
     let x=-g.measureText('전 그 작은 차이가…').width/2+g.measureText('전 그 ').width, w=g.measureText('작은 차이').width
     curve(x,34,x+w*.54,42,x+w,33,bd,5,s(v,6.71,7.28))
   })
 })
 let e=s(v,6.21,6.70)
 if(e>.001)alpha(e,()=>{
   local(1056,689,.02,1,()=>{
    mid(0,0,'왠지 우리 아이답지…',53,ink,'Pen')
    let x=-g.measureText('왠지 우리 아이답지…').width/2+g.measureText('왠지 ').width, w=g.measureText('우리 아이').width
    curve(x,34,x+w*.54,42,x+w,33,bd,5,s(v,7.58,8.21))
   })
 })
 const end=s(v,7.93,8.68)
 if(end>.01)alpha(end,()=>{
    curve(389,745,582,807,697,753,bd,3,end)
    curve(741,753,849,807,1069,745,bd,3,end)
    local(720,752,-.07,over(v,7.98,8.55),()=>poly('M0 15 C-38 -3 -13 -26 0 -10 C13 -26 38 -3 0 15Z',clay))
 })
}
function letterTwo(u){reader(u,3)}
function finale(t){
 if(t<129.15){
   let u=(t-125.38)*1.77
   folderPrint(t,failedScene,u,D.lastGame,5,true,1.029+.02*sin(u*.51),956,492,-.008)
 }else if(t<133.66){
   let u=(t-129.47)*1.63
   folderPrint(t,newScene,u,D.failedScene,6,true,1.024+.022*s(u,1,4),955,492,.009)
 }else if(t<140.04){
   let u=t-134.12
   folderPrint(t,letterTwo,u,D.newScene,7,u<2.83||u>4.38,1.045-.026*s(u,.1,3.1),958,492,.009)
 }else if(t<149.65){
   let u=t-140.39
   folderPrint(t,oppositeWishes,u,D.secondTicket,8,true,1.019+.044*s(u,1.44,7.6),956,492,.009-.016*s(u,0,2.31))
 }else if(t<157.98){
   const u=(t-149.65)*1.36
   folderPrint(t,lastFlower,u,null,null,true,1.027+.042*s(u,1.44,5.6)*s(u,11.51,9.41),956,492,-.004)
 }else{

   let u=t-157.98
   deskExtras(t)
   atBook(()=>{
    bookBase()
    if(u<.84){g.drawImage(D.finaleNote,0,0);pageTurn(D.cover,1-s(u,0,.84))}
    else g.drawImage(D.cover,0,0)
    coil()
   },1.027-.023*s(u,.2,2.8),956,492,-.004-.015*s(u,.3,2.51))
   if(u>.46)coverParade(t,true)
   let nick=over(t,163.17,163.70)
   if(t>=163.17){
    let h=1249-588*nick
    animal('pygmy',1465,h+164,313,t*.5,'idle',false,-.12*nick)
    alertMark(1538,h-188,.95*s(t,163.53,163.75))
   }
   fly(1275,804,(t-161.98)/1.26,456,0,-.091)
   if(u>3.9)alpha(s(u,3.93,4.55),()=>mid(960,998,'리블리 아일랜드  ·  AI 기능 제안',40,'#513321','Note'))
 }
}


function flipPlate(fn,sec,dur,cached){
 if(sec<0){g.drawImage(cached,0,0);return}
 fn()
 if(sec<=dur)pageTurn(cached,s(sec,0,dur))
}
function smallStar(x,y,z,angle=.06){
 local(x,y,angle,z/20,()=>{let p='M-1 -19 Q1 -5 14 0 Q2 2 0 19 Q-3 4 -15 1 Q-2 -1 -1 -19 Z';poly(p,'#ffe467');poly(p,ink,2.6)})
}
function narrowLeaf(x,y,r,a){local(x,y,a,1,()=>{curve(0,0,r*.45,-r*.69,0,-r,'#f2d9a6',2);curve(0,-r,-r*.53,-r*.46,0,0,'#f2d9a6',2)})}
function assembleLabel(){
 return make(560,676,()=>{
   g.scale(2,2);g.translate(140,168)
   // The shared arched title on the game card, a single gold field, a pale central device.
   poly('M-133 -132 Q-130 -148 -121 -149 Q-25 -140 116 -149 Q131 -149 132 -134 L123 128 Q122 154 3 157 Q-116 153 -121 130Z','#fff9df')
   local(0,2,0,.95,()=>{
    let frame='M -89 -128 L89 -128 Q89 -106 112 -103 L106 99 Q83 104 84 123 Q0 136 -82 123 Q-83 104 -106 100 L-113 -103 Q-93 -104 -89 -128Z'
    poly(frame,'#126447');poly(frame,'#be9950',4)
    local(0,0,0,.904,()=>{poly(frame,'#c89e4e');poly(frame,'#f6d990',2)})
    g.drawImage(imgs.title_mixterin,-110,-126,220,83)
    // The light keyhole on an amber ground is kept open at this size.
    poly('M-18 -9 Q-36 -42 0 -51 Q35 -44 18 -9 L22 0 Q59 12 60 59 L-60 59 Q-57 15 -22 0 Z','#efd59e')
    local(0,-27,0,1,()=>poly('M0 -12 L3 -4 12 -4 5 2 8 11 0 6 -8 11 -5 2 -12 -4 -3 -4 Z','#bc8f3a'))
    for(let side of [-1,1]){protect(()=>{g.scale(side,1);curve(78,53,89,-22,43,-44,'#ecd18c',2.8)
       for(let n=0;n<4;n++)narrowLeaf([80,79,75,60][n],[45,20,-6,-24][n],15,.47)
    })}
    poly('M-88 57 Q-51 62 88 57 L86 84 75 89 71 97 Q4 107 -69 97 L-75 89 -87 84 Z','#fff0c9')
    curve(-49,76,4,79,48,75,'#bc9347',4)
    ellipse(0,111,4,4,'#f8e3ab')
   })
 })
}
function makeBottle(){
 D.label=assembleLabel()
 D.unsealed=make(501,786,()=>g.drawImage(imgs.medicine,850,127,501,786,0,0,501,786))
 D.sealed=make(501,786,()=>g.drawImage(imgs.medicine,178,127,501,786,0,0,501,786))
 D.cap=make(240,303,()=>clip(0,0,240,284,18,()=>g.drawImage(imgs.medicine,309,159,240,303,0,0,240,303)))
 for (let cel of [D.cap,D.sealed,D.unsealed]){
  let ct=cel.getContext('2d'),px=ct.getImageData(0,0,cel.width,cel.height)
  for(let i=3;i<px.data.length;i+=4)if(px.data[i]<40)px.data[i]=0
  ct.putImageData(px,0,0)
 }
 D.flask=make(501,786,()=>{g.drawImage(D.sealed,0,0);g.drawImage(D.label,110,383,280,338)})
 D.sheetPour=stencil(D.unsealed,20,white)
 D.sheetClosed=stencil(D.sealed,20,white)
}
function stencil(im,d,col){
 return make(im.width,im.height,()=>{
  for(let n=0;n<24;n++)g.drawImage(im,cos(T*n/24)*d,sin(T*n/24)*d)
  g.globalCompositeOperation='source-in';rect(0,0,im.width,im.height,col);g.globalCompositeOperation='source-over'
 })
}
function formula(x,y,h,q,theta=0){
 local(x,y,theta,h/700,()=>{
  let closed=q>4.53;
  shadow(5,7,6,'#86632029');part(closed?'sheetClosed':'sheetPour',0,0,501);off()
  part(closed?'sealed':'unsealed',0,0,501)
  if(!closed){
    let k=s(q,2.74,3.49),z=s(q,4.12,4.54)
    if(k>0)local(-329*(1-z)+48*k*(1-z),-400+(1-k)*-120+z*188,-.79*(1-z),1,()=>{
      alpha(k,()=>{
       g.save();g.scale(1,1-.53*z);poly('M-38 5 L-25 175 Q-22 210 0 210 Q23 210 25 175 L38 5Z','#83bdbe')
       poly('M-25 70 L-18 176 Q-17 201 0 201 Q12 201 16 181 L26 70Z','#d1f0e5')
       curve(-17,85,-17,134,-10,165,white,4)
       g.restore();part('cap',0,0,240)
      })
    })
    let r=s(q,3.31,3.88);if(r>0&&r<1){
     let dx=lerp(-127,0,r),dy=lerp(-251,-161,r)-34*sin(r*pi)
     light(dx,dy,109,'#69efe7',.68)
     ellipse(dx,dy,19,23,'#57d8c6',-.7)
     ellipse(dx-5,dy-7,5,7,white)
    }
  }
  let k=s(q,3.86,4.5)
  if(k>0)local(0,159,0,1,()=>{
   let a=(1-k)*Math.PI*.51;g.scale(1-.21*sin(a),1)
   clip(-152,-169,304,341*k,12,()=>raw(D.label,0,0,280))
   if(k<1){curve(-119,-169+333*k,0,-194+333*k,124,-169+333*k,'#fffcdf',14*(1-k))}
  })
 })
}
function miniMark(x,y,rad,who){
 local(x,y,0,rad/36,()=>{
 if(who==='plant'){
  curve(0,24,6,-1,-8,-24,ink,3.4);leaf(2,16,35,.94,'#7b9b49');leaf(0,23,26,-1.07,'#7b9b49');ellipse(-11,-24,7,15,'#93ad45',-.35)
 }else{
  poly('M-11 -11 L-11 -18 L11 -18 11 -11 C26 -8 21 27 13 27 L-13 27 C-20 27 -24 -5 -11 -11Z','#a45e25')
  rect(-10,-27,20,15,ink,4);ellipse(0,-29,6,8,ink);rect(-11,0,22,20,'#fffcde',3);rect(-7,3,14,12,green,2);ellipse(0,10,4,4,gold)
 }
 })
}
function dyePaper(){
 makeBottle()
 D.paper=make(bw,bh,()=>{
  rect(0,0,bw,bh,'#fcf7f0',10)
  clip(65,17,bw-84,bh-40,0,()=>{
    for(let i=72;i<bw;i+=34)line(i,0,i,bh,'#d5cec99c',1.65)
    for(let i=19;i<bh;i+=34)line(0,i,bw,i,'#d4cac59c',1.55)
  })
  tile(grain,bw,bh,.22)
 })
 D.cover=make(bw,bh,()=>{
  rect(0,0,bw,bh,'#276052',13);rect(37,0,6,bh,'#6d783b30')
  rect(69,0,3,bh,'#f7eea24f')
  gilt();local(753,370,-.009,1,()=>{
   shadow(3,7,4,'#5b451826');rect(-431,-206,862,422,'#fffaf4',3);off()
   let lineP='M-369 -183 L367 -183 Q370 -143 409 -144 L409 154 Q366 153 366 194 L-369 194 Q-369 152 -411 153 L-411 -145 Q-370 -144 -369 -183Z'
   poly(lineP,'#827e76',5.1)
   mid(0,-76,'리블리 연구 노트',93,ink,'Note')
   curve(-236,-8,9,-12,239,-8,ink,4)
   miniMark(-313,55,35,'plant');miniMark(306,53,35,'bottle')
   mid(0,55,'스텔라와 크리스마스 선물',52,ink,'Note')
   mid(0,134,'Livly Alchemy',43,ink,'Pen')
  })
  local(1306,56,.083,1,()=>{
    rect(-90,-90,180,175,'#fff8e1');rect(-80,-99,161,174,'#e7c26d')
    smallStar(-32,17,17,-.11);hand(-6,15,'12',53,ink)
  })
  tile(grain,bw,bh,.45)
 })
 D.coils=make(180,bh,()=>{
  for(let y=37;y<bh-16;y+=46){
    ellipse(91,y,12,12,'#967444');ellipse(92,y,9,10,'#271f24')
    curve(36,y+8,46,y+2,89,y+7,'#6c4a373e',14)
    for(const d of [-7,5]){
      curve(39,y+d+2,45,y+d-3,92,y+d+1,'#2d292b',9)
      curve(51,y+d-3,67,y+d-3,78,y+d-3,'#787271',2.8)
    }
    curve(38,y-5,34,y+1,38,y+7,'#554940',5)
  }
 })
 D.lawn=make(1330,517,()=>{
   ellipse(660,387,584,65,'#744d2e33')
   poly('M95 169 H1229 V297 C1212 495 110 504 95 297 Z','#a06b32')
   for(let i=0;i<5;i++){
    let y=158+i*29
    poly('M98 '+y+' C 114 '+(y+175)+' 1217 '+(y+173)+' 1227 '+(y+1),'#d9974b64',3)
   }
   ellipse(663,175,575,147,'#6e9819')
   ellipse(663,149,579,144,'#87b32a')
   ellipse(664,132,465,120,'#96c033')
   curve(111,171,121,197,202,204,'#69971c',5)
   curve(1022,230,1180,211,1211,159,'#669817',4)
   local(662,349,0,1,()=>{
    shadow(0,4,3,'#4325024f')
    rect(-271,-43,542,86,'#bd822b',36);off();rect(-269,-44,538,82,'#e3b43a',37);border(-258,-34,516,62,'#f8d463',3,32)
    for(let i of [-1,1]){ellipse(i*226,-3,10,10,'#97632a');ellipse(i*226,-1,7,8,'#dca324')}
    mid(0,2,'My Island',54,'#ffdf73','Serif');mid(0,-1,'My Island',54,'#976727','Serif')
   })
   tile(grain,1330,517,.2)
 })
}


let nod=0,wind=0
function grove(t,end=false){
 const z=end?s(t,57.46,61.86):1-s(t,.43,3.65)
 const k=end?1.014+.70*s(t,58.3,60.66):1.015+1.48*z
 // Slow pull back from the eye to the whole island. The desk recedes at a different rate.
 local(960,540,.003*z,1+(k-1)*.36,()=>{
 g.translate(-951-29*z,-551+30*z)
 rect(-200,-220,2400,1740,'#ae8659')
 local(820,409,-.052,1,()=>{
 rect(-1350,-930,2940,1024,'#a47f50')
 rect(-1320,-930,2174,868,'#6e4e2c')
 winterWindow(t)
 rect(-348,-770,42,679,'#75552c')
 rect(-1250,-87,2046,20,'#503919')
 rect(-1300,-60,2131,43,'#c3985a')
 rect(-1300,-16,2126,111,'#d8d4c2')
 poly('M-960 152 L777 92 158 432 -1001 619Z','#e7c78f')
 poly('M-873 173 L-187 151 -816 534 -1257 596Z','#f8dca8')
 poly('M453 128 L654 117 101 470 -57 458Z','#e4bc7d')
 rect(880,-847,900,977,'#e2d3ab')
 for(let i=0;i<2;i++){
  let x=931+i*131;rect(x,-489,119,618,i?'#748381':'#b26a4c',6)
  rect(x+9,13,99,10,'#efce8f');rect(x+9,42,99,4,'#efce8f')
 }
 })
 // Pencil cup cropped against edge.
 local(1780,408,-.062,1,()=>{
 ellipse(20,260,233,38,'#49362154')
 ellipse(0,-77,141,30,'#536362')
 for(let j=0;j<4;j++){
  local(-69+j*54,-60,[-.28,-.05,.22,.41][j],1,()=>{
   let y=[265,329,259,220][j]
   let hue=['#a8523e','#d49f2f','#476874','#6a7243'][j]
   rect(-17,-y,34,y,hue)
   poly('M-17 '+(-y)+' L0 '+(-y-57)+' L17 '+(-y)+'Z','#eac490')
   poly('M-6 '+(-y-37)+' L0 '+(-y-57)+' L6 '+(-y-37)+'Z',hue)
  })
 }
 poly('M-141 -78 Q0 -25 141 -78 L125 226 Q-7 284 -125 226Z','#738b8c')
 curve(-137,-32,3,25,138,-32,'#93a9a7',14)
 })
 ellipse(1002,880,870,118,'#6e4b285e',-.041)
 tile(grain,W+90,H+60,.27)
 })
 local(960,540,0,k,()=>{
 g.translate(-960-(end?155:94)*z,-540+(end?25:-24)*z)
 const ox=0
 g.drawImage(D.lawn,293,530)
 // back row: latest research-island artwork
 local(768,654,.008*sin(2*t),1,()=>raw('tree_plain',0,-282,471))
 raw('plant_fern',510,661,152)
 raw('plant_tuft',989,675,88)
 raw('plant_bed_purple',539,718,211)
 raw('plant_clover',879,736,113)
 islandCast(t)
 raw('plant_bed_white',669,766,179)
 raw('plant_bed_orange',1374,733,193)
 raw('plant_tuft',1284,791,79)
 for(let i=0;i<9;i++)petal(478+rand(45+i)*920,16+rand(22+i)*388,t,i+2)
 })
}

function magicPage(u){
 let solo=s(u,4.88,6.10)*s(u,8.89,8.13)
 g.save();g.globalAlpha*=1-s(u,4.82,5.54)*s(u,8.89,8.26)
 outline(u,'새 변신약 실험')
 let first=ease(u,.45,1.3),second=ease(u,1.22,2.11)
 for(let i=0;i<2;i++){
  let k=i?second:first,x=233+i*324
  if(!i)alpha(s(u,.49,.96),()=>ellipse(x,267,103,100,'#587e9eb8'));printSticker(i?'fruit_wreath_ribbon':'fruit_snow_crystal',x,264,i?165:180,u-i*.7-.51,.06*(i?1:-1))
  if(k>0)alpha(k,()=>{
   mid(x,413,i?'리본':'눈꽃',55,i?red:bd,'Note')
   mid(x,157,i?'덧열매':'주 열매',40,i?red:bd,'Note')
 })
 }
 alpha(second,()=>mid(394,290,'+',63,ink,'Note'))
 let z=s(u,2.14,3.22)
 curve(233,461,259,543,389,557,ink,3.5,z)
 curve(545,464,530,560,389,557,ink,3.5,z)
 arrow(389,557,670,695,824,472,ink,s(u,2.78,3.92))
 hand(180,669,'두 열매의 성질을 한 병에',56,bd,s(u,2.35,3.71),-.04)
 curve(179,703,389,706,597,684,'#e5b94597',13,s(u,3.72,4.24))
 if(u>1.56){
  for(let i=0;i<7;i++){
   let p=unit(u,1.78+i*.13,3.26+i*.1);if(p<=0||p>=1)continue
   let x=lerp(i%2?246:584,971,p),y=239-sin(p*pi)*88+1*p
   ellipse(x+sin(i)*11,y+cos(i)*11,7+i%3,7+i%3,i%2?'#91a547':'#7ac3c9')
  }
 }
 g.restore();let q=over(u,2.37,3.19)
 if(q>0){
  let x=1050,y=331+38*(1-q)
  local(x,y,.023-.054*q,q,()=>{
   let j=s(u,3.02,4.2);if(j)alpha(j,()=>protect(()=>{
    g.setLineDash([13,13])
    let p='M-46 -234 Q-130 -230 -94 -64 Q-153 -48 -148 44 L-140 196 Q-134 251 -28 245 L96 239 Q156 237 148 84 L153 -20 Q150 -48 91 -75 Q118 -246 -46 -234Z'
    poly(p,'#ddb844',4)
   }))
   formula(0,0,430,u)
   if(u>3.43)light(0,7,154,'#fbe684',.44*sin(unit(u,3.43,4.72)*pi))
  })
  for(let i=0;i<5;i++){let r=i*1.7,p=unit(u,4.12+i*.15,5.26+i*.18);if(p>0&&p<1)smallStar(x+cos(r)*211,y+sin(r)*202,24*sin(p*pi),-.09)}
 }
 let v=over(u,4.78,5.43)
 if(v>0)local(1054,651,-.021,v,()=>{
  curve(-176,32,-11,37,188,26,'#f2cb5eaa',28)
  mid(0,-3,'믹스테린',101,ink,'Note')
  for(let i of [-1,1])line(i*186,10,i*207,-29,'#daa433',5)
 })
 if(solo>0)alpha(solo,()=>{
   hand(588,333,'Mixterin',75,bd,s(u,5.5,6.40),-.072)
   arrow(670,363,722,439,870,374,bd,s(u,6.12,6.82))
   smallStar(837,290,17*solo)
   smallStar(576,277,9*solo)
 })
}
function coverScene(time){
 const k=s(time,4.6,9.6),z=1.48-.48*k,a=.012-.033*k
 deskExtras(time)
 atBook(()=>{bookBase();g.drawImage(D.cover,0,0);coil()},z,946+14*k,508-13*k,a)
 coverParade(time)
}


function petal(x,y,ts,i){let q=(rand(i+46)+ts*.12)%1;alpha(s(q,0,.18)*s(q,1,.7)*.84,()=>ellipse(x+cos(q*5+i)*54,y+q*270,5+rand(i)*6,3+rand(i)*3,i%3?'#fffdf1':'#f3cb6f',q*6+i))}
function springPage(u){
 outline(u,'집사에게서 온 편지')
 let f=s(u,.03,.72)
 // envelope tucked below the letter
 local(439,422,.10-.12*f,1,()=>{
 alpha(f,()=>{shadow(6,10,10);part('mail',0,0,519,.06);off()})})
 let up=ease(u,.45,1.22)
 if(up>0)local(447,435+200*(1-up),.024+(1-up)*.06,1,()=>alpha(up,()=>{
 shadow(3,10,12);rect(-323,-262,654,540,'#fff9e7',3);off()
 for(let i=0;i<7;i++)line(-288,-152+i*72,294,-151+i*72,'#94abbb60',1.4)
 tape(-21,-266,194,-.04,'#95b39d',s(u,1.2,1.6))
 hand(-267,-185,'박사님께',61,bd,s(u,.81,1.28),-.03)
 hand(-263,-111,'우리 아이의 뿔이',54,ink,s(u,1.23,1.98))
 hand(-264,-39,'나뭇가지처럼 자라면 어떨까요?',53,ink,s(u,1.97,3.16))
 hand(-263,40,'등에 작은 풀밭도 생기면',54,ink,s(u,4.95,5.83))
 hand(-262,111,'참 좋겠어요.',55,ink,s(u,5.8,6.43))
 hand(15,188,'스텔라의 집사가',46,bd,s(u,6.7,7.31),-.021)
 if(u>2.91)penStroke(-264,-9,-133,-3,-22,-9,u-3.2)
 if(u>6.44)penStroke(-174,68,-68,72,58,65,u-6.93)
 }))
 local(1096,400,-.061,1,()=>{
 const q=s(u,1.3,2.08)
 paperPhoto(0,0,539,492,0,q,()=>{
 rect(0,0,539,500,'#ecedd1')
 ellipse(252,398,227,37,'#dadfa6')
 tall('stella',270,424,373,u*.4)
 })
 })
 printSticker('twig',912,166,171,u-2.58,-.34)
 printSticker('grass',1300,573,201,u-5.76,.18)
 hand(882,688,'우리 집 스텔라',59,green,s(u,2.35,3.05),.025)
 hand(851,750,'이 눈매는 꼭 그대로!',49,bd,s(u,7.89,8.73),-.04)
 arrow(1284,200,1305,284,1160,327,bd,s(u,6.02,6.54))
 hand(1109,130,'여기에!',48,bd,s(u,6.45,6.87),-.046)
}

function botany(u){
 outline(u,'풀밭에 꽃이 핀다면?')
 const x=213,Y=272
 printSticker('fruit_cat_grass',x,Y,115,u-.38,.04)
 hand(x+120,Y-9,'고양이풀',57,ink,s(u,.67,1.38),-.02)
 hand(x+127,Y+45,'주 열매',40,green,s(u,.91,1.68),-.015,'Note')
 printSticker('fruit_white_bellflower',x,558,180,u-3.73,-.035)
 hand(x+120,532,'흰 도라지꽃',57,ink,s(u,4,4.97),-.03)
 hand(x+121,590,'덧열매',40,green,s(u,4.5,5.1),-.03,'Note')
 alpha(s(u,3.23,3.64),()=>mid(217,418,'+',59,bd,'Note'))
 const clock=u*.45
 local(978,435,.025,1,()=>{
 paperPhoto(0,0,699,570,0,s(u,.62,1.28),()=>{
 rect(0,0,700,570,'#f1f3da');ellipse(350,487,255,22,'#c9d8ac')
 tall('planted',356,503,457,clock)
 })
 })
 curve(330,342,412,349,502,335,bd,4,s(u,1.57,2.06))
 if(u>3.6) {
 let q=s(u,3.7,5.6)
 ring(1006,389,55,48,q,clay,-.09)
 arrow(1143,123,1150,244,1046,336,clay,s(u,5.01,5.95))
 hand(891,99,'왼쪽에만 살짝!',57,clay,s(u,5.5,6.4),-.04)
 }
}
function sketchCrumb(x,y,sc,k){
 local(x,y,0,sc,()=>{const path='M-17 24 Q-57 3 -45 -22 Q-40 -41 -27 -36 Q-16 -54 -4 -43 Q14 -57 25 -36 Q43 -40 46 -15 Q52 5 14 24 L21 33 Q0 39 -19 34 Z';poly(path,'#f69b87');alpha(k,()=>poly(path,'#419caa'));for(let ang of [-.71,-.36,.03,.38,.72])local(0,24,ang,1,()=>curve(0,0,2,-27,0,-60,'#fff9dd',4))})
}
function problemPage(u){
 outline(u,'잘 안 됐던 조합')
 let q=s(u,.23,.99)
 paperPhoto(735,412,1138,478,-.013,q,()=>{
 rect(5,5,1130,465,'#fbf6ea')
 g.drawImage(imgs.study,600,79,592,552,110,18,463,432)
 g.drawImage(imgs.study,867,211,195,166,661,43,429,366)
 line(633,54,634,401,'#bc9e68',2)
 })
 ring(1058,391,202,114,s(u,1.42,2.07),clay,-.08)
 hand(135,720,'조개가 포개지면',57,bd,s(u,1.43,2.78),-.036)
 hand(514,707,'하나만 고르기 어려웠다.',57,ink,s(u,3.61,5.42),.014)
 arrow(1246,631,1294,539,1200,487,clay,s(u,3.12,3.84))
}
function recordPage(u){
 outline(u,'다시 놓아 본 조개')
 const a=s(u,.22,1.06)
 paperPhoto(395,422,575,543,-.023,a,()=>{
 rect(0,0,575,550,'#faf3df');g.drawImage(imgs.study,0,79,598,553,21,13,530,490)
 })
 hand(784,197,'장식마다 따로 기록하기',58,bd,s(u,.44,1.48),-.017)
 for(let i=0;i<3;i++){let k=over(u,1.3+i*.33,1.8+i*.33);if(!k)continue;let x=829+i*201;
 local(x,361,-.09+i*.08,k,()=>{ellipse(0,0,75,76,i==1?'#fcddad':'#cfe3d7');sketchCrumb(0,2,1.08,i==1?s(u,2.78,3.17):0);mid(0,114,'0'+(i+1),38,green,'Note')})}
 ring(1030,358,91,86,s(u,2.22,2.78),clay,.07)
 hand(791,564,'위치',51,ink,s(u,1.52,2.04))
 hand(985,564,'윤곽',51,ink,s(u,1.93,2.45))
 hand(1170,564,'앞뒤 순서',51,ink,s(u,2.33,2.85))
 curve(793,613,977,624,1330,607,bd,4,s(u,2.88,3.36))
}
function nextPage(u){
 outline(u,'집사의 두 번째 편지')
 const clock=u*.37
 paperPhoto(460,439,659,585,-.029,s(u,.14,.85),()=>{
 rect(0,0,659,585,'#e8edcf');ellipse(337,510,257,19,'#a5c78b7d');tall('bloom',327,523,471,clock)
 })
 hand(879,238,'저 꽃 한 송이만',62,ink,s(u,.41,1.41),-.04)
 hand(863,331,'노랗게 물들여도 될까요?',56,ink,s(u,3.12,4.45),-.04)
 ring(492,348,20,20,s(u,1.2,1.82),bd,-.15)
 arrow(912,266,760,175,513,338,bd,s(u,1.45,2.3))
 let w=over(u,3.93,4.51)
 if(w>0)flower(1226,459,44*w,'#ffce38',.235)
 if(u>5.1){let p=unit(u,5.46,6.22)
 hand(901,526,'물론이지.',77,bd,p,-.05)
 hand(1056,652,'연구소장 드림',53,bd,s(u,6.15,6.74),-.08)
 penStroke(1049,696,1174,696,1311,656,(u-6.57)*2.65)
 }
}


function portal(u){
 outline(u,'어디에 꽃을 피울까?')
 hand(101,270,'고양이풀',64,green,s(u,.52,1.15))
 hand(140,361,'+ 흰 도라지꽃',57,ink,s(u,1.01,1.93),-.034)
 hand(145,604,'결과는…?',75,bd,ease(u,3.17,4.13),-.083)
 arrow(324,614,562,614,638,399,bd,s(u,4.18,4.96))
 paperPhoto(944,438,797,572,.018,s(u,1.77,2.45),()=>{
 rect(0,0,797,572,'#e3edd6')
 ellipse(415,471,285,49,'#b0ca79')
 raw('tree_plain',254,236,354)
 raw('plant_fern',181,455,164)
 tall('planted',546,484,329,u*.4)
 raw('plant_bed_white',247,476,106);raw('plant_bed_orange',679,478,125)
 })
 for(let n=0;n<7;n++)glowStar(1120+145*cos(n*3),334+167*sin(n*3),15*sin(unit(u,2.3+n*.19,3.11+n*.19)*pi),gold)
}
function pageStatic(body,dt){return make(bw,bh,()=>printPage(dt,body,[null,firstPage,magicPage,botany,portal,problemPage,recordPage,nextPage].indexOf(body)))}
function folderPrint(time,fun,u,old,id,pen,z=1,x=956,y=493,a=.009,turn=.77){
 deskExtras(time,pen)
 atBook(()=>{
  bookBase()
  let cur=()=>printPage(u,fun,id)
  if(old&&u<.33)flipPlate(cur,u+.46,turn,old)
  else cur()
  coil()
 },z,x,y,a)
}
function sub(time){time=displayTime;
 let i=story.findIndex(q=>q[0]<=time&&q[1]>=time)
 if(i<0)return
 let [a,b,v,txt]=story[i],q=s(time,a,a+.14)*s(time,b,b-.16)
 alpha(q,()=>{let z=41;g.font=z+'px "Serif"';let w=g.measureText(txt).width
 local(960,1012+(1-q)*4,0,1,()=>{rect(-w/2-33,-37,w+66,75,'#231e25dc',4);mid(0,-4,txt,z,'#fffdf1','Serif')})})
}
function summerSegment(time){
 t=time
 if(t<16)opening(t)
 else if(t<65)letters(t)
 else if(t<125)demo(t)
 else finale(t)
 if(process.env.CLEAN!=='1'){sub(t);tag10(t)}
 if(t<.46||t>164.52)alpha(t<.5?1-s(t,0,.46):s(t,164.52,165),()=>rect(0,0,W,H,'#142e2e'))
}
let displayTime=0
function at(q){
 displayTime=q; if(q<121)q+=q<502/24?0:q<1114/24?117/24:7;
 g=screen.getContext('2d');g.save();g.lineJoin='round';g.lineCap='round';g.scale(V,V);segmentAt(q);g.restore()
}
async function run(){
 for(let [id,f] of Object.entries({keeper:'head.png',jacket:'body.png',sleeve:'arm.png',parlor:'bg_stage.jpg'}))shots[id]=await loadImage('./assets/duet/'+f)
 if(process.argv[2]==='expression'){eyeTest15();return}
 if(process.argv[2]!=='rush'){
 buildAssets()
 preparePost()
 if(typeof prepLetters==='function')prepLetters()
 await prepDemo();for(const id of ['neo','plus','classic'])shots[id]=await loadImage('./assets/potions/'+id+'.jpg');await prepWinter();prep11()}
 let action=process.argv[2];V=+(process.env.RATIO||1)
 if(action==='plates'){plates();return}
 if(action==='medicine'){
 const bottle=make(810,1080,()=>formula(405,540,955,9))
 fs.writeFileSync('./assets/Mixterin.png',bottle.toBuffer('image/png'))
 const label=make(1120,1352,()=>raw(D.label,560,676,1120))
 fs.writeFileSync('./assets/Label.png',label.toBuffer('image/png'));return}

 if(action==='rush'){
 const times=process.argv.slice(4).map(Number),cols=+(process.env.COLS||3),w=+(process.env.PREVIEW||373),h=w*590/849
 let out=C(w*cols,Math.ceil(times.length/cols)*h),ox=out.getContext('2d')
 for(const [i,time] of times.entries()){
  let zz=make(849,590,()=>drawLapField(time-156.77))
  ox.drawImage(zz,(i%cols)*w,Math.floor(i/cols)*h,w,h)
 }
 fs.writeFileSync('proof/'+process.argv[3]+'.jpg',out.toBuffer('image/jpeg',96));return
 }
 if(action==='sheet'){
 const times=process.argv.slice(4).map(Number),cols=+(process.env.COLS||3),w=+(process.env.PREVIEW||512),h=w*9/16
 let out=C(w*cols,Math.ceil(times.length/cols)*h),ox=out.getContext('2d')
 screen=C(W*V,H*V)
 for(const [i,q] of times.entries()){await nextVideo(q);at(q);ox.drawImage(screen,(i%cols)*w,Math.floor(i/cols)*h,w,h)}
 fs.writeFileSync('proof/'+process.argv[3]+'.jpg',out.toBuffer('image/jpeg',95));return
 }
 if(action==='frame'){screen=C(W,H);await nextVideo(+process.argv[3]);at(+process.argv[3]);fs.writeFileSync('proof/full.png',screen.toBuffer('image/png'));return}
 let [lo,hi,file]=process.argv.slice(2);const rate=24;lo=Number(lo)/24;hi=Number(hi)/24
 let ff=spawn('ffmpeg',['-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgba','-s',W*V+'x'+H*V,'-r','24','-i','pipe:0','-an','-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-c:v','libx264','-threads','3','-preset','veryfast','-crf','16','-g','48','-movflags','+faststart',file],{stdio:['pipe','inherit','inherit']})
 let exit=once(ff,'exit'),start=Date.now();screen=C(W*V,H*V)
 for(let i=Math.round(+lo*rate);i<Math.round(+hi*rate);i++){
  await nextVideo(i/rate);at(i/rate)
  if(!ff.stdin.write(screen.data()))await once(ff.stdin,'drain')
  if(i%48===47){console.log(((i+1)/rate)+'s, '+((Date.now()-start)/1000).toFixed(2)+' s elapsed, RSS '+Math.round(process.memoryUsage().rss/1e6)+' MB');if(global.gc)global.gc()}
 }
 ff.stdin.end();let [code]=await exit;process.exitCode=code
}

function plates(){
 fs.mkdirSync('plates',{recursive:true})
 for(const [index,name] of ['letter','alchemy','layout','editing'].entries()){
  const frame=make(1920,1080,()=>{
   deskExtras(6)
   atBook(()=>{bookBase();printPage(1,()=>{},0);coil()},1.145,960,540,-.006)
   local(451,544,-.036,1,()=>{
    mid(-4,-333,'연금 공방',80,ink,'Pen')
    curve(-130,-290,2,-286,119,-298,bd,4)
    if(index===0||index===3){
     paperPhoto(-8,-42,391,371,-.027,1,()=>{
       rect(1,1,390,378,'#eff0d4')
       ellipse(189,302,142,21,'#cbdc9c')
       tall(index===0?'planted':'bloom',190,311,256,.64)
     })
     mid(5,227,'우리 집 스텔라',56,green,'Pen')
    }else{
     part('grass',-88,-93,195,.09)
     mid(100,-127,'주 열매',37,blue,'Note')
     mid(97,-61,'고양이풀',59,ink,'Pen')
     mid(-60,48,'+',55,bd,'Note')
     part('bell',-106,187,165,.04)
     mid(99,162,'덧열매',37,blue,'Note')
     mid(96,218,'흰 도라지꽃',55,ink,'Pen')
    }
    mid(-4,353,'Livly Alchemy',49,'#8c5c49','Pen')
   })
   local(1469,527,.02,1,()=>{
     if(index===0){
      local(4,-70,.024,1,()=>{
        shadow(3,8,9);rect(-203,-256,406,516,'#fff9e7');off()
        for(let k=0;k<6;k++)line(-175,-144+k*67,171,-144+k*67,'#bccaaa',1)
        tape(-9,-254,167,-.097,'#8eb2a3')
        hand(-166,-180,'박사님께',52,bd)
        hand(-166,-45,'등에 난 풀은 그대로',46,ink)
        hand(-166,22,'한쪽에만 흰 꽃이',46,ink)
        hand(-166,89,'피면 어떨까요?',46,ink)
        curve(-169,53,-109,49,-26,53,bd,4)
      })
      part('bell',87,209,194,.16)
     }else if(index===1){
      mid(0,-302,'새 변신약',46,green,'Note')
      formula(0,-68,322,8,-.054)
      curve(-165,181,1,190,148,172,'#f4ce6a91',29)
      mid(0,156,'믹스테린',72,green,'Serif')
      mid(0,248,'Mixterin',61,clay,'Pen')
     }else if(index===2){
      hand(-177,-324,'AI의 제안',64,bd)
      curve(-176,-285,-84,-277,59,-288,bd,4)
      hand(-177,-202,'두 열매와 부위를 보고',48,ink)
      hand(-177,-139,'장식의 위치와 크기,',48,ink)
      hand(-177,-75,'기울기를 정해요.',48,ink)
      hand(-177,72,'코드로 다듬기',63,green)
      curve(-177,112,-41,119,113,107,green,4)
      hand(-177,191,'몸에 닿도록 옮기고',48,ink)
      hand(-177,254,'서로 얼마나 가릴지',48,ink)
      hand(-177,317,'조절해요.',48,ink)
     }else{
      hand(-174,-303,'한 송이씩 따로',66,bd)
      curve(-174,-256,-48,-252,141,-266,bd,4)
      for(let j=0;j<3;j++)flower(-125+j*123,-75+(j%2)*22,47,j===1?'#f9cd41':'#d5cff3',j*.43)
      ring(-1,-55,61,61,1,clay,-.21)
      hand(-172,90,'꽃마다 윤곽과 자리를',48,ink)
      hand(-172,156,'기록해 두면 원하는',48,ink)
      hand(-172,222,'한 송이만 고칠 수 있어요.',46,ink)
     }
   })
   shadow(1,4,17,'#20190855');rect(697,-26,526,1135,'#fffdf5');off()
   g.clearRect(711,0,498,1080)
  })
  fs.writeFileSync('plates/0'+(index+1)+'-'+name+'.png',frame.toBuffer('image/png'))
 }
}



// Paper theatre, December. All distances here are in the book's own coordinates.
function fall(w,h,time,n=55){
 for(let j=0;j<n;j++){
  const a=rand(38.7+j), x=(w*rand(j+27.51)+20*sin(time*.74+j)+w)%w,y=(h*rand(j+.14)+time*(16+29*a)+h)%h,r=1.3+3.6*a
  ellipse(x,y,r,r,'#fffef4da')
 }
}
function pine(x,y,h,hue,snow=true){
 local(x,y,0,h/220,()=>{
   rect(-6,-64,12,64,'#986441')
   for(let j=0;j<3;j++)local(0,-29-51*j,0,1-.173*j,()=>{
     poly('M-84 0 Q-42 -43 -2 -133 Q34 -44 82 -6 Q51 10 20 2 Q-14 22 -37 5 Q-65 11 -84 0',hue)
     if(snow)poly('M-84 0 L-66 -19 Q-56 -3 -34 -14 Q-11 3 21 -12 Q54 0 65 -26 L82 -6 Q51 10 20 2 Q-14 22 -37 5 Q-65 11 -84 0','#fffbefdc')
   })
 })
}
function winterWindow(u){
 local(-1310,-920,0,1,()=>clip(0,0,2102,817,0,()=>{
  rect(0,0,2102,817,'#bbdce0')
  ellipse(1427,593,1214,240,'#d9e8de')
  for(let i=0;i<20;i++)pine(12+105*i,762+31*cos(i),204+166*rand(i+.7),i%2?'#8cb2ae':'#9bbeb5')
  ellipse(866,886,1582,203,'#fff9ef');fall(2102,817,u,190)
 }))
}
function branches(x,y,k,ang){
 local(x,y,ang,k,()=>{
   for(let j=0;j<3;j++){
    local(-5,0,-1.6+.91*j,1,()=>{
      line(0,0,0,-140,'#795434',4)
      for(let i=0;i<8;i++)for(let d of [-1,1]){
        const a=2-i*15+rand(j+7*i)*4
        line(0,a,d*(27-1.9*i),a-37,'#254d41',5)
        line(0,a-6,d*(24-2.1*i),a-46,'#6a9269',4)
      }
    })
   }
   for(let j=0;j<4;j++){let xx=-6+24*cos(j*1.73),yy=4+18*sin(j*1.73);ellipse(xx,yy,12,12,'#b52f27');ellipse(xx-3,yy-5,3,3,'#fa9e82')}
 })
}
function gilt(){
 border(87,23,1335,790,'#d3ad6d',2,15)
 for(let j=0;j<4;j++)local(j%2?1422:87,j<2?24:812,j<2?(j%2?pi*.5:0):(j%2?pi:pi*1.5),1,()=>{
   curve(0,125,54,58,123,0,'#e1bb75',2.3)
   glowStar(29,29,14,'#edc079')
 })
 for(let i=0;i<45;i++){
  let x=140+1193*rand(i+.42),y=67+679*rand(i+91.7)
  if((x>264&&x<1234)&&(y>123&&y<643))continue
  glowStar(x,y,5+13*rand(i+2.47),'#e8ca85')
 }
 for(let i=0;i<3;i++)glowStar(754+(i-1)*79,690+abs(i-1)*12,i===1?48:20,'#f0d39a')
}
function ribbons(v){
 ellipse(-5,134,117,16,'#a258432a')
 tall('pygmy',5,126,228,.36*v)
 printSticker('fruit_wreath_ribbon',34,-95,102,v-.22,.22)
 printSticker('fruit_wreath_ribbon',-103,72,69,v-1.15,-.35)
 printSticker('fruit_wreath_ribbon',103,17,56,v-1.55,.06)
}
function snowYard(w,h,u){
 const grad=g.createLinearGradient(0,0,0,h)
 grad.addColorStop(0,'#204d58');grad.addColorStop(1,'#88b8b0')
 rect(0,0,w,h,grad)
 for(let i=0;i<14;i++){
   let x=rand(i*1.3+.7)*w,y=h*(.12+.46*rand(i-.51))
   glowStar(x,y,3+4*(1+sin(u*2+i)),i%4?'#faf2dd':'#f3cf71')
 }
 for(let i=0;i<10;i++)pine(i*w/9,h*.86,h*(.16+rand(i+.3)*.15),'#427571',false)
 ellipse(w*.3,h*.97,w*1.2,h*.22,'#d8e7e8')
 ellipse(w*.8,h*1.08,w*.99,h*.28,'#fff8e8')
 fall(w,h,u,w>620?63:42)
}
function wishTree(x,y,h,u,z=1){
 local(x,y,0,h/400,()=>{
  pine(0,0,400,'#245846')
  for(let i=0;i<3;i++){
   let wd=58+31*i,top=-316+i*91
   curve(-wd,top,0,top+86,wd,top+3,'#d0994b',4.6)
   for(let j=0;j<7+i;j++){
    let a=j/(6+i),x=wd*(a*2-1),y=top+170*(1-a)*a
    let q=sin(i+j*77+u*3)
    light(x,y,23,'#ffc470',.34+.22*q)
    ellipse(x,y,7.8,8.1,(j+i)%3?'#ffda7d':'#e9664d')
   }
  }
  raw('fruit_wreath_ribbon',32,-224,64,.15)
  raw('fruit_wreath_ribbon',-44,-97,60,-.21)
  if(z>0){
    light(0,-391,107,'#ffd384',(.41+.09*sin(3*u))*z)
    raw('fruit_star_ornament',0,-393,90*z,.04*sin(2*u))
    glowStar(17,-405,14+6*cos(u*3),white)
  }
 })
}
function snapshot(w,h,u,star=1,after=false){
 snowYard(w,h,u)
 wishTree(w*.283,h*.848,h*.695,u,star)
 ellipse(.686*w,h*.876,w*.207,14,'#636e8638')
 tall(after?'meadow':'stella',w*.667,h*.88,h*.563,.325*u)
 fall(w,h,u+1,13)
}
function oldChristmasPage(u){
 outline(u,'크리스마스를 기다리는 집사의 편지')
 const k=ease(u,.28,1.12)
 if(k>0)local(447,441+245*(1-k),-.027+.047*(1-k),1,()=>alpha(k,()=>{
   shadow(4,8,12);rect(-322,-285,639,573,'#fff9eb');off()
   for(let j=0;j<7;j++)line(-295,-171+j*69,292,-171+j*69,'#989fba62',1.6)
   tape(53,-284,177,.074,'#9fbfaf',s(u,.82,1.5))
   hand(-264,-208,'박사님, 선물 잘 받았어요!',53,bd,s(u,.52,2.75),-.018)
   hand(-264,-139,'저도 스텔라한테',51,ink,s(u,4.16,5.68))
   hand(-266,-71,'선물을 해 주고 싶어요.',51,ink,s(u,5.61,6.93))
   hand(-267,-4,'나뭇가지 같은 뿔에 눈꽃이,',53,green,s(u,8,10.5))
   hand(-264,64,'빨간 리본도 하나 달면 어떨까요?',47,green,s(u,12.01,14.34))
   hand(-268,134,'다른 곳은 지금 모습 그대로요!',51,bd,s(u,15.83,17.62))
   hand(7,206,'스텔라의 집사가',44,walnut,s(u,17.94,18.85),-.043)
   if(u>10.22)penStroke(-256,25,-100,32,148,22,u-10.51)
   if(u>17.37)penStroke(-204,161,-115,169,-41,159,u-17.73)
 }))
 let a=s(u,2.3,4.22)
 expFrame(1077,406,548,493,.043,u-2.45,()=>snapshot(548,493,u))
 if(a>0){
   hand(933,694,'우리 집 스텔라',57,green,s(u,4.6,6.2),.029)
   ring(965,265,60,56,s(u,5.23,5.84)*s(u,8.05,7.34),white,.1)
   printSticker('fruit_snow_crystal',1301,173,119,u-8.33,.19)
   printSticker('fruit_wreath_ribbon',854,614,133,u-12.36,-.22)
   if(u>=15.77){

    hand(924,766,'이번엔 뿔만!',52,bd,s(u,16.46,17.77),-.027)
   }
 }
}



const snowPick=checking?null:JSON.parse(fs.readFileSync('./proof/freshpick.json','utf8'))
let frostArt=false
async function nextVideo(q){q+=7;if(q<102.50||q>=121)return;q=91.5+(q-102.50);if(q>=91.5&&q<110)D.shot=await loadImage('./duo/'+String(Math.min(443,Math.round((q-91.5)*24))).padStart(3,'0')+'.jpg')}
async function prepWinter(){
 D.lastGame=make(bw,bh,()=>printPage(8,()=>benchDemo(124.992)))
 D.failedScene=make(bw,bh,()=>printPage(6.65,failedScene,7))
 D.newScene=make(bw,bh,()=>printPage(6.55,newScene,8))
 D.secondTicket=make(bw,bh,()=>printPage(5.92,letterTwo,3))
 D.wishes=make(bw,bh,()=>printPage(9.2,oppositeWishes,8))
 D.proposal=make(bw,bh,()=>printPage(7.58,proposal,null))
 D.wish=make(bw,bh,()=>printPage(5.92,wish,9))
 D.selection=make(bw,bh,()=>printPage(5.94,selection,null))
 D.finaleNote=make(bw,bh,()=>printPage(13.49,giftPage,9))
 D.work=make(1920,1080,()=>{
   deskExtras(5)
   atBook(()=>{bookBase();printPage(1,()=>{},0);coil()},1.193,960,540,.003)
   local(409,506,-.047,1,()=>{
    mid(0,-306,'믹스테린',75,green,'Serif')
    curve(-146,-261,-9,-251,146,-263,'#d89c54',4)
    raw('fruit_white_bellflower',-52,-95,198,-.21)
    raw('fruit_white_bellflower',75,0,202,.12)
    mid(3,177,'오늘 수확한',56,ink,'Pen')
    mid(-5,251,'흰 도라지꽃 두 개',56,ink,'Pen')
   })
   local(1513,490,.034,1,()=>{
    mid(0,-293,'연금 공방',62,ink,'Note')
    formula(-6,-26,356,7,.012)
    mid(1,226,'스텔라와 함께',56,bd,'Pen')
    mid(7,301,'꽃 피울 준비!',56,bd,'Pen')
    curve(-136,337,6,320,128,335,bd,4)
   })
 })
}
function mixing(u){
 g.drawImage(D.work,0,0)
 let z=1+.18*s(u,4,7.9)*s(u,11.17,9.5)+.095*s(u,12.3,13.11)*s(u,15.4,14.2),w=540*z
 shadow(3,5,25,'#371f266b');rect(960-w/2-12,-35,w+24,1160,white);off()
 g.drawImage(D.shot,960-w/2,540-w,w,2*w)
 for(let i=0;i<16;i++){
   let f=(rand(9+i)+.21*u)%1
   let x=960+Math.sign(i-7.5)*(w*.5+47+rand(i+13)*111+17*cos(u*2+i))
   glowStar(x,986-863*f,13*sin(f*pi)*(1+.65*sin(u*5+i*3)),'#e1aa49')
 }
 if(u<2.24||u>15.45)alpha(s(u,0,.47)*s(u,2.22,1.94)+s(u,15.45,15.72)*s(u,18.43,18.13),()=>{
   rect(1241,944,533,67,'#fffae8e8',10)
   mid(1507,975,'저장한 조합으로 재생',33,walnut,'Note')
 })
}
function oldProposal(u){
 outline(u,'두 열매를 섞는 방법')
 expFrame(419,384,507,473,-.032,u-.03,()=>g.drawImage(shots.marks,4,43,1019,961,0,0,507,473))
 arrow(678,425,750,386,796,419,bd,s(u,2.05,2.84))
 expFrame(1042,388,511,475,.025,u-2.4,()=>detailPic(14,[134,211,133],0,0,511,475))
 hand(223,674,'AI가 제안한 다섯 자리',55,bd,s(u,.38,1.35),-.02)
 hand(832,679,'코드로 위치와 크기 보정',51,green,s(u,3.21,4.44),.018)
 hand(335,766,'꽃이 등에 닿고, 풀 사이에서도 보이도록.',54,ink,s(u,4.58,5.74))
}
function wish(u){
 outline(u,'스텔라 집사의 두 번째 부탁')
 expFrame(485,435,674,550,-.037,u-.06,()=>snapshot(674,550,u,1,true))
 hand(922,252,'잠깐만요,',58,ink,s(u,1.82,2.31),-.024)
 hand(914,336,'하나 빠졌어요!',70,red,s(u,2.28,3.35),-.043)
 ring(326,301,84,72,s(u,3.31,3.97),'#ffefae',-.13)
 hand(917,493,'트리에는 마지막에',52,green,s(u,4.05,4.96))
 hand(902,576,'꼭 별을 달잖아요.',58,green,s(u,4.74,5.67),-.038)
 printSticker('fruit_star_ornament',1178,696,135,u-4.84,-.08)
}
function oldSelection(u){
 let f=snowPick, key=u<2.85?'winter0':'winter1'
 pane(key,108,28,358,[[f.x,f.y,25,u-2.55]])
 columnHeader(u,0,'제일 높이 핀 한 송이만')
 const crop=[135,219,128],w=782,h=469
 expFrame(954,394,w,h,.014,u-.08,()=>{
   detailPic(key,crop,0,0,w,h)
   let xx=(f.x-crop[0])*w/crop[2],yy=(f.y-crop[1])*w/crop[2]
   ring(xx,yy,57,67,s(u,1.04,2),u<2.85?'#fffaeb':'#cf4a2b',.06)
   if(u>2.7&&u<3.43)alpha(1-s(u,2.7,3.43),()=>ellipse(xx,yy,43,43,white))
 })
 hand(640,714,'이 꽃을 골라서…',55,bd,s(u,.82,2.07),-.012)
 printSticker('fruit_star_ornament',1160,722,126,u-3.72,.12)
 arrow(978,732,1029,707,1067,726,bd,s(u,3.41,4.02))
}
function giftPage(u){
 const k=s(u,.02,.64)
 outline(u,'스텔라와 크리스마스 선물')
 expFrame(532,434,814,597,-.029,u-.2,()=>{
   snowYard(814,597,u)
   ellipse(423,520,242,22,'#6c879431')
   const a=s(u,5.95,6.98)
   const beat=u*.27,tipX=isExtra?421:429,tipY=isExtra?232:242
   const z=1+1.09*s(u,1.05,3.8)*s(u,10.4,7.54)
   local(441+46*(z-1),217+87*(z-1),0,z,()=>{
    g.translate(-441,-217)
    frostArt=false
    tall(a<.474?'meadow':(isExtra?'twinkleSolid':'twinkle'),407,518,429,beat)
    frostArt=false
    if(u>1.38&&u<5.9){
     for(let i=0;i<4;i++)glowStar(466+i*24,257+(i%2)*9,11*sin(pi*unit(u,1.4+i*.61,2.9+i*.61)),'#ffe77f')
    }
    if(u>4.3&&u<6.52){
     let f=s(u,4.32,6.45), x=tipX+(1-f)*129,y=tipY-(1-f)*105-17*sin(pi*f)
     light(x,y,49,'#fdd079',.48)
     raw('fruit_star_ornament',x,y,(64-32*f)*s(u,4.32,4.85),-.21+.21*f)
    }
    if(a>0&&a<1){let e=sin(pi*a);light(tipX,tipY,90,'#fff4aa',e);glowStar(tipX,tipY,e*54,white,a*.27)}
    for(let i=0;i<8;i++){
     const p=unit(u,6.49+i*.081,7.85+i*.081),d=24+p*79
     glowStar(tipX+d*cos(i*T/8),tipY+d*sin(i*T/8),sin(pi*p)*(9+7*rand(i)),i%2?white:'#ffdc89')
    }
   })
   fall(814,597,3.42+u,21)
 })
 hand(220,785,isExtra?'도라지꽃 열네 송이는 그대로':'흰 도라지꽃 사이에 별 하나',38,walnut,s(u,.12,.78),-.01,'Note')
 hand(1004,212,'등에 있는 건',54,ink,s(u,3.9,4.68),-.011)
 hand(990,284,'스텔라의 별이고요.',53,ink,s(u,4.63,5.88),-.037)
 if(u>5.6){
   hand(1009,409,'이건 제가',63,bd,s(u,6.47,7.22),-.047)
   hand(978,496,'선물하는 거예요.',61,bd,s(u,7.1,8.51),-.028)
   curve(979,540,1109,543,1308,519,'#c89c41',4.5,s(u,8.11,8.9))
 }
 if(u>8.82){
   printSticker('fruit_wreath_ribbon',1165,624,109,u-9.3,.06)
   hand(983,740,'Stella polaris mono',47,green,s(u,9.46,11.44),-.053,'Note')
 }
}
function legacy(time){
 t=time
 if(t<16)opening(t)
 else if(t<30.72)letters(t)
 else if(t<35.81)letters(30.72+9.17*unit(t,30.72,35.81))
 else if(t<55.55)folderPrint(t,firstPage,t-36.25,D.envelope,2,t<38.5||t>53,1.024+.023*sin((t-36)*.22),954,494,-.012+.016*s(t,36,55))
 else if(t<68.7)letters(53.035+11.959*unit(t,55.55,68.7))
 else if(t<71.8)demo(65+5.135*unit(t,68.7,71.8))
 else if(t<91.5)demo(70.16+24.91*unit(t,71.8,91.5))
 else if(t<110)mixing(t-91.5)
 else if(t<117)demo(113.54+11.45*unit(t,110,117))
 else if(t<124)folderPrint(t,failedScene,t-117.42,D.lastGame,5,true,1.031,955,492,-.012)
 else if(t<130.21)folderPrint(t,proposal,t-124.41,D.failedScene,null,true,1.024,955,492,.004)
 else if(t<133.66)folderPrint(t,newScene,(t-130.44)*2.04,D.proposal,6,true,1.038,955,492,-.008,.64)
 else if(t<149.65)finale(t)
 else if(t<155.93)folderPrint(t,wish,t-150.07,D.wishes,null,true,1.041,955,492,-.008)
 else if(t<161.37)folderPrint(t,selection,t-156.32,D.wish,null,false,1.032,955,492,-.006)
 else if(t<174.96)folderPrint(t,giftPage,t-161.76,D.selection,9,true,1.02+.036*s(t,162,170)*s(t,174.96,172.53),956,492,-.004)
 else finale(157.98+7.01*unit(t,174.96,179))
 if(process.env.CLEAN!=='1'){sub(t);tag10(t)}
 if(t<.46||t>178.61)alpha(t<.5?1-s(t,0,.46):s(t,178.61,179),()=>rect(0,0,W,H,'#142e2e'))
}


const isExtra=!checking&&process.env.EXTRA==='1';if(isExtra)story[38][3]='꽃은 그대로 두고, 그 사이에 별 하나만 더요!'
function benchDemo(t){
 if(t<76.61){oldBench(t);return}
 let v=t-76.61
 if(t<95.08){
  const k=t<79.51?'trayNew':t<85.76?'plantedNew':'plantedNew'
  pane(k,113,30,356,[[53,730,37,t-79],[220,697,35,t-94.62]])
  if(t<79.51){
   columnHeader(v,0,'방금 수확한 열매를 찾아서')
   expFrame(955,390,765,446,-.018,v-.07,()=>{
    detailPic(k,[2,535,424],0,0,765,446)
    ring(90,346,64,73,s(v,.4,1.22),clay,-.14)
   })
   hand(647,716,'여기 있네, 흰 도라지꽃!',59,bd,s(v,.53,1.94),-.025)
  }else if(t<85.76){
   v=t-79.51
   columnHeader(v,0,'스텔라의 등에 꽃을 피우려면')
   expFrame(962,386,770,419,.018,v-.03,()=>{
    detailPic('plantedNew',[41,470,346],0,0,770,419)
   })
   printSticker('fruit_white_bellflower',684,704,149,v-.81,-.04)
   hand(788,685,'흰 도라지꽃 열매 두 개',59,bd,s(v,1.47,3.23),-.027)
   curve(791,727,1022,742,1233,709,bd,4,s(v,3.25,4.08))
  }else{
   v=t-85.76
   columnHeader(v,0,'내가 고른 곳은, 바로 여기!')
   expFrame(963,381,759,436,-.015,v-.03,()=>{
    detailPic('plantedNew',[90,197,252],0,0,759,436)
    ring(363,235,137,67,s(v,1,2.11),'#fef8e9',.044)
   })
   arrow(735,659,832,629,917,514,bd,s(v,2.27,3.17))
   hand(632,719,'등에는 하얀 꽃을 가득',56,bd,s(v,2.61,4.43),-.035)
   hand(1091,712,'별무늬는 그대로',43,green,s(v,4.76,6.23),.018,'Note')
   if(v>7.47) for(let j=0;j<3;j++)smallStar(944+j*65,423+j%2*17,sin(pi*unit(v,7.47+j*.36,8.55+j*.36))*23)
  }
  return
 }
 const elapsed=t-113.53,run=elapsed>2.8?'flowerRun'+String(Math.floor((elapsed-2.8)*18)%24).padStart(2,'0'):null
 pane(run?'meadowFull':'meadowNew',113,30,356,[],run)
 columnHeader(elapsed,0,'등 위에 핀 도라지꽃')
 expFrame(953,403,779,486,.014,elapsed-.07,()=>{
    if(!run)detailPic('meadowNew',[122,215,177],0,0,779,486)
    else detailPic(run,[79,194,270],0,0,779,486)
    for(let i=0;i<5;i++){
      let p=sin(pi*unit(elapsed,.38+.21*i,1.26+.21*i));if(p>.01)smallStar(189+90*i,138-i%2*37,26*p,.14*i)
    }
 })
 hand(593,733,'걸을 때마다 살랑살랑.',54,bd,s(elapsed,1.14,3.27),-.037)
 hand(1081,731,'뿔은 그대로!',47,green,s(elapsed,5.13,6.6),.036,'Note')
}

function oldSelection12(u){
 let f=snowPick,key=u<2.14?'freshPick':u<3.68?'freshLarge':'freshNew'
 if(isExtra){key=u<1.89?'altBefore':u<3.67?'altRange':'altSolid';f={x:192,y:254}}
 const pose=key==='freshLarge'?8:0
 pane(key,108,28,358,[[f.x,f.y,25,u-1.91]])
 columnHeader(u,0,isExtra?'꽃과 꽃 사이에 별을 하나 더':'가장 높이 핀 꽃 한 송이만')
 const crop=[132,208-pose,144],w=772,h=467
 expFrame(944,387,w,h,.014,u-.09,()=>{
  detailPic(key,crop,0,0,w,h)
  let xx=(f.x-crop[0])*w/crop[2],yy=(f.y-208)*w/crop[2]
  if(u<3.68)ring(xx,yy+12,67,73,s(u,.32,1.04),u<2.14?'#ad4232':'#fff9dc',.1)
  if(u>3.54&&u<4.29)alpha(sin(pi*clamp((u-3.54)/.75)),()=>light(xx,yy,118,'#ffec92',.63))
 })
 hand(614,696,isExtra?'꽃은 그대로 두고…':'이 꽃을 골라서…',52,bd,s(u,.34,1.27),-.023)
 printSticker('fruit_star_ornament',1134,685,114,u-2.27,.1)
 arrow(969,700,1010,662,1050,688,bd,s(u,2.07,2.61))
 if(isExtra)hand(614,768,'처음 핀 열네 송이는 그대로',35,green,s(u,2.96,3.61),-.008,'Note');else hand(614,768,'교체 범위 밖 변화 0픽셀   ·   같은 자세에서 비교',32,green,s(u,2.96,3.61),-.008,'Note')
}




function tag10(t){
 const entering = t>=16&&t<30.72 || t>=57.60&&t<63.98
 const reveal = entering ? s(t-(t<20.86?16:t<25.76?20.86:t<30.72?25.76:58.06),.72,1.06):1
 const [label,mode]=t<16?['오프닝',0]:t<30.72?['후기 각색',0]:t<35.81?['연구 노트',0]:t<57.60?['집사의 요청',0]:t<63.98?['후기 각색',0]:t<74.84?['연구 노트',0]:t<84.90?['기존 게임 화면',0]:t<96.1?['신규 기능 제안',3]:t<111.19?['인게임 시연',1]:t<121?['인게임 컷씬',2]:t<128?['인게임 시연',1]:t<144.66?['실험 기록',0]:t<150.94?['연구 노트',0]:t<156.38?['인게임 시연',1]:t<176.9?['연구 노트',0]:['엔딩',0]
 const col=['#473537f5','#17594df5','#23486af5','#853944f5'][mode]
 g.save();g.globalAlpha*=reveal
 g.font='34px "Note"'
 const w=Math.ceil(g.measureText(label).width)+82
 const x=50, y=1012
 shadow(1,3,5,'#3a17152b');rect(x,y-33,w,66,col,10);off()
 if(mode===1||mode===2){
   poly('M'+(x+22)+' '+(y-11)+' l17 11 l-17 11 Z','#f3d08a')
 }else{
   glowStar(x+30,y,12,'#f5d592')
 }
 mid(x+47+(w-63)/2,y-2,label,34,'#fff8e5','Note')
 g.restore()
}


function prep11(){
 D.classic11=make(bw,bh,()=>printPage(11.2,classicPage,5))
 D.pause11=make(bw,bh,()=>printPage(9.79,oppositeWishes,4))
 D.request11=make(bw,bh,()=>printPage(17.13,firstPage,2))
}
function oldClassicPage(u){
 pane('classic',111,41,339,[])
 hand(524,82,'리블리 아일랜드의 변신약',57,ink,s(u,0,.87),-.012,'Note')
 hand(534,154,'섬에서 수확한 열매로 만들지.',52,green,s(u,.71,2.26),-.005)
 for(let j=0;j<2;j++){
  let x=727+417*j,tl=u-(j?5.89:2.90),color=j?'#873459':'#145c64'
  if(tl<0)continue
  expFrame(x,431,312,483,j?.022:-.027,tl,()=>{
    rect(0,0,312,483,white)
    g.drawImage(shots[j?'plus':'neo'],42,379,990,1596,13,10,286,454)
  })
  alpha(s(tl,.17,.59),()=>{
    mid(x,711,j?'플러스테린':'네오베르민',52,color,'Note')
    mid(x,771,j?'같은 종의 또 다른 모습':'다른 종으로 변신',39,walnut,'Note')
    curve(x-105,738,x,733,x+103,737,color,3,s(tl,.69,1.41))
  })
 }
}
function oldCutClock(u){
 return u<1.83?u:u<3.84?u+1.13:u<5.24?u+4.69:u<7.35?u+5.91:u+8.61
}
function segmentAt12(time){
 t=time
 if(t<16)opening(t)
 else if(t<30.72)letters(t)
 else if(t<35.81)letters(30.72+9.17*unit(t,30.72,35.81))
 else if(t<57.60)folderPrint(t,firstPage,t-36.25,D.envelope,2,t<38.5||t>53,1.024+.023*sin((t-36)*.22),954,494,-.012+.016*s(t,36,55))
 else if(t<63.98){let u=t-58.06;folderPrint(t,letterTwo,u,D.request11,3,u<2.83||u>4.38,1.045-.026*s(u,.1,3.1),958,492,.009)}
 else if(t<74.12){let u=t-64.33;folderPrint(t,oppositeWishes,u,D.secondTicket,4,true,zoom16(u),956-s(u,8.24,10.62),492,.009-.016*s(u,0,2.31))}
 else if(t<84.90)turn16(t)
 else if(t<93)letters(53.035+11.959*unit(t,84.90,93))
 else if(t<96.1)demo(65+5.135*unit(t,93,96.1))
 else if(t<111.19)demo(70.16+24.91*unit(t,96.1,111.19))
 else if(t<121)mixing(cutClock(t-111.19))
 else if(t<128)demo(113.54+11.45*unit(t,121,128))
 else if(t<135)folderPrint(t,failedScene,t-128.42,D.lastGame,7,true,1.031,955,492,-.012)
 else if(t<141.21)folderPrint(t,proposal,t-135.41,D.failedScene,null,true,1.024,955,492,.004)
 else if(t<144.66)folderPrint(t,newScene,t-141.44,D.proposal,8,true,1.038,955,492,-.008,.64)
 else if(t<150.94)folderPrint(t,wish,t-145.08,D.newScene,9,true,1.041,955,492,-.008)
 else if(t<156.38)folderPrint(t,selection,t-151.33,D.wish,null,false,1.032,955,492,-.006)
 else lastLap(t)
 if(process.env.CLEAN!=='1'){sub(time);tag10(time)}
 if(time>178.38)alpha(s(time,178.38,178.98),()=>rect(0,0,W,H,'#171722'))
}

// The cover nearly closes on the doctor's line. The same rig comes round again.
function drawLapField(u){
 const W=849,H=590
 snowYard(W,H,u)
 wishTree(123,472,329,u)
 pine(784,467,249,'#498275')
 ellipse(405,650,670,187,'#eef3ec')
 const z=solve12(u), x=z.x, y=531
 const lift=sin(pi*unit(u,4.99,5.39))
 const zoom=1+.075*s(u,.25,1.28)*s(u,4.25,3.04)
 local(419,319,0,zoom,()=>{
   g.translate(-419,-319)
   const air=clamp(z.lift/75)
   alpha(1-air*.47,()=>ellipse(x+17,531,185-air*24,15-air*3,'#587a8f32'))
   for(let [px,py,d] of z.soles)alpha(.77*s(d,24,0),()=>ellipse(px,py+1,23,4,'#6d96a957'))
   powder12(u,false)
   body12(z,lift)
   powder12(u,true)
   runKeeper14(u)
   if(u<3.5){
    let glow=sin(pi*unit(u,.49,1.85))
    light(x+22,y-271,68,'#ffd65a',glow*.56)
    glowStar(x+22,y-271,glow*32,white,u*.49)
   }
   if(u>11.07&&u<13.36)alpha(s(u,11.07,11.32)*s(u,13.36,13.12),()=>local(361,103,-.083,over(u,11.07,11.42),()=>{
    ellipse(0,0,59,47,'#fffcef')
    poly('M-18 32 L-57 65 L-43 17 Z','#fffcef')
    mid(2,0,'?',64,bd,'Note')
   }))
   if(lift>0){
    for(let j=-1;j<2;j++)line(x-199+j*42,80+12*j*j,x-200+j*64,44+19*j*j,'#ffe19b',7,lift)
   }
 })
 fall(W,H,u*.71,17)
}
function tickBook(u,x,y){
 let moments=[1.78,7.03,10.94,13.81,15.66,16.19,16.57,16.89,17.13,17.36,17.55,17.71,17.88,18.06,18.23]
 for(let j=0;j<moments.length;j++){
   let mt=moments[j],q=s(u,mt,mt+.095)
   if(!q)continue
   let slot=j%5,ox=x+132*Math.floor(j/5),px=ox+slot*23
   if(slot<4)line(px,y-24+rand(j)*7,px-7+rand(j+4)*5,y+28+rand(j+.73)*6,bd,6,q)
   else line(ox-14,y+19,ox+82,y-11,red,6,q)
 }
}
function notebookEnd(u){
 outline(u,'스텔라의 겨울 산책')
 expFrame(538,437,849,590,-.023,u-.03,()=>drawLapField(u))
 hand(207,783,'눈꽃과 리본, 흰 도라지꽃 사이에 작은 별 하나.',38,walnut,s(u,.41,1.95),-.014,'Note')
 const x=1007
 hand(x,175,'추가 요청 횟수',44,ink,s(u,.63,1.43),-.026,'Note')
 tickBook(u,x+12,251)
 const d=s(u,2.23,3.35)
 if(d>0)local(1182,399,-.065,1,()=>{
    alpha(d,()=>{border(-153,-61,306,115,'#788169',4,11)})
    hand(-122,-1,'관찰 종료',68,green,d,0,'Note')
 })
 line(1006,435,1346,369,red,8,s(u,5.39,5.62))
 line(1050,359,1290,437,red,5,s(u,5.6,5.76))
 hand(1008,535,'한 바퀴만 더!',63,bd,s(u,6.81,8.34),-.035)
 const q=s(u,10.57,10.76)*s(u,14.59,13.98)
 if(q>0)alpha(q,()=>hand(1301,516,'…?',68,clay,1,.04,'Note'))
 const f=over(u,15.08,15.44)
 if(f>.01)local(1186,623,.049,f,()=>{
   shadow(2,4,11,'#57362839');rect(-196,-110,383,239,'#fff0b8',3);off()
   tape(-58,-108,136,-.121,'#eaa685',s(u,15.18,15.55))
   hand(-162,-32,'관찰 시간 연장.',62,bd,s(u,15.56,16.52),-.013)
   hand(-156,48,'집사의 요청으로.',56,ink,s(u,16.61,17.71),-.015)
   curve(-163,75,8,62,158,68,clay,5,s(u,17.76,18.21))
 })
}
function lastLap(t){
 let u=t-156.77
 const close=s(u,3.76,4.96)*(1-s(u,4.97,5.38))
 const rattle=sin((u-4.97)*31)*s(u,4.97,5.09)*s(u,5.61,5.21)
 let z=1.017+.04*s(u,.42,2.32)*s(u,4.25,2.91)+.038*s(u,14.33,15.83)*s(u,20.85,20)
 deskExtras(t,true)
 atBook(()=>{
   bookBase()
   if(u<.33)flipPlate(()=>printPage(u,notebookEnd,null),u+.46,.77,D.selection)
   else printPage(u,notebookEnd,null)
   if(close>0)pageTurn(D.cover,1-.89*close)
   if(u>20.08)pageTurn(D.cover,1-s(u,20.08,20.84))
   coil()
 },z,956+7*rattle,492-10*rattle,-.006+.008*rattle)
 if(u>4.79&&u<5.51)alpha(s(u,4.79,4.92)*s(u,5.51,5.29),()=>local(1520,267,.141,over(u,4.79,5.07),()=>{
   shadow(2,4,4,'#60321851');ellipse(0,0,103,83,'#fffbec');off()
   poly('M44 49 L104 112 L75 30 Z','#fffbec')
   mid(0,0,'!!',125,red,'Note')
 }))
 if(u>20.95)alpha(s(u,20.95,21.16),()=>local(1468,791,-.149,over(u,20.95,21.28),()=>{
   shadow(0,5,7,'#29272d77');rect(-146,-65,298,130,'#fff0b8',4);off()
   tape(-40,-65,122,.08,'#89aca2')
   mid(2,2,'한 바퀴 더!',56,bd,'Note')
 }))
}

// Canter on the notebook stage. Units are in the actor's original rig.
const lapLength=1330,stride=lapLength/4
const legs12=[
 {i:0,j:1,top:[53,20],knee:[55,20],low:[52,206],off:-.074,ground:391,front:true,near:false},
 {i:2,j:3,top:[81,23],knee:[79,23],low:[53,198],off:.165,ground:367,front:false,near:false},
 {i:11,j:12,top:[90,25],knee:[86,25],low:[60,204],off:.241,ground:397,front:false,near:true},
 {i:13,j:14,top:[65,22],knee:[63,22],low:[51,212],off:0,ground:436,front:true,near:true}
]
const runTimes12=[[7.76,2.65,.34,1],[13.46,4.00,.37,2]]
function route12(u){
 let d=0,power=0,pre=0,recover=0,accent=0,v=0
 for(let [a,dur,e,n] of runTimes12){
   let local=u-a,f=clamp(local/dur)*dur
   let k=(f<e?f*f/(2*e):f>dur-e?dur-e-(dur-f)**2/(2*e):f-.5*e)/(dur-e)
   let sp=clamp(Math.min(f,dur-f)/e)*n*lapLength/(dur-e)
   if(n===2){sp*=.812+.376*k;k=k*(.812+.188*k)}
   v+=sp;d+=k*n*lapLength
   let end=a+dur
   power+=s(local,0,.31)*s(u,end,end-.32)
   pre+=sin(pi*unit(local,-.25,.12))**2
   recover+=sin(pi*unit(u,end-.15,end+.16))
   accent+=s(local,-.3,.2)*s(u,end+.28,end-.12)*(n===2?.98:.55)
 }
 const x=386-22*s(u,1,3.2)-d+lapLength*Math.floor((d+646)/lapLength)
 return {u,x,d,v,power,pre,recover,accent,p:.355+d/stride}
}
function keyframe12(track,q){
 q=(q%1+1)%1
 for(let i=1;i<track.length;i++){
   let a=track[i-1],b=track[i]
   if(q<=b[0]){
    const m=i===1?track[track.length-2]:track[i-2],n=i===track.length-1?track[1]:track[i+1]
    const f=(q-a[0])/(b[0]-a[0]),df=b[0]-a[0]
    return a.slice(1).map((v,j)=>{
      const l=j+1,ab=(b[l]-m[l])/(b[0]-m[0]+(i===1?1:0)),bc=(n[l]-v)/(n[0]-a[0]+(i===track.length-1?1:0))
      return lerp(v,b[l],f*f*(3-2*f))+df*f*(1-f)*((1-f)*ab-f*bc)
    })
   }
 }
}
function tr12(A,pt){return [A[0]*pt[0]+A[2]*pt[1]+A[4],A[1]*pt[0]+A[3]*pt[1]+A[5]]}
function mat12(angle,scale,pivot,to){
 const c=scale*cos(angle),b=scale*sin(angle)
 return [c,b,-b,c,to[0]-c*pivot[0]+b*pivot[1],to[1]-b*pivot[0]-c*pivot[1]]
}
function mul12(A,B){
 return [A[0]*B[0]+A[2]*B[1],A[1]*B[0]+A[3]*B[1],A[0]*B[2]+A[2]*B[3],A[1]*B[2]+A[3]*B[3],...tr12(A,[B[4],B[5]])]
}
function solve12(u){
 const z=route12(u),{x,power:v,p,accent,pre,recover}=z
 const info=rec.twinkle,k=416/info.h,r=rigs.twinkle
 const idle=r.clips.idle,fp=(u*.257%1)*idle.length,j=Math.floor(fp)
 const base=idle[j].map((a,h)=>a.map((w,i)=>lerp(w,idle[(j+1)%idle.length][h][i],fp-j)))
 const [height,tilt]=keyframe12([[0,16,-.086],[.107,-24,-.102],[.219,-8,-.005],[.326,-16,.071],[.456,35,.112],[.635,85,.058],[.788,77,-.008],[.93,41,-.062],[1,16,-.086]],p)
 let lift=v*height*(.90+.16*accent)-pre*21-recover*12
 let lean=tilt*v-.02*pre+.037*recover
 const root=mat12(lean,1,[0,0],[0,-lift])
 const head=mat12(v*(.031+.046*cos(T*(p-.17)))+.072*recover-.05*pre,1,[-159,-70],[-159,-70])
 const tail=mat12(-v*(.38+.16*sin(T*(p-.18)))-pre*.12,1,[163,-51],[163,-51])
 const xf=base.map((b,i)=>mul12(root,([4,5,6,15,16,17,18].includes(i)?mul12(head,b):i===7?mul12(tail,b):b)))
 let soles=[]
 for(const leg of legs12){
   const {i,j,top,knee,low,off,ground,front,near}=leg
   let phase=((p-off)%1+1)%1
   let pose=front?[[0,.42,.28],[.105,.33,-.095],[.213,.093,-.49],[.355,-.055,-.95],[.48,.27,-1.2],[.6,.67,-.91],[.721,.81,-.055],[.841,.706,.515],[.934,.55,.439],[1,.42,.28]]
     :[[0,.32,.23],[.11,-.035,.093],[.231,-.455,-.30],[.418,-.718,-.599],[.555,-.43,-.69],[.70,.072,-.714],[.837,.39,-.29],[.938,.36,.22],[1,.32,.23]]
   let [ua,la]=keyframe12(pose,phase)
   const A=base[i],B=base[j],sc=Math.hypot(A[0],A[1]),aa=Math.atan2(A[1],A[0]),bb=Math.atan2(B[1],B[0])
   let pin=tr12(root,tr12(A,top))
   let kneeRest=tr12(B,knee),anchorRest=tr12(A,top)
   let delta=[kneeRest[0]-anchorRest[0],kneeRest[1]-anchorRest[1]]
   const span=Math.hypot(...delta),rel=aa-Math.atan2(-delta[0],delta[1])
   const stance=front?.213:.231
   const ph=phase>.85?phase-1:phase
   const plant=s(ph,-.113,0)*s(ph,stance+.113,stance)
   let rot=lerp(aa,ua,v)
   let kn=[pin[0]-span*sin(rot-rel),pin[1]+span*cos(rot-rel)]
   let offset=(ph-(front?.148:.105))*stride/k
   const footLen=(low[1]-knee[1])*sc
   const horizontal=(anchorRest[0]+offset-kn[0]-(low[0]-knee[0])*sc)
   let lockAng=-Math.asin(Math.min(.92,Math.max(-.92,horizontal/footLen)))
   let ang=lerp(bb,lerp(la,lockAng,plant),v)
   let lowTr=mat12(ang,sc,knee,kn)
   let sole=tr12(lowTr,low)
   let edge=Math.abs(sin(ang))*sc*(front?18:27)
   let diff=ground-sole[1]-edge
   let fit=diff*plant*v
   if(diff<0)fit=diff*v
   pin[1]+=fit;kn[1]+=fit
   xf[i]=mat12(rot,sc,top,pin)
   xf[j]=mat12(ang,sc,knee,kn)
   soles.push([x+(sole[0]-info.x)*k,531+(ground-info.y)*k,Math.max(0,diff-fit)*k])
 }
 return {xf,soles,lift,...z}
}
function body12(z,bounce){
 let info=rec.twinkle,sc=416/info.h
 local(z.x,531-13*bounce,.013*bounce,sc,()=>{
   g.translate(-info.x,-info.y)
   for(let i=0;i<z.xf.length;i++)protect(()=>{
     g.transform(...z.xf[i])
     if((i===12||i===3)&&z.power>0){
       const near=i===12
       alpha(z.power,()=>ellipse(near?91:81,29,near?35:32,34,near?'#123576':'#0e2e69'))
     }
     g.drawImage(imgs[rigs.twinkle.imgs[i]],0,0)
   })
 })
}
let bursts12
function findBursts12(){
 const out=[]
 for(let j=0;j<legs12.length;j++)for(let strideIdx=0;strideIdx<=13;strideIdx++){
   let leg=legs12[j]
   let point=(strideIdx+leg.off-.355)*stride
   if(point<=0||point>=3*lapLength)continue
   let l=7.73,h=17.50
   for(let i=0;i<31;i++){let m=(l+h)*.5;if(route12(m).d<point)l=m;else h=m}
   let at=(l+h)*.5,z=solve12(at),[x,y,air]=z.soles[j]
   if(x< -167||x>853||z.power<.48||air>7)continue
   out.push({at,x,y,front:leg.front,near:leg.near,f:clamp(z.v/790),seed:strideIdx*2.4+j*.5155,air})
 }
 for(const [u,side] of [[7.87,1],[13.59,1],[10.23,-1],[17.28,-1]]){
   let z=solve12(u),[x,y]=z.soles[side===1?2:3]
   if(side<0)x=z.x-37
   out.push({at:u,x,y,front:false,near:true,f:1,seed:u,brake:side<0,launch:side>0})
 }
 out.sort((a,b)=>a.at-b.at)
 fs.writeFileSync('proof/hooves.json',JSON.stringify(out,null,1))
 return out
}
function powder12(u,top){
 if(!bursts12)bursts12=findBursts12()
 for(const b of bursts12){
  let dt=u-b.at
  if(dt<0||dt>.81)continue
  const k=(.8+.31*b.f)*(b.front?.71:1)*(b.near?1:.72)*((b.launch||b.brake)?1.28:1)
  const strength=b.near?.95:.73
  const w=b.brake?-1:1,r=j=>rand(b.seed*14.38+j*1.754)
  if(!top && !b.front && b.near && dt<.51){
    const t=dt/.51,spread=s(t,0,.56),l=(41+78*spread)*k,hh=(8+31*spread)*k
    alpha(.96*s(t,0,.11)*s(t,1,.41),()=>local(b.x+w*(dt*84),b.y-1,0,1,()=>{
      g.scale(l*w,hh)
      poly('M-.08 .02 Q.14 -.36 .36 -.43 Q.76 -.51 1.15 -1.38 Q1.12 -.80 .92 -.57 Q1.06 -.60 1.13 -.71 Q.81 .04 .31 .03 Z','#a4c9d8')
      poly('M-.08 -.03 C.29 -.62 .61 -.30 1.125 -1.36 Q1.055 -.79 .832 -.49 Q1.01 -.565 1.08 -.64 Q.82 -.16 .38 -.08 Z','#fafdff')
      poly('M.42 -.22 Q.89 -.44 1.02 -.97 Q.83 -.38 .65 -.27Z','#d6edfa')
    }))
  }
  if(!top){
    const tt=dt/.58
    if(tt<1)alpha(strength*s(tt,0,.04)*s(tt,1,.2),()=>{
      ellipse(b.x+27*w*tt,b.y+3,24+tt*19,5,'#87b0c052')
      for(let i=0;i<2;i++){
        let v=dt*(1.1+i*.42)
        line(b.x+(12+74*v)*w,b.y+2+i*3,b.x+(26+92*v+26*i)*w,b.y+i*3-7*v,'#accbd4',1.9)
      }
    })
  }
  if((b.near&&!b.front)===top){
    for(let i=0;i<5;i++){
      const age=dt-i*.021,len=.32+.2*r(i+4)
      if(age<=0||age>=len)continue
      const t=age/len,rr=(12+13*r(i+31))*k*(.22+.78*s(t,0,.32))*(1-.55*s(t,.58,1))
      let xx=b.x+w*(5+i*9+age*(75+i*79)) ,yy=b.y-2-rr*.42-(12+i*13+21*r(i+78))*k*t*(1.38-.49*t)
      alpha(strength*s(t,1,.41),()=>{
        ellipse(xx,yy+3,rr*1.23,rr*.97,'#a2c5d7c4')
        ellipse(xx,yy,rr*1.23,rr*.97,'#fffefaff')
        ellipse(xx-3,yy+rr*.48,rr*.8,rr*.46,'#e2f0f8')
      })
    }
  }
  if(top===b.near){
    for(let i=0;i<(b.front?6:12);i++){
      const age=dt-r(62+i)*.089
      if(age<=0)continue
      let vy=(202+238*r(120+i))*k,vx=62+r(160+i)*403
      let xx=b.x+w*(i+vx*age),yy=b.y-3-vy*age+535*age*age
      let m=clamp(age/(2*vy/1070)),rr=(2.28+4.47*r(90+i))*(1-.45*m)*k
      if(yy>b.y+2)continue
      alpha(strength*s(m,1,.52),()=>{
        if(i%4===0&&age<.23)line(xx,yy,xx+age*vx*.155*w,yy-age*(vy-1070*age)*.135,'#fffef2',rr*.77)
        ellipse(xx+1,yy+1,rr,rr*.94,'#75a5bd94')
        ellipse(xx,yy,rr,rr*.90,'#ffffff')
      })
    }
  }
 }
}

function unusedBox13(x,y,w,a,u){
 local(x,y,a,w/300,()=>{
  shadow(0,6,9,'#49281938');rect(-134,-77,268,167,'#9e3e36',8);off()
  rect(-134,-71,268,154,'#bf493b',7)
  for(let i=0;i<9;i++)for(let j=0;j<4;j++)glowStar(-116+i*29,-36+34*j+(i%2)*8,4.6,'#f2aa73')
  rect(-140,-85,280,46,'#91302d',7)
  rect(-144,-93,288,47,'#de5e47',7)
  rect(-19,-92,38,181,'#f2c462',3)
  rect(-13,-92,8,180,'#ffe7a4',3)
  for(let i of [-1,1])local(i*9,-92,0,1,()=>{
    g.scale(i,1)
    poly('M0 1 C4 -37 63 -60 68 -36 Q77 -11 0 1Z','#f5c868')
    poly('M8 -4 Q48 -43 59 -33 Q68 -19 8 -4Z','#b4753c')
  })
  rect(-23,-109,46,34,'#ffdf88',11)
  local(72,3,-.167+.03*cos(u*5),1,()=>{
   rect(-39,-24,78,48,'#fbf0d5',4)
   glowStar(0,0,19,'#c79546')
  })
 })
}
function visitor13(u){
 const left=222,right=584,floor=421
 const speaking=(u<3.65||u>3.96&&u<7.3||u>7.61&&u<11.15||u>11.57&&u<14.95)
 const ask=s(u,3.52,4.05)*s(u,10.4,9.9)
 const tip=sin(u*3.62)*.028+.051*sin(u*2.1)-.115*ask
 g.drawImage(shots.parlor,0,-390,810,1214)
 ellipse(right,floor+3,183,14,'#502c2944')
 tall('stella',right,floor+3,345,u*.286)
 local(left,floor,0,1,()=>{
   ellipse(0,3,64,10,'#4a201e52')
   local(18,-159,-.24-.25*ask-.04*cos(u*4),1,()=>g.drawImage(shots.sleeve,-14,-12,28,120))
   g.drawImage(shots.jacket,-49,-190,82,190)
   ellipse(-2,-190,13,6,'#ec8b96')
   local(0,-195,tip,150/402,()=>{
     g.translate(-201,-386)
     keeperHead15(u,false)
     ellipse(269,383,13,10,'#f197a4')
     if(speaking&&sin(u*18.3)+sin(u*24.1)>.19)ellipse(269,383,9,7+2*cos(u*22),'#823e58')
     else curve(254,379,270,396,284,378,'#713e58',5.6)
   })
   local(-31,-169,-.27-.29*ask-.077*sin(u*4),1,()=>g.drawImage(shots.sleeve,-14,-13,28,120))
 })
 if(u>.28&&u<2.21)alpha(s(u,.28,.49)*s(u,2.21,1.85),()=>local(346,115,-.051,over(u,.28,.64),()=>{
   ellipse(0,0,89,43,'#fff8e7')
   poly('M-42 19 L-65 63 L-12 30 Z','#fff8e7')
   mid(-1,0,'박사님!',41,ink,'Note')
 }))
 if(u>3.79)ring(512,142,113,76,s(u,3.79,4.51)*s(u,11.07,10.29),'#ffdf8b',-.11)
}
function firstPage(u){
 outline(u,'공방을 찾아온 스텔라 집사의 요청')
 expFrame(509,406,812,502,-.026,u-.01,()=>visitor13(u))
 hand(179,723,'“스텔라한테 크리스마스 선물을 해 주고 싶어요!”',48,ink,s(u,.61,3.49),-.012)
 const p=s(u,3.68,4.09)
 if(p>0)alpha(p,()=>{
  hand(975,196,'오늘의 부탁',54,bd,1,.014,'Note')
  curve(984,236,1113,227,1325,235,'#ceab65',4,s(u,3.78,4.68))
  hand(974,293,'스텔라의 뿔에',50,ink,s(u,3.86,5.16),.012)
  alpha(s(u,5.45,5.85),()=>ellipse(1029,398,60,60,'#577c9bad'));printSticker('fruit_snow_crystal',1029,398,108,u-5.51,-.11)
  hand(1115,402,'하얀 눈꽃',53,green,s(u,5.46,6.22))
  printSticker('fruit_wreath_ribbon',1031,527,106,u-7.65,-.045)
  hand(1115,524,'빨간 리본!',53,red,s(u,7.76,9.01))
  hand(968,650,'다른 곳은 지금 모습',49,ink,s(u,11.59,12.91),-.019)
  hand(1018,721,'그대로요!',65,bd,s(u,12.91,13.64),-.045)
  if(u>13.15)penStroke(1019,759,1142,765,1262,745,u-13.61)
 })
}
function classicPage(u){
 pane('classic',111,41,339,[])
 hand(524,82,'리블리 아일랜드의 변신약',57,ink,s(u,0,.87),-.012,'Note')
 hand(534,154,'섬에서 수확한 열매로 만들지.',52,green,s(u,.71,2.26),-.005)
 for(let j=0;j<2;j++){
  let x=727+417*j,tl=u-(j?5.89:2.90),color=j?'#873459':'#145c64'
  if(tl<0)continue
  let f=s(tl,.02,.43)
  alpha(f,()=>local(x,427-38*(1-f),j?.017:-.017,.99+.01*f,()=>{
    shadow(3,5,12,'#4b272746')
    rect(-162,-246,324,492,'#fffef9',18);off()
    g.drawImage(shots[j?'plus':'neo'],40,372,1000,1615,-148,-239,296,478)
    tape(-156,32,96,1.54,'#88b9a8',s(tl,.38,.60))
    tape(155,-14,96,1.52,'#88b9a8',s(tl,.5,.72))
  }))
  alpha(s(tl,.17,.59),()=>{
    mid(x,711,j?'플러스테린':'네오베르민',52,color,'Note')
    mid(x,771,j?'같은 종의 또 다른 모습':'다른 종으로 변신',39,walnut,'Note')
    curve(x-105,738,x,733,x+103,737,color,3,s(tl,.69,1.41))
  })
 }
}

function v16Original(time){
 const lg=process.env.LONG==='1'
 const tt=lg&&time>=121?time-104/24:time
 const m=time+104/24
 if(time<35.81){segmentAt12(time);return}
 if(time<57.6-104/24){
   folderPrint(time,firstPage,time-36.25,D.envelope,2,time<49.39||time>51.29,1.024+.023*sin((time-36)*.22),954,494,-.012+.016*s(time,36,52))
   sub(time);tag10(38);return
 }
 if(time<96.10-104/24){
   segmentAt12(m)
   return
 }
 if(time<102.50||lg&&time<106.83333){
   const k=lg?106.83333:102.50
   const mt=70.16+24.91*unit(time,96.10-104/24,k)
   demo(mt)
   if(lg&&time>=100.1){
    if(time<104.52){
     const q=s(time,100.37,100.53)*s(time,104.44,104.28)
     alpha(q,()=>{
      g.font='41px "Serif"';const line='등에 하얀 꽃이 가득 피면 좋겠어요.'
      let w=g.measureText(line).width
      rect(960-w/2-33,975,w+66,75,'#231e25dc',4);mid(960,1008,line,41,'#fffdf1','Serif')
     })
    }else sub(time-104/24)
   }else sub(time)
   tag10(101);return
 }
 if(time<121){mixing(time-102.50);tag10(112);return}
 if(time>=150.94&&time<156.38+(process.env.EXTEND==='1'?2:0)){
   folderPrint(time,selection,time-151.33,D.wish,null,false,1.032,955,492,-.006)
   if(time<156.60)sub(time)
   tag10(154);return
 }
 if(time>=156.38&&process.env.EXTEND==='1'){segmentAt12(time-2);return}
 segmentAt12(time)
}
function selection(u){
 const key=u<2.03?'freshPick':u<3.20?'freshLarge':'freshNew', swapped=u>=3.20
 pane(key,108,28,358,[[snowPick.x,snowPick.y,22,u-1.76]])
 columnHeader(u,0,'가운데 꽃 한 송이만 골라서')
 const ox=406,oy=208,w=772,h=461,zm=2.06
 expFrame(943,391,w,h,.006,u-.06,()=>{
  let sky=g.createLinearGradient(0,0,0,h);sky.addColorStop(0,'#234656');sky.addColorStop(1,'#73988b')
  rect(0,0,w,h,sky)
  for(let j=0;j<26;j++){
   let x=rand(j+22)*w,y=rand(j+7)*226
   if(abs(x-ox)<88&&y>95)continue
   ellipse(x,y,1.6,1.6,'#fff5cb9c')
  }
  const rr=rigs[swapped?'twinkle':'meadow']
  local(ox,oy,0,zm,()=>{
    g.translate(-33,167)
    for(const j of [8,9,10])protect(()=>{g.transform(...rr.clips.idle[0][j]);g.drawImage(imgs[rr.imgs[j]],0,0)})
  })
  const mark=s(u,.62,1.24)*s(u,3.08,2.81)
  if(mark>0)alpha(mark,()=>ring(ox-7,oy+4,72,79,s(u,.62,1.29),'#ffdf86',.08))
  let glow=sin(pi*unit(u,3.19,3.91))
  if(glow>.001){
    glowStar(ox-66,oy-50,21*glow,'#fff5b4')
    glowStar(ox+49,oy-87,14*glow,'#fff9c6')
    glowStar(ox+85,oy+27,12*glow,'#fff9c6')
  }
  const title=swapped?'교체 후':'교체 전'
  rect(38,39,145,55,'#153640be',10)
  mid(110,66,title,36,'#fffae9','Note')
 })
 hand(574,687,'흰 도라지꽃',54,ink,s(u,.36,1.36),-.014)
 arrow(838,691,914,678,978,691,bd,s(u,1.58,2.22))
 hand(1010,690,'별 장식 하나',55,bd,s(u,2.12,2.91),-.018)
 hand(578,762,'다섯 자세에서 확인   ·   교체 범위 밖 변화 0픽셀',35,green,s(u,3.17,3.82),-.008,'Note')
}


// The visitor and her Livly use the same distance curve, with space to take turns.
function keeperTrail14(u) {
 const z=route12(u-.092), step=lapLength/5
 const x=657-9*s(u,2,3.5)-z.d+lapLength*Math.floor((z.d+472)/lapLength)
 return {...z, x, step, phase:z.d/step+.15}
}
let prints14
function footsteps14(){
 const p=[]
 for(let i=0;i<30;i++){
   const goal=(i*.5+.16)*lapLength/5
   let a=7.77,b=17.56
   for(let n=0;n<29;n++){
      let u=(a+b)/2
      if(keeperTrail14(u).d<goal)a=u;else b=u
   }
   let {x,power}=keeperTrail14(b)
   if(x>933||x<-97||power<.22)continue
   p.push({t:b,x:x+38+(i%2?-14:16),seed:i,force:power})
 }
 fs.writeFileSync('proof/steps.json',JSON.stringify(p))
 return p
}
function bootSnow14(u){
 if(!prints14)prints14=footsteps14()
 for(let {t,x,seed,force} of prints14){
    let dt=u-t;if(dt<0||dt>.43)continue
    for(let i=0;i<6;i++){
      let h=rand(i*3.085+seed*44.82),frac=dt/(.25+h*.18)
      if(frac>1)continue
      let a=x+dt*(61+209*h)+i*4,b=538-i-4*frac*(1-frac)*(6+5*i)
      let r=(i<3?8:4)*(.72+.55*h)*(.7+frac)
      alpha(force*s(frac,0,.085)*s(frac,1,.39),()=>{
        ellipse(a,b+2,r+1,r*.7+1,'#b3d1db')
        ellipse(a-1,b,r,r*.84,'#fffefa')
      })
    }
 }
}
function runKeeper14(u) {
 const r=keeperTrail14(u),{phase,pre,recover,x,power}=r
 const wait=s(u,4.65,4.91)*s(u,6.9,6.16)
 const upbeat=s(u,6.27,6.71)*s(u,7.71,7.28), giggle=s(u,17.65,18.1)*s(u,19.74,19.22)
 const ask=s(u,11.05,11.66)*s(u,13.45,13.19)
 const speak= (u>4.8&&u<6.26)||(u>6.57&&u<9.56)||(u>13.44&&u<15.47)
 const wave=wait+.56*upbeat+.76*giggle
 const hop=sin(pi*unit(u,4.87,5.29))**2*21+sin(pi*unit(u,17.89,18.31))**2*18
 const air=(1-cos(2*T*(phase-.135)))/2, k=.977
 const spring=power*(-13+22*air)-pre*13-recover*14
 const height=119+spring
 const lean= .163*power+.147*pre+.074*recover+.043*wait+.048*upbeat+.085*ask+.045*giggle+.009*sin(u*3.6)
 const nod=.017*sin(3*u)+.046*power*sin(T*(phase*2-.53))-.138*ask+.096*(wait+giggle)-.07*recover
 const smooth=power*air
 bootSnow14(u)
 if(x<-158||x>1009)return
 const floor=541
 ellipse(x+3,floor-2,60-17*smooth,9-2*smooth,'#62829333')
 local(x,floor-hop*k,0,k,()=>{
    g.scale(-1,1)
    function leg(front) {
      const offset=front?-16:15, q=(phase+(front?0:.5))%1
      // The foot is planted in world coordinates during support and folds on recovery.
      let [swing,lift,toe]=keyframe12([[0,38,0,.035],[.07,19.38,0,0],[.139,1.03,0,0],[.25,-28.5,0,.032],[.326,-48.72,5,.36],[.46,-65,34,.97],[.58,-49,56,1.08],[.715,-2,40,.61],[.852,43,22,.08],[.942,49,8,-.08],[1,38,0,.035]],q)
      let dx=power*swing,dy=height-23-power*lift
      const turn=toe*power
      const len=48.8, r=Math.min(2*len,Math.hypot(dx,dy))
      const a=-Math.atan2(dx,dy),bend=Math.acos(r/(2*len))
      const thigh=a-bend,shin=a+bend
      const hip=offset-5, top=-height
      const kneeX=hip-len*sin(thigh),kneeY=top+len*cos(thigh)
      const bootX=kneeX-len*sin(shin),bootY=kneeY+len*cos(shin)
      const fabric='#3e3737'
      if(lift*power<6)ellipse(bootX+1,-.5,19,3,'#61828d2c')
      local(bootX,bootY,turn,1,()=>{
         if(front)g.drawImage(shots.jacket,0,443,108,69,-17.8,-2,41,25.15)
         else g.drawImage(shots.jacket,115,443,105,69,-16,-2,39,25.15)
      })
      ellipse(kneeX,kneeY,16,16,fabric)
      local(kneeX,kneeY,shin,1,()=>{
         if(front)g.drawImage(shots.jacket,0,298,98,152,-17.7,-5,36.55,56.7)
         else g.drawImage(shots.jacket,108,298,96,152,-17.3,-5,35.7,56.7)
      })
      local(hip,top,thigh,1,()=>{
         ellipse(0,0,16.2,14.3,fabric)
         if(front)g.drawImage(shots.jacket,12,199,91,140,-17.6,-3.2,34.2,52.7)
         else g.drawImage(shots.jacket,111,199,85,140,-16.2,-3.2,32.5,52.7)
      })
      ellipse(kneeX,kneeY,14.6,11.2,front?'#413939':'#3c3636')
      if(front){
        for(const px of [-11,-3]){
         curve(kneeX+px*cos(thigh)+9*sin(thigh),kneeY+px*sin(thigh)-9*cos(thigh),
         kneeX+px,kneeY,kneeX+px*cos(shin)-10*sin(shin),kneeY+px*sin(shin)+10*cos(shin),'#eab547',4.8)
        }
      }
    }
    function arm(front){
      let h=front?-29:17
      let swing=cos(T*(phase-.095))*(front?1:-1)
      let a=(front?-.23:-.15)+.03*sin(u*3.6)
      let b=a-.066
      if(front){
        a+=.31*ask-.42*wave
        b+=.10*ask-2.41*wave+.10*wait*sin(T*2.45*u)
      }else{
        a-=.28*upbeat+.57*giggle
        b-=.56*upbeat+1.87*giggle
      }
      a=lerp(a,.19+.99*swing,power)
      b=lerp(b,-1.19+.86*swing,power)
      local(h,-51,a,1,()=>{
        g.drawImage(shots.sleeve,0,0,71,145,-13,-11,26,53.1)
        local(0,40,b-a,1,()=>{
          ellipse(0,0,12.9,12.4,'#fff9e8')
          g.drawImage(shots.sleeve,0,130,71,174,-13,-6.5,26,63.7)
        })
      })
    }
    local(0,-height,lean,1,()=>arm(false))
    leg(false)
    local(-6,-height,0,1,()=>{rect(-29,-11,58,21,'#3d3636',9)})
    leg(true)
    local(0,-height,lean,1,()=>{
      g.drawImage(shots.jacket,0,0,220,202,-47,-71,82,75.3)
      ellipse(-6,-71,13,5,'#ec8b96')
      local(-3,-76+.9*sin(u*4),nod-lean*.47,150/402,()=>{
        g.translate(-201,-386)
        keeperHead15(u,true)
        ellipse(269,383,13,10,'#f197a4')
        if(speak&&sin(u*18.3)+sin(u*24.1)>.19||giggle>.4)ellipse(269,383,10,8+1.5*cos(u*22),'#823e58')
        else if(ask>.6)ellipse(269,383,6.5,6,'#713e58')
        else curve(254,379,270,396,284,378,'#713e58',5.6)
      })
      arm(true)
    })
 })
}




// Angled face: the smaller eye is almost as tall, and partly occluded by hair.
function acting15(u,outdoors){
 const marks=outdoors?[1.37,3.14,4.74,7.53,10.58,12.51,14.68,17.54]:[1.21,4.37,7.29,10.08,12.25,14.17]
 let blink=0
 for(let i=0;i<marks.length;i++){
   let v=u-marks[i], duration=[.166,.149,.176,.151][i%4]
   const closing=unit(v,-.137,-.008), opening=unit(v,.016+duration,.016)
   const lid=Math.min(closing,opening)
   blink=Math.max(blink,lid*.70+.30*s(lid,0,1))
 }
 const squint=(a,b)=>s(u,a-.115,a+.006)*s(u,b+.165,b-.006)
 const laugh=outdoors?Math.max(squint(8.065,8.51),squint(15.77,16.25),squint(17.91,19.28)):0
 return [Math.max(blink,laugh),laugh>0]
}
function keeperHead15(u,outdoors){
 const [amount,smile]=acting15(u,outdoors)
 paintFace15(amount,smile)
}
function paintFace15(amount,smile){
 if(amount<.001){g.drawImage(shots.keeper,0,0,402,415);return}
 // Move both lids over the stationary eye art. The eyelash line follows the upper lid.
 const head=make(402,415,()=>{
  g.drawImage(shots.keeper,0,0,402,415)
  for(const far of [false,true])protect(()=>{
    const a=amount
    const lidArea=new Path2D(far?
      'M303 323 Q312 316 317 300 Q325 307 332 298 L344 299 Q346 324 336 344 Q325 354 312 344 Q304 338 303 323Z':
      'M182 306 Q181 295 197 295 Q236 293 248 299 Q254 302 251 316 Q248 346 221 349 Q182 351 182 306Z')
    g.clip(lidArea)
    const x=far?324.8:217.7, half=far?20.3:33.4
    const Y=smile?(far?327:326):(far?325:323)
    const bend=smile?(far?-17:-20):(far?12:16)
    const left=lerp(far?305:303,Y,a)
    const right=lerp(far?308:305,Y+(far?-.4:1),a)
    const upper=lerp(far?305:303,Y+bend,a)
    const x0=x-half,x1=x+half
    const tint=g.createLinearGradient(0,297,0,348)
    tint.addColorStop(0,far?'#df9ca5':'#deaaa3')
    tint.addColorStop(.58,far?'#ec9da7':'#ec9fa9')
    tint.addColorStop(1,far?'#ec99a4':'#ed9ba6')
    g.fillStyle=tint
    const inset=(far?1.1:3.2)+(far?3.25:4.4)*a
    const w=far?5.8:6.6
    const t=inset/(half*2),h=1-t
    let l=h*h*left+2*h*t*upper+t*t*right,r=t*t*left+2*h*t*upper+h*h*right
    let mid=h*t*left+(h*h+t*t)*upper+h*t*right
    const xL=x0+inset-2.4,xR=x1-inset+2.4
    g.beginPath()
    g.rect(x0-7,293,2*half+14,61)
    const open=1-a
    if(open>0){
      g.moveTo(xL,l)
      g.quadraticCurveTo(x,mid,xR,r)
      const depth=open*(far?54:58)
      const f=lerp(.34,-.07,open)
      const base1=r+(mid-r)*2/3+depth
      const base2=l+(mid-l)*2/3+depth
      g.bezierCurveTo(xR-(xR-xL)*f,base1,xL+(xR-xL)*f,base2,xL,l)
      g.closePath()
    }
    g.fill('evenodd')
    curve(x0+inset,l,x,mid,x1-inset,r,'#645972',w)
  })
 })
 g.drawImage(head,0,0,402,415)
}
function eyeTest15(){
 const o=make(1000,712,()=>{
  rect(0,0,1000,712,'#f2eee6')
  let i=0
  for(let happy of [false,true])for(let a of [0,.21,.58,.88,1,1,.66,.17]){
   const face=make(402,415,()=>paintFace15(a,happy))
   let dx=i%4*250,dy=Math.floor(i/4)*178
   g.drawImage(face,142,246,234,167,dx,dy,244,174);i++
  }
 })
 fs.writeFileSync('proof/expressions.png',o.toBuffer('image/png'))
}

function zoom16(u){return 1.019+.044*s(u,1.44,7.6)-.039*s(u,8.24,10.62)}
function turn16(time){
 const u=time-64.33,k=unit(time,74.12,75.62),q=.61*k+.39*k*k*(3-2*k)
 deskExtras(time,true)
 atBook(()=>{bookBase();printPage(time-74.49,classicPage,5)
   if(k<1)pageTurn(D.pause11,q)
   coil()
 },zoom16(u),956-s(u,8.24,10.62),492,-.007)
}
const samples18=checking?null:JSON.parse(fs.readFileSync('proof/metrics.json','utf8'))
const flower18=checking?[]:samples18.before.slice(2,5).sort((a,b)=>a.root[1]-b.root[1])
function sky18(w,h){
 const grd=g.createLinearGradient(0,0,0,h)
 grd.addColorStop(0,'#203f51');grd.addColorStop(1,'#6b9895')
 rect(0,0,w,h,grd)
 for(let k=0;k<29;k++){
  const x=rand(k+9)*w,y=rand(k+29)*h*.78,r=(.002+.003*rand(k+41))*w
  ellipse(x,y,r,r,'#fffae58c')
 }
}
function stamp18(c,style){
 return make(c.width,c.height,()=>{
   g.drawImage(c,0,0)
   g.globalCompositeOperation='source-in'
   rect(0,0,c.width,c.height,style)
   g.globalCompositeOperation='source-over'
 })
}
function blossom18(scene){
 let w=860,h=680
 const position=fn=>local(426,392,0,4.30,()=>{g.translate(-305,-169);fn()})
 const objects=flower18.map(p=>make(w,h,()=>position(()=>{
    let sprite=shots[p.sprite],height=p.height,width=sprite.width*height/sprite.height
    g.translate(...p.root)
    if(p.flip)g.scale(-1,1)
    g.drawImage(sprite,-width*.5,-height,width,height)
 })))
 const combined=make(w,h,()=>objects.forEach(c=>g.drawImage(c,0,0)))
 const colour=['#77d8c2','#ffbd53','#ef8eaa']
 const transparent=scene==='pick'
 return make(w,h,()=>{
   sky18(w,h)
   position(()=>g.drawImage(imgs[rigs.meadow.imgs[8]],0,170))
   function outlineImage(c,color,r){
     const a=stamp18(c,color)
     for(let n=0;n<24;n++)g.drawImage(a,Math.sin(n*T/24)*r,Math.cos(n*T/24)*r)
   }
   if(scene==='flat'){
     g.drawImage(combined,0,0)
   }else if(scene==='all'){
     outlineImage(combined,'#ffcf67',11)
     g.drawImage(combined,0,0)
     alpha(.15,()=>g.drawImage(stamp18(combined,'#ffeabc'),0,0))
   }else{
     objects.forEach((o,i)=>{
       const isMid=flower18[i].id==='m_3'
       if(transparent){
         if(isMid)outlineImage(o,'#ffcd55',12)
         alpha(isMid?1:.45,()=>g.drawImage(o,0,0))
       }else{
         outlineImage(o,'#fff7ee',7)
         g.drawImage(stamp18(o,colour[i]),0,0)
         alpha(.20,()=>g.drawImage(o,0,0))
       }
     })
   }
 })
}
function showFlowers18(k,w,h){
 if(!D['sample_'+k])D['sample_'+k]=blossom18(k)
 g.drawImage(D['sample_'+k],0,0,w,h)
}
function failedScene(u){
 outline(u,'꽃 세 송이를 한 장에 합치면?')
 expFrame(425,390,574,452,-.024,u-.05,()=>{
  showFlowers18('flat',574,452)
  alpha(s(u,3.31,3.68),()=>showFlowers18('all',574,452))
  alpha(s(u,3.56,3.19),()=>{
    ring(295,191,87,85,s(u,1.56,2.14),white,-.12)
    ring(294,190,92,90,s(u,1.65,2.22),'#ffca65',-.12)
  })
  const r=s(u,2.50,3.24)
  alpha(r*s(u,3.68,3.26),()=>ellipse(294,191,30*r,30*r,'#fff8eebb'))
 })
 hand(175,675,'한 장에 담은 도라지꽃 세 송이',45,ink,s(u,.41,1.66),-.019,'Note')
 hand(781,222,'가운데 꽃만 눌렀는데…',56,bd,s(u,1.39,2.49),-.016)
 curve(789,254,1015,260,1132,248,bd,4,s(u,2.45,2.81))
 hand(782,352,'세 송이가 한꺼번에',56,ink,s(u,3.16,4.09),-.008)
 hand(782,436,'선택됐다.',59,ink,s(u,4.04,4.58),-.01)
 const z=over(u,4.84,5.23)
 if(z>0)local(1045,615,-.052,z,()=>{
  border(-268,-65,536,130,'#ad5038',5,11)
  border(-259,-56,518,112,'#ad5038',2,8)
  mid(0,0,'한 송이만 바꾸기 실패',56,red,'Note',480)
 })
}
function proposal(u){
 outline(u,'리본도 한 개씩 따로 그렸다')
 expFrame(398,377,514,431,-.024,u-.04,()=>{
   rect(0,0,514,431,'#f5ebda')
   for(let j=0;j<6;j++){
    let x=110+(j%3)*146,y=130+Math.floor(j/3)*164
    let k=over(u,.21+.207*j,.70+.207*j)
    if(k<=0)continue
    local(x,y,0,k,()=>{
      rect(-67,-70,134,140,'#fffdf4',14)
      raw(shots['lie_'+j],0,0,113)
    })
   }
   ring(110,129,72,67,s(u,2.43,3.05),bd,-.18)
 })
 hand(144,667,'AI가 그린 리본 여섯 가지',49,bd,s(u,1.28,2.53),-.018,'Note')
 arrow(674,385,740,346,793,378,bd,s(u,3.05,3.83))
 expFrame(1060,375,534,437,.020,u-3.45,()=>{
   sky18(534,437)
   const rig=rigs.fir
   const n=(u*.256*48+36)%48,p=Math.floor(n)
   const liz=s(u,4.59,5.05)
   const peek=sin(pi*unit(u,4.87,5.73))
   local(267,209,0,.87,()=>{
    g.translate(233,356)
    for(const j of [8,4,5,6,15,16,17,18])protect(()=>{
     const f=rig.clips.idle
     g.transform(...f[p][j].map((q,i)=>lerp(q,f[(p+1)%48][j][i],n-p)))
     if(j===16||j===17){
       if(liz<=0)return
       g.translate(303,836)
       g.rotate(-.34*(1-liz))
       g.scale(1+.46*(1-liz),1+.46*(1-liz))
       g.translate(-303,-836-235*(1-liz))
       g.globalAlpha*=liz
     }
     g.drawImage(imgs[rig.imgs[j]],0,0)
    })
   })
   if(peek>0)for(const [x,y,r] of [[259,190,21],[382,158,14],[388,239,12]])glowStar(x,y,r*peek,'#ffe797',-.12)
 })
 hand(832,665,'뿔에 맞춘 크기와 각도',50,green,s(u,4.79,5.82),.013,'Note')
 hand(305,764,'리본의 위치를 뿔에 맞춰 저장하면 함께 움직인다.',48,ink,s(u,5.32,6.41),-.012)
}
function newScene(u){
 outline(u,'꽃마다 모양과 자리를 따로 저장했다')
 const labels=['겹쳐 핀 세 송이','한 송이씩 구분','가운데 꽃만 선택']
 for(let i=0;i<3;i++){
   const v=u-.94*i,x=311+415*i,a=[-.023,.015,-.012][i]
   expFrame(x,338,387,322,a,v-.02,()=>{
     showFlowers18(['flat','masks','pick'][i],387,322)
   })
   alpha(s(v,.28,.62),()=>local(x,548,a,1,()=>mid(0,0,labels[i],46,i===2?bd:ink,'Note')))
 }
 alpha(s(u,3.37,3.92),()=>{
  hand(161,676,'남은 과제',49,red,1,-.019,'Note')
  mid(821,678,'꽃이 겹치면 뒤에 핀 꽃을 고르기 어렵다.',55,ink,'Pen',923)
 })
 curve(161,718,272,728,340,714,clay,4,s(u,3.97,4.44))
}


function segmentAt(time){
 t=time
 if(displayTime < 121)return v16Original(time)
 if(t<128+16/24)folderPrint(t,failedScene,t-121.44,D.lastGame,7,true,1.031,955,492,-.012)
 else if(t<136+20/24)folderPrint(t,proposal,t-129.09,D.failedScene,null,true,1.024,955,492,.004)
 else if(t<144+16/24)folderPrint(t,newScene,t-137.24,D.proposal,8,true,1.038,955,492,-.008)
 else return v16Original(t)
 sub(time);tag10(131)
}

// 본선에서는 섬의 리블리 목록을 보여 주는 도입부와 공방 시연을 따로 편집했습니다.
// 제작 당시의 두 편집본을 같은 파일에 두고 공통 코드를 공유합니다.
function renderWorkshop(island){
 const folder=process.cwd(), frame=island?islandFrame:liveFrame
const source='hi'
const script=JSON.parse(fs.readFileSync(folder+'/script.json','utf8')),reel=JSON.parse(fs.readFileSync(folder+'/'+source+'/timeline.json','utf8'))
const infoA=[
[0,'박사와 함께 따라 하기','리블리 연금 공방  믹스테린',''],
[3.48,'섬에서 열매를 수확해요','나무에 열린 흰 도라지꽃','white_bellflower'],
[7.54,'흰 도라지꽃 다섯 개를 땄어요','수확한 열매는 약을 만들 때 써요','white_bellflower'],
[10.6,'수확한 열매는 어디로 갈까요?','/item  →  인벤토리  →  나무 열매','white_bellflower'],
[18.14,'스텔라와 연금 공방으로','/livly  →  연금 공방',''],
[22.65,'뿔을 눈꽃 모양으로','주 열매로 뿔 모양을 바꿔요','snow_crystal'],
[32.53,'눈꽃 위에 빨간 리본을','덧열매로 리본을 묶어요','wreath_ribbon'],
[39.71,'스텔라와 함께 만드는 약','눈꽃 두 개와 리본 한 개',''],
[46.86,'스텔라에게 약을 건네요','가운데 물약 병을 톡!',''],
[51.94,'눈꽃 뿔에 리본이 달렸어요','스텔라의 얼굴은 그대로예요','wreath_ribbon'],
[58.535,'아까 딴 꽃은 어디에 쓸까요?','이번에는 등을 골라요','white_bellflower'],
[63.84,'스텔라의 등에 꽃을 피워요','섬에서 수확한 흰 도라지꽃 두 개','white_bellflower']
]
const infoB=[
[0,'꽃 한 송이만 별로 바꿀까요?','스텔라의 등에 핀 흰 도라지꽃','white_bellflower'],
[5.46,'별을 달 부위를 골라요','등  →  덧열매  →  별 장식','star_ornament'],
[10.92,'장식 바꾸기를 선택해요','옆에 핀 꽃은 그대로 두고','star_ornament'],
[13.42,'바꿀 꽃을 한 송이만 골라요','금색 테두리 안에 별이 놓여요','star_ornament'],
[21.59,'꽃 한 송이가 별이 됐어요','나머지 꽃은 그대로예요','star_ornament'],
[25.27,'스텔라의 작은 겨울 정원','전체를 눌러 걷는 모습을 볼까요?','white_bellflower'],
[28.22,'스텔라의 작은 겨울 정원','눈꽃과 리본, 흰 도라지꽃과 별','star_ornament']
]
const lensA=[
[0,215,500,430],[3.01,215,351,381,.64],[7.62,215,117,218,.0],[10.79,204,826,351,.0],[11.95,215,189,430],[15.38,181,291,348,.38],[17.97,215,802,430],[20.18,209,785,340],[22.5,215,336,354],[25.7,215,544,331],[27.66,268,690,324],[29.55,215,564,349],[33.78,164,690,324],[36.14,215,607,417],[39.69,215,486,430],[40.86,215,422,430,.52],[43.79,215,477,430,.5],[46.77,215,382,421,.6],[50.82,215,468,430,.45],[52.28,215,473,430,.55],[54.26,224,473,371,.85],[58.535,220,307,282],[62.51,215,342,356,.62],[63.56,215,565,356],[65.16,162,690,324],[67.94,215,604,418]]
const lensB=[[0,215,505,430],[2.78,215,296,331],[5.24,215,342,361,.43],[8.12,215,571,367],[9.51,215,690,340],[10.88,215,628,379],[13.36,206,283,272],[14.08,207,268,209,.6],[17.49,205,275,191,.38],[19.77,215,850,381],[21.61,215,503,430],[23.05,258,491,275,.7],[25.19,215,344,362],[27.99,215,292,320],[28.7,215,290,315,.5]]
function position(tm,keys){
 let i=keys.findLastIndex(k=>k[0]<=tm);let [a,x,y,w,d=0]=keys[i]
 if(i&&d&&tm-a<d){let z=s(tm,a,a+d),r=keys[i-1];x=lerp(r[1],x,z);y=lerp(r[2],y,z);w=lerp(r[3],w,z)}
 const h=w*520/870;x=Math.max(w/2,Math.min(430-w/2,x));y=Math.max(h/2,Math.min(932-h/2,y))
 return [x-w/2,y-h/2,w,h]
}
function target(label){
 const E=i=>reel.events.find(k=>k[1]==i)?.[0]
 const a=script[label],A=label=='A',taps=[],p=[[0,A?0:E(26)+3]]
 for(let [frame,x,y,k] of reel.taps){
  if(!a.taps[k])continue
  if(k==5){p.push([12.02,reel.taps.find(r=>r[3]==4)[0]],[12.06,E(6)+3]);continue}
  if(k==18)p.push([46.98,E(18)])
  if(k==20)p.push([55.33,E(20)])
  if(k==34)p.push([21.545,reel.taps.find(r=>r[3]==32)[0]],[21.55,E(34)])
  const at=a.taps[k];p.push([at,frame]);taps.push([at,x,(source=="hi"&&k===32)?910:y,k])
 }
 p.push([a.n,A?reel.taps.find(r=>r[3]==24)?.[0]+1:reel.n-1])
 return {p,taps,lens:A?lensA:lensB,info:A?infoA:infoB,voices:a.voice,n:a.n}
}
function pic(frames,tm){
 let i=frames.findLastIndex(k=>k[0]<=tm)
 let [a,b]=frames[i], [c,d]=frames[Math.min(i+1,frames.length-1)]
 if(c<=a)return b
 return Math.min(d,Math.round(lerp(b,d,(tm-a)/(c-a))))
}
const paths={A:target('A'),B:target('B')}
paths.B.info=paths.B.info.filter(v=>v[0]<25)
paths.B.voices=paths.B.voices.filter(v=>v[0]<25)
paths.B.lens=[[0,235,293,155],[3.78,220,307,278,.72],[5.39,215,343,356,.40],...paths.B.lens.filter(v=>v[0]>7&&v[0]<25)]
paths.B.taps=paths.B.taps.filter(v=>v[3]<34&&v[3]!==26)
paths.B.p=paths.B.p.filter(v=>v[0]<25)
paths.B.p.push([25.75,reel.taps.find(r=>r[3]==34)[0]-1])
let page,spot,memo,lastF=-1,current,lastNote='',noteLayer
function plate(){
 const base=make(W,H,()=>{
  deskExtras(1.14,true)
  atBook(()=>{bookBase();g.drawImage(D.paper,0,0);coil()
   shadow(3,9,19,'#47281050');rect(73,5,391,826,'#fff',9);off()
   shadow(3,8,17,'#502f1239');rect(495,143,896,546,white,2);off()
   border(495,143,896,546,'#b38c6355',1.5)
  },1.085,962,477,0)
  tag10(122)
 })
 return base
}
function stampFor(item){
 const [at,title,foot,fruit]=item
 if(lastNote==title+foot)return
 lastNote=title+foot
 noteLayer=make(bw,bh,()=>{
  line(512,40,512,106,ink,7)
  note(540,71,title,59,ink,'Note','left',fruit?702:816)
  if(fruit){
   const key='fruit_'+fruit
   shadow(2,4,6,'#65391127');raw(key,1326,73,111,.094);off()
  }
  local(938,763,-.012,1,()=>{
   g.font='54px "Pen"'
   let w=Math.min(776,g.measureText(foot).width)
   curve(-w*.51,19,0,25,w*.51,16,'#efc95c74',16)
   mid(0,-2,foot,54,green,'Pen',780)
  })
  tape(529,152,133,-.33,'#7da992')
  tape(1355,680,137,-.34,'#7da992')
 })
}
function view(im,tm,cam,box,plan,big){
 let [px,py,w,h]=cam,[x,y,ww,hh]=box
 const kx=ww/w,ky=hh/h
 clip(x,y,ww,hh,big?0:4,()=>{
  g.imageSmoothingEnabled=true;g.imageSmoothingQuality='medium'
  g.drawImage(im,px*im.width/430,py*im.height/932,w*im.width/430,h*im.height/932,x,y,ww,hh)
  for(const [at,cx,cy,k] of plan.taps){
   if(tm<at-.44||tm>at+.17)continue
   if([1,3,7,8].includes(k)&&big) continue
   if(k===26&&tm>at||k===20&&tm>at)continue; if(k==4&&tm>at+.04)continue; if(k==10&&tm>=22.5)continue
   const u=unit(tm,at-.44,at+.17),q=unit(tm,at-.44,at),r=big?36:16,xx=x+(cx-px)*kx,yy=y+(cy-py)*ky
   const rr=r*(1.24-.48*q+.76*s(tm,at,at+.17))
   alpha(s(u,0,.19)*s(u,1,.73),()=>{
    ellipse(xx,yy,rr,rr,'#ffdc7240')
    g.beginPath();g.arc(xx,yy,rr,0,T);g.strokeStyle='#874520cf';g.lineWidth=big?9:5;g.stroke()
    g.strokeStyle='#fff8d8';g.lineWidth=big?5:3;g.stroke()
    ellipse(xx,yy,r*.23,r*.23,'#fffcf1')
   })
  }
 })
}
async function liveFrame(seg,tm){
 const i=Math.round(tm*24), ribbon=i>=953&&i<1397
 const realT=tm
 let plan=paths[seg],n,sourceNow=source,it
 if(seg==='B'){
  it=plan.info.findLast(k=>k[0]<=tm)
  n=pic(plan.p,tm)
 }else if(seg==='D'){
   n=i
   it=[0,'스텔라의 등에 핀 도라지꽃','걸음마다 꽃도 살랑살랑','white_bellflower']
   plan={taps:[[1.75,215,883,26]],voices:[[.33,2.24,'F3','어, 피었어요!'],[3.09,6.63,'F3','걸을 때마다 꽃밭도 따라 움직여요!']],lens:[[0,268,502,295],[.1,289,489,205,1.36],[1.785,220,307,278],[3.96,225,307,266,2.3]]}
 }else if(ribbon){
  tm=(i-953)/24
  n=i-953;sourceNow='ribbon24'
  const disp=[
   [0,'스텔라와 함께 만드는 약','눈꽃 두 개와 리본 한 개',''],
   [10.62,'스텔라에게 약을 건네요','가운데 물약 병을 톡!',''],
   [14.5,'눈꽃 뿔에 리본이 달렸어요','스텔라의 얼굴은 그대로예요','wreath_ribbon']
  ]
  it=disp.findLast(k=>k[0]<=tm)
  plan={...plan, lens:[[0,215,484,430],[2.85,215,451,430,.32],[3.93,215,418,430,.43],[5.64,215,450,430,.5],[6.5,215,491,430,.44],[9.15,215,457,430,.4],[10.24,215,391,430,.66],[12.97,215,423,430,.45],[14.48,215,463,430,.62],[16.3,224,468,400,.68]], taps:[[307/24,189.2,414.7,18]],voices:plan.voices.slice(11,13).map(([a,b,v,line],j)=>{const start=(j?49:42.85)-953/24;return [start,start+(b-a),v,line]})}
 }else{
  if(i>=1397)tm-=69/24
  it=plan.info.findLast(k=>k[0]<=tm);n=pic(plan.p,tm)
 }
 let filename=folder+'/'+sourceNow+'/'+String(n).padStart(4,'0')+'.jpg'
 if(seg==='A'&&i<540)filename=folder+'/island24b/'+String(i===287||i===288?289:i).padStart(4,'0')+'.jpg'
 if(seg==='D'||(seg==='B'&&i<=219)||(seg==='A'&&(i>=540&&i<=642||i>=1397&&i<=1610)))filename=folder+'/benchLive/'+seg.toLowerCase()+String(i).padStart(4,'0')+'.jpg'
 if(filename!==lastF){current=await loadImage(fs.readFileSync(filename));lastF=filename}
 g=screen.getContext('2d');g.lineJoin='round';g.lineCap='round';g.drawImage(page,0,0)
 stampFor(it)
 atBook(()=>{
  view(current,tm,[0,0,430,932],[82,14,373,808],plan,false)
  view(current,tm,position(tm,plan.lens),[508,156,870,520],plan,true)
  g.drawImage(noteLayer,0,0)
 },1.085,962,477,0)
 const cap=plan.voices.find(v=>v[0]<=tm&&v[1]>=tm)
 if(cap){
  const [a,b,voice,txt]=cap,q=s(tm,a,a+.11)*s(tm,b,b-.14)
  alpha(q,()=>{g.font='41px "Serif"';let w=g.measureText(txt).width
  local(960,1012+(1-q)*4,0,1,()=>{rect(-w/2-33,-37,w+66,75,'#231e25dc',4);mid(0,-4,txt,41,'#fffdf1','Serif')})})
 }
}
async function islandFrame(seg,tm){
 const idx=Math.round(tm*24)
 if(seg==='A'&&idx>=225)tm=(idx-144)/24
 const i=Math.round(tm*24), ribbon=i>=953&&i<1397
 const realT=tm
 let plan=paths[seg],n,sourceNow=source,it
 if(seg==='B'){
  it=plan.info.findLast(k=>k[0]<=tm)
  n=pic(plan.p,tm)
 }else if(seg==='D'){
   n=i
   it=[0,'스텔라의 등에 핀 도라지꽃','걸음마다 꽃도 살랑살랑','white_bellflower']
   plan={taps:[[1.75,215,883,26]],voices:[[.33,2.24,'F3','어, 피었어요!'],[3.09,6.63,'F3','걸을 때마다 꽃밭도 따라 움직여요!']],lens:[[0,268,502,295],[.1,289,489,205,1.36],[1.785,220,307,278],[3.96,225,307,266,2.3]]}
 }else if(ribbon){
  tm=(i-953)/24
  n=i-953;sourceNow='ribbon24'
  const disp=[
   [0,'스텔라와 함께 만드는 약','눈꽃 두 개와 리본 한 개',''],
   [10.62,'스텔라에게 약을 건네요','가운데 물약 병을 톡!',''],
   [14.5,'눈꽃 뿔에 리본이 달렸어요','스텔라의 얼굴은 그대로예요','wreath_ribbon']
  ]
  it=disp.findLast(k=>k[0]<=tm)
  plan={...plan, lens:[[0,215,484,430],[2.85,215,451,430,.32],[3.93,215,418,430,.43],[5.64,215,450,430,.5],[6.5,215,491,430,.44],[9.15,215,457,430,.4],[10.24,215,391,430,.66],[12.97,215,423,430,.45],[14.48,215,463,430,.62],[16.3,224,468,400,.68]], taps:[[307/24,189.2,414.7,18]],voices:plan.voices.slice(11,13).map(([a,b,v,line],j)=>{const start=(j?49:42.85)-953/24;return [start,start+(b-a),v,line]})}
 }else{
  if(i>=1397)tm-=69/24
  it=plan.info.findLast(k=>k[0]<=tm);n=pic(plan.p,tm);if(seg==='A'&&idx>=225&&idx<234){it=plan.info[1];plan={...plan,lens:[[0,215,783,416],[3.21,215,351,381,.44]]}}
 }
 let filename=folder+'/'+sourceNow+'/'+String(n).padStart(4,'0')+'.jpg'
 if(seg==='A'&&i<540)filename=folder+'/island24b/'+String(i===287||i===288?289:i).padStart(4,'0')+'.jpg'
 if(seg==='D'||(seg==='B'&&i<=219)||(seg==='A'&&(i>=540&&i<=642||i>=1397&&i<=1610)))filename=folder+'/benchLive/'+seg.toLowerCase()+String(i).padStart(4,'0')+'.jpg'
 if(seg==='A'&&idx<431){
   filename=folder+(idx>=208?'/harvest24/':'/friends24/')+String(idx).padStart(4,'0')+'.jpg'
   if(idx<225){
    const inGrid=idx>=81&&idx<=207
    it=inGrid?[0,'아일랜드에 있는 리블리','믹스테린을 마실 수 있는 리블리 9종','']:idx>=208?[0,'섬에서 열매를 수확해요','나무에 열린 흰 도라지꽃','white_bellflower']:idx>=44&&idx<=80?[0,'어떤 리블리가 약을 마실 수 있을까요?','/livly  →  아일랜드에 있는 리블리','']:[0,'박사와 함께 따라 하기','리블리 연금 공방  믹스테린','']
    plan={...plan,voices:[plan.voices[0],[4.03,9.03,'M2','참, 이 약을 마실 수 있는 리블리는 아직 이 아홉 종뿐이라네.']],taps:[[54/24,180,894,101],[80/24,208,724,102],[207/24,215,242,103],[216/24,61,828,104],[224/24,326,829,1]],lens:[[0,215,477,430],[1.69,210,822,388,.45],[55/24,207,784,346,.31],[81/24,215,479,424],[98/24,215,419,424,14/24],[5.04,215,633,410,.56],[6.57,215,809,410,.58],[208/24,215,807,430],[9.01,215,783,416,.19],[9.21,215,351,381,.44]]}
   }
  }
  if(seg==='A'&&idx>=225&&idx<238)plan={...plan,voices:paths.A.voices.slice(1)}
  if(filename!==lastF){current=await loadImage(fs.readFileSync(filename));lastF=filename}
 g=screen.getContext('2d');g.lineJoin='round';g.lineCap='round';g.drawImage(page,0,0)
 stampFor(it)
 atBook(()=>{
  view(current,tm,[0,0,430,932],[82,14,373,808],plan,false)
  view(current,tm,position(tm,plan.lens),[508,156,870,520],plan,true)
  if(seg==='A'&&idx>=81&&idx<=207){
   const op=s(tm,4.99,5.28)
   const edge=g.createLinearGradient(0,156,0,676)
   for(const [a,b] of [[0,1],[.103,1],[.137,0],[.864,0],[.894,1],[1,1]])edge.addColorStop(a,'rgba(246,242,234,'+(op*b)+')')
   g.fillStyle=edge;g.fillRect(508,156,870,520)
  }
  g.drawImage(noteLayer,0,0)
 },1.085,962,477,0)
 if(seg==='A'&&idx<7)alpha(1-s(tm,0,.29),()=>rect(0,0,1920,1080,'#fff9eb'))
 const cap=plan.voices.find(v=>v[0]<=tm&&v[1]>=tm)
 if(cap){
  const [a,b,voice,txt]=cap,q=s(tm,a,a+.11)*s(tm,b,b-.14)
  alpha(q,()=>{g.font='41px "Serif"';let w=g.measureText(txt).width
  local(960,1012+(1-q)*4,0,1,()=>{rect(-w/2-33,-37,w+66,75,'#231e25dc',4);mid(0,-4,txt,41,'#fffdf1','Serif')})})
 }
}
async function output(){
 buildAssets();page=plate();screen=C(W,H)
 if(process.argv[3]=='sheet'){
  const args=process.argv.slice(5),w=416,h=234,cols=3
  const sheetOut=C(w*cols,h*Math.ceil(args.length/cols)),ctx=sheetOut.getContext('2d')
  for(let i=0;i<args.length;i++){
   const seg=args[i][0],t=+args[i].slice(1)
   await frame(seg,t)
   ctx.drawImage(screen,(i%cols)*w,Math.floor(i/cols)*h,w,h)
  }
  fs.writeFileSync(folder+'/proof/'+process.argv[4]+'.jpg',sheetOut.toBuffer('image/jpeg',94))
  return
 }
 for(let seg of (island?['A']:process.argv.slice(3))){
  const ff=spawn('ffmpeg',['-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgba','-s','1920x1080','-r','24','-i','pipe:0','-an','-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-c:v','libx264','-threads','4','-preset','veryfast','-crf','16','-g','48','-video_track_timescale','12288','-movflags','+faststart',folder+'/proof/'+(island?'Island':'Live')+seg+'.mp4'],{stdio:['pipe','inherit','inherit']})
  const done=once(ff,'exit'),start=Date.now()
  for(let i=(seg==='B'?20:0);i<(island?432:({A:1797,D:168,B:618})[seg]);i++){
   await frame(seg,i/24)
   if(!ff.stdin.write(screen.data()))await once(ff.stdin,'drain')
   if(i%96===95){console.log(seg,(i+1)/24,Math.round((Date.now()-start)/1000),'s',Math.round(process.memoryUsage().rss/1e6));if(global.gc)global.gc()}
  }
  ff.stdin.end();const [code]=await done;if(code)throw Error('encoder '+code)
 }
}
run=output;return setup()
}

async function main(){
  const mode=process.argv[2]
  if(checking){
    // 그림과 뼈대가 없어도 실제 주행 함수의 이동 거리와 걸음 수를 검증할 수 있습니다.
    const assert=require('node:assert/strict')
    const before=route12(0), after=route12(20)
    let prev=before
    for(let i=1;i<=20*24;i++){
      const now=route12(i/24)
      assert.ok(Number.isFinite(now.p) && now.d>=prev.d-1e-8)
      assert.ok(Math.abs((now.p-before.p)*stride-now.d)<1e-8)
      prev=now
    }
    assert.ok(Math.abs(after.d-3*lapLength)<1e-8)
    console.log('route12 OK', {distance:after.d,strides:(after.d-before.d)/stride})
    return
  }
  if(mode==='island'||mode==='workshop')return renderWorkshop(mode==='island')
  return setup()
}
// 전체 영상 제작에는 비공개 원화, 폰트, 모션 데이터, 대본과 게임 캡처가 필요합니다.
// node film21.cjs --check-motion 은 Node.js만으로 실행됩니다.
if(require.main===module) main().catch(e=>{console.error(e);process.exitCode=1})
