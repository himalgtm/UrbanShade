// Paths share the satellite grid, so changing layers preserves the selection and zoom.
const indicators=[
 ['poverty','Below poverty level',20,['0%','5%','10%','15%','20%+']],
 ['income','Median household income',200000,['$0','$50k','$100k','$150k','$200k+']],
 ['older','Residents aged 65+',40,['0%','10%','20%','30%','40%+']],
 ['density','People per km² of land',4000,['0','1k','2k','3k','4k+']]
];
const tractPalette=['#f6eed6','#c0d6c0','#79b2aa','#367783','#183852'];
const areas=community.tracts.map(row=>{
 const path=new Path2D();
 for(const ring of row.rings){
   path.moveTo(...ring[0]);
   for(const pt of ring.slice(1))path.lineTo(...pt);
   path.closePath();
 }
 return {row,path};
});
let chosen=null;
function selectArea(){
 chosen=point?areas.find(a=>g.isPointInPath(a.path,point[0]*W,point[1]*H,'evenodd')):null;
}
function paintAreas(l,t,b,c){
 const [key,,max]=indicators[layer-5]||[];
 ctx.save();ctx.translate(l,t);ctx.scale(b/W,c/H);
 ctx.lineJoin='round';ctx.lineWidth=.75*W/b;ctx.strokeStyle='#fffcf0ca';
 for(const a of areas){
   ctx.fillStyle=layer===11?priorityColor(a):layer===10?modelColor(a):layer===9?clusterColors[clusterOf(a)]:a.row[key]==null?'#d5d6d5':'rgb('+color(tractPalette,a.row[key]/max).join(',')+')';
   ctx.fill(a.path,'evenodd');ctx.stroke(a.path);
 }
 if(chosen){
   ctx.strokeStyle='#142f25';ctx.lineWidth=3*W/b;ctx.stroke(chosen.path);
   ctx.strokeStyle='white';ctx.lineWidth=1*W/b;ctx.stroke(chosen.path);
 }
 ctx.restore();
}
function areaSummary(){
 if(layer===11)return prioritySummary();
 if(layer===10)return modelSummary();
 if(layer===9)return clusterSummary();
 const [key,label,,ticks]=indicators[layer-5],s=community.stats[key];
 $('nav').hidden=$('#yearTitle').hidden=true;
 $('#units').hidden=false;
 $('#units').textContent=F?'°F / °C':'°C / °F';
 $('#legend').textContent=label;
 $('#ramp').style.background='linear-gradient(to right,'+tractPalette.join(',')+')';
 $('#ticks').innerHTML=ticks.map(v=>'<span>'+v+'</span>').join('');
 const rows=[['Lowest',s.low],['Highest',s.high]].map(([name,r])=>
 '<tr><td>'+name+' '+s.n+'</td><td>'+temp(r.heat)+'</td><td>'+r.canopy.toFixed(1)+'%</td></tr>').join('');
 $('#summary').innerHTML='<strong>Tracts by '+['poverty rate','income','share aged 65+','density'][layer-5]+'</strong>'+
 '<table><thead><tr><th>Group</th><th>Surface</th><th>Canopy</th></tr></thead><tbody>'+rows+'</tbody></table>'+
 '<p>Group medians across 193 tracts. Heat covers 2022–25 and canopy uses 2021.</p>';
 inspect();draw();
}
function areaDetails(el){
 if(layer===11)return priorityDetails(el);
 if(layer===10)return modelDetails(el);
 if(layer===9)return clusterDetails(el);
 if(!chosen){el.innerHTML='<strong>Explore a tract</strong><p>Select a tract to see local estimates and margins of error.</p>';return}
 const r=chosen.row;
 const number=(n,k)=>n==null?'—':k==='income'&&n===250001?'$250,000+':
 (k==='income'?'$':'')+n.toLocaleString('en-US',{maximumFractionDigits:1})+(['poverty','older'].includes(k)?'%':'');
 const rows=[['population','Residents'],['poverty','Poverty'],['income','Income'],['older','Age 65+'],['density','People/km²']].map(([k,label])=>
 '<tr class="'+(indicators[layer-5][0]===k?'current':'')+'"><td>'+label+'</td><td>'+number(r[k],k)+'</td><td>'+number(r[k+'_moe'],k)+'</td></tr>').join('');
 el.innerHTML='<div class="line"><strong>Tract '+r.tract+'</strong><button id="clear">Clear</button></div>'+
 '<table><thead><tr><th>ACS 2020–24</th><th>Estimate</th><th>± MOE</th></tr></thead><tbody>'+rows+'</tbody></table>'+
 '<div class="small">90% margins · Rate errors in percentage points</div>'+
 '<p>'+temp(r.heat)+' surface · '+r.canopy.toFixed(1)+'% canopy<br>'+r.coverage+'% of tract mapped</p>'+
 (r.poverty_moe>5?'<p>Poverty estimate has a margin over 5 percentage points.</p>':'');
 $('#clear').onclick=()=>{point=null;selectArea();inspect();draw()};
}
