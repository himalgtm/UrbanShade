// Single US Letter page. Keep the PDF stream ASCII so offsets match byte lengths.
function comparisonPDF(a,b,weight,unit){
 const ink='0.12 0.14 0.13',green='0.07 0.36 0.28',gray='0.31 0.34 0.32';
 const ops=[];
 function text(x,y,value,size=11,font=1,color=ink){
   const str=String(value).replace(/–/g,"\x96").replace(/[()\\]/g,'\\$&').replace(/[^ -~]/g,c=>'\\'+c.charCodeAt(0).toString(8).padStart(3,'0'));
   ops.push(color+' rg BT /F'+font+' '+size+' Tf '+x+' '+(792-y)+' Td ('+str+') Tj ET');
 }
 function line(y){
   ops.push('0.78 0.83 0.80 RG 0.6 w 44 '+(792-y)+' m 568 '+(792-y)+' l S');
 }
 const scenarios={balanced:'Balanced',heat:'Heat first',equity:'Equity first'};
 const rust='0.64 0.26 0.12';
 // Match the header's SVG curves, with the PDF y-axis inverted.
 ops.push('q 0.71 0 0 -0.71 42 764 cm '+green+' RG 2.2 w 3 27 m 3 13 16 16 16 3 c 8 31 m 8 14 22 20 22 3 c 14 33 m 14 18 28 24 28 6 c 20 33 m 20 23 33 27 33 13 c 26 33 m 30.667 31 33.333 28 34 24 c S Q');
 text(74,49,'UrbanShade',24,3,green);
 text(423,46,'Denton County, Texas, 2022–2025',10,3,gray);
 line(63);
 text(44,94,'Tree planting priorities',26,3);
 text(423,91,scenarios[weight]+' weighting',10,3,gray);

 // The browser geometries are in 30 m UTM grid cells. Reuse one boundary
 // layer for the county and both detail maps, clipping each viewport.
 const geometry=t=>t.rings.map(r=>r.map(([x,y],i)=>x+' '+y+(i?' l':' m')).join(' ')+' h').join(' ');
 const boundaries=community.tracts.map(geometry).join('\n')+'\nB*\n';
 const pair=[a,b].map(r=>community.tracts.find(t=>t.geoid===r.geoid));
 const colors=[green,rust];
 function map(left,idx){
   const county=idx===-1;
   let cx=study.width/2,cy=study.height/2,s=112/Math.max(study.width,study.height);
   if(!county){
     const pts=pair[idx].rings.flat();
     const xs=pts.map(p=>p[0]),ys=pts.map(p=>p[1]);
     const w=Math.max(...xs)-Math.min(...xs),h=Math.max(...ys)-Math.min(...ys);
     cx=Math.min(...xs)+w/2;cy=Math.min(...ys)+h/2;
     s=Math.min(129/w,91/h);
   }
   const dx=left+83-cx*s,dy=622+cy*s;
   ops.push('q '+left+' 564 166 116 re W n 0.975 0.978 0.966 rg '+left+' 564 166 116 re f');
   ops.push('q '+s+' 0 0 '+(-s)+' '+dx+' '+dy+' cm 1 j 0.87 0.91 0.88 rg 0.64 0.72 0.68 RG '+((county ? .25 : .55)/s)+' w /County Do');
   pair.forEach((t,i)=>{
     if(county||idx===i)ops.push(colors[i]+' rg '+geometry(t)+' f*');
   });
   ops.push('Q');
   if(county){
     const positions=pair.map(t=>{
       const [u,v]=clusters.byId[t.geoid].focus;
       return [dx+u*s,dy-v*s];
     });
     const [[x1,y1],[x2,y2]]=positions;
     if(Math.max(Math.abs(x1-x2),Math.abs(y1-y2))<8){
       // One split symbol represents two locations within a marker width.
       const X=(x1+x2)/2-5,Y=(y1+y2)/2-4;
       ops.push(green+' rg '+X+' '+Y+' 5 8 re f '+rust+' rg '+(X+5)+' '+Y+' 5 8 re f 1 1 1 RG 1 w '+X+' '+Y+' 10 8 re S');
     }else{
       positions.forEach(([X,Y],i)=>ops.push('1 1 1 RG 1.4 w '+colors[i]+' rg '+(X-3.5)+' '+(Y-3.5)+' 7 7 re B'));
     }
     text(left+6,127,'N',8,2);
     ops.push(ink+' rg '+(left+9)+' 678 m '+(left+6)+' 673 l '+(left+12)+' 673 l h f');
   }
   ops.push('Q');
   const km=[.05,.1,.2,.5,1,2,5,10,20].filter(n=>n*s/.03<=46).pop()||.01;
   const len=km*s/.03;
   ops.push(ink+' RG 0.9 w '+left+' 555 m '+left+' 552 l'+' '+(left+len)+' 552 l '+(left+len)+' 555 l S');
   text(left+len+5,242,km<1?Math.round(km*1000)+' m':km+' km',8,1,gray);
   text(left+96,242,county?'County extent':'Tract '+pair[idx].tract,9,2,county?gray:colors[idx]);
 }
 map(44,-1);map(223,0);map(402,1);
 text(44,263,'Census tract  [1]',12,3);
 text(44,274,'GEOID',8,1,gray);text(258,274,a.geoid,8,1,gray);text(423,274,b.geoid,8,1,gray);
 text(258,263,a.tract,16,3,green);text(423,263,b.tract,16,3,rust);
 line(279);
 let y=296;
 function row(label,format,active=false){
   const f=active?2:3;
   const size=active?10:11;
   text(44,y,label,size,f);text(258,y,format(a),size,f);text(423,y,format(b),size,f);
   y+=19;
 }
 for(const k of Object.keys(scenarios))row(scenarios[k]+' rank',r=>'#'+r[k+'_rank'],weight===k);
 row('Priority score (0–100)  [6]',r=>r[weight+'_score'].toFixed(1));
 line(y-11);y+=6;
 row('Summer surface temperature  [2]',r=>(unit==='F'?r.heat*1.8+32:r.heat).toFixed(1)+'°'+unit);
 row('Tree canopy  [3]',r=>r.canopy.toFixed(1)+'%');
 const survey=(r,k)=>r[k].toFixed(1)+'% ± '+r[k+'_moe'].toFixed(1)+' pp';
 row('Below poverty level  [4]',r=>survey(r,'poverty'));
 row('Residents aged 65+  [4]',r=>survey(r,'older'));
 row('People per km²  [1, 4]',r=>Math.round(r.density).toLocaleString('en-US'));
 row('Land flagged for review  [3, 5]',r=>r.review_ha.toFixed(2)+' ha');
 row('Mapped coverage  [2]',r=>r.coverage.toFixed(1)+'%');
 line(503);
 const [heat,canopy,social,density,land]=priorityData.weights[weight];
 text(44,523,'Rank 1 indicates the highest priority for a site visit among 193 tracts. Field verification is required before planting.',10,3);
 text(44,538,'The score weights heat ('+heat+'%), low canopy ('+canopy+'%), poverty and age ('+social+'%), population density ('+density+'%) and flagged land ('+land+'%) [6].',10,3);
 text(44,553,'Survey estimates include approximate 90% margins of error in percentage points (pp) [4].',10,3);
 text(44,591,'References',16,3);
 const references=[
   'U.S. Census Bureau. (2024). TIGER/Line Shapefiles. Texas census tracts, Denton County.',
   'U.S. Geological Survey. Landsat 8–9 Collection 2 Level-2 Surface Temperature. June–August, 2022–2025.',
   'U.S. Forest Service. National Land Cover Database. Tree Canopy Cover, 2021 (v2021-4).',
   'U.S. Census Bureau. American Community Survey, 2020–2024 five-year estimates. Tables B01001 and B17001.',
   'Multi-Resolution Land Characteristics Consortium. National Land Cover Database 2021. Land cover and imperviousness.',
   'Gautam, Himal. UrbanShade [software]. GitHub.'
 ];
 references.forEach((entry,i)=>{
   text(44,614+20*i,'['+(i+1)+']',10,3,gray);
   text(65,614+20*i,entry,10,3);
 });
 const repository='https://github.com/himalgtm/UrbanShade';
 text(265,714,repository,10,3,green);
 const link='<< /Type /Annot /Subtype /Link /Rect [263 74 445 89] /Border [0 0 0] /A << /S /URI /URI ('+repository+') >> >>';
 const stream=ops.join('\n')+'\n';
 const objects=['<< /Type /Catalog /Pages 2 0 R >>','<< /Type /Pages /Count 1 /Kids [3 0 R] >>',
  '<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Annots [9 0 R] /Resources << /XObject << /County 8 0 R >> /Font << /F1 4 0 R /F2 5 0 R /F3 6 0 R >> >> /Contents 7 0 R >>',
  ...['Helvetica','Helvetica-Bold','Times-Roman'].map(name=>'<< /Type /Font /Subtype /Type1 /Encoding /WinAnsiEncoding /BaseFont /'+name+' >>'),
  '<< /Length '+stream.length+' >>\nstream\n'+stream+'endstream',
  '<< /Type /XObject /Subtype /Form /BBox [-20 -20 '+(study.width+20)+' '+(study.height+20)+'] /Resources << >> /Length '+boundaries.length+' >>\nstream\n'+boundaries+'endstream',
  link,
  '<< /Title (UrbanShade - Tree planting priorities) /Author (Himal Gautam) >>'];
 let pdf='%PDF-1.4\n',xref='xref\n0 11\n0000000000 65535 f \n';
 objects.forEach((obj,i)=>{
   xref+=String(pdf.length).padStart(10,'0')+' 00000 n \n';
   pdf+=(i+1)+' 0 obj\n'+obj+'\nendobj\n';
 });
 return pdf+xref+'trailer\n<< /Size 11 /Info 10 0 R /Root 1 0 R >>\nstartxref\n'+pdf.length+'\n%%EOF\n';
}
