// Model maps use only predictions made while the tract was held out.
let modelKey='linear', direction='west_east', showError=true;
const modelNames={mean:'Training mean',linear:'Linear regression',forest:'Random Forest',xgb:'XGBoost'};
const predictorNames={ndvi:'Greenness',canopy:'Tree canopy',density:'Density',impervious:'Impervious cover'};
const errorColors=['#235c89','#78afc7','#faf6e8','#e99968','#a83828'];
const recordFor=a=>modelData.byId[direction][a.row.geoid];
const delta=(v,signed=false)=>((signed&&v>0)?'+':'')+(v*(F?1.8:1)).toFixed(2)+(F?'°F':'°C');

function modelColor(a){
 const r=recordFor(a),p=r[modelKey];
 const rgb=showError?color(errorColors,(r.observed-p+3)/6):color(palettes[0],(p-32)/28);
 return 'rgb('+rgb.join(',')+')';
}

function modelSummary(){
 const summary=modelData.stats[direction], m=summary.metrics[modelKey];
 $('nav').hidden=$('#yearTitle').hidden=true;
 $('#units').hidden=false;
 $('#units').textContent=F?'°F / °C':'°C / °F';
 $('#legend').textContent=showError?'Observed − predicted':'Predicted surface temperature';
 $('#ramp').style.background='linear-gradient(to right,'+(showError?errorColors:palettes[0]).join(',')+')';
 $('#ticks').innerHTML=(showError?[-3,-1.5,0,1.5,3].map(n=>Number((n*(F?1.8:1)).toFixed(1))+'°'):
 [32,39,46,53,60].map(n=>Math.round(F?n*1.8+32:n)+'°')).map(t=>'<span>'+t+'</span>').join('');
 const options=Object.entries(modelNames).map(([k,name])=>'<option value="'+k+'">'+name+'</option>').join('');
 $('#summary').innerHTML='<label for="fit">Model</label><select id="fit">'+options+'</select>'+
 '<label for="bands">Five test regions</label><select id="bands"><option value="west_east">West to east</option><option value="south_north">South to north</option></select>'+
 '<table><thead><tr><th>R²</th><th>MAE</th><th>RMSE</th></tr></thead><tbody><tr><td>'+m.r2.toFixed(3)+'</td><td>'+delta(m.mae)+'</td><td>'+delta(m.rmse)+'</td></tr></tbody></table>'+
 '<p>'+(showError?'Red areas were hotter than predicted. Blue areas were cooler.':'Each estimate comes from a model trained outside the test region and its immediate neighbors.')+'</p>'+
 '<button id="swap">'+(showError?'Show predicted temperatures':'Show prediction errors')+'</button>';
 for(const [id,value] of [['fit',modelKey],['bands',direction]]){
  const input=$('#'+id);input.value=value;
  input.onchange=()=>{if(id==='fit')modelKey=input.value;else direction=input.value;update();$('#'+id).focus()};
 }
 $('#swap').onclick=()=>{showError=!showError;update();$('#swap').focus()};
 inspect();draw();
}

function modelDetails(el){
 const r=chosen?recordFor(chosen):null;
 let html=r?'<div class="line"><strong>Tract '+r.tract+' · Fold '+r.fold+'</strong><button id="clear">Clear</button></div>'+
 '<table><thead><tr><th>Observed</th><th>Predicted</th><th>Error</th></tr></thead><tbody><tr><td>'+temp(r.observed)+'</td><td>'+temp(r[modelKey])+'</td><td>'+delta(r.observed-r[modelKey],true)+'</td></tr></tbody></table>':
 '<strong>Explore a tract</strong><p>Select a tract to compare its measured and predicted surface temperatures.</p>';
 if(modelKey==='xgb'){
  const score=k=>r?r['shap_'+k]:modelData.stats[direction].importance[k];
  const order=Object.keys(predictorNames).sort((a,b)=>Math.abs(score(b))-Math.abs(score(a)));
  html+='<p>'+(r?'SHAP contributions from '+temp(r.shap_base):'Average absolute SHAP contribution')+'</p><table><tbody>'+
   order.map(k=>'<tr><td>'+predictorNames[k]+'</td><td>'+delta(score(k),!!r)+'</td></tr>').join('')+'</tbody></table>';
 }
 el.innerHTML=html;
 if(r)$('#clear').onclick=()=>{point=null;selectArea();inspect();draw()};
}
