// đo dấu tiếng Việt bị xén: so vùng mực thật của từng ký tự với hộp tô màu (background-clip:text), hộp cắt (overflow) và mặt nạ (clip-path)
// của mọi phần tử cha. Trả về [[đoạn chữ, ký tự, mất trên (em), mất dưới (em), nguyên nhân, phông]].
()=>{const out=[];const cv=document.createElement('canvas').getContext('2d');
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
return out}
