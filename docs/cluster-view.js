const clusterColors={cold:'#327591',neutral:'#d5dbd5',hot:'#bd4730'};
const clusterNames={cold:'Cold spot',neutral:'No significant cluster',hot:'Hot spot'};
let bordersOnly=false;
const clusterOf=area=>clusters.byId[area.row.geoid][bordersOnly?'rook_cluster':'cluster'];
function clusterSummary(){
 const s=clusters.meta[bordersOnly?'rook':'queen'];
 $('nav').hidden=$('#yearTitle').hidden=true;
 $('#units').hidden=false;
 $('#units').textContent=F?'°F / °C':'°C / °F';
 $('#legend').textContent='Heat clusters · 2022–25';
 $('#ramp').style.background='linear-gradient(to right,#327591 33%,#d5dbd5 33% 67%,#bd4730 67%)';
 $('#ticks').innerHTML='<span>Cold · '+s.cold+'</span><span>Inconclusive · '+s.neutral+'</span><span>Hot · '+s.hot+'</span>';
 $('#summary').innerHTML='<label for="rule">Count tracts that share</label>'+
 '<select id="rule"><option>A border or corner</option><option>A border only</option></select>'+
 '<div class="line"><strong>Moran’s I · '+s.moran.toFixed(3)+'</strong><span class="small">p = '+s.p.toFixed(5)+'</span></div>'+
 '<p>Similar temperatures cluster across the county. Gray tracts can still be hot.</p>'+
 '<button id="locate">Find the hot spot ↗</button>';
 const rule=$('#rule');
 rule.selectedIndex=Number(bordersOnly);
 rule.onchange=()=>{bordersOnly=rule.selectedIndex===1;update();$('#rule').focus()};
 $('#locate').onclick=()=>{
   const target=areas.find(a=>clusterOf(a)==='hot');
   if(!target)return;
   const [u,v]=clusters.byId[target.row.geoid].focus;
   point=[u/W,v/H];chosen=target;
   const [, ,b,c]=canvas.bounds;
   x=(.5-point[0])*b*3/scale;y=(.5-point[1])*c*3/scale;scale=3;
   inspect();draw();
 };
 inspect();draw();
}
function clusterDetails(el){
 if(!chosen){
  el.innerHTML='<strong>Inspect a cluster</strong><p>Select a tract to see its temperature, its neighbors and the local test result.</p>';
  return;
 }
 const row=chosen.row,s=clusters.byId[row.geoid],label=clusterOf(chosen);
 const [z,q,n]=bordersOnly?[s.rook_z,s.rook_q,s.rook_neighbors]:[s.gi_z,s.q,s.neighbors];
 el.innerHTML='<div class="line"><strong>Tract '+row.tract+'</strong><button id="clear">Clear</button></div>'+
 '<p>'+clusterNames[label]+' · '+n+' neighbors</p>'+
 '<table><thead><tr><th>Surface</th><th>Gi* z</th><th>Adjusted p</th></tr></thead><tbody><tr><td>'+
 temp(row.heat)+'</td><td>'+z.toFixed(2)+'</td><td>'+q.toFixed(4)+'</td></tr></tbody></table>'+
 '<div class="small">'+row.canopy.toFixed(1)+'% tree canopy · '+row.coverage+'% mapped</div>'+
 (s.cluster!==s.rook_cluster?'<p>The result changes when corner neighbors are excluded.</p>':'');
 $('#clear').onclick=()=>{point=null;selectArea();inspect();draw()};
}
