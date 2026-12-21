'use strict'

// 以正交投影繪製真實座標欄中的 Cα 折線。深度排序只影響繪圖，保留殘基順序。
function renderStructure(root,d){
 const matched=d.records.filter(r=>r.status==='mapped')
 const excluded=d.records.filter(r=>r.status!=='mapped')
 const summary=block('未標註結構的觀測',excluded.length?
   table(excluded,['row','subject_id','sample_id','mz','rt','intensity','accession','reason']):'<p>所有峰皆已定位。</p>')
 if(!matched.length){
   root.innerHTML=block('無法顯示結構','<p>沒有通過鑑定與結構檢查的觀測。請核對下方原因與本機 AlphaFold DB 快取。</p>')+summary
   return
 }
 const colors=['#164dba','#36b8de','#efc527','#ee732b']
 const band=s=>s>90?0:s>=70?1:s>=50?2:3
 const legend=['很高 >90','高 70–90','低 50–<70','很低 <50']
 root.innerHTML='<article><div class="row" style="margin-top:0"><h2 style="margin:0">AlphaFold DB · 蛋白結構</h2>'+
   '<select aria-label="選擇蛋白" id="protein">'+d.proteins.map(p=>'<option value="'+esc(p.accession)+'">'+esc(p.accession+' · '+p.name)+'</option>').join('')+'</select></div>'+
   '<div class="structure"><div><div class="molecule"><div class="row"><b id="sourceBadge"></b><button id="resetView">重設視角</button></div>'+
   '<canvas tabindex="0" id="backbone" aria-label="Cα 立體軌跡，拖曳或方向鍵旋轉，加減鍵縮放"></canvas>'+
   '<div class="row"><label><input id="peptides" type="checkbox"> 標示已定位胜肽</label><span id="residue"></span></div></div>'+
   '<div class="row"><small>拖曳或方向鍵旋轉 · 懸停查看殘基</small><div><button id="zoomOut" aria-label="縮小">−</button> <button id="zoomIn" aria-label="放大">＋</button></div></div>'+
   '</div><div id="proteinInfo"></div></div><h3>質譜峰與胜肽位置</h3><div id="peaks"></div></article>'+summary

 bindBackbone(d,colors,band,(p,points,inspect)=>{
   const id=p.accession
   $('proteinInfo').innerHTML='<h2>'+esc(p.name||id)+'</h2><p>'+esc([p.gene,p.model,'v'+p.version].filter(Boolean).join('　·　'))+'</p>'+
     stats({'序列長度':p.residues+' aa','估算分子量':p.mass_kda.toFixed(2)+' kDa','平均 pLDDT':p.mean_plddt,'胜肽覆蓋率':fmt(p.coverage_pct)+'%'})+
     '<h3>局部信心 pLDDT</h3><canvas id="confidence" aria-label="依序列位置顯示 pLDDT 分級"></canvas>'+
     '<small>1 → '+p.residues+'　·　極高 '+p.above_90+'　·　極低 '+p.below_50+' 個殘基</small>'+
     '<div class="legend">'+legend.map((name,i)=>'<span><i style="background:'+colors[i]+'"></i>'+name+'</span>').join('')+'</div>'+
     '<p class="notice">pLDDT 低於 50 的區段不宜解讀。局部信心無法證明整體構形、蛋白身分或體液中的實際結構。</p>'+
     '<small>分子量依模型序列估算，未計入轉譯後修飾。覆蓋率以已定位胜肽的殘基聯集計算。</small>'
   const strip=$('confidence'),g=strip.getContext('2d')
   strip.width=points.length;strip.height=1
   points.forEach((r,i)=>{g.fillStyle=colors[band(r.plddt)];g.fillRect(i,0,1,1)})
   strip.onpointermove=ev=>inspect(points[Math.floor(ev.offsetX/strip.clientWidth*points.length)])
   strip.onpointerleave=()=>inspect()
   $('peaks').innerHTML=table(matched.filter(r=>r.accession===id).map(r=>({
     樣本:r.sample_id,受試者:r.subject_id,檢體:r.specimen,'m/z':r.mz,'RT (min)':r.rt,強度:r.intensity,
     胜肽:r.peptide,位置:r.peptide_start+'–'+r.peptide_end,'平均 pLDDT':r.peptide_mean_plddt,'低於 50':r.peptide_low_confidence,
     '蛋白 q':r.protein_q,鑑定來源:r.id_ref
   })))
 })
}

function bindBackbone(d,colors,band,showDetails){
 const canvas=$('backbone'), ctx=canvas.getContext('2d')
 let coords=[],points=[],projection=[],pitch,yaw,zoom,radius,drag
 function draw(){
   const width=canvas.clientWidth,height=canvas.clientHeight
   if(!width||!height||!coords.length)return
   const density=Math.min(2,window.devicePixelRatio||1)
   canvas.width=width*density;canvas.height=height*density
   ctx.scale(density,density)
   let scale=Math.min(width,height)*.49/radius*zoom
   const a=Math.cos(yaw),b=Math.sin(yaw),c=Math.cos(pitch),e=Math.sin(pitch)
   projection=coords.map(([x,y,z],i)=>{
     const t=a*z-b*x
     return {x:width/2+(a*x+b*z)*scale,y:height/2+(c*y-e*t)*scale,z:e*y+c*t,i}
   })
   if($('focusDomain')){
     const xs=projection.map(p=>p.x),ys=projection.map(p=>p.y)
     const x0=Math.min(...xs),y0=Math.min(...ys),dx=Math.max(...xs)-x0,dy=Math.max(...ys)-y0
     const fit=.87*zoom*Math.min(width/dx,height/dy)
     for(const p of projection){
       p.x=width/2+(p.x-x0-dx/2)*fit
       p.y=height/2+(p.y-y0-dy/2)*fit
     }
     scale*=fit
   }
   const thickness=Math.max(3,Math.min(15,scale*1.85))
   const highlight=$('peptides')?.checked
   ctx.lineCap='round';ctx.lineJoin='round'
   // 依殘基分色，兩端各延伸至相鄰 Cα 的中點。
   for(const p of [...projection].sort((u,v)=>u.z-v.z)){
     const residue=points[p.i]
     const color=highlight?(residue.in_peptide?'#007e69':'#bdcdd9'):colors[band(residue.plddt)]
     const weight=thickness*(1+.13*p.z/radius)
     const prev=projection[p.i-1]||p,next=projection[p.i+1]||p
     const stroke=(offset,w,tone)=>{
       ctx.beginPath()
       ctx.moveTo((prev.x+p.x)/2,(prev.y+p.y)/2+offset)
       ctx.lineTo(p.x,p.y+offset)
       ctx.lineTo((next.x+p.x)/2,(next.y+p.y)/2+offset)
       ctx.lineWidth=w;ctx.strokeStyle=tone;ctx.stroke()
     }
     stroke(1,weight+1.5,'rgba(13,48,82,.27)')
     stroke(0,weight,color)
     stroke(-weight*.18,weight*.2,'rgba(255,255,255,.27)')
     const ball=ctx.createRadialGradient(p.x-weight*.17,p.y-weight*.22,0,p.x,p.y,weight*.58)
     ball.addColorStop(0,'rgba(255,255,255,.65)');ball.addColorStop(.48,color);ball.addColorStop(1,'rgba(7,33,57,.35)')
     ctx.beginPath();ctx.arc(p.x,p.y,weight*.58,0,2*Math.PI);ctx.fillStyle=ball;ctx.fill()
   }
 }
 function resetView(){
   pitch=-.53;yaw=.62;zoom=1;draw()
 }
 function magnify(factor){zoom=Math.min(4,Math.max(.4,zoom*factor));draw()}
 function inspect(p){
   $('residue').textContent=p?p.aa+' '+p.position+'　pLDDT '+fmt(p.plddt)+(p.in_peptide?' · 胜肽':''):'Cα 軌跡'
 }
 canvas.onpointerdown=ev=>{canvas.setPointerCapture(ev.pointerId);drag=[ev.clientX,ev.clientY]}
 canvas.onlostpointercapture=()=>{drag=null}
 canvas.onpointerleave=()=>inspect()
 canvas.onpointermove=ev=>{
   if(drag){
     yaw+=(ev.clientX-drag[0])*.012;pitch+=(ev.clientY-drag[1])*.012
     drag=[ev.clientX,ev.clientY];draw();return
   }
   let nearest,dist=19
   for(const p of projection){
     const delta=Math.hypot(ev.offsetX-p.x,ev.offsetY-p.y)
     if(delta<dist){dist=delta;nearest=points[p.i]}
   }
   inspect(nearest)
 }
 canvas.onkeydown=ev=>{
   if(ev.key==='ArrowRight')yaw+=.15
   else if(ev.key==='ArrowLeft')yaw-=.15
   else if(ev.key==='ArrowUp')pitch-=.15
   else if(ev.key==='ArrowDown')pitch+=.15
   else if(ev.key==='+')magnify(1.2)
   else if(ev.key==='-')magnify(1/1.2)
   else return
   ev.preventDefault();draw()
 }
 $('zoomIn').onclick=()=>magnify(1.2)
 $('zoomOut').onclick=()=>magnify(1/1.2)
 $('resetView').onclick=resetView
 if($('peptides'))$('peptides').onchange=()=>{
   $('sourceBadge').textContent=$('sourceBadge').textContent.split(' ｜')[0]+($('peptides').checked?' ｜ 綠色為已定位胜肽':'')
   draw()
 }
 const resize=new ResizeObserver(()=>{if(canvas.isConnected)draw();else resize.disconnect()})
 resize.observe(canvas)
 $('protein').onchange=()=>{
   const id=$('protein').value,p=d.proteins.find(v=>v.accession===id)
   const all=d.residues.filter(v=>v.accession===id)
   points=$('focusDomain')?.checked ? all.filter(r=>r.position>=p.start && r.position<=p.end) : all
   const center=['x','y','z'].map(k=>points.reduce((n,r)=>n+r[k],0)/points.length)
   coords=points.map(v=>[v.x-center[0],v.y-center[1],v.z-center[2]])
   radius=Math.max(1,...coords.map(v=>Math.hypot(...v)))
   $('sourceBadge').textContent=p.simulated_structure?'◇ 合成座標 · 僅供示範':'◇ AlphaFold DB · 預測座標'
   showDetails(p,all,inspect)
   inspect();resetView()
   if($('peptides'))$('peptides').onchange()
 }
 if($('focusDomain'))$('focusDomain').onchange=$('protein').onchange
 $('protein').onchange()
}
