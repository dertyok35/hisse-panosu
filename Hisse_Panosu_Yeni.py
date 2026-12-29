# -*- coding: utf-8 -*-
# HISSE PANOSU - cift tikla calissin. Ek paket gerekmez, Yahoo Finance'e dogrudan baglanir.
import os, hashlib, sys, json, re, time, datetime, pathlib, webbrowser, traceback
import urllib.request, urllib.parse, urllib.error, socket, zlib, struct, functools, http.server, threading
from concurrent.futures import ThreadPoolExecutor

TEMPLATE = '<!DOCTYPE html>\n<html lang="tr">\n<head>\n<meta charset="utf-8">\n<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">\n<title>Hisse Panosu</title>\n<meta name="theme-color" content="#0a1220"><link rel="manifest" href="manifest.json"><link rel="apple-touch-icon" href="icon-192.png"><meta name="mobile-web-app-capable" content="yes"><meta name="apple-mobile-web-app-capable" content="yes"><meta name="apple-mobile-web-app-title" content="Hisse Panosu">\n<meta name="color-scheme" content="dark light">\n<style>\n:root{--bg:#0a1220;--card:#101b2e;--line:#1f2f4a;--tx:#e6edf7;--mu:#8497b3;--up:#2fd4a3;--dn:#ff5c7a;--ac:#f2b43c;--bl:#5aa9ff;\nbox-sizing:border-box;padding-top:env(safe-area-inset-top,0px);padding-bottom:env(safe-area-inset-bottom,0px)}\n@media (prefers-color-scheme:light){:root:not([data-theme="dark"]){--bg:#f1f4f9;--card:#fff;--line:#d7dfec;--tx:#14213a;--mu:#5d6e8b;--up:#0b9a72;--dn:#d6304f;--ac:#b9780a;--bl:#1f6fd1}}\n*{box-sizing:border-box}\nbody{margin:0;background:var(--bg);color:var(--tx);font:15px/1.5 system-ui,-apple-system,"Segoe UI",sans-serif}\n.wrap{max-width:1100px;margin:0 auto;padding:14px}\nheader{display:flex;flex-wrap:wrap;gap:10px 18px;align-items:baseline;margin-bottom:12px}\n.tk{font:800 30px/1 "Arial Narrow",system-ui,sans-serif;letter-spacing:-.5px}\n.px{font-size:20px;font-weight:600}\n.verdict{font-size:20px;font-weight:700;padding-left:16px;border-left:3px solid var(--dn)}\n.tools{margin-left:auto;display:flex;gap:8px}\ninput,button{font:inherit;background:var(--card);color:var(--tx);border:1px solid var(--line);border-radius:8px;padding:6px 10px}\ninput{width:96px;text-transform:uppercase}\nbutton{cursor:pointer}button:focus-visible,input:focus-visible{outline:2px solid var(--bl)}\n.card{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:12px;margin-bottom:12px}\n.card h2{margin:0 0 6px;font-size:14px;font-weight:600;color:var(--mu)}\n.grid{display:grid;grid-template-columns:1fr;gap:12px}\n@media(min-width:760px){.grid{grid-template-columns:300px 1fr}}\n.kpis{display:grid;grid-template-columns:1fr 1fr 1fr;gap:8px}\n.kpi b{display:block;font-size:26px;line-height:1.1}.kpi span{font-size:12px;color:var(--mu)}\n.dn{color:var(--dn)}.up{color:var(--up)}\n.bar{height:8px;border-radius:4px;background:linear-gradient(90deg,var(--dn),var(--line) 50%,var(--up));position:relative;margin:8px 0 12px}\n.bar i{position:absolute;top:-4px;width:4px;height:16px;border-radius:2px;background:var(--tx);transform:translateX(-2px)}\n.row{display:flex;justify-content:space-between;font-size:13px}\n.row span:first-child{color:var(--mu)}\n.ch{width:100%}\n.note{font-size:12px;color:var(--mu);border:1px dashed var(--line);border-radius:8px;padding:8px 10px}\n</style>\n</head>\n<body>\n<div class="wrap">\n<header>\n  <div class="tk" id="tk">SISE</div>\n  <div class="px" id="px"></div>\n  <div class="verdict" id="vd"></div>\n  <div class="tools"><input id="tin" value="SISE" maxlength="6" aria-label="Hisse kodu"><button id="go">Yeniden üret</button></div>\n</header>\n<div class="card"><h2>Yorum</h2><div id="sum"></div></div>\n<div class="grid">\n  <div>\n    <div class="card"><h2>Göstergeler</h2>\n      <div class="kpis">\n        <div class="kpi"><b id="rsi"></b><span>RSI (14)</span></div>\n        <div class="kpi"><b id="cmf"></b><span>CMF (20)</span></div>\n        <div class="kpi"><b id="mfi"></b><span>MFI (14)</span></div>\n      </div>\n    </div>\n    <div class="card"><h2>Yön haritası</h2>\n      <div class="row"><span>Son 5 gün</span><span id="t5"></span></div><div class="bar"><i id="m5"></i></div>\n      <div class="row"><span>Son 20 gün</span><span id="t20"></span></div><div class="bar"><i id="m20"></i></div>\n      <div class="row"><span>Ana trend</span><span id="t100"></span></div><div class="bar"><i id="m100"></i></div>\n    </div>\n    <div class="card"><h2>Kapanış gücü, son 20 gün</h2><div id="cs" class="ch" style="height:130px"></div></div>\n  </div>\n  <div class="card"><h2>Teknik yapı, son 100 gün: mum, SMA50/100/200, EMA144, VWAP</h2><div id="main" class="ch" style="height:430px"></div>\n    <div class="row" style="margin-top:4px"><span id="lo"></span><span id="hi"></span></div></div>\n</div>\n<div class="card"><h2>Para akışı (CMF) ve fiyat</h2><div id="cmfc" class="ch" style="height:240px"></div></div>\n<p class="note">Bu sayfadaki veriler gerçek değil: tohumlu rastgele örnek veridir ve her hisse kodu için sabit bir seri üretir. Göstergeler gerçek formüllerle hesaplanır, ancak fiyatlar piyasayı yansıtmaz. Gerçek veri için bir veri sağlayıcıya bağlamak gerekir. Eğitim amaçlıdır, yatırım tavsiyesi değildir.</p>\n</div>\n<script>\nconst $=id=>document.getElementById(id),css=n=>getComputedStyle(document.documentElement).getPropertyValue(n).trim();\nconst f=(x,d=2)=>x.toLocaleString(\'tr-TR\',{minimumFractionDigits:d,maximumFractionDigits:d});\nfunction rng(s){let a=s>>>0;return()=>{a|=0;a=a+0x6D2B79F5|0;let t=Math.imul(a^a>>>15,1|a);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296}}\nfunction gen(code){let s=0;for(const c of code)s=s*31+c.charCodeAt(0);const r=rng(s),n=330,D=[];let p=40+r()*10,d=new Date(2026,10,30);\n const dates=[];while(dates.length<n){if(d.getDay()%6)dates.unshift(new Date(d));d.setDate(d.getDate()-1)}\n const drift=(r()-.62)*.0035;\n for(let i=0;i<n;i++){const o=p,c=o*(1+drift+(r()-.5)*.045),h=Math.max(o,c)*(1+r()*.012),l=Math.min(o,c)*(1-r()*.012);D.push({t:dates[i],o,h,l,c,v:(.6+r()*.9)*1e6});p=c}return D}\nconst sma=(a,n)=>a.map((_,i)=>i<n-1?null:a.slice(i-n+1,i+1).reduce((x,y)=>x+y,0)/n);\nfunction ema(a,n){const k=2/(n+1);let e=a[0];return a.map(x=>e=x*k+e*(1-k))}\nfunction rsi(c,n=14){let g=0,l=0;const o=c.map(()=>null);for(let i=1;i<c.length;i++){const d=c[i]-c[i-1];if(i<=n){g+=Math.max(d,0)/n;l+=Math.max(-d,0)/n}else{g=(g*(n-1)+Math.max(d,0))/n;l=(l*(n-1)+Math.max(-d,0))/n}if(i>=n)o[i]=100-100/(1+g/(l||1e-9))}return o}\nfunction cmf(D,n=20){return D.map((_,i)=>{if(i<n-1)return null;let m=0,v=0;for(let j=i-n+1;j<=i;j++){const x=D[j],R=x.h-x.l||1e-9;m+=((x.c-x.l)-(x.h-x.c))/R*x.v;v+=x.v}return m/v})}\nfunction mfi(D,n=14){const tp=D.map(x=>(x.h+x.l+x.c)/3);return D.map((_,i)=>{if(i<n)return null;let p=0,q=0;for(let j=i-n+1;j<=i;j++){const m=tp[j]*D[j].v;tp[j]>=tp[j-1]?p+=m:q+=m}return 100-100/(1+p/(q||1e-9))})}\nfunction vwap(D,n=20){return D.map((_,i)=>{if(i<n-1)return null;let a=0,b=0;for(let j=i-n+1;j<=i;j++){a+=(D[j].h+D[j].l+D[j].c)/3*D[j].v;b+=D[j].v}return a/b})}\nconst L={paper_bgcolor:\'rgba(0,0,0,0)\',plot_bgcolor:\'rgba(0,0,0,0)\',margin:{l:40,r:8,t:6,b:28},showlegend:false,dragmode:\'pan\'};\nconst cfg={displayModeBar:false,responsive:true,scrollZoom:false};\nfunction render(){\n const code=($(\'tin\').value||\'SISE\').toUpperCase();$(\'tk\').textContent=code;\n const D=gen(code),c=D.map(x=>x.c),N=D.length,last=D[N-1],prev=D[N-2];\n const s50=sma(c,50),s100=sma(c,100),s200=sma(c,200),e144=ema(c,144),vw=vwap(D),R=rsi(c),C=cmf(D),M=mfi(D);\n const ch=(last.c/prev.c-1)*100,i0=N-100,H=D.slice(i0);\n $(\'px\').innerHTML=f(last.c)+\' <span class="\'+(ch<0?\'dn\':\'up\')+\'">\'+(ch<0?\'▼\':\'▲\')+\' %\'+f(Math.abs(ch))+\'</span>\';\n const r=R[N-1],cm=C[N-1],mf=M[N-1],bad=r<45&&cm<0&&last.c<s50[N-1],good=r>55&&cm>0&&last.c>s50[N-1];\n const Y=window.yorum?window.yorum(code):{baslik:\'\',html:\'\',renk:\'--ac\'};$(\'vd\').textContent=Y.baslik;$(\'vd\').style.borderColor=css(Y.renk);\n const c5=(last.c/D[N-6].c-1)*100,c20=(last.c/D[N-21].c-1)*100,gap=(last.c/s50[N-1]-1)*100,hi=Math.max(...H.map(x=>x.h)),lo=Math.min(...H.map(x=>x.l));\n $(\'sum\').innerHTML=Y.html;\n const col=(el,v,fmt)=>{el.textContent=fmt;el.className=v<0?\'dn\':\'up\'};\n $(\'rsi\').textContent=f(r,0);$(\'mfi\').textContent=f(mf,0);col($(\'cmf\'),cm,f(cm));\n const pos=(el,t,v,txt)=>{$(t).textContent=txt;$(el).style.left=Math.max(3,Math.min(97,50+v*50))+\'%\'};\n const c5m=C[N-1],c20m=C.slice(N-20).reduce((a,b)=>a+b,0)/20;\n pos(\'m5\',\'t5\',c5m*3,(c5m<0?\'Satıcılar önde\':\'Alıcılar önde\')+\' · CMF \'+f(c5m));\n pos(\'m20\',\'t20\',c20m*3,(c20m<0?\'Satıcılar önde\':\'Alıcılar önde\')+\' · CMF \'+f(c20m));\n const avg=c.slice(N-50).reduce((a,b)=>a+b,0)/50;pos(\'m100\',\'t100\',(last.c/avg-1)*4,(last.c<avg?\'Aşağı yönlü\':\'Yukarı yönlü\')+\' · 50G ort. %\'+f((last.c/avg-1)*100,1));\n $(\'lo\').textContent=\'100G dip \'+f(lo);$(\'hi\').textContent=\'100G tepe \'+f(hi);\n const up=css(\'--up\'),dn=css(\'--dn\'),mu=css(\'--mu\'),ln=css(\'--line\'),tx=css(\'--tx\'),ac=css(\'--ac\'),bl=css(\'--bl\');\nconst sl=a=>a.slice(i0),T=(x,y,t,c,a)=>\'<text x="\'+x+\'" y="\'+y+\'" fill="\'+c+\'" font-size="11" text-anchor="\'+(a||\'start\')+\'">\'+t+\'</text>\';\nconst draw=(id,w,h,s)=>{$(id).innerHTML=\'<svg viewBox="0 0 \'+w+\' \'+h+\'" style="width:100%;height:100%" role="img">\'+s+\'</svg>\'};\n{const W=800,Hh=430,pl=6,pr=48,pt=8,pb=22,cw=W-pl-pr,chh=Hh-pt-pb,L5=[[s50,tx,\'SMA50\'],[e144,\'#b27cff\',\'EMA144\'],[s100,bl,\'SMA100\'],[s200,ac,\'SMA200\'],[vw,up,\'VWAP\']];\nlet mn=Math.min(...H.map(d=>d.l)),mx=Math.max(...H.map(d=>d.h));\nL5.forEach(a=>sl(a[0]).forEach(v=>{if(v!=null){mn=Math.min(mn,v);mx=Math.max(mx,v)}}));\nconst y=v=>pt+(mx-v)/(mx-mn)*chh,bw=cw/H.length,X=i=>pl+(i+.5)*bw,vm=Math.max(...H.map(d=>d.v));\nlet s=\'\';\nfor(let k=0;k<5;k++){const v=mn+(mx-mn)*k/4;s+=\'<line x1="\'+pl+\'" x2="\'+(W-pr)+\'" y1="\'+y(v)+\'" y2="\'+y(v)+\'" stroke="\'+ln+\'"/>\'+T(W-pr+4,y(v)+4,f(v,1),mu)}\nH.forEach((d,i)=>{const col=d.c>=d.o?up:dn,vh=d.v/vm*chh*.16;\n s+=\'<rect x="\'+(X(i)-bw*.4)+\'" y="\'+(pt+chh-vh)+\'" width="\'+bw*.8+\'" height="\'+vh+\'" fill="\'+mu+\'" opacity=".3"/>\'\n +\'<line x1="\'+X(i)+\'" x2="\'+X(i)+\'" y1="\'+y(d.h)+\'" y2="\'+y(d.l)+\'" stroke="\'+col+\'"/>\'\n +\'<rect x="\'+(X(i)-bw*.35)+\'" y="\'+y(Math.max(d.o,d.c))+\'" width="\'+bw*.7+\'" height="\'+Math.max(1,Math.abs(y(d.o)-y(d.c)))+\'" fill="\'+col+\'"/>\'});\nL5.forEach((a,j)=>{s+=\'<polyline fill="none" stroke="\'+a[1]+\'" stroke-width="1.4"\'+(a[2]==\'VWAP\'?\' stroke-dasharray="2 3"\':\'\')+\' points="\'+sl(a[0]).map((v,i)=>v==null?\'\':X(i)+\',\'+y(v)).join(\' \')+\'"/>\'+T(pl+4+j*80,pt+12,a[2],a[1])});\nfor(let i=0;i<H.length;i+=20)s+=T(X(i),Hh-6,H[i].t.toLocaleDateString(\'tr-TR\',{day:\'numeric\',month:\'short\'}),mu,\'middle\');\ndraw(\'main\',W,Hh,s)}\n{const v=D.slice(N-20).map(d=>(d.c-d.l)/((d.h-d.l)||1e-9)-.5);\nlet s=\'<line x1="0" x2="300" y1="65" y2="65" stroke="\'+ln+\'"/>\';\nv.forEach((a,i)=>{s+=\'<rect x="\'+(i*15+2)+\'" y="\'+(a<0?65:65-a*120)+\'" width="11" height="\'+Math.abs(a)*120+\'" fill="\'+(a<0?dn:up)+\'"/>\'});\ndraw(\'cs\',300,130,s)}\n{const k=D.slice(N-30),cv=C.slice(N-30),W=800,Hh=240,pl=8,pr=48,pt=8,pb=22,cw=W-pl-pr,chh=Hh-pt-pb,m=Math.max(...cv.map(Math.abs))*1.15,yc=v=>pt+(m-v)/(2*m)*chh,pm=Math.min(...k.map(d=>d.c)),pM=Math.max(...k.map(d=>d.c)),yp=v=>pt+(pM-v)/(pM-pm)*chh,bw=cw/30,X=i=>pl+(i+.5)*bw;\nlet s=\'<line x1="\'+pl+\'" x2="\'+(W-pr)+\'" y1="\'+yc(0)+\'" y2="\'+yc(0)+\'" stroke="\'+mu+\'"/>\';\ncv.forEach((v,i)=>{s+=\'<rect x="\'+(X(i)-bw*.35)+\'" y="\'+Math.min(yc(v),yc(0))+\'" width="\'+bw*.7+\'" height="\'+Math.abs(yc(v)-yc(0))+\'" fill="\'+(v<0?dn:bl)+\'"/>\'});\ns+=\'<polyline fill="none" stroke="\'+tx+\'" stroke-width="2" points="\'+k.map((d,i)=>X(i)+\',\'+yp(d.c)).join(\' \')+\'"/>\'+T(W-pr+4,yp(pM)+4,f(pM,1),mu)+T(W-pr+4,yp(pm)+4,f(pm,1),mu)+T(pl+4,pt+12,\'CMF\',bl)+T(pl+50,pt+12,\'Fiyat\',tx);\nfor(let i=0;i<30;i+=5)s+=T(X(i),Hh-6,k[i].t.toLocaleDateString(\'tr-TR\',{day:\'numeric\',month:\'short\'}),mu,\'middle\');\ndraw(\'cmfc\',W,Hh,s)}\n}\n$(\'go\').onclick=render;$(\'tin\').addEventListener(\'keydown\',e=>{if(e.key===\'Enter\')render()});\naddEventListener(\'load\',render);\nmatchMedia(\'(prefers-color-scheme: light)\').addEventListener(\'change\',render);\n</script>\n</body>\n</html>\n'
TARAMA_HTML = '<style>\n.flt{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:8px;margin-top:10px}\n.flt label{font-size:12px;color:var(--mu);display:block;margin-bottom:2px}.flt select{width:100%}\n.chips{display:flex;flex-wrap:wrap;gap:6px;margin-top:10px}.chips button{border-radius:999px;padding:6px 12px;font-size:13px}\n.tw{max-height:420px;overflow:auto;margin-top:10px;border:1px solid var(--line);border-radius:8px}\n#ttb{width:100%;border-collapse:collapse;font-size:13px}\n#ttb th,#ttb td{padding:6px 9px;text-align:right;white-space:nowrap}\n#ttb th.l,#ttb td.l{text-align:left}#ttb td.k{font-weight:600}\n#ttb th{position:sticky;top:0;background:var(--card);color:var(--mu);font-weight:600;border-bottom:1px solid var(--line);cursor:pointer;user-select:none}\n#ttb tbody tr{cursor:pointer;border-top:1px solid var(--line)}\n#ttb tbody tr:hover,#ttb tbody tr:focus-visible{background:var(--line);outline:none}\n.sg{text-align:left!important;white-space:normal!important;min-width:170px;color:var(--ac)}\n.st{cursor:pointer;color:var(--mu);font-size:16px}.st.on{color:var(--ac)}\n.hint{font-size:12px;color:var(--mu);margin:8px 0 0}\n@media(max-width:600px){.wrap{padding:10px}.tk{font-size:26px}.px,.verdict{font-size:17px}.tools{margin-left:0;width:100%}\n input,select,button{font-size:16px}#main{height:320px!important}.flt{grid-template-columns:1fr 1fr}#ttb{font-size:12px}}\n</style>\n<p class="hint" id="gun">Veri: Yahoo Finance · hazırlanma: __ZAMAN__ · son işlem günü: <span id="sgun"></span></p>\n<div id="ph" class="hint" style="display:none">__TELEFON__</div>\n<details class="card" open><summary style="cursor:pointer;font-weight:600">Hisse taraması<span id="tcount" style="color:var(--mu);font-weight:400"></span></summary>\n<div id="tchips" class="chips"></div>\n<div id="tflt" class="flt"></div>\n<div class="tw"><table id="ttb"><thead><tr><th data-s="fav">★</th><th class="l" data-s="k">Kod</th><th data-s="p">Fiyat</th><th data-s="d1">Gün %</th><th data-s="d5">5 gün %</th><th data-s="rsi">RSI</th><th data-s="cmf">CMF</th><th data-s="hr">Hacim</th><th data-s="liq">İşlem mn ₺</th><th data-s="skor">Skor</th><th data-s="trend">Ana trend</th><th class="l">Sinyaller</th></tr></thead><tbody></tbody></table></div>\n<div style="margin-top:8px"><button id="csvb" type="button">Excel’e aktar (CSV)</button></div>\n<p class="hint">Başlığa tıklayınca o sütuna göre sıralanır, satıra tıklayınca hisse aşağıda yorumuyla açılır, ★ ile takip listesine eklersin (bu cihazda saklanır). Skor: trend, para akışı, RSI, momentum, hacim ve sinyallerden hesaplanan 0-100 arası bir özettir; alım sinyali değildir. Ana trend yükseliş: fiyat SMA50’nin, SMA50 de SMA200’ün üstünde. Hacim: bugünkü hacmin 20 günlük ortalamaya oranı. Sinyaller son birkaç günde yeni oluşan kesişim ve kırılımlardır.</p></details>\n'
TARAMA_JS = '(function(){\nconst codes=Object.keys(DATA),mean=(a,n)=>a.slice(-n).reduce((x,y)=>x+y,0)/n,cl=(x,a,b)=>Math.max(a,Math.min(b,x)),fx=(x,d=1)=>f(Math.abs(x),d);\nconst SL={p50u:\'SMA50’yi yukarı kesti\',p50d:\'SMA50’yi aşağı kesti\',gc:\'Altın kesişim\',dc:\'Ölüm kesişimi\',b20:\'20G zirve kırılımı\',b20v:\'Hacimli 20G kırılım\',b50:\'50G zirve kırılımı\',rsiu:\'RSI toparlanıyor\',rsid:\'RSI geri çekiliyor\'};\nconst sigTxt=m=>Object.keys(m.sig).filter(k=>!(k==\'b20\'&&m.sig.b20v)).map(k=>SL[k]).join(\', \');\nconst rp=r=>r>=80?.4:r>=70?.7:r>=50?1:r>=40?.6:r>=30?.3:.2;\nconst M=codes.map(code=>{const a=DATA[code],N=a.length,c=a.map(r=>r[4]);let mm=0,vv=0;\n for(let j=N-20;j<N;j++){const r=a[j],R=(r[2]-r[3])||1e-9;mm+=((r[4]-r[3])-(r[2]-r[4]))/R*r[5];vv+=r[5]}\n const s50=mean(c,50),s200=mean(c,200),v20=mean(a.map(r=>r[5]),20),hh=a.map(r=>r[2]),vl=a.map(r=>r[5]),sm=(i,n)=>{let s=0;for(let j=i-n+1;j<=i;j++)s+=c[j];return s/n},RS=rsi(c),sig={};\n for(let i=N-5;i<N;i++){if(c[i-1]<=sm(i-1,50)&&c[i]>sm(i,50)&&c[N-1]>s50)sig.p50u=1;if(c[i-1]>=sm(i-1,50)&&c[i]<sm(i,50)&&c[N-1]<s50)sig.p50d=1}\n for(let i=N-10;i<N;i++){const a1=sm(i-1,50),b1=sm(i-1,200),a2=sm(i,50),b2=sm(i,200);if(a1<=b1&&a2>b2&&s50>s200)sig.gc=1;if(a1>=b1&&a2<b2&&s50<s200)sig.dc=1}\n for(let i=N-3;i<N;i++){const pm=n=>Math.max(...hh.slice(i-n,i)),av=vl.slice(i-20,i).reduce((x,y)=>x+y,0)/20;if(c[i]>pm(20)){sig.b20=1;if(av&&vl[i]>=1.5*av)sig.b20v=1}if(c[i]>pm(50))sig.b50=1}\n const r6=RS.slice(-6);if(Math.min(...r6)<30&&RS[N-1]>=30)sig.rsiu=1;if(Math.max(...r6)>70&&RS[N-1]<=70)sig.rsid=1;\n const p=c[N-1],d5=(p/c[N-6]-1)*100,d20=(p/c[N-21]-1)*100,cmf=vv?mm/vv:0,hr=v20?a[N-1][5]/v20:0,rs=RS[N-1],trend=p>s50&&s50>s200?\'u\':p<s50&&s50<s200?\'d\':\'m\';\n const sp=(sig.b20v?3:sig.b20?1.5:0)+(sig.b50?1:0)+(sig.p50u?2:0)+(sig.gc?3:0)+(sig.rsiu?2:0)-(sig.p50d?2:0)-(sig.dc?3:0)-(sig.rsid?1.5:0);\n const skor=Math.round(25*(trend==\'u\'?1:trend==\'m\'?.5:0)+20*cl((cmf+.3)/.6,0,1)+15*rp(rs)+15*cl((d5+5)/15,0,1)+10*cl((d20+10)/30,0,1)+5*cl(hr/2,0,1)+10*cl(.5+sp/10,0,1));\n return{sig,k:code,p,d1:(p/c[N-2]-1)*100,d5,d20,rsi:rs,cmf,hr,s50,s200,trend,skor,liq:mean(a.map(r=>r[4]*r[5]),20),last:a[N-1][0],hi:Math.max(...hh.slice(-100)),lo:Math.min(...a.slice(-100).map(r=>r[3]))}});\nwindow.yorum=code=>{const m=M.find(x=>x.k==code);if(!m)return{baslik:\'\',html:\'\',renk:\'--ac\'};\n let b,renk=\'--ac\';\n if(m.trend==\'u\'){b=m.cmf>0?\'Yükseliş yapısı, para girişi var\':\'Yükseliş yapısı, para girişi zayıflıyor\';if(m.cmf>0)renk=\'--up\'}\n else if(m.trend==\'d\'){b=m.cmf<0?\'Düşüş yapısı, satıcılar önde\':\'Düşüş yapısında, alıcı ilgisi artıyor\';if(m.cmf<0)renk=\'--dn\'}\n else b=\'Kararsız bölge\';\n const P=[];\n P.push(\'<b>\'+code+\'</b> \'+f(m.p)+\' ₺’de. Fiyat 50 günlük ortalamanın (\'+f(m.s50)+\') %\'+fx((m.p/m.s50-1)*100)+(m.p>m.s50?\' üstünde\':\' altında\')+\', 50 günlük ortalama da 200 günlüğün \'+(m.s50>m.s200?\'üstünde\':\'altında\')+\'. \'+{u:\'Orta vadeli görünüm yukarı yönlü.\',d:\'Orta vadeli görünüm aşağı yönlü.\',m:\'Kısa ve uzun vadeli göstergeler birbirini doğrulamıyor, net bir yön yok.\'}[m.trend]);\n let s=\'Son 5 günde %\'+fx(m.d5)+(m.d5>=0?\' yükseldi\':\' geriledi\')+\', son 20 günde %\'+fx(m.d20)+(m.d20>=0?\' yükseldi.\':\' geriledi.\');\n if(Math.abs(m.d5)>=15)s+=\' Bu kadar sert bir hareketten sonra ters yönlü düzeltmeler sık görülür.\';\n else if(m.d5>0&&m.d20<0)s+=\' Kısa vadeli toparlanma var ama 20 günlük tablo hâlâ negatif.\';\n else if(m.d5<0&&m.d20>0)s+=\' Yükselişin ardından kısa vadeli bir geri çekilme yaşanıyor.\';\n P.push(s);\n let c2=(m.cmf>.15?\'Para girişi belirgin\':m.cmf>.05?\'Para girişi ılımlı\':m.cmf>-.05?\'Para akışı dengeli\':m.cmf>-.15?\'Hafif para çıkışı var\':\'Para çıkışı belirgin\')+\' (CMF \'+f(m.cmf)+\').\';\n if(m.d5>2&&m.cmf<0)c2+=\' Fiyat yükselirken para akışının bunu desteklememesi zayıf bir işaret.\';\n if(m.d5<-2&&m.cmf>.1)c2+=\' Fiyat düşerken alıcı tarafının güçlü kalması toparlanma ihtimaline işaret edebilir.\';\n const R0=\'RSI \'+f(m.rsi,0)+\' ile \';\n c2+=\' \'+(m.rsi<30?R0+\'aşırı satım bölgesinde.\':m.rsi<45?R0+\'zayıf bölgede.\':m.rsi<55?R0+\'nötr bölgede.\':m.rsi<70?R0+\'güçlü bölgede.\':R0+\'aşırı alım bölgesinde, kısa vadede ısınmış olabilir.\');\n c2+=\' \'+(m.hr>=2?\'Bugünkü hacim ortalamanın \'+f(m.hr,1)+\' katı, harekete ilgi yüksek.\':m.hr>=1.2?\'Hacim ortalamanın biraz üstünde.\':m.hr<=.6?\'Hacim ortalamanın altında (\'+f(m.hr,1)+\'×), hareketin güvenilirliği sınırlı olabilir.\':\'\');\n P.push(c2);\n let k2=\'\';if(Object.keys(m.sig).length)k2+=\'Son günlerde oluşan sinyaller: \'+sigTxt(m)+\'. \';\n if(m.p>=m.hi*.95)k2+=\'100 günlük zirvenin %\'+fx((1-m.p/m.hi)*100)+\' altında, yani zirveye yakın.\';else if(m.p<=m.lo*1.05)k2+=\'100 günlük dibe yakın (dipten %\'+fx((m.p/m.lo-1)*100)+\' yukarıda).\';\n if(k2)P.push(k2);\n let rk=\'\';if(m.liq<5e6)rk+=\'İşlem değeri düşük (günlük ortalama yaklaşık \'+f(m.liq/1e6,1)+\' mn ₺); küçük emirler bile fiyatı oynatabilir. \';if(Math.abs(m.d1)>=9)rk+=\'Günlük hareket tavan/taban civarında. \';\n if(rk)P.push(\'<b>Dikkat:</b> \'+rk);\n P.push(\'Teknik görünüm skoru: <b>\'+m.skor+\'/100</b> (\'+(m.skor>=65?\'güçlü\':m.skor>=45?\'orta\':\'zayıf\')+\').\');\n const e=EK[code],ek=e?[[\'panel\',\'🚦 Panel\'],[\'plan\',\'📋 İşlem planı\'],[\'ayrinti\',\'📐 Ayrıntılar\'],[\'temel\',\'🏦 Temel\']].filter(x=>e[x[0]]).map(x=>\'<details style="margin-top:8px"><summary style="cursor:pointer;font-weight:600">\'+x[1]+\'</summary><div style="white-space:pre-line;margin-top:6px">\'+e[x[0]]+\'</div></details>\').join(\'\'):\'\';\n return{baslik:b,renk,html:(e&&e.ozet?\'<div style="margin-bottom:6px">\'+e.ozet+\'</div>\':\'\')+ek+P.map(p=>\'<p style="margin:6px 0">\'+p+\'</p>\').join(\'\')+\'<p class="hint">Bu yorum yalnızca geçmiş fiyat ve hacimden otomatik üretilmiştir; yatırım tavsiyesi değildir.</p>\'}};\nconst any=[\'\',\'Fark etmez\'];\nconst F=[\n [\'cmf\',\'Para girişi (CMF 20 gün)\',[any,[\'+\',\'Pozitif (para girişi)\'],[\'-\',\'Negatif (para çıkışı)\']],(m,v)=>v==\'+\'?m.cmf>0:m.cmf<0],\n [\'trend\',\'Ana trend\',[any,[\'u\',\'Yükseliş\'],[\'d\',\'Düşüş\'],[\'m\',\'Kararsız\']],(m,v)=>m.trend==v],\n [\'rsi\',\'RSI (14)\',[any,[\'os\',\'30 altı (aşırı satım)\'],[\'lo\',\'30 – 50\'],[\'hi\',\'50 – 70\'],[\'ob\',\'70 üstü (aşırı alım)\']],(m,v)=>({os:m.rsi<30,lo:m.rsi>=30&&m.rsi<50,hi:m.rsi>=50&&m.rsi<70,ob:m.rsi>=70})[v]],\n [\'d5\',\'Son 5 gün\',[any,[\'u\',\'Yükselenler\'],[\'d\',\'Düşenler\']],(m,v)=>v==\'u\'?m.d5>0:m.d5<0],\n [\'vol\',\'Hacim (bugün / 20 gün ort.)\',[any,[\'1.5\',\'1,5 katı ve üstü\'],[\'2\',\'2 katı ve üstü\']],(m,v)=>m.hr>=+v],\n [\'liq\',\'Likidite (günlük ort. işlem)\',[any,[\'1\',\'En az 1 mn ₺\'],[\'5\',\'En az 5 mn ₺\'],[\'20\',\'En az 20 mn ₺\'],[\'100\',\'En az 100 mn ₺\']],(m,v)=>m.liq>=+v*1e6,\'1\'],\n [\'pos\',\'100 günlük konum\',[any,[\'top\',\'Tepeye yakın (%95 ve üstü)\'],[\'bot\',\'Dibe yakın (%5 içinde)\']],(m,v)=>v==\'top\'?m.p>=m.hi*.95:m.p<=m.lo*1.05],\n [\'sig\',\'Sinyal (yeni oluşanlar)\',[any,[\'any\',\'Herhangi bir sinyal var\'],[\'p50u\',\'Fiyat SMA50’yi yukarı kesti (5 gün)\'],[\'p50d\',\'Fiyat SMA50’yi aşağı kesti (5 gün)\'],[\'gc\',\'Altın kesişim (10 gün)\'],[\'dc\',\'Ölüm kesişimi (10 gün)\'],[\'b20\',\'20 günlük zirve kırılımı (3 gün)\'],[\'b20v\',\'Hacimli 20 günlük kırılım\'],[\'b50\',\'50 günlük zirve kırılımı (3 gün)\'],[\'rsiu\',\'RSI 30 altından toparlandı\'],[\'rsid\',\'RSI 70 üstünden geri çekildi\'],[\'top\',\'Toplanma şartları\']],(m,v)=>v==\'any\'?Object.keys(m.sig).length>0:v==\'top\'?m.cmf>.05&&m.rsi>=50&&m.rsi<=70&&m.p>m.s50&&!!m.sig.b20&&m.d20<=20&&m.liq>=1e6:!!m.sig[v]],\n [\'s200\',\'SMA200\',[any,[\'u\',\'Fiyat üstünde\'],[\'d\',\'Fiyat altında\']],(m,v)=>v==\'u\'?m.p>m.s200:m.p<m.s200],\n [\'model\',\'Tarama modeli / panel\',[any,[\'mom\',\'🚀 Momentum\'],[\'den\',\'⚖️ Dengeli\'],[\'GİR\',\'🟢 Panel: GİR\'],[\'HAZIRLAN\',\'🟡 Panel: HAZIRLAN\']],(m,v)=>{const e=EK[m.k];return !!e&&(e.m.includes(v)||e.g==v)}],\n [\'fav\',\'Liste\',[any,[\'1\',\'Sadece takip listem\']],(m,v)=>FAV.has(m.k)]\n];\nlet FAV=new Set(),SORT={key:\'skor\',dir:-1},LIM=300;\ntry{FAV=new Set(JSON.parse(localStorage.getItem(\'hp_takip\')||\'[]\'))}catch(e){}\nconst saveFav=()=>{try{localStorage.setItem(\'hp_takip\',JSON.stringify([...FAV]))}catch(e){}};\nconst S=[[\'skor-\',\'Skor: yüksekten düşüğe\'],[\'skor+\',\'Skor: düşükten yükseğe\'],[\'cmf-\',\'CMF: yüksekten düşüğe\'],[\'rsi+\',\'RSI: düşükten yükseğe\'],[\'rsi-\',\'RSI: yüksekten düşüğe\'],[\'d5-\',\'5 gün: en çok yükselen\'],[\'d5+\',\'5 gün: en çok düşen\'],[\'hr-\',\'Hacim oranı: yüksek\'],[\'liq-\',\'İşlem değeri: yüksek\'],[\'d1-\',\'Gün: en çok yükselen\'],[\'d1+\',\'Gün: en çok düşen\'],[\'k+\',\'Kod (A-Z)\']];\nconst opt=o=>\'<option value="\'+o[0]+\'">\'+o[1]+\'</option>\';\n$(\'tflt\').innerHTML=F.map(x=>\'<div><label for="f_\'+x[0]+\'">\'+x[1]+\'</label><select id="f_\'+x[0]+\'">\'+x[2].map(opt).join(\'\')+\'</select></div>\').join(\'\')\n +\'<div><label for="f_sort">Sırala</label><select id="f_sort">\'+S.map(opt).join(\'\')+\'</select></div>\';\nfunction reset(){F.forEach(x=>$(\'f_\'+x[0]).value=x[4]||\'\');SORT={key:\'skor\',dir:-1};LIM=300;$(\'f_sort\').value=\'skor-\'}\nconst PRE=[[\'En güçlü 20\',{},\'skor-\',20],[\'Para girişi + yükseliş\',{cmf:\'+\',trend:\'u\'},\'cmf-\'],[\'Hacimli kırılım\',{sig:\'b20v\'},\'hr-\'],[\'Dipten dönüş\',{sig:\'rsiu\',cmf:\'+\'},\'cmf-\'],[\'🧲 Toplanma\',{sig:\'top\'},\'cmf-\'],[\'🚀 Momentum\',{model:\'mom\'},\'skor-\'],[\'⚖️ Dengeli\',{model:\'den\'},\'skor-\'],[\'🟢 Panel: GİR\',{model:\'GİR\'},\'skor-\'],[\'📊 Günün yükselenleri\',{},\'d1-\',20],[\'📉 Günün düşenleri\',{},\'d1+\',20],[\'Zayıflayanlar\',{trend:\'d\',cmf:\'-\'},\'skor+\'],[\'Takip listem\',{fav:\'1\',liq:\'\'},\'skor-\']];\n$(\'tchips\').innerHTML=PRE.map((p,i)=>\'<button type="button" data-p="\'+i+\'">\'+p[0]+\'</button>\').join(\'\')+\'<button type="button" id="f_reset">Sıfırla</button>\';\nfunction setSort(v){SORT={key:v.slice(0,-1),dir:v.slice(-1)==\'-\'?-1:1}}\nconst tl=m=>m.trend==\'u\'?[\'Yükseliş\',\'up\']:m.trend==\'d\'?[\'Düşüş\',\'dn\']:[\'Karışık\',\'\'];\nlet CUR=[];\nfunction apply(){\n CUR=M.filter(m=>F.every(x=>{const v=$(\'f_\'+x[0]).value;return !v||x[3](m,v)}));\n const {key,dir}=SORT;CUR.sort((a,b)=>key==\'k\'?dir*a.k.localeCompare(b.k):key==\'trend\'?dir*(a.skor-b.skor):key==\'fav\'?dir*((FAV.has(a.k)?1:0)-(FAV.has(b.k)?1:0)):dir*(a[key]-b[key]));\n $(\'tcount\').textContent=\' · \'+CUR.length+\' / \'+M.length+\' hisse\'+(LIM<CUR.length?\' (ilk \'+LIM+\' gösteriliyor)\':\'\');\n $(\'ttb\').tBodies[0].innerHTML=CUR.slice(0,LIM).map(m=>{const t=tl(m),fv=FAV.has(m.k);return \'<tr tabindex="0" data-k="\'+m.k+\'"><td><span class="st\'+(fv?\' on\':\'\')+\'" data-f="\'+m.k+\'" role="button" aria-label="Takip listesi">\'+(fv?\'★\':\'☆\')+\'</span></td><td class="l k">\'+m.k+\'</td><td>\'+f(m.p)+\'</td><td class="\'+(m.d1<0?\'dn\':\'up\')+\'">\'+f(m.d1)+\'</td><td class="\'+(m.d5<0?\'dn\':\'up\')+\'">\'+f(m.d5)+\'</td><td>\'+f(m.rsi,0)+\'</td><td class="\'+(m.cmf<0?\'dn\':\'up\')+\'">\'+f(m.cmf)+\'</td><td>\'+f(m.hr)+\'×</td><td>\'+f(m.liq/1e6,1)+\'</td><td><b>\'+m.skor+\'</b></td><td class="\'+t[1]+\'">\'+t[0]+\'</td><td class="sg">\'+sigTxt(m)+\'</td></tr>\'}).join(\'\')\n  ||\'<tr><td colspan="12" style="text-align:center;color:var(--mu)">Bu filtrelerle hisse bulunamadı.</td></tr>\';\n}\nfunction open_(k){$(\'tin\').value=k;render();$(\'sum\').scrollIntoView({behavior:\'smooth\',block:\'start\'})}\n$(\'tflt\').addEventListener(\'change\',e=>{if(e.target.id==\'f_sort\')setSort(e.target.value);LIM=300;apply()});\n$(\'tchips\').addEventListener(\'click\',e=>{const b=e.target.closest(\'button\');if(!b)return;reset();if(b.id!=\'f_reset\'){const p=PRE[+b.dataset.p];Object.entries(p[1]).forEach(([k,v])=>$(\'f_\'+k).value=v);$(\'f_sort\').value=p[2];setSort(p[2]);LIM=p[3]||300}apply()});\ndocument.querySelector(\'#ttb thead\').addEventListener(\'click\',e=>{const th=e.target.closest(\'th[data-s]\');if(!th)return;const k=th.dataset.s;SORT=SORT.key==k?{key:k,dir:-SORT.dir}:{key:k,dir:k==\'k\'?1:-1};LIM=300;apply()});\nconst tb=$(\'ttb\').tBodies[0];\nconst go=e=>{const st=e.target.closest(\'[data-f]\');if(st){const k=st.dataset.f;FAV.has(k)?FAV.delete(k):FAV.add(k);saveFav();apply();return}const tr=e.target.closest(\'tr[data-k]\');if(tr)open_(tr.dataset.k)};\ntb.addEventListener(\'click\',go);tb.addEventListener(\'keydown\',e=>{if(e.key===\'Enter\')go(e)});\n$(\'csvb\').onclick=()=>{const q=v=>\'"\'+String(v).replace(/"/g,\'""\')+\'"\',n=(x,d=2)=>x.toFixed(d).replace(\'.\',\',\');\n const rows=[[\'Kod\',\'Fiyat\',\'Gün %\',\'5 gün %\',\'RSI\',\'CMF\',\'Hacim oranı\',\'İşlem mn TL\',\'Skor\',\'Ana trend\',\'Sinyaller\'].map(q).join(\';\')].concat(CUR.map(m=>[q(m.k),n(m.p),n(m.d1),n(m.d5),n(m.rsi,0),n(m.cmf),n(m.hr),n(m.liq/1e6,1),m.skor,q(tl(m)[0]),q(sigTxt(m))].join(\';\')));\n const a=document.createElement(\'a\');a.href=URL.createObjectURL(new Blob([\'\\uFEFF\'+rows.join(\'\\r\\n\')],{type:\'text/csv;charset=utf-8\'}));a.download=\'Tarama_\'+M[0].last+\'.csv\';document.body.appendChild(a);a.click();a.remove()};\n$(\'sgun\').textContent=M.map(m=>m.last).sort().pop();\nif(/^(localhost|127\\.0\\.0\\.1)$/.test(location.hostname))$(\'ph\').style.display=\'block\';\nreset();apply();\n})();\n'

HISSELER = ["AKBNK", "AKSEN", "ALARK", "ARCLK", "ASELS", "ASTOR", "BIMAS", "BRSAN", "CIMSA", "DOAS", "DOHOL", "EGEEN", "EKGYO", "ENJSA", "ENKAI", "EREGL", "FROTO", "GARAN", "GUBRF", "DUNYH", "A1CAP", "A1YEN", "ACSEL", "ADEL", "ADESE", "ADGYO", "AEFES", "AFYON", "AGESA", "AGHOL", "AGROT", "AGYO", "AHGAZ", "AHSGY", "AKCNS", "AKENR", "AKFGY", "AKFIS", "AKFYE", "AKGRT", "AKMGY", "AKSA", "AKSGY", "AKSUE", "AKYHO", "ALBRK", "ALCAR", "ALCTL", "ALFAS", "ALGYO", "ALKA", "ALKIM", "ALKLC", "ALTNY", "ALVES", "ANELE", "ANGEN", "ANHYT", "ANSGR", "APBDL", "APLIB", "ARASE", "ARDYZ", "ARENA", "ARFYE", "ARMGD", "ARSAN", "ARTMS", "ARZUM", "ASGYO", "ASUZU", "ATAGY", "ATAKP", "ATATP", "ATEKS", "ATLAS", "ATSYH", "AVGYO", "AVHOL", "AVOD", "AVPGY", "AVTUR", "AYCES", "AYDEM", "AYEN", "AYES", "AYGAZ", "AZTEK", "BAGFS", "BAHKM", "BAKAB", "BALAT", "BALSU", "BANVT", "BARMA", "BASCM", "BASGZ", "BAYRK", "BEGYO", "BERA", "BEYAZ", "BFREN", "BIENY", "BIGCH", "BIGEN", "BINBN", "BINHO", "BIOEN", "BIZIM", "BJKAS", "BKRGY", "BLCYT", "BMSCH", "BMSTL", "BNTAS", "BOBET", "BORLS", "BORSK", "BOSSA", "BRISA", "BRKO", "BRKSN", "BRKVY", "BRLSM", "BRMEN", "BRYAT", "BSOKE", "BTCIM", "BUCIM", "BULGS", "BURCE", "BURVA", "BVSAN", "BYDNR", "CANTE", "CASA", "CATES", "CCOLA", "CELHA", "CEMAS", "CEMTS", "CEMZY", "CEOEM", "CGCAM", "CLEBI", "CMBTN", "CMENT", "CONSE", "COSMO", "CRDFA", "CRFSA", "CUSAN", "CVKMD", "CWENE", "DAGI", "DAPGM", "DARDL", "DCTTR", "DENGE", "DERHL", "DERIM", "DESA", "DESPC", "DEVA", "DGATE", "DGGYO", "DGNMO", "DIRIT", "DITAS", "DMRGD", "DMSAS", "DNISI", "BIGTK", "DOCO", "DOFER", "DOGUB", "DOKTA", "DSTKF", "DURDO", "DURKN", "DYOBY", "DZGYO", "EBEBK", "ECILC", "ECZYT", "EDATA", "EDIP", "EFOR", "EGEGY", "EGEPO", "EGGUB", "EGPRO", "EGSER", "EKIZ", "EKOS", "EKSUN", "ELITE", "EMKEL", "EMNIS", "ENDAE", "ENERY", "ENSRI", "ENTRA", "EPLAS", "ERBOS", "ERCB", "ERSU", "ESCAR", "ESCOM", "ESEN", "ETILR", "ETYAT", "EUHOL", "EUKYO", "EUPWR", "EUREN", "EUYO", "EYGYO", "FADE", "FENER", "FLAP", "FMIZP", "FONET", "FORMT", "FORTE", "FRIGO", "FZLGY", "GARFA", "GEDIK", "GEDZA", "GENIL", "GENTS", "GEREL", "GESAN", "GIPTA", "GLBMD", "GLCVY", "GLRYH", "GLYHO", "GMTAS", "GOKNR", "GOLTS", "GOODY", "GOZDE", "GRNYO", "GRSEL", "GRTHO", "GSDDE", "GSDHO", "GSRAY", "GUNDG", "GWIND", "GZNMI", "HALKB", "HALKS", "HATEK", "HATSN", "HDFGS", "HEDEF", "HEKTS", "HKTM", "HLGYO", "HOROZ", "HRKET", "HTTBT", "HUBVC", "HUNER", "HURGZ", "ICBCT", "ICUGS", "IDGYO", "IEYHO", "IHAAS", "IHEVA", "IHGZT", "IHLAS", "IHLGM", "IHYAY", "IMASM", "INDES", "INFO", "INGRM", "INTEK", "INTEM", "INVEO", "INVES", "ISATR", "ISBIR", "ISBTR", "ISCTR", "ISDMR", "ISFIN", "ISGLK", "ISGSY", "ISGYO", "ISIST", "ISKPL", "ISKUR", "ISMEN", "ISSEN", "ISYAT", "IZENR", "IZFAS", "IZINV", "IZMDC", "JANTS", "KAPLM", "KAREL", "KARSN", "KARTN", "KATMR", "KAYSE", "KBORU", "KCAER", "KCHOL", "KENT", "KERVN", "KFEIN", "KGYO", "KIMMR", "KLGYO", "KLKIM", "KLMSN", "KLNMA", "KLRHO", "KLSER", "KLSYN", "KLYPV", "KMPUR", "KNFRT", "KOCMT", "KONKA", "KONTR", "KONYA", "KOPOL", "KORDS", "KOTON", "KRDMA", "KRDMB", "KRDMD", "KRGYO", "KRONT", "KRPLS", "KRSTL", "KRTEK", "KRVGD", "KSTUR", "KTLEV", "KTSKR", "KUTPO", "KUVVA", "KUYAS", "KZBGY", "KZGYO", "LIDER", "LIDFA", "LILAK", "LINK", "LKMNH", "LMKDC", "LOGO", "LRSHO", "LUKSK", "LYDHO", "LYDYE", "MAALT", "MACKO", "MAGEN", "MAKIM", "MAKTK", "MANAS", "MARBL", "MARTI", "MAVI", "MEDTR", "MEGAP", "MEGMT", "MEKAG", "MEPET", "MERCN", "MERIT", "MERKO", "METRO", "BLUME", "MGROS", "MHRGY", "MIATK", "MMCAS", "MNDRS", "MNDTR", "MOBTL", "MOGAN", "MOPAS", "MPARK", "MRGYO", "MRSHL", "MSGYO", "MTRKS", "MTRYO", "MZHLD", "NATEN", "NETAS", "NIBAS", "NTGAZ", "NTHOL", "NUGYO", "NUHCM", "OBAMS", "OBASE", "ODAS", "ODINE", "OFSYM", "ONCSM", "ONRYT", "OPTGY", "ORCAY", "ORGE", "ORMA", "ORZAX", "OSMEN", "OSTIM", "OTKAR", "OTTO", "OYAKC", "OYAYO", "OYLUM", "OYYAT", "OZATD", "OZGYO", "OZKGY", "OZRDN", "OZSUB", "OZYSR", "PAGYO", "PAMEL", "PAPIL", "PARSN", "PASEU", "PATEK", "PCILT", "PEKGY", "PENGD", "PENTA", "PETKM", "PETUN", "PGSUS", "PINSU", "PKART", "PKENT", "PLTUR", "PNLSN", "PNSUT", "POLHO", "POLTK", "PRDGS", "PRKAB", "PRKME", "PRZMA", "PSDTC", "PSGYO", "QNBFK", "QNBTR", "QTEMZ", "QUAGR", "RALYH", "RAYSG", "REEDR", "RGYAS", "RNPOL", "RODRG", "RTALB", "RUBNS", "RUZYE", "RYGYO", "RYSAS", "SAFKR", "SAHOL", "SAMAT", "SANEL", "SANFM", "SANKO", "SARKY", "SASA", "SAYAS", "SDTTR", "SEGMN", "SEGYO", "SEKFK", "SEKUR", "SELEC", "SELVA", "SERNT", "SEYKM", "SILVR", "SISE", "SKBNK", "SKTAS", "SKYLP", "SKYMD", "SMART", "SMRTG", "SMRVA", "SNGYO", "SNICA", "GATEG", "SNPAM", "SODSN", "SOKE", "SOKM", "SONME", "SRVGY", "SUMAS", "SUNTK", "SURGY", "SUWEN", "TABGD", "TARKM", "TATEN", "TATGD", "TAVHL", "TEHOL", "TBORG", "TCELL", "TCKRC", "TDGYO", "TEKTU", "TERA", "TEZOL", "TGSAS", "THYAO", "TKFEN", "TKNSA", "TLMAN", "TMPOL", "TMSN", "TNZTP", "TOASO", "TRCAS", "TRGYO", "TRHOL", "TRILC", "TSGYO", "TSKB", "TSPOR", "TTKOM", "TTRAK", "TUCLK", "TUKAS", "TUPRS", "TUREX", "TURGG", "TURSG", "UFUK", "ULAS", "ULKER", "ULUFA", "ULUSE", "ULUUN", "UMPAS", "UNLU", "USAK", "VAKBN", "VAKFN", "VAKKO", "VANGD", "VBTYZ", "VERTU", "VERUS", "VESBE", "VESTL", "VKFYO", "VKGYO", "VKING", "VRGYO", "VSNMD", "YAPRK", "YATAS", "YAYLA", "YBTAS", "YEOTK", "YESIL", "YGGYO", "YIGIT", "YKBNK", "YKSLN", "YONGA", "YUNSA", "YYAPI", "YYLGD", "ZEDUR", "ZELOT", "ZOREN", "ZRGYO", "MARMR", "MCARD", "GENKM", "AAGYO", "LXGYO", "SVGYO", "UCAYM", "NETCD", "MEYSU", "BESTE", "ATATR", "AKHAN", "ZGYO", "FRMPL", "ZERGY", "PAHOL", "VAKFA", "ECOGR", "DOFRB", "SOHOE", "BETAE", "EMPAE", "KARCL", "ENPRA", "EKDMR", "ORZAX", "GOLDA", "EKIM", "SARAE", "METEN", "ALBTN", "MASFN", "QUICK", "CITAS", "TKNKA", "KPEKS", "VEYAS", "BTC"]
SKIP = ["ALTIN", "ALTINS", "ALTINS1", "GLDTR", "GMSTR", "OPK30", "OPT25", "OPX30", "USDTR", "XAUUSD", "Z30EA", "Z30KE", "Z30KP", "ZGOLD", "ZPBDL", "ZPLIB", "ZPT10", "ZPX30", "ZRE20", "ZSR25", "ZTM25"]


BENIM_HTML = r'''<style>
.taze{display:flex;gap:6px 12px;align-items:center;flex-wrap:wrap;border:1px solid var(--line);border-left-width:5px;border-radius:8px;padding:8px 12px;margin:6px 0 10px;font-size:13px;background:var(--card)}
.taze.ok{border-left-color:var(--up)}.taze.warn{border-left-color:var(--ac)}.taze.off{border-left-color:var(--mu)}
.taze.bad{border-left-color:var(--dn);background:rgba(255,92,122,.12)}
.taze span{color:var(--mu)}.taze button{margin-left:auto;padding:4px 12px;font-size:13px}
.bh-sum{font-size:14px;margin:8px 0}.bh-warn{color:var(--ac);font-weight:600;margin:6px 0}
.bh-p{border:1px solid var(--line);border-radius:10px;padding:10px 12px;margin-top:8px}
.bh-h{display:flex;flex-wrap:wrap;gap:4px 12px;align-items:baseline;cursor:pointer}
.bh-h b{font-size:18px}.bh-m{font-size:13px;color:var(--mu);margin-top:4px}
.bhu{color:var(--up)}.bhd{color:var(--dn)}
.bh-lv{display:flex;flex-wrap:wrap;gap:6px;margin-top:8px}
.bh-lv span{font-size:12px;border:1px solid var(--line);border-radius:999px;padding:3px 10px;white-space:nowrap}
.bh-lv .near{border-color:var(--ac);color:var(--ac)}
.bh-lv .hit{background:var(--dn);border-color:var(--dn);color:#fff;font-weight:700}
.bh-lv .hit.g{background:var(--up);border-color:var(--up);color:#06231a}
#bht{width:100%;min-height:150px;font:14px/1.5 ui-monospace,Consolas,monospace;background:var(--bg);color:var(--tx);border:1px solid var(--line);border-radius:8px;padding:8px;margin-top:8px}
.bh-btns{display:flex;gap:8px;flex-wrap:wrap;margin-top:8px}
</style>
<details class="card" open id="bhc"><summary style="cursor:pointer;font-weight:600">Benim hisselerim<span id="bhn" style="color:var(--mu);font-weight:400"></span></summary>
<div id="bh"></div>
<div class="bh-btns"><button id="bhe" type="button">Düzenle</button></div>
<div id="bhx" style="display:none">
<textarea id="bht" spellcheck="false" placeholder="Her satır bir hisse:&#10;KOD LOT MALİYET | Etiket Fiyat | Etiket Fiyat&#10;&#10;Örnek:&#10;ABCDE 1000 12,50 | Stop 10,80 | Satış 15 | Satış 17,5"></textarea>
<div class="bh-btns"><button id="bhs" type="button">Kaydet</button><button id="bhk" type="button">Metni kopyala</button><span id="bhm" class="hint" style="align-self:center"></span></div>
</div>
<p class="hint">Bilgiler yalnızca bu cihazın tarayıcısında saklanır, sayfaya ya da GitHub’a gönderilmez. Telefonda ve bilgisayarda ayrı girilir; “Metni kopyala” ile birinden diğerine taşıyabilirsin. Etiketi “Stop/Destek/Zarar” ile başlayan seviyeler fiyat altına inince, diğerleri (Satış/Hedef…) fiyat üstüne çıkınca işaretlenir. Planın kapanış bazlıysa gün içi fiyat geçici olabilir. Yatırım tavsiyesi değildir.</p></details>
'''
BENIM_JS = r'''(function(){
const el=$('taze'),TS=+el.dataset.ts,pad=n=>String(n).padStart(2,'0'),H=3600000;
const trd=ms=>new Date(ms+3*H);
function ago(ms){const m=Math.round(ms/60000);if(m<1)return 'az önce';if(m<60)return m+' dk önce';const h=Math.floor(m/60);return h<48?h+' sa '+(m%60)+' dk önce':Math.floor(h/24)+' gün önce'}
function upd(){
 const now=Date.now(),age=now-TS,t=trd(now),wd=t.getUTCDay(),mn=t.getUTCHours()*60+t.getUTCMinutes(),open=wd>=1&&wd<=5&&mn>=645&&mn<=1110;
 const last=($('sgun').textContent||'').trim(),today=t.toISOString().slice(0,10),u=trd(TS);
 let cls,msg;
 if(open){
  if(age<=75*60000){cls='ok';msg='Veri güncel'}else if(age<=150*60000){cls='warn';msg='Veri gecikmiş olabilir'}else{cls='bad';msg='Veri eski! Karar vermeden önce fiyatı başka kaynaktan doğrula'}
  if(cls=='ok'&&last&&last!==today){cls='warn';msg='Bugünün mumu yok (tatil ya da veri gecikmesi olabilir)'}
 }else if(age>80*H){cls='bad';msg='Otomatik güncelleme durmuş olabilir'}else{cls='off';msg='Borsa kapalı'}
 el.className='taze '+cls;document.body.classList.toggle('eski',cls=='warn'||cls=='bad');
 el.innerHTML='<b>'+msg+'</b><span>Son güncelleme: '+pad(u.getUTCDate())+'.'+pad(u.getUTCMonth()+1)+' '+pad(u.getUTCHours())+':'+pad(u.getUTCMinutes())+' ('+ago(age)+') · fiyatlar yaklaşık 15 dk gecikmeli</span><button type="button" id="yen">Yenile</button>';
}
el.onclick=e=>{if(e.target.id=='yen')location.href=location.pathname+'?t='+Date.now()};
upd();setInterval(upd,60000);document.addEventListener('visibilitychange',()=>{if(!document.hidden)upd()});
})();
(function(){
const KEY='benim_v1',box=$('bh');
const nf=(x,d=2)=>x.toLocaleString('tr-TR',{minimumFractionDigits:d,maximumFractionDigits:d});
const sg=(x,d=2)=>(x>0?'+':x<0?'−':'')+nf(Math.abs(x),d);
const esc=s=>String(s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const numP=s=>{s=String(s).trim();return s.includes(',')?parseFloat(s.replace(/\./g,'').replace(',','.')):parseFloat(s)};
const lotP=s=>parseInt(String(s).replace(/[.,\s]/g,''),10);
let txt='';try{txt=localStorage.getItem(KEY)||''}catch(e){}
function parse(t){
 const out=[],err=[];
 t.split(/\r?\n/).forEach((ln,i)=>{
  ln=ln.trim();if(!ln||ln[0]=='#')return;
  const parts=ln.split('|').map(x=>x.trim()),h=parts[0].split(/\s+/);
  const k=(h[0]||'').toUpperCase(),lot=lotP(h[1]),mal=numP(h[2]);
  if(!k||!(lot>0)||!(mal>0)){err.push((i+1)+'. satır anlaşılmadı: '+ln);return}
  const lv=[];
  parts.slice(1).forEach(p=>{const w=p.split(/\s+/),pr=numP(w.pop()),a=w.join(' ')||'Seviye';if(pr>0)lv.push({a:a,p:pr});else if(p)err.push((i+1)+'. satırda seviye anlaşılmadı: '+p)});
  lv.sort((x,y)=>x.p-y.p);
  out.push({k:k,lot:lot,mal:mal,lv:lv});
 });
 return {out:out,err:err};
}
function draw(){
 const {out,err}=parse(txt);
 $('bhn').textContent=out.length?' · '+out.length+' pozisyon':'';
 if(!out.length){box.innerHTML='<p class="hint">Henüz pozisyon girilmedi. “Düzenle”ye bas, her hisse için bir satır yaz: <b>KOD LOT MALİYET | Etiket Fiyat | …</b></p>';return}
 let tv=0,tc=0;
 const R=out.map(o=>{const d=DATA[o.k],sk=(typeof SONK!='undefined')&&SONK[o.k];let p,pc,kisa=false;if(d){const N=d.length;p=d[N-1][4];pc=d[N-2]?d[N-2][4]:p}else if(sk){p=sk[1][1];pc=sk[0][1];kisa=true}else return {o:o};const val=p*o.lot,cost=o.mal*o.lot;tv+=val;tc+=cost;return {o:o,p:p,day:(p/pc-1)*100,val:val,cost:cost,kisa:kisa}});
 let h='',mx=null;
 R.forEach(r=>{if(r.val&&(!mx||r.val>mx.val))mx=r});
 const pl=tv-tc;
 h+='<div class="bh-sum">Toplam değer <b>'+nf(tv,0)+' ₺</b> · maliyet '+nf(tc,0)+' ₺ · K/Z <b class="'+(pl<0?'bhd':'bhu')+'">'+sg(pl,0)+' ₺ ('+sg(tc?pl/tc*100:0,1)+'%)</b></div>';
 if(mx&&tv&&mx.val/tv>0.4)h+='<div class="bh-warn">⚠ Yoğunlaşma: '+esc(mx.o.k)+' girilen pozisyonların %'+nf(mx.val/tv*100,0)+'’i</div>';
 R.forEach(r=>{
  const o=r.o;
  if(!r.p){h+='<div class="bh-p"><b>'+esc(o.k)+'</b> <span class="hint">veri bulunamadı (kod yanlış ya da listede yok)</span></div>';return}
  const pp=r.val-r.cost,cl=pp<0?'bhd':'bhu',dc=r.day<0?'bhd':'bhu';
  h+='<div class="bh-p"><div class="bh-h"'+(r.kisa?'':' data-k="'+esc(o.k)+'"')+'><b>'+esc(o.k)+'</b><span style="font-size:18px">'+nf(r.p)+' ₺</span><span class="'+dc+'">'+sg(r.day)+'%</span></div>';
  h+='<div class="bh-m">'+nf(o.lot,0)+' lot · maliyet '+nf(o.mal)+' · K/Z <b class="'+cl+'">'+sg(pp,0)+' ₺ ('+sg((r.p/o.mal-1)*100,1)+'%)</b> · tutar '+nf(r.val,0)+' ₺ · pay %'+nf(tv?r.val/tv*100:0,0)+(r.kisa?' · <i>yeni halka arz: grafik/analiz yok, sadece fiyat</i>':'')+'</div>';
  if(o.lv.length){h+='<div class="bh-lv">'+o.lv.map(L=>{
   const dist=(L.p/r.p-1)*100,stop=/^(stop|destek|zarar|kes)/i.test(L.a),hit=stop?r.p<=L.p:r.p>=L.p,near=!hit&&Math.abs(dist)<=3;
   return '<span class="'+(hit?'hit'+(stop?'':' g'):near?'near':'')+'">'+esc(L.a)+' '+nf(L.p)+' · '+(hit?(stop?'TETİKLENDİ':'ULAŞILDI'):sg(dist,1)+'%')+'</span>'}).join('')+'</div>'}
  h+='</div>';
 });
 if(err.length)h+='<p class="bh-warn">'+err.map(esc).join('<br>')+'</p>';
 box.innerHTML=h;
}
box.addEventListener('click',e=>{const t=e.target.closest('.bh-h');if(!t)return;$('tin').value=t.dataset.k;render();$('sum').scrollIntoView({behavior:'smooth',block:'start'})});
$('bhe').onclick=()=>{const x=$('bhx');const on=x.style.display=='none';x.style.display=on?'block':'none';if(on)$('bht').value=txt;$('bhe').textContent=on?'Kapat':'Düzenle'};
$('bhs').onclick=()=>{txt=$('bht').value;let ok=true;try{localStorage.setItem(KEY,txt)}catch(e){ok=false}$('bhm').textContent=ok?'Kaydedildi':'Tarayıcı kaydetmeye izin vermiyor (özel sekme olabilir)';draw()};
$('bhk').onclick=()=>{const t=$('bht');t.select();let ok=false;try{ok=document.execCommand('copy')}catch(e){}if(!ok&&navigator.clipboard)navigator.clipboard.writeText(t.value);$('bhm').textContent='Kopyalandı'};
draw();
})();
'''

def lan_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "BILGISAYAR-IP"

def bos_port():
    for p in range(8765, 8790):
        s = socket.socket()
        try:
            s.bind(("0.0.0.0", p))
            s.close()
            return p
        except OSError:
            s.close()
    return 8765

def png(boyut):
    s = boyut
    rows = [bytearray(bytes((10, 18, 32)) * s) for _ in range(s)]
    def rect(x0, y0, x1, y1, col):
        a, b = int(x0 * s), int(x1 * s)
        for y in range(int(y0 * s), int(y1 * s)):
            rows[y][a * 3:b * 3] = bytes(col) * (b - a)
    yesil, kirmizi = (47, 212, 163), (255, 92, 122)
    for cx, (w0, w1, b0, b1), col in ((0.24, (0.55, 0.9, 0.62, 0.82), yesil), (0.5, (0.2, 0.7, 0.3, 0.58), kirmizi), (0.76, (0.12, 0.6, 0.2, 0.5), yesil)):
        rect(cx - 0.012, w0 - 0.05, cx + 0.012, w1 + 0.03, col)
        rect(cx - 0.07, b0, cx + 0.07, b1, col)
    raw = b"".join(b"\x00" + bytes(r) for r in rows)
    def chunk(k, d):
        c = struct.pack(">I", len(d)) + k + d
        return c + struct.pack(">I", zlib.crc32(k + d) & 0xffffffff)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", s, s, 8, 2, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b"")

def yaz_pwa(klasor):
    (klasor / "icon-192.png").write_bytes(png(192))
    (klasor / "icon-512.png").write_bytes(png(512))
    (klasor / "manifest.json").write_text(json.dumps({
        "name": "Hisse Panosu", "short_name": "Hisse Panosu", "start_url": "./index.html", "display": "standalone",
        "background_color": "#0a1220", "theme_color": "#0a1220",
        "icons": [{"src": "icon-192.png", "sizes": "192x192", "type": "image/png"},
                  {"src": "icon-512.png", "sizes": "512x512", "type": "image/png"}]}), encoding="utf-8")

class Sessiz(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass

def sunucu_baslat(klasor, port):
    try:
        srv = http.server.ThreadingHTTPServer(("0.0.0.0", port), functools.partial(Sessiz, directory=str(klasor)))
    except OSError as e:
        print("Sunucu baslatilamadi (%s). Dosyayi dogrudan aciyorum." % e)
        webbrowser.open((klasor / "Hisse-Panosu-gercek.html").as_uri())
        return
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    ip = lan_ip()
    print("\n==============================================================")
    print(" BILGISAYARDA : http://localhost:%d" % port)
    print(" TELEFONDAN   : http://%s:%d   (ayni Wi-Fi'ye bagliyken)" % (ip, port))
    print(" Telefon icin bu pencere ACIK kalmali. Windows guvenlik duvari sorarsa")
    print(" 'Ozel aglar'a izin ver' de.")
    print("==============================================================")
    webbrowser.open("http://localhost:%d/index.html" % port)

def temizle(L):
    out = []
    for t in L:
        t = t.upper().replace(".IS", "")
        if re.fullmatch(r"[A-Z0-9]{3,6}", t) and not t.startswith("X") and t not in SKIP and t not in out:
            out.append(t)
    return out

def cek(t):
    son_hata = "bilinmiyor"
    for deneme in range(3):
        for host in ("query1", "query2"):
            url = "https://%s.finance.yahoo.com/v8/finance/chart/%s.IS?range=2y&interval=1d&includeAdjustedClose=false" % (host, t)
            try:
                req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120 Safari/537.36", "Accept": "application/json"})
                d = json.loads(urllib.request.urlopen(req, timeout=20).read().decode("utf-8"))
                r = d["chart"]["result"][0]
                off = r["meta"].get("gmtoffset", 0)
                q = r["indicators"]["quote"][0]
                rows = []
                for i, ts in enumerate(r["timestamp"]):
                    o, h, l, c, v = q["open"][i], q["high"][i], q["low"][i], q["close"][i], q["volume"][i]
                    if None in (o, h, l, c):
                        continue
                    gun = datetime.datetime.utcfromtimestamp(ts + off).strftime("%Y-%m-%d")
                    rows.append([gun, round(o, 2), round(h, 2), round(l, 2), round(c, 2), int(v or 0)])
                # Yahoo son gunun mumunu bazen bos verir: botla ayni sekilde anlik fiyattan tamamla
                m = r["meta"]
                fiyat, zaman = m.get("regularMarketPrice"), m.get("regularMarketTime")
                if rows and fiyat and zaman:
                    gun = datetime.datetime.utcfromtimestamp(zaman + off).strftime("%Y-%m-%d")
                    if gun > rows[-1][0]:
                        onceki = rows[-1][4]
                        rows.append([gun, onceki, round(m.get("regularMarketDayHigh") or max(onceki, fiyat), 2),
                                     round(m.get("regularMarketDayLow") or min(onceki, fiyat), 2), round(fiyat, 2),
                                     int(m.get("regularMarketVolume") or 0)])
                if len(rows) < 300:
                    if len(rows) >= 2:
                        KISA[t] = [[rows[-2][0], rows[-2][4]], [rows[-1][0], rows[-1][4]]]
                    return t, None, "yeterli gecmis yok (%d gun)" % len(rows)
                rows = rows[-330:]
                return t, rows, "son kapanis %s (%s)" % (rows[-1][4], rows[-1][0])
            except urllib.error.HTTPError as e:
                son_hata = "HTTP %s" % e.code
                if e.code == 404:
                    return t, None, "HTTP 404 (Yahoo'da yok)"
            except Exception as e:
                son_hata = "%s" % e
        time.sleep(2 * (deneme + 1))
    return t, None, "hata: " + son_hata

KISA = {}   # 300 gunden kisa gecmisli hisseler (yeni halka arz): sadece son 2 kapanis
BUILD = "--build" in sys.argv
if BUILD:
    sys.argv.remove("--build")

def tg_gonder(tok, chat, metin):
    veri = urllib.parse.urlencode({"chat_id": chat, "text": metin}).encode()
    req = urllib.request.Request("https://api.telegram.org/bot%s/sendMessage" % tok, data=veri)
    urllib.request.urlopen(req, timeout=20).read()

def telegram_bildir(klasor, secili):
    """Telegram bilgileri ve seviyeler GitHub Secrets'tan (ortam degiskeni) okunur; dosyada token/seviye YOK.
    Loglar herkese acik oldugu icin rakam/seviye yazdirilmaz."""
    tok, chat = os.environ.get("TELEGRAM_TOKEN", "").strip(), os.environ.get("TELEGRAM_CHAT_ID", "").strip()
    sev = os.environ.get("SEVIYELER", "")
    if not (tok and chat):
        return
    bugun = (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=3)).strftime("%Y-%m-%d")
    durum_dosya = klasor / "bildirim_durum.json"
    try:
        durum = json.loads(durum_dosya.read_text(encoding="utf-8"))
    except Exception:
        durum = {}
    durum = {k: v for k, v in durum.items() if v == bugun}   # sadece bugunku kayitlar kalsin
    gonderilen = 0
    try:
        if os.environ.get("GITHUB_EVENT_NAME") == "workflow_dispatch":
            tg_gonder(tok, chat, "Hisse Panosu: Telegram baglantisi calisiyor.")
            gonderilen += 1
        for ln in sev.splitlines():
            ln = ln.strip()
            if not ln or ln[0] == "#":
                continue
            parca = [x.strip() for x in ln.split("|")]
            kod = (parca[0].split() or [""])[0].upper()
            rows = secili.get(kod)
            if rows:
                fiyat = rows[-1][4]
            elif kod in KISA:
                fiyat = KISA[kod][1][1]
            else:
                continue
            for sv in parca[1:]:
                w = sv.split()
                if len(w) < 1:
                    continue
                try:
                    hedef = float(w[-1].replace(".", "").replace(",", ".") if "," in w[-1] else w[-1])
                except ValueError:
                    continue
                etiket = " ".join(w[:-1]) or "Seviye"
                stop = re.match(r"(?i)(stop|destek|zarar|kes)", etiket) is not None
                vurdu = fiyat <= hedef if stop else fiyat >= hedef
                if not vurdu:
                    continue
                anahtar = hashlib.sha1(("%s|%s|%s" % (kod, etiket, hedef)).encode()).hexdigest()[:16]
                if anahtar in durum:
                    continue
                f = lambda x: ("%.2f" % x).replace(".", ",")
                ok = "\U0001F534" if stop else "\U0001F7E2"
                if stop:
                    metin = "%s %s: %s seviyesinin (%s) altına inildi. Son fiyat %s." % (ok, kod, etiket, f(hedef), f(fiyat))
                else:
                    metin = "%s %s: %s seviyesine (%s) ulaşıldı. Son fiyat %s." % (ok, kod, etiket, f(hedef), f(fiyat))
                metin += "\nFiyat yaklaşık 15 dk gecikmeli. Planın kapanış bazlıysa gün sonu kapanışına bak. Yatırım tavsiyesi değildir."
                tg_gonder(tok, chat, metin)
                durum[anahtar] = bugun
                gonderilen += 1
    except Exception as e:
        print("Telegram bildirimi gonderilemedi: %s" % type(e).__name__)
    finally:
        try:
            durum_dosya.write_text(json.dumps(durum), encoding="utf-8")
        except Exception:
            pass
    print("Telegram: %d mesaj gonderildi." % gonderilen)

def _sma(x, n, i):
    return sum(x[i - n + 1:i + 1]) / n

def _rsi(c, n=14):
    if len(c) < n + 2:
        return None
    g = l = 0.0
    for i in range(1, n + 1):
        d = c[i] - c[i - 1]
        g += max(d, 0); l += max(-d, 0)
    g /= n; l /= n
    for i in range(n + 1, len(c)):
        d = c[i] - c[i - 1]
        g = (g * (n - 1) + max(d, 0)) / n; l = (l * (n - 1) + max(-d, 0)) / n
    return 100.0 if l == 0 else 100 - 100 / (1 + g / l)

def tarama_bildir(klasor, secili):
    """Gun sonu (kapanis sonrasi) aday listesi: 20/50 gunluk ortalamayi yukari kesen + para girisi (CMF>0) + hacim artisi olan hisseler.
    Alim sinyali DEGILDIR; gecmis testte tutarli ustunluk gostermedi. Telegram bilgileri Secrets'tan gelir."""
    tok, chat = os.environ.get("TELEGRAM_TOKEN", "").strip(), os.environ.get("TELEGRAM_CHAT_ID", "").strip()
    if not (tok and chat):
        return
    test = os.environ.get("GITHUB_EVENT_NAME") == "workflow_dispatch"
    tr = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=3)
    bugun = tr.strftime("%Y-%m-%d")
    if not test:
        if tr.weekday() > 4 or tr.hour * 60 + tr.minute < 18 * 60 + 20:
            return   # sadece kapanistan sonra, hafta ici
    durum_dosya = klasor / "bildirim_durum.json"
    try:
        durum = json.loads(durum_dosya.read_text(encoding="utf-8"))
    except Exception:
        durum = {}
    durum = {k: v for k, v in durum.items() if v == bugun}
    anahtar = "tarama|" + bugun
    if anahtar in durum and not test:
        return
    adaylar, ustu50, toplam = [], 0, 0
    sonun = max((r[-1][0] for r in secili.values()), default="")
    if not test and sonun != bugun:
        return   # bugunun mumu yok (tatil ya da veri gecikmesi)
    for kod, rows in secili.items():
        if len(rows) < 201 or rows[-1][0] != sonun:
            continue
        c = [r[4] for r in rows]; h = [r[2] for r in rows]; l = [r[3] for r in rows]; v = [r[5] for r in rows]
        i = len(c) - 1
        s20, s50, s200 = _sma(c, 20, i), _sma(c, 50, i), _sma(c, 200, i)
        toplam += 1
        if c[i] > s50:
            ustu50 += 1
        if sum(c[j] * v[j] for j in range(i - 20, i)) / 20 < 5e6:
            continue   # islem hacmi dusuk
        va = sum(v[i - 20:i]) / 20
        if va <= 0:
            continue
        mm = vv = 0.0
        for j in range(i - 19, i + 1):
            R = (h[j] - l[j]) or 1e-9
            mm += ((c[j] - l[j]) - (h[j] - c[j])) / R * v[j]; vv += v[j]
        cmf = mm / vv if vv else 0
        hr = v[i] / va
        rs = _rsi(c)
        k20 = c[i - 1] <= _sma(c, 20, i - 1) and c[i] > s20
        k50 = c[i - 1] <= _sma(c, 50, i - 1) and c[i] > s50
        if not (k20 or k50) or cmf <= 0.05 or hr < 1.2 or rs is None or rs >= 75:
            continue
        trend = c[i] > s200 and s50 > s200
        adaylar.append(dict(kod=kod, p=c[i], gun=(c[i] / c[i - 1] - 1) * 100, k="20+50" if (k20 and k50) else "20" if k20 else "50",
                            cmf=cmf, hr=hr, trend=trend, skor=(2 if trend else 0) + min(hr, 3) + cmf * 5))
    adaylar.sort(key=lambda a: -a["skor"])
    f = lambda x, d=2: ("%.*f" % (d, x)).replace(".", ",")
    gen = (ustu50 / toplam * 100) if toplam else 0
    satirlar = ["\U0001F4CA Gün sonu aday listesi (%s)" % tr.strftime("%d.%m"),
                "Piyasa genişliği: hisselerin %%%d'i 50 günlüğün üstünde%s." % (round(gen), " (zayıf piyasa, sinyaller daha az güvenilir)" if gen < 35 else "")]
    if adaylar:
        satirlar.append("20/50 günlüğü yukarı kesen + para girişi + hacim artışı:")
        for a in adaylar[:8]:
            satirlar.append("%s%s %s · %s ₺ (%s%%) · SMA%s · CMF %s · hacim %s×" % (
                "\u2B06\uFE0F" if a["trend"] else "\u25AB\uFE0F", "", a["kod"], f(a["p"]), ("+" if a["gun"] >= 0 else "") + f(a["gun"], 1), a["k"], f(a["cmf"]), f(a["hr"], 1)))
        satirlar.append("\u2B06\uFE0F = uzun vadeli trend de yukarı. Toplam %d aday." % len(adaylar))
    else:
        satirlar.append("Bugün koşulları sağlayan aday yok.")
    satirlar.append("Alım sinyali değildir. Geçmiş testte bu tür sinyaller piyasadan tutarlı biçimde iyi çıkmadı; yatırım tavsiyesi değildir.")
    try:
        tg_gonder(tok, chat, "\n".join(satirlar))
        durum[anahtar] = bugun
        durum_dosya.write_text(json.dumps(durum), encoding="utf-8")
        print("Telegram tarama: %d aday listelendi." % min(len(adaylar), 8))
    except Exception as e:
        print("Telegram tarama gonderilemedi: %s" % type(e).__name__)

def main():
    klasor = pathlib.Path(__file__).resolve().parent
    ek = klasor / "hisseler.txt"
    if sys.argv[1:]:
        liste = temizle(sys.argv[1:])
    elif ek.exists():
        liste = temizle(re.split(r"[\s,;]+", ek.read_text(encoding="utf-8", errors="ignore")))
    else:
        liste = list(HISSELER)
    bugun = datetime.date.today().isoformat()
    cache = klasor / "veri_cache.json"
    veri, yok = {}, set()
    if cache.exists():
        try:
            c = json.loads(cache.read_text(encoding="utf-8"))
            if c.get("tarih") == bugun and time.time() - cache.stat().st_mtime < 1800:
                veri, yok = c.get("veri", {}), set(c.get("yok", []))
                KISA.update(c.get("kisa", {}))
        except Exception:
            pass
    eksik = [t for t in liste if t not in veri and t not in yok]
    print("%d hisse listede, %d tanesi cekilecek (gerisi bugunden kayitli)." % (len(liste), len(eksik)))
    if eksik:
        print("Ilk seferde birkac dakika surebilir, pencereyi kapatma...")
    hatalar, sayac = [], 0
    try:
        with ThreadPoolExecutor(4) as ex:
            for t, rows, msg in ex.map(cek, eksik):
                sayac += 1
                if rows:
                    veri[t] = rows
                else:
                    hatalar.append(t + ": " + msg)
                    if msg.startswith("yeterli") or "404" in msg:
                        yok.add(t)
                if sayac % 25 == 0 or sayac == len(eksik):
                    print("  %d/%d islendi, %d basarili" % (sayac, len(eksik), len([x for x in liste if x in veri])))
    finally:
        cache.write_text(json.dumps({"tarih": bugun, "veri": veri, "yok": sorted(yok), "kisa": KISA}), encoding="utf-8")
    if hatalar:
        print("\nVeri alinamayan %d kod (hisse olmayan fon/sertifika olabilir). Ilk 8:" % len(hatalar))
        for h in hatalar[:8]:
            print("  YOK  " + h)
    secili = {t: veri[t] for t in liste if t in veri}
    if not secili:
        raise SystemExit("Hic veri alinamadi. Yukaridaki YOK satirlarindaki hata mesajini (HTTP kodu vb.) bana gonder.")

    try:
        import pano_ek
        ek_veri = pano_ek.hesapla(secili)
    except Exception as e:
        print("Panel bolumu eklenemedi: %s %s" % (type(e).__name__, e))
        ek_veri = {}
    html = TEMPLATE
    bas, son = html.index("function gen(code){"), html.index("const sma=")
    html = html[:bas] + ("const SONK=" + json.dumps({t: KISA[t] for t in liste if t in KISA and t not in secili}, separators=(",", ":")) + ";\n"
        "const EK=" + json.dumps(ek_veri, ensure_ascii=False).replace("</s", "<\\/s") + ";\n"
        "const DATA=" + json.dumps(secili, separators=(",", ":")) + ";\n"
        "function gen(code){return DATA[code].map(r=>({t:new Date(r[0]),o:r[1],h:r[2],l:r[3],c:r[4],v:r[5]}))}\n") + html[son:]
    html = html.replace("const code=($('tin').value||'SISE').toUpperCase();$('tk').textContent=code;",
        "let code=($('tin').value||'').toUpperCase().trim();if(!DATA[code])code=DATA.SISE?'SISE':Object.keys(DATA)[0];$('tin').value=code;$('tk').textContent=code;")
    sec = "".join("<option value=\"%s\">" % t for t in sorted(secili))
    html = re.sub(r'<input id="tin"[^>]*>', lambda m: '<input id="tin" value="SISE" maxlength="6" list="hl" autocomplete="off" aria-label="Hisse kodu" title="Kodu yaz ya da listeden sec"><datalist id="hl">%s</datalist>' % sec, html)
    html = html.replace("$('go').onclick=render;", "$('go').onclick=render;$('tin').onchange=render;$('tin').onfocus=e=>e.target.select();")
    html = html.replace(">Yeniden üret<", ">Göster<")
    not_ = ('<p class="note">Veriler Yahoo Finance (yfinance değil, doğrudan Yahoo) kaynaklıdır; gecikmeli veya eksik olabilir, resmi kaynak değildir. '
            'Eğitim amaçlıdır, yatırım tavsiyesi değildir.</p>')
    html = re.sub(r'<p class="note">.*?</p>', lambda m: not_, html, flags=re.S)

    html = html.replace('</head>', '<style>.bayat{display:none;color:#e11d48;font-weight:700}body.eski .bayat{display:inline}</style></head>', 1)
    port = bos_port()
    telefon = ("Telefondan aç: aynı Wi-Fi’deyken Edge’de <b>http://%s:%d</b> adresini yaz, sonra menüden “Ana ekrana ekle” de. Bu pencere (siyah ekran) açık kalmalı." % (lan_ip(), port))
    tr_simdi = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=3)   # Turkiye saati (sunucu UTC olsa da)
    ts_ms = int(time.time() * 1000)
    tarama_html = TARAMA_HTML.replace("__ZAMAN__", tr_simdi.strftime("%d.%m.%Y %H:%M")).replace("__TELEFON__", telefon)
    tarama_html = tarama_html.replace('<p class="hint" id="gun">', '<div id="taze" class="taze" data-ts="%d"></div><p class="hint" id="gun">' % ts_ms, 1)
    tarama_html = tarama_html.replace('<details class="card" open><summary style="cursor:pointer;font-weight:600">Hisse taraması', BENIM_HTML + '<details class="card" open><summary style="cursor:pointer;font-weight:600">Hisse taraması', 1)
    html = html.replace('<div class="card"><h2>Yorum</h2>', tarama_html + '<div class="card"><h2>Yorum</h2>', 1)
    hesap_kutusu = '<details class="card" open><summary style="cursor:pointer;font-weight:600">🧮 Adet hesaplayıcı</summary>\n<p style="display:flex;flex-wrap:wrap;gap:8px">\n<label>Alış <input id="h_al" inputmode="decimal" size="7"></label>\n<label>Zarar kes <input id="h_st" inputmode="decimal" size="7"></label>\n<label>Hedef <input id="h_hd" inputmode="decimal" size="7"></label>\n<label>En fazla kayıp TL <input id="h_rk" inputmode="decimal" size="7" value="2000"></label>\n<label>Hisse başı sınır TL <input id="h_sn" inputmode="decimal" size="8" value="40000"></label></p>\n<p id="h_so">Alış ve zarar kes fiyatını yazın.</p>\n<p class="hint">Komisyon hariçtir. Taban ya da boşlukta zarar kes fiyatından satılamayabilir.</p></details>\n<script>\n(function(){\nconst g=id=>document.getElementById(id);\nconst oku=id=>{let t=g(id).value.trim();if(t.includes(\',\'))t=t.replace(/\\./g,\'\').replace(\',\',\'.\');return parseFloat(t)};\nconst tl=x=>x.toLocaleString(\'tr-TR\',{maximumFractionDigits:0});\nfunction hesap(){\n const al=oku(\'h_al\'),st=oku(\'h_st\'),hd=oku(\'h_hd\'),rk=oku(\'h_rk\'),sn=oku(\'h_sn\'),so=g(\'h_so\');\n if(!(al>0&&st>0&&rk>0&&sn>0)){so.textContent=\'Alış ve zarar kes fiyatını yazın.\';return}\n if(st>=al){so.textContent=\'Zarar kes, alış fiyatının altında olmalı.\';return}\n const r=Math.floor(rk/(al-st)+1e-9),s=Math.floor(sn/al+1e-9),n=Math.min(r,s);\n let m=\'<b>\'+tl(n)+\' adet</b> · tutar \'+tl(n*al)+\' TL · zarar keste kayıp \'+tl(n*(al-st))+\' TL\'+(s<r?\' (hisse başı sınır belirledi)\':\'\');\n if(hd>al){const o=(hd-al)/(al-st);m+=\'<br>Hedefte kazanç \'+tl(n*(hd-al))+\' TL · 1 TL riske \'+o.toLocaleString(\'tr-TR\',{maximumFractionDigits:1})+\' TL kazanç\'+(o<1.5?\' <b>⚠️ zayıf oran</b>\':\'\')}\n so.innerHTML=m+\'<br><i>Yalnızca adet hesabıdır, alım onayı değildir.</i>\'}\n[\'h_al\',\'h_st\',\'h_hd\',\'h_rk\',\'h_sn\'].forEach(i=>g(i).addEventListener(\'input\',hesap));\n})();\n</script>\n'
    html = html.replace('<div class="card"><h2>Yorum</h2>', hesap_kutusu + '<div class="card"><h2>Yorum</h2>', 1)
    html = html.replace("$('go').onclick=render;", TARAMA_JS + BENIM_JS + "$('go').onclick=render;", 1)
    hedef = klasor   # GitHub (--build) dosyalari ana klasorde bekler
    if not BUILD:    # bilgisayarda her calistirma kendi tarihli klasorune kaydedilir
        hedef = klasor / "ciktilar" / datetime.datetime.now().strftime("%Y-%m-%d_%H%M")
        hedef.mkdir(parents=True, exist_ok=True)
        print("Cikti klasoru: %s" % hedef)
    cikti = hedef / "Hisse-Panosu-gercek.html"
    cikti.write_text(html, encoding="utf-8")
    (hedef / "index.html").write_text(html, encoding="utf-8")
    yaz_pwa(hedef)
    print("\nHazir: %d hisse." % len(secili))
    telegram_bildir(klasor, secili)
    tarama_bildir(klasor, secili)
    if BUILD:
        return
    sunucu_baslat(hedef, port)

if __name__ == "__main__":
    try:
        main()
    except SystemExit as e:
        print(e)
    except Exception:
        traceback.print_exc()
    if not BUILD:
        input("\nSunucuyu ve pencereyi kapatmak icin Enter'a bas...")
