'use strict';
const $=s=>document.querySelector(s), canvas=$('canvas'), ctx=canvas.getContext('2d'),
 W=study.width,H=study.height,years=study.years, sheet=document.createElement('canvas'),
 g=sheet.getContext('2d',{willReadFrequently:true});
sheet.width=W;sheet.height=H;
let year=3,layer=0,F=false,scale=1,x=0,y=0,point=null,raw=[],ready=false;
const temp=t=>(F?t*1.8+32:t).toFixed(1)+'°'+(F?'F':'C');
const palettes=[['#256276','#56a69b','#c2d9ae','#f8e5a4','#f3aa61','#d76a42','#a23336','#581d36'],
['#dce5df','#f3d298','#eb9657','#c3523c','#782337'],
['#f0ede2','#d6e5d8','#acd0bd','#78b6a3','#459686','#226d66','#144940'],
['#a18b77','#e5d5ab','#c1d38c','#77aa61','#36734c','#073f37'],
['#f5f1da','#c2d7ac','#87b98a','#43816e','#12493d']];
function color(list,t){
 let v=Math.min(1,Math.max(0,t))*(list.length-1),i=Math.min(Math.floor(v),list.length-2);
 return [1,3,5].map(n=>Math.round(parseInt(list[i].slice(n,n+2),16)*(1-v+i)+parseInt(list[i+1].slice(n,n+2),16)*(v-i)));
}
function update(){
 $('#mode').selectedIndex=layer;
 $('#note').textContent=layer>=10?'Landsat · NLCD · ACS 2020–24':layer===9?'USGS Landsat · TIGER/Line 2024':layer>=5?'U.S. Census · ACS 2020–24 · TIGER/Line 2024':'USGS Landsat · USFS · U.S. Census';
 if(layer>=5){areaSummary();return}
 const a=years[year],repeat=layer===1, colors=palettes[layer];
 $('nav').hidden=$('#yearTitle').hidden=repeat||layer===4;
 $('nav').querySelectorAll('button').forEach((b,i)=>b.setAttribute('aria-pressed',i===year));
 $('#units').textContent=F?'°F / °C':'°C / °F';
 $('#units').hidden=layer!==0&&layer!==3;
 $('#legend').textContent=['Median surface temperature','Summers in the hottest 10%','Usable observations','Median NDVI','Canopy cover in 2021'][layer];
 $('#ramp').style.background='linear-gradient(to right,'+colors.join(',')+')';
 let ticks=layer===0?[32,39,46,53,60].map(n=>Math.round(F?n*1.8+32:n)+'°'):layer===3?['≤0','0.2','0.4','0.6','0.8','1']:layer===4?['0%','25%','50%','75%','100%']:colors.map((_,i)=>i);
 $('#ticks').innerHTML=ticks.map(t=>'<span>'+t+'</span>').join('');
 let share=study.histogram[4]/study.histogram.reduce((a,b)=>a+b)*100;
 const v=vegetation.years[year];
 const [title,value,note]=[
 ['County median',temp(a.median),a.dates.length+' daytime scenes · June–August '+a.year+'. Surface temperatures can be much higher than air temperatures.'],
 ['In the hottest 10% every summer',share.toFixed(1)+'%','Share of comparable area, 2022–2025. Dark red marks locations that ranked in the top tenth all four summers.'],
 ['Summer '+a.year,a.dates.length+' scenes',a.coverage+'% of the county had at least three usable readings. Water and cloudy pixels were excluded.'],
 ['County median NDVI',v.ndvi.toFixed(2),'Higher values mean greener vegetation, including grass and crops. Trees are mapped separately.'],
 ['Mean canopy cover',vegetation.meanCover.toFixed(1)+'%','2021 Forest Service estimate over land with temperature data in all four summers.']][layer];
 $('#summary').innerHTML='<span class="small">'+title+'</span><b>'+value+'</b><p>'+note+'</p>';
 if(layer===3){
   $('#summary').innerHTML+='<p>In '+a.year+', median surface temperature was '+temp(v.low.medianC)+' where 2021 canopy was below 10%, and '+temp(v.high.medianC)+' where it was at least 40%.</p>';
 }
 inspect();
 if(!ready)return;
 const img=g.createImageData(W,H),d=img.data,r=raw[layer===4?9:layer===3?year+5:repeat?4:year],lut=Array.from({length:256},(_,i)=>color(colors,layer===0?(10+i/4-32)/28:layer===3?(i-100)/100:layer===4?i/100:i/(colors.length-1)));
 for(let i=0;i<r.length;i+=4){
    const k=r[i+(layer===2?1:0)];
    if(layer===0?k===0:k===255)continue;
    const c=lut[k];d[i]=c[0];d[i+1]=c[1];d[i+2]=c[2];d[i+3]=255;
 }
 g.putImageData(img,0,0);draw();
}
function inspect(){
 const el=$('#inspect');el.classList.toggle('active',!!point);
 if(layer>=5){areaDetails(el);return}
 if(!point){el.innerHTML='<strong>Explore a location</strong><p>Select a point on the map to compare all four summers.</p>';return}
 const i=4*(Math.floor(point[1]*H)*W+Math.floor(point[0]*W));
 const cover=raw[9][i];
 const rows=years.map((a,n)=>{
   const k=raw[n][i],green=raw[5+n][i],count=raw[layer===3?5+n:n][i+1];
   const selected=n===year&&layer!==1&&layer!==4;
   return '<tr class="'+(selected?'current':'')+'"><td>'+a.year+'</td><td>'+(k?temp(k/4+10):'—')+'</td><td>'+(green===255?'—':((green-100)/100).toFixed(2))+'</td><td>'+count+'/'+a.dates.length+'</td></tr>';
 }).join('');
 el.innerHTML='<div class="line"><strong>Selected location</strong><button id="clear">Clear</button></div>'+
   '<table><thead><tr><th>Year</th><th>Surface</th><th>NDVI</th><th>'+(layer===3?'NDVI':'Heat')+' obs.</th></tr></thead><tbody>'+rows+'</tbody></table>'+
   '<div class="small">2021 tree canopy · '+(cover===255?'No estimate':cover+'%')+'</div>';
 $('#clear').onclick=()=>{point=null;selectArea();inspect();draw()};
}
function draw(){
 const w=canvas.clientWidth,h=canvas.clientHeight,small=w<560;
 ctx.clearRect(0,0,w,h);
 if(!ready){ctx.fillStyle='#274339';ctx.fillText('Loading satellite data…',30,50);return}
 const a=Math.min((w-(small?34:128))/W,(h-(small?50:90))/H)*scale,b=a*W,c=a*H;
 x=Math.max(-b*.49,Math.min(b*.49,x));y=Math.max(-c*.49,Math.min(c*.49,y));
 const l=(w-b)/2+x,t=(h-c)/2+y;
 canvas.bounds=[l,t,b,c];if(layer>=5)paintAreas(l,t,b,c);else ctx.drawImage(sheet,l,t,b,c);
 ctx.beginPath();for(const [u,v] of study.boundary)ctx.lineTo(l+u*b,t+v*c);
 ctx.closePath();ctx.strokeStyle='#536e61';ctx.lineWidth=1;ctx.stroke();
 ctx.font='bold '+(small?11:13)+'px Arial';ctx.textAlign='center';ctx.lineJoin='round';
 for(const [name,[u,v]] of Object.entries(study.places)){
   if(scale<1.5&&!['Sanger','Pilot Point','Denton','Lewisville','Justin','Little Elm','Krum'].includes(name))continue;
   if(small&&scale<1.5&&name==='Krum')continue;
   const X=l+u*b,Y=t+v*c;
   ctx.fillStyle='#222f2a';ctx.strokeStyle='#fffdf5';ctx.lineWidth=3;
   ctx.strokeText(name,X,Y-6);ctx.fillText(name,X,Y-6);
   ctx.beginPath();ctx.arc(X,Y+1,3,0,7);ctx.stroke();ctx.fill()
 }
 if(point){
  ctx.strokeStyle='#183f34';ctx.lineWidth=3;ctx.fillStyle='white';ctx.beginPath();ctx.arc(l+point[0]*b,t+point[1]*c,6,0,7);ctx.fill();ctx.stroke()
 }
 ctx.fillStyle='#223c32';ctx.font='12px Arial';ctx.textAlign='left';
 const km=scale>3?1:5,len=km*1000*a/30;
 ctx.fillRect(14,h-11,len,2);ctx.fillText(km+' km',14,h-16);ctx.fillText('↑ N',14,22);
}
function zoom(z,u=0,v=0){
 const s=Math.max(1,Math.min(9,scale*z));x=u+(x-u)*s/scale;y=v+(y-v)*s/scale;scale=s;if(s===1)x=y=0;draw()
}
$('#plus').onclick=()=>zoom(1.45);$('#minus').onclick=()=>zoom(1/1.45);$('#home').onclick=()=>zoom(0);
canvas.onwheel=e=>{e.preventDefault();zoom(Math.exp(-e.deltaY*.0015),e.offsetX-canvas.clientWidth/2,e.offsetY-canvas.clientHeight/2)};
function pick(X,Y){
 if(!ready)return;
 const [l,t,b,c]=canvas.bounds,u=(X-l)/b,v=(Y-t)/c;
 if(u<0||u>=1||v<0||v>=1||raw[0][4*(Math.floor(v*H)*W+Math.floor(u*W))+1]===255)point=null;
 else point=[u,v];selectArea();inspect();draw();
}
let drag;
canvas.onpointerdown=e=>{canvas.setPointerCapture(e.pointerId);drag=[e.offsetX,e.offsetY,x,y]};
canvas.onpointermove=e=>{if(!drag||scale===1)return;x=drag[2]+e.offsetX-drag[0];y=drag[3]+e.offsetY-drag[1];draw()};
canvas.onpointerup=e=>{if(drag&&Math.hypot(e.offsetX-drag[0],e.offsetY-drag[1])<5)pick(e.offsetX,e.offsetY);drag=null};
canvas.onpointercancel=()=>drag=null;
canvas.onkeydown=e=>{
 if(e.key==='Enter')pick(canvas.clientWidth/2,canvas.clientHeight/2);
 if(e.key.startsWith('Arrow')){e.preventDefault();x+=({ArrowLeft:28,ArrowRight:-28}[e.key]||0);y+=({ArrowUp:28,ArrowDown:-28}[e.key]||0);draw()}
};
$('#mode').onchange=e=>{layer=e.target.selectedIndex;update()};
$('#units').onclick=()=>{F=!F;update()};
years.forEach((v,i)=>{
 let btn=document.createElement('button');btn.textContent=v.year;btn.onclick=()=>{year=i;update()};$('nav').append(btn);
 $('#dates').innerHTML+='<p>'+v.year+' · '+v.dates.map(s=>s.slice(5)).join(', ')+'</p>';
});
new ResizeObserver(()=>{
 const d=devicePixelRatio;canvas.width=canvas.clientWidth*d;canvas.height=canvas.clientHeight*d;ctx.setTransform(d,0,0,d,0,0);draw();
}).observe(canvas);
update();
Promise.all(['2022','2023','2024','2025','repeat',...years.map(y=>y.year+'-ndvi'),'canopy'].map(async name=>{
 let img=new Image();img.src=name+'.png';await img.decode();g.drawImage(img,0,0);return g.getImageData(0,0,W,H).data;
})).then(data=>{raw=data;ready=true;update();
 document.querySelectorAll('#findings [data-view]').forEach(button=>button.disabled=false);
 restoreComparison()}).catch(()=>{$('#inspect').textContent='Map data unavailable. Open the hosted map or serve the web folder over HTTP.'});

// Wait for the initial map bounds before navigating from the findings.
for(const button of document.querySelectorAll('#findings [data-view]')){
 button.disabled=!ready;
 button.onclick=()=>{
   $('#findings').close();
   layer=Number(button.dataset.view);
   point=null;
   chosen=null;
   x=y=0;
   scale=1;
   if(layer===11)scenario='balanced';
   update();
   if(layer===11){
     const list=$('#shortlist');
     list.selectedIndex=1;
     list.dispatchEvent(new Event('change'));
   }
   canvas.focus({preventScroll:true});
   if(window.matchMedia('(max-width:750px)').matches)window.scrollTo(0,0);
 };
}
