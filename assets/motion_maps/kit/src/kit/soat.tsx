import React, { useEffect } from "react";
import { getInputProps, useCurrentFrame } from "remotion";
// SOÁT KHỐI ĐÈ / DÍNH NHAU (cùng bộ đo với cảnh motion graphic của app: assets/kiem/do_khoi.js — packaging/dong_bo_soat.py chép sang đây).
// Chỉ chạy khi render.py <rmap> <comp> --soat truyền inputProps {soat: true}; lúc dựng phim không làm gì.
export const DO = String.raw`()=>{const out=[],W=innerWidth,H=innerHeight,k=Math.min(W,H)/1080;
const mo=e=>{let o=1,b=0;for(let p=e;p&&p.nodeType==1;p=p.parentElement){const s=getComputedStyle(p);if(s.display=='none'||s.visibility=='hidden')return [0,0];o*=+s.opacity;const m=/blur\(([\d.]+)px/.exec(s.filter);if(m)b=Math.max(b,+m[1])}return [o,b]};
const al=c=>{const m=/rgba?\(([^)]+)\)/.exec(c);if(!m)return c&&c!='transparent'&&c!='none'?1:0;const v=m[1].split(/[ ,\/]+/);return v.length>3?+v[3]:1};
const cat=e=>{let r=e.getBoundingClientRect(),b=[r.left,r.top,r.right,r.bottom];for(let p=e.parentElement;p&&p!==document.body;p=p.parentElement){const s=getComputedStyle(p);if(s.overflowX!='visible'||s.overflowY!='visible'){const q=p.getBoundingClientRect();b=[Math.max(b[0],q.left),Math.max(b[1],q.top),Math.min(b[2],q.right),Math.min(b[3],q.bottom)]}}return b};
const ten=e=>((e.dataset&&(e.dataset.khoi||e.dataset.khoiCum))||(e.innerText||'').trim().replace(/\s+/g,' ')||e.className.baseVal||e.className||e.tagName).toString().slice(0,34);
const K=[];for(const e of document.body.querySelectorAll('*')){if(e.closest('svg')||['SCRIPT','STYLE'].includes(e.tagName)||e.closest('[data-khoi-bo]'))continue;const cum=e.closest('[data-khoi-cum]');if(cum&&cum!==e)continue;        // cụm khai sẵn (ảnh + băng dính…) tính là một khối
 const s=getComputedStyle(e);
 const anh=['IMG','VIDEO'].includes(e.tagName),chu=(s.webkitBackgroundClip||s.backgroundClip)=='text';
 const vien=['Top','Right','Bottom','Left'].filter(x=>parseFloat(s['border'+x+'Width'])>=1.5&&s['border'+x+'Style']!='none'&&al(s['border'+x+'Color'])>.25).length;
 const nen=!chu&&(al(s.backgroundColor)>.3||(s.backgroundImage.includes('gradient(')&&!s.backgroundImage.includes('transparent')&&!/, ?0\)/.test(s.backgroundImage))||s.backgroundImage.includes('url('));
 if(!cum&&!(e.dataset&&e.dataset.khoi)&&!anh&&!nen&&vien<3)continue;const b=cat(e),w=b[2]-b[0],h=b[3]-b[1];if(w<90*k||h<44*k||w*h>W*H*.55||b[2]<=0||b[0]>=W||b[3]<=0||b[1]>=H)continue;
 const [o,bl]=mo(e);if(o<.6||bl>2.5)continue;K.push([e,b])}
for(let i=0;i<K.length;i++)for(let j=i+1;j<K.length;j++){const [a,p]=K[i],[c,q]=K[j];if(a.contains(c)||c.contains(a))continue;
 const x=Math.min(p[2],q[2])-Math.max(p[0],q[0]),y=Math.min(p[3],q[3])-Math.max(p[1],q[1]),Sp=(p[2]-p[0])*(p[3]-p[1]),Sq=(q[2]-q[0])*(q[3]-q[1]);
 if(x>0&&y>0&&x*y>=.94*Math.min(Sp,Sq))continue;                                   // khối nhỏ nằm trọn trong khối lớn = nhãn trên ảnh, biểu tượng trong thẻ
 if(x>3*k&&y>3*k)out.push(['đè',ten(a),ten(c),Math.round(Math.min(x,y))]);
 else if((x>-6*k&&x<=3*k&&y>.3*Math.min(p[3]-p[1],q[3]-q[1]))||(y>-6*k&&y<=3*k&&x>.3*Math.min(p[2]-p[0],q[2]-q[0]))){const cung=a.parentElement===c.parentElement&&a.className===c.className&&parseFloat(getComputedStyle(a).borderTopLeftRadius)<1;if(!cung)out.push(['dính',ten(a),ten(c),Math.round(-Math.max(-1e3,Math.min(x,y)))])}}
document.querySelectorAll("[data-ghim-mat]").forEach(e=>out.push(["mất",e.dataset.ghimMat,"",0]));     // Motion Maps: callout có khai mà điểm nằm ngoài vùng nhìn thấy
// chữ vắt qua mép một khối không chứa nó
const tw=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT);let n;while(n=tw.nextNode()){const t=n.data.trim(),e=n.parentElement;if(!t||['SCRIPT','STYLE'].includes(e.tagName)||e.closest('svg'))continue;const g=document.createRange();g.selectNodeContents(n);const r=g.getBoundingClientRect(),d=r.height*.24;if(r.width<8)continue;
 const b=[r.left,r.top+d,r.right,r.bottom-d],[o,bl]=mo(e);if(o<.6||bl>2.5)continue;for(const [c,q] of K){if(c.contains(e))continue;const x=Math.min(b[2],q[2])-Math.max(b[0],q[0]),y=Math.min(b[3],q[3])-Math.max(b[1],q[1]);if(x>4*k&&y>4*k&&x*y<.94*(b[2]-b[0])*(b[3]-b[1]))out.push(['chữ đè',t.slice(0,30),ten(c),Math.round(Math.min(x,y))])}}
// chữ đè chữ: đo MỰC thật từng chữ (bỏ bản sao cùng nội dung, chữ mờ làm nền)
const C=document.createElement('canvas').getContext('2d'),M=[],t2=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT);while(n=t2.nextNode()){let t=n.data.trim();const e=n.parentElement;if(!t||['SCRIPT','STYLE'].includes(e.tagName)||e.closest('svg')||e.closest('[data-khoi-bo]'))continue;
 const g=document.createRange();g.selectNodeContents(n);const rs=g.getClientRects();if(!rs.length)continue;const [o,bl]=mo(e);if(o<.6||bl>2.5)continue;const s=getComputedStyle(e);if(s.textTransform=='uppercase')t=t.toUpperCase();
 C.font=[s.fontStyle,s.fontWeight,s.fontSize,s.fontFamily].join(' ');const m=C.measureText(t);for(const r of rs){if(r.width<14*k||r.height<14*k||r.right<=0||r.left>=W||r.bottom<=0||r.top>=H)continue;const z=r.height/(m.fontBoundingBoxAscent+m.fontBoundingBoxDescent),y=r.top+m.fontBoundingBoxAscent*z;
  M.push([e,t,[r.left,Math.max(r.top,y-m.actualBoundingBoxAscent*z),r.right,Math.min(r.bottom,y+m.actualBoundingBoxDescent*z)],n,s.textTransform=='uppercase'])}}
const ra={};for(const [e,t,p] of M){const h=p[3]-p[1],v=Math.max(-p[0],-p[1],p[2]-W,p[3]-H),u=ten(e.closest('div')||e);if(h>=22*k&&v>Math.max(4*k,.1*h)&&!ra[u]){ra[u]=1;out.push(['ra khung',u,'',Math.round(v)])}}      // chữ bị mép khung hình cắt
const cai=(e,nd,hoa)=>{const s=getComputedStyle(e),g=document.createRange(),r=[];C.font=[s.fontStyle,s.fontWeight,s.fontSize,s.fontFamily].join(' ');for(let i=0;i<nd.data.length;i++){const c=nd.data[i];if(!c.trim())continue;g.setStart(nd,i);g.setEnd(nd,i+1);const b=g.getBoundingClientRect(),m=C.measureText(hoa?c.toUpperCase():c),z=b.height/(m.fontBoundingBoxAscent+m.fontBoundingBoxDescent),y=b.top+m.fontBoundingBoxAscent*z;r.push([b.left,y-m.actualBoundingBoxAscent*z,b.right,y+m.actualBoundingBoxDescent*z])}return r};
const da={};for(let i=0;i<M.length;i++)for(let j=i+1;j<M.length;j++){const [a,ta,p]=M[i],[c,tc,q]=M[j];if(a===c||ta==tc||a.contains(c)||c.contains(a))continue;const x=Math.min(p[2],q[2])-Math.max(p[0],q[0]),y=Math.min(p[3],q[3])-Math.max(p[1],q[1]),h=Math.min(p[3]-p[1],q[3]-q[1]);
 if(x>6*k&&y>Math.max(3*k,.05*h)){let y=0;const A=cai(a,M[i][3],M[i][4]),B=cai(c,M[j][3],M[j][4]);          // dấu của chữ lớn vươn lên cạnh dòng dẫn thì không phải đè: xét từng chữ cái
  for(const u of A)for(const v of B)if(Math.min(u[2],v[2])-Math.max(u[0],v[0])>3*k)y=Math.max(y,Math.min(u[3],v[3])-Math.max(u[1],v[1]));if(y<=Math.max(3*k,.05*h))continue;
  const u=ten(a.closest('div')||a),v=ten(c.closest('div')||c);if(u!=v&&!da[u+v]){da[u+v]=1;out.push(['chữ đè chữ',u,v,Math.round(y)])}}}
return out}`.trim();
// đo dấu tiếng Việt bị xén (assets/kiem/do_dau.js)
export const DAU = String.raw`()=>{const out=[];const cv=document.createElement('canvas').getContext('2d');
const vis=e=>{for(let p=e;p&&p.nodeType==1;p=p.parentElement){const s=getComputedStyle(p);if(s.display=='none'||s.visibility=='hidden'||+s.opacity<.05)return false}return true};
const tw=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT);let n;const nodes=[];while(n=tw.nextNode())if(n.data.trim()&&!['SCRIPT','STYLE'].includes(n.parentElement.tagName))nodes.push(n);
for(const n of nodes){const el=n.parentElement;if(!vis(el))continue;const cs=getComputedStyle(el);const fs=parseFloat(cs.fontSize);
 // chữ trong suốt mà không phần tử nào tô màu cho nó = vô hình (29/12: số trên biểu đồ mất hẳn)
 if((cs.webkitTextFillColor||cs.color).replace(/ /g,'').endsWith(',0)')){let to=0;for(let p=el;p&&p!==document.body;p=p.parentElement){const s=getComputedStyle(p);if((s.webkitBackgroundClip||s.backgroundClip)=='text'&&s.backgroundImage!='none')to=1}if(!to)out.push([n.data.slice(0,24).trim(),n.data.trim()[0],1,1,'chữ vô hình',cs.fontFamily.split(',')[0]])}
 let txt=n.data;if(cs.textTransform=='uppercase')txt=txt.toUpperCase();
 cv.font=[cs.fontStyle,cs.fontWeight,fs+'px',cs.fontFamily].join(' ');
 const r=document.createRange();r.selectNodeContents(n);const rects=[...r.getClientRects()];if(!rects.length)continue;
 // content area của chữ: rect cao = ascent+descent của phông → baseline = top + fontBoundingBoxAscent
 const m0=cv.measureText('x');const k=(rects[0].height/(m0.fontBoundingBoxAscent+m0.fontBoundingBoxDescent))||1;
 for(let i=0;i<txt.length;i++){const ch=txt[i];if(!/[À-ỹgjpqyQ]/.test(ch))continue;const q=document.createRange();q.setStart(n,i);q.setEnd(n,i+1);const c=q.getBoundingClientRect();if(!c.width)continue;
  const m=cv.measureText(ch);const base=c.top+m0.fontBoundingBoxAscent*k;const top=base-m.actualBoundingBoxAscent*k,bot=base+m.actualBoundingBoxDescent*k;
  let mt=0,mb=0,ai='';
  // hộp tô màu chuyển sắc: chữ trong suốt chỉ hiện trong hộp của phần tử có background-clip:text gần nhất (chính nó hoặc cha)
  let trans=(cs.webkitTextFillColor||cs.color).replace(/ /g,'').endsWith(',0)');
  if(trans){let best=1e9,bt=0,bb=0,bn='';for(let p=el;p&&p!==document.body;p=p.parentElement){const s=getComputedStyle(p);if((s.webkitBackgroundClip||s.backgroundClip)=='text'&&s.backgroundImage!='none'){const b=p.getBoundingClientRect();const a=Math.max(0,b.top-top),d=Math.max(0,bot-b.bottom);if(a+d<best){best=a+d;bt=a;bb=d;bn=p.className||p.tagName}}}
   if(best<1e9){mt=bt;mb=bb;ai='tô:'+bn}}
  for(let p=el;p&&p!==document.body;p=p.parentElement){const s=getComputedStyle(p);const b=p.getBoundingClientRect();
   if(p.id!='root'&&s.overflowY!='visible'&&s.overflowY!='auto'&&b.height<innerHeight*.95){const a=b.top-top,d=bot-b.bottom;if(a>mt){mt=a;ai='cắt:'+p.className}if(d>mb){mb=d;ai='cắt:'+p.className}}
   const cp=s.clipPath;if(cp.startsWith('inset(')){const v=cp.slice(6,-1).split(' ').map(x=>x.endsWith('%')?parseFloat(x)/100*b.height:parseFloat(x));const t0=v[0],b0=v.length>2?v[2]:v[0];const a=b.top+t0-top,d=bot-(b.bottom-b0);if(a>mt){mt=a;ai='mặt nạ:'+p.className}if(d>mb){mb=d;ai='mặt nạ:'+p.className}}}
  const f=fs*k;if(mt>f*.012||mb>f*.012)out.push([txt.slice(0,24).trim(),ch,+(mt/f).toFixed(3),+(mb/f).toFixed(3),ai,cs.fontFamily.split(',')[0]])}}
return out}`.trim();
export const SoatKhoi: React.FC = () => {
  const f = useCurrentFrame(), bat = !!(getInputProps() as { soat?: boolean }).soat;
  useEffect(() => { if (!bat) return; document.fonts.ready.then(() => { const r = new Function("return (" + DO + ")()")(); const d: [string, string, number, number, string][] = new Function("return (" + DAU + ")()")(); for (const x of d) if (!x[4].startsWith("mặt nạ") && Math.max(x[2], x[3]) > 0.03) r.push(["mất dấu", x[0], x[1], Math.round(Math.max(x[2], x[3]) * 100)]); console.info("@@KHOI " + JSON.stringify([f, r])); }); }, [f, bat]);
  return null;
};
