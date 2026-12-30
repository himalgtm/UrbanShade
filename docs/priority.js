// Tract ranks are precomputed. Selecting a scenario never changes the underlying observations.
let scenario='balanced';
const priorityColors=['#eeeede','#cbdcc5','#8bb9a1','#448873','#105345'];
const priorityRow=a=>priorityData.byId[a.row.geoid];
const rankFor=r=>r[scenario+'_rank'];
const priorityColor=a=>{
 const rank=rankFor(priorityRow(a));
 return priorityColors[rank<=10?4:rank<=25?3:rank<=50?2:rank<=100?1:0];
};
function prioritySummary(){
 const rows=Object.values(priorityData.byId).sort((a,b)=>rankFor(a)-rankFor(b));
 const stable=rows.filter(r=>r.top10_count===3).length;
 $('nav').hidden=$('#yearTitle').hidden=true;
 $('#units').hidden=false;
 $('#units').textContent=F?'°F / °C':'°C / °F';
 $('#legend').textContent='Field review priority';
 $('#ramp').style.background='linear-gradient(to right,'+priorityColors.map((v,i)=>v+' '+i*20+'% '+(i+1)*20+'%').join(',')+')';
 $('#ticks').innerHTML=['101–193','51–100','26–50','11–25','Top 10'].map(x=>'<span>'+x+'</span>').join('');
 $('#summary').innerHTML='<label for="scenario">Weighting</label><select id="scenario"><option value="balanced">Balanced</option><option value="heat">Heat first</option><option value="equity">Equity first</option></select>'+
 '<label for="shortlist">Top ten tracts</label><select id="shortlist"><option value="">Locate a tract…</option>'+
 rows.slice(0,10).map(r=>'<option value="'+r.geoid+'">'+rankFor(r)+'. Tract '+r.tract+' · '+r[scenario+'_score'].toFixed(1)+'</option>').join('')+'</select>'+
 '<p>'+stable+' tracts stay in the top ten under all three scenarios. Verify sites before planting.</p>';
 $('#scenario').value=scenario;
 $('#scenario').onchange=e=>{scenario=e.target.value;update();$('#scenario').focus()};
 $('#shortlist').onchange=e=>{
   const id=e.target.value;
   if(!id)return;
   chosen=areas.find(a=>a.row.geoid===id);
   const [u,v]=clusters.byId[id].focus;
   point=[u/W,v/H];
   const [,,b,c]=canvas.bounds;
   x=(.5-point[0])*b*3/scale;y=(.5-point[1])*c*3/scale;scale=3;
   inspect();draw();
 };
 document.querySelector('#shortlist').disabled=!ready;
 inspect();draw();
}
function priorityDetails(el){
 const weights=priorityData.weights[scenario];
 const names=['Heat','Canopy gap','Poverty & age','Density','Open space proxy'];
 const r=chosen?priorityRow(chosen):null;
 $('#shortlist').value=r&&rankFor(r)<=10?r.geoid:'';
 const header=r?'<div class="line"><strong>#'+rankFor(r)+' · Tract '+r.tract+'</strong><button id="clear">Clear</button></div>'+
 '<p>'+r[scenario+'_score'].toFixed(1)+' / 100 · Ranked '+r.best+'–'+r.worst+' across scenarios</p>':
 '<strong>How scores add up</strong><p>Select a tract to inspect its score.</p>';
 el.innerHTML=header+'<table><thead><tr><th>Factor</th><th>Weight</th>'+(r?'<th>Points</th>':'')+'</tr></thead><tbody>'+
 priorityData.keys.map((k,i)=>'<tr><td>'+names[i]+'</td><td>'+weights[i]+'%</td>'+
 (r?'<td>'+(weights[i]*r[k+'_pctile']/100).toFixed(1)+'</td>':'')+'</tr>').join('')+'</tbody></table>'+
 (r?'<p>'+temp(r.heat)+' surface · '+r.canopy.toFixed(1)+'% canopy<br>'+r.review_ha.toFixed(2)+' ha flagged for review</p>'+
 (r.poverty_moe>5||r.older_moe>5?'<p>Survey margin exceeds 5 points for poverty or age.</p>':'')+
 (r.coverage<70?'<p>Less than 70% mapped.</p>':''):'')+
 (r?'<button id="compareOpen">Compare with another tract</button>':'')+
 '<button id="rankDownload">Download all ranks (CSV)</button>';
 if(r)$('#compareOpen').onclick=()=>compareTracts(r);
 if(r)$('#clear').onclick=()=>{point=null;selectArea();inspect();draw()};
 $('#rankDownload').onclick=()=>{
   const rows=Object.values(priorityData.byId).sort((a,b)=>rankFor(a)-rankFor(b));
   const cols=Object.keys(rows[0]);
   const csv=[cols.join(','),...rows.map(r=>cols.map(k=>r[k]).join(','))].join('\r\n');
   const link=document.createElement('a');
   link.href=URL.createObjectURL(new Blob([csv],{type:'text/csv'}));
   link.download='UrbanShade-'+scenario+'.csv';link.click();
   setTimeout(()=>URL.revokeObjectURL(link.href),30000);
 };
}

// Keep the map selection fixed while browsing a second tract.
function compareTracts(first,otherId){
 const others=Object.values(priorityData.byId).filter(r=>r.geoid!==first.geoid);
 const select=$('#otherTract');
 const previous=otherId||select.value;
 const next=others.reduce((a,b)=>rankFor(a)<rankFor(b)?a:b);
 others.sort((a,b)=>a.tract.localeCompare(b.tract,'en',{numeric:true}));
 select.replaceChildren(...others.map(r=>new Option('Tract '+r.tract,r.geoid)));
 select.value=previous && previous!==first.geoid?previous:next.geoid;
 $('#reference').textContent='Selected tract '+first.tract+' · '+$('#scenario').selectedOptions[0].text;
 const survey=(r,key)=>r[key].toFixed(1)+'%<span class="margin"> ± '+r[key+'_moe'].toFixed(1)+'</span>';
 const metrics=[
   ['Balanced',r=>'#'+r.balanced_rank,'balanced'],
   ['Heat first',r=>'#'+r.heat_rank,'heat'],
   ['Equity first',r=>'#'+r.equity_rank,'equity'],
   ['Score / 100',r=>r[scenario+'_score'].toFixed(1)],
   ['Surface temp.',r=>temp(r.heat)],
   ['Canopy',r=>r.canopy.toFixed(1)+'%'],
   ['Poverty',r=>survey(r,'poverty')],
   ['Age 65+',r=>survey(r,'older')],
   ['People / km²',r=>Math.round(r.density).toLocaleString('en-US')],
   ['Flagged land',r=>r.review_ha.toFixed(2)+' ha'],
   ['Mapped',r=>r.coverage.toFixed(1)+'%']
 ];
 function renderComparison(){
   const second=priorityData.byId[select.value];
   const unit=F?'F':'C';
   const link=new URL(location.href);
   link.search="";
   link.hash=new URLSearchParams({first:first.geoid,second:second.geoid,weight:scenario,unit});
   const status=$('#copyStatus'),manual=$('#manual');
   manual.hidden=true;
   status.textContent='';
   $('#copyLink').onclick=async()=>{
     try{
       await navigator.clipboard.writeText(link.href);
       status.textContent='Link copied';
     }catch{
       manual.value=link.href;
       manual.hidden=false;
       manual.select();
       status.textContent='Copy the selected address below.';
     }
   };
   $('#pdf').onclick=()=>{
     const file=new Blob([comparisonPDF(first,second,scenario,unit)],{type:'application/pdf'});
     const download=document.createElement('a');
     download.href=URL.createObjectURL(file);
     download.download='UrbanShade-'+first.tract+'-'+second.tract+'-'+scenario+'-'+unit+'.pdf';
     download.click();
     setTimeout(()=>URL.revokeObjectURL(download.href),30000);
   };
   $('#comparison').innerHTML='<table aria-label="Tract rankings and observations"><thead><tr><th>Tract</th><th>'+first.tract+'</th><th>'+second.tract+'</th></tr></thead><tbody>'+
    metrics.map(([label,format,key])=>'<tr class="'+(key===scenario?'current':'')+'"><td>'+label+'</td><td>'+format(first)+'</td><td>'+format(second)+'</td></tr>').join('')+'</tbody></table>';
 }
 select.onchange=renderComparison;
 renderComparison();
 $('#compare').showModal();
}

function restoreComparison(){
 if(!ready || !location.hash)return;
 const params=new URLSearchParams(location.hash.slice(1));
 const id=params.get('first'),other=params.get('second'),weight=params.get('weight'),unit=params.get('unit');
 const first=areas.find(a=>a.row.geoid===id);
 if(!first || id===other || !Object.hasOwn(priorityData.byId,other) ||
    !Object.hasOwn(priorityData.weights,weight) || !['C','F'].includes(unit))return;
 scenario=weight;
 F=unit==='F';
 layer=11;
 chosen=first;
 const [u,v]=clusters.byId[id].focus;
 point=[u/W,v/H];
 const [,,b,c]=canvas.bounds;
 x=(.5-point[0])*b*3/scale;
 y=(.5-point[1])*c*3/scale;
 scale=3;
 update();
 compareTracts(priorityRow(first),other);
}
window.addEventListener('hashchange',restoreComparison);
