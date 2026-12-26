// Logical coordinates are portrait pixels. No network, external fonts or HTML from input.
const {createCanvas,loadImage}=require('@napi-rs/canvas')
module.exports=function(job){
const cv=createCanvas(1080,1920),g=cv.getContext('2d')
const {colors:P,scenes:S,series,cover,rtl,media,font,duration}=job
const {primary:A,ink:I,background:B,card:C,highlight:H}=P
const clip=x=>Math.max(0,Math.min(1,x)),out=x=>1-(1-clip(x))**3
const mix=(a,b,p)=>a+(b-a)*p
const light=x=>{
 const v=x.match(/[a-f0-9]{2}/gi).map(n=>parseInt(n,16)/255).map(c=>c<=.04045?c/12.92:((c+.055)/1.055)**2.4)
 return v[0]*.2126+v[1]*.7152+v[2]*.0722
}
function contrast(a,b){let x=light(a),y=light(b);return (Math.max(x,y)+.05)/(Math.min(x,y)+.05)}
function fg(bg,want){
 const best=[I,B,C,A,H].sort((a,b)=>contrast(b,bg)-contrast(a,bg))[0]
 if(contrast(best,bg)<4.5)throw Error('Insufficient contrast '+bg)
 return contrast(want,bg)>=4.5?want:best
}
function box(x,y,w,h,r,f,s,l=2){g.beginPath();g.roundRect(x,y,w,h,r);if(f){g.fillStyle=f;g.fill()}if(s){g.strokeStyle=s;g.lineWidth=l;g.stroke()}}
function dot(x,y,r,f){box(x-r,y-r,2*r,2*r,r,f)}
function line(x,y,X,Y,f,l=3){g.beginPath();g.moveTo(x,y);g.lineTo(X,Y);g.lineWidth=l;g.strokeStyle=f;g.stroke()}
function group(fn,a=1){g.save();g.globalAlpha*=clip(a);fn();g.restore()}
function txt(str,y,z,f,x=540,w=880,weight=800){
 if(!str)return
 const ar=/[\u0600-\u06ff]/.test(str)
 g.direction=ar?'rtl':'ltr';g.textAlign='center';g.textBaseline='alphabetic'
 function set(){g.font=weight+' '+z+'px '+(font|| (ar?'"Noto Sans Arabic"':'Arial'))+',sans-serif'}
 set();z=Math.min(z,z*w/Math.max(1,g.measureText(str).width));set()
 if(z<26)throw Error('Shorten text: '+str.slice(0,30))
 const m=g.measureText(str)
 g.fillStyle=f;g.fillText(str,x,y+(m.actualBoundingBoxAscent-m.actualBoundingBoxDescent)/2)
}
function badge(str,x,y,w,bg){box(x-w/2,y-40,w,80,40,bg);txt(str,y,35,fg(bg,B),x,w-36)}
function orbit(t,col){
 // Camera-space projection of a rotating wire cube
 const v=Array.from({length:8},(_,i)=>{
   let x=(i&1)?1:-1,y=(i&2)?1:-1,z=(i&4)?1:-1
   const a=t*.68,b=t*.25+.3
   const X=x*Math.cos(a)-z*Math.sin(a),Z=x*Math.sin(a)+z*Math.cos(a)
   const Y=y*Math.cos(b)-Z*Math.sin(b),D=5+Z*Math.cos(b)+y*Math.sin(b)
   return [540+X*970/D,905+Y*970/D]
 })
 for(let i=0;i<8;i++)for(let bit of [1,2,4])if(!(i&bit))line(...v[i],...v[i|bit],col,5)
}
function mascot(x,y,t){
 group(()=>{
  g.translate(x,y+7*Math.sin(4*t));g.rotate(.055*Math.sin(4*t))
  box(-97,-74,194,148,54,A);box(-81,-51,162,93,35,fg(A,B))
  for(let d of [-1,1])box(d*33-8,-24,16,Math.cos(t*4)>.98?6:36,8,A)
  line(0,-75,0,-102,A,8);dot(0,-109,14,A)
  line(91,44,130+10*Math.sin(t*7),-12,A,17);dot(133+10*Math.sin(t*7),-21,21,A)
 })
}
let img
async function paint({t,frame,poster=false}){
 if(frame){img=await loadImage(frame)}
 g.setTransform(cv.width/1080,0,0,cv.width/1080,0,0);g.lineCap='round'
 const j=poster?0:Math.max(0,S.findLastIndex(s=>s.start<=t)),s=poster?cover:S[j]
 const d=poster?1:s.end-s.start,u=poster?1:t-s.start,p=clip(u/d),entry=out(u/Math.min(.46,d*.24))
 const mode=s.mode,bright=s.light??['chat','focus','compare','guide'].includes(mode)
 const bg=bright?I:B, ink=fg(bg,bright?B:I), accent=fg(bg,bright?H:A)
 const plate=bright?B:C, on=fg(plate,I)
 box(0,0,1080,1920,0,bg)
 group(()=>{for(let i=-10;i<=10;i++){let x=540+i*86+18*Math.sin(t*.7);line(x,0,x,1920,ink,1)}
 for(let y=0;y<1920;y+=86)line(0,y,1080,y,ink,1)},.046)
 group(()=>{g.translate(540,914);g.rotate(.04*t);for(let i=0;i<72;i++){
 line(0,-468,0,i%6?-482:-510,accent,i%6?2:5);g.rotate(Math.PI/36)}},.37)
 txt(series,164,39,ink,322,438)
 txt(poster?'STUDIO':String(j+1).padStart(2,'0')+'    /    '+String(S.length).padStart(2,'0'),164,34,ink,824,240)
 line(100,228,980,228,ink,2)
 if(!poster)line(rtl?980:100,228,rtl?980-880*t/duration:100+880*t/duration,228,A,8)
 function shot(x,y,w,h,z=1,dx=0){
  group(()=>{box(x-w/2,y-h/2,w,h,48,plate);g.clip()
   const scale=Math.max(w/img.width,h/img.height)*z
   g.drawImage(img,x-img.width*scale/2+dx,y-img.height*scale/2,img.width*scale,img.height*scale)})
  box(x-w/2,y-h/2,w,h,48,null,H,3)
 }
 if(s.orbit)group(()=>orbit(u,accent),.27)
 const visual=poster||['product','spot'].includes(mode)
 if(visual&&frame){
  const z=poster?1.18:mode==='spot'?1.22+.09*p:1.02+.05*p
  shot(540,914,884,824,z,mode==='spot'?22*Math.sin(p*3):0)
  if(!poster&&mode==='spot'){
   const k=clip(s.from??0)+((s.to??1)-(s.from??0))*out(p*.86)
   line(164,1373,916,1373,H,4);dot(164+752*k,1373,16,A)
  }
 }else if(mode==='chat'||mode==='guide'){
  mascot(rtl?221:859,1104,u)
  if(frame&&s.thumbnail)shot(540,555,240,220,1.04)
  group(()=>{g.translate(0,50*(1-entry));box(108,660,864,290,66,plate)
   box(rtl?192:794,918,87,66,12,plate);txt(s.items[0]||s.head,803,72,on,540,766)},.45+.55*entry)
  for(let k=0;k<3;k++)dot(492+k*48,1098+9*Math.sin(7*u+k),13,ink)
  if(s.items[1])badge(s.items[1],540,1260,650,plate)
 }else if(mode==='flow'||mode==='layers'||mode==='focus'){
  const items=s.items.length?s.items:[s.head,s.sub].filter(Boolean)
  const active=Math.min(items.length-1,Math.floor(p*items.length))
  for(let k=0;k<items.length;k++){
   const y=910+(k-(items.length-1)/2)*208,selected=active===k
   const reveal=out((u-.11*k)/.36)
   group(()=>{g.translate((1-reveal)*(rtl?100:-100),0)
    if(mode==='flow'&&k<items.length-1){line(540,y+70,540,y+135,H,6);dot(540,y+70+65*(p*items.length%1),11,A)}
    if(mode==='layers'){g.translate(0,-(k-1)*82*(1-entry));g.transform(1,-.08,0,1,0,43)}
    const fill=selected?A:plate
    box(142,y-78,796,156,34,fill,selected?ink:H,3)
    txt(items[k],y,56,fg(fill,I),540,565)
    txt('0'+(k+1),y,33,fg(fill,I),rtl?853:227,84)
   },reveal*(mode==='focus'&&!selected?.65:1))
  }
 }else if(mode==='compare'){
  for(let k=0;k<2;k++){
   const x=rtl?747-k*414:333+k*414,y=910+60*(1-out((u-.14*k)/.38))
   const f=k?plate:A
   box(x-190,y-247,380,494,38,f)
   const col=fg(f,I)
   if(!s.delivery){txt(String(k+1).padStart(2,"0"),y-84,105,col,x,274)}else if(!k){for(let m=2;m>=0;m--)box(x-74+12*m,y-130-19*m,149,115,15,f,col,5)}
   else{box(x-85,y-150,170,125,24,null,col,6);g.beginPath();g.moveTo(x-16,y-121);g.lineTo(x+35,y-88);g.lineTo(x-16,y-55);g.fillStyle=col;g.fill()}
   txt(s.items[k]||String(k+1),y+94,57,col,x,320)
  }
 }else{
  if(mode==='timer'){
   g.beginPath();g.arc(540,912,277,-Math.PI/2,Math.PI*2*p-Math.PI/2);g.strokeStyle=A;g.lineWidth=16;g.stroke()
   txt(String(Math.ceil(d-u)),912,240,ink)
  }else{
   const cue=s.cues?.filter(c=>u>=c[0]).at(-1)
   const word=cue?.[1]||s.items[0]||s.head
   const pop=cue?out((u-cue[0])/.25):entry
   group(()=>{g.translate(540,910);const z=.82+.18*pop;g.scale(z,z)
    txt(word,0,mode==='quote'?98:170,ink,0,898)
    line(-360,156,-360+720*entry,156,A,11)
   })
   if(s.items[1])txt(s.items[1],1205,54,accent)
  }
 }
 const repeat=!frame&&!s.items?.length&&!s.cues?.length&&!['timer','compare'].includes(mode)
 if(!repeat)txt(s.head,374+33*(1-entry),poster?105:84,ink)
 if(!(repeat&&['flow','focus','layers'].includes(mode)))txt(s.sub,1504+28*(1-out((u-.05)/.32)),poster?100:78,accent)
 if(s.tag)badge(s.tag,540,1644,530,plate)
 if(!poster&&j>0&&u<.21&&S[j-1].mode!==mode&&(!visual||!["product","spot"].includes(S[j-1].mode)))box(rtl?0:1080*out(u/.21),0,1080*(1-out(u/.21)),1920,0,A)
 return cv.toBuffer('image/jpeg',94)
}

return paint
}
