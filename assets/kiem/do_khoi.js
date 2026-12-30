// đo KHỐI ĐÈ NHAU / DÍNH NHAU trên một cảnh (người dùng chốt 29/12/2026: khối không đè, không dính lẹo, trên dưới trái phải đều hở một chút;
// chỉ lớp nền đã làm mờ / nhạt phía sau mới được nằm dưới khối nhấn). Trả về [[loại, khối A, khối B, px]].
()=>{const out=[],W=innerWidth,H=innerHeight,k=Math.min(W,H)/1080;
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
return out}
