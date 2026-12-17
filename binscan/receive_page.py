"""The /receive page: camera-first, text under it, three outcomes, one card.
One file, one string, same as PAGE in app.py. Every state carries a glyph."""

RECEIVE_PAGE = r"""<!doctype html><html><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">
<title>receive</title>
<style>
body{background:#111;color:#eee;font:17px system-ui;margin:0;padding:12px 12px 80px}
h1{font-size:20px;margin:4px 0 10px}
.row{display:flex;gap:8px;align-items:center;margin:8px 0}
input[type=text],input[type=number]{font:inherit;padding:10px;border-radius:8px;border:1px solid #444;background:#1b1b1b;color:#eee;width:100%}
input[type=number]{width:70px;text-align:right}
button{font:inherit;padding:12px 16px;border-radius:10px;border:0;background:#2b6cb0;color:#fff}
button.big{width:100%;font-size:20px;padding:16px;background:#2f855a}
button.chip{background:#333;padding:8px 12px;font-size:15px}
button.chip.on{background:#2b6cb0}
button.warn{background:#b7791f}
.card{background:#1b1b1b;border:1px solid #333;border-radius:12px;padding:12px;margin:10px 0}
.card.pick{cursor:pointer}
.line{border-top:1px solid #2a2a2a;padding:8px 0}
.muted{color:#999;font-size:14px}
.ok{color:#9ae6b4}.bad{color:#feb2b2}.warnc{color:#fbd38d}
img.thumb{width:56px;height:56px;object-fit:cover;border-radius:8px;background:#222}
#msg{min-height:24px}
.tabs{display:flex;gap:8px}.tabs button{flex:1;background:#333}.tabs button.on{background:#2b6cb0}
.picker{border:1px solid #444;border-radius:10px;margin:8px 0;background:#161616}
.picker .loc{padding:12px;border-top:1px solid #2a2a2a;cursor:pointer}.picker .loc:first-child{border-top:0}
.picker .loc b{display:block}.picker .loc .muted{font-size:13px}
.picker .head{padding:8px;display:flex;gap:8px;align-items:center}
</style></head><body>
<div class="tabs"><button id="tabR" class="on" onclick="tab('R')">Receive</button><button id="tabP" onclick="tab('P')">Pending <span id="pcount"></span></button></div>
<div id="R">
<h1>Receive a box <span class="muted" id="siteTag"></span></h1>
<div class="row">
 <label class="chip" style="flex:1"><input id="photo" type="file" accept="image/*" capture="environment" onchange="go()" style="width:100%"></label>
</div>
<div class="row"><input id="text" type="text" placeholder="or type / dictate a few words" enterkeyhint="go" onkeydown="if(event.key==='Enter')go()"><button onclick="go()">Go</button></div>
<div class="row"><button class="chip" id="siteLRD" onclick="setSite('LRD')">LRD</button><button class="chip" id="siteSLN" onclick="setSite('SLN')">SLN</button><span class="muted">site</span></div>
<div id="msg" class="muted"></div>
<div id="out"></div>
</div>
<div id="P" style="display:none"><h1>Pending</h1><div id="pend"></div></div>
<script>
const $=id=>document.getElementById(id);
let SITE=null, LAST=null, PLAN=null, RECEIPT=null, UNDO_T=null;
try{SITE=localStorage.getItem('binscan.home')||null}catch(e){}
function setSite(s){SITE=s;try{localStorage.setItem('binscan.home',s)}catch(e){};paintSite()}
function paintSite(){['LRD','SLN'].forEach(s=>$('site'+s).classList.toggle('on',SITE===s));$('siteTag').textContent=SITE?'('+SITE+')':'(site?)'}
paintSite();
function tab(t){$('R').style.display=t==='R'?'':'none';$('P').style.display=t==='P'?'':'none';$('tabR').classList.toggle('on',t==='R');$('tabP').classList.toggle('on',t==='P');if(t==='P')loadPending()}
function msg(t,cls){$('msg').innerHTML='<span class="'+(cls||'muted')+'">'+t+'</span>'}
function esc(s){return String(s==null?'':s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]))}
async function jpost(url,body){const r=await fetch(url,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)});let d={};try{d=await r.json()}catch(e){d={error:'HTTP '+r.status+' (not JSON)'}};if(!r.ok)throw new Error(d.error||d.detail||('HTTP '+r.status));return d}
async function go(){
  const fd=new FormData();fd.append('text',$('text').value);fd.append('site',SITE||'');
  const f=$('photo').files[0];if(f)fd.append('photo',f);
  if(!f&&!$('text').value.trim()){msg('[??] shoot the label or type a few words');return}
  msg('[..] reading…');$('out').innerHTML='';
  let d;try{const r=await fetch('/api/receive/match',{method:'POST',body:fd});d=await r.json();if(!r.ok)throw new Error(d.error||r.status)}catch(e){msg('[XX] '+esc(e.message),'bad');return}
  LAST=d;$('photo').value='';
  if(d.site&&!SITE)setSite(d.site);
  if(d.label_error)msg('[!!] label not read ('+esc(d.label_error)+') - matched on the text only','warnc');
  else if(d.label)msg('[OK] read: '+esc([...d.label.orders,...d.label.skus,...d.label.words].join(' · ').slice(0,120)));
  else msg('[OK] matched on text');
  if(d.verdict==='one'){openCard(d.results[0].card,d.results[0]);return}
  if(d.verdict==='several'){$('out').innerHTML='<div class="muted">[??] which one is in your hand?</div>'+d.results.map(cardHtml).join('');return}
  const o=await fetch('/api/receive/open?site='+(SITE||''));const od=await o.json();
  $('out').innerHTML='<div class="muted">[??] no match - every open order'+(SITE?' at '+SITE:'')+', newest first</div>'+(od.orders||[]).map(c=>cardHtml({card:c,decisive:[],shared:[]})).join('')+
   '<button class="chip" onclick="location.href=\'/\'">no PO for this - file it by hand</button>';
  if(d.results&&d.results.length)fetch('/api/receive/unsettled',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({text:d.text,results:d.results.map(r=>({reference:r.reference,po:r.po,score:r.score}))})});
}
const CLOSED={30:'received',40:'CANCELLED',50:'LOST',60:'RETURNED'};
function cardHtml(r){const c=r.card;const tail=(c.supplier_reference||'').slice(-7);const why=(r.decisive&&r.decisive.length)?'[OK] '+r.decisive.join(', '):(r.shared&&r.shared.length?'matches on '+r.shared.join(', '):'');
  const img=(c.lines[0]&&c.lines[0].image)?'<img class="thumb" src="'+esc(c.lines[0].image)+'">':'<div class="thumb"></div>';
  const flag=c.closed?'<div class="warnc">[!!] already '+(CLOSED[c.status]||'closed')+' - a second delivery?</div>':'';
  return '<div class="card pick" onclick=\'openCard('+JSON.stringify(c).replace(/'/g,'&#39;')+')\'><div class="row">'+img+'<div><b>'+esc(c.reference)+'</b> · '+esc(c.issue_date)+' · …'+esc(tail)+' · '+esc(c.supplier)+' · '+esc(c.site||'site?')+'<div class="muted">'+c.lines.map(l=>esc(l.name)+' ×'+l.quantity).join('<br>')+'</div><div class="muted">'+esc(why)+'</div></div></div>'+flag+'</div>'}
async function openCard(c){
  tab('R');$('out').scrollIntoView({block:'start'}); // the plan draws into #out on the Receive tab; a tap from Pending used to build it out of sight
  if(c.closed){$('out').innerHTML='<div class="card"><div class="warnc">[!!] '+esc(c.reference)+' is already '+(CLOSED[c.status]||'closed')+'.</div><div class="muted">A second box for a closed order. Nothing to receive here; keep the box and the order link: <a href="'+esc(c.url)+'">'+esc(c.reference)+'</a></div></div>';return}
  let p;try{p=await jpost('/api/receive/plan',{po:c.po,site:SITE})}catch(e){msg('[XX] '+esc(e.message),'bad');return}
  PLAN=p;renderPlan()}
function renderPlan(){const p=PLAN;const other=p.site&&SITE&&p.site!==SITE?'<div class="warnc">[!!] this order ships to '+esc(p.site)+', you are at '+esc(SITE)+' - boxes do travel; carry on if it is in your hand</div>':'';
  let h='<div class="card"><b>'+esc(p.reference)+'</b> <span class="muted">'+esc(p.when)+'</span>'+other;
  if(p.warnings.length)h+='<div class="bad">[XX] '+p.warnings.map(esc).join('<br>')+'<br><span class="muted">fix the supplier part first; receiving now would book the pack price per piece</span></div>';
  p.lines.forEach((l,i)=>{h+='<div class="line"><div>'+esc(l.name)+' <span class="muted">'+esc(l.sku)+'</span></div><div class="row"><input type="number" min="0" step="any" value="'+l.packs+'" onchange="setPacks('+i+',this.value)"> <span class="muted">of '+l.outstanding+' packs × '+l.pack+' = <b>'+(l.packs*l.pack)+'</b> pieces @ $'+l.unit+'</span></div>'+
    '<div class="row"><span class="muted">to</span> <b>'+esc(l.dest.path)+'</b> <span class="muted">('+esc(l.dest.source)+(l.merge_into?', merges into '+l.before:', new row')+')</span></div>'+
    '<div class="row"><button class="chip" onclick="toReceiving('+i+')">Receiving</button><button class="chip" onclick="pick('+i+')">choose…</button></div><div id="pick'+i+'"></div></div>'});
  h+=p.lines.length?'<button class="big" id="allHere" '+(p.warnings.length?'disabled':'')+' onclick="commit()">All here</button>':'<div class="muted">[OK] nothing outstanding on this order</div>';
  h+='</div>';$('out').innerHTML=h}
async function replan(){const lines={};PLAN.lines.forEach(l=>{lines[l.line]={packs:l.packs,dest:l.dest.pk}});try{PLAN=await jpost('/api/receive/plan',{po:PLAN.po,lines:lines,site:SITE})}catch(e){msg('[XX] '+esc(e.message),'bad')};renderPlan()}
function setPacks(i,v){PLAN.lines[i].packs=parseFloat(v)||0;replan()}
function toReceiving(i){PLAN.lines[i].dest={pk:(PLAN.site||SITE)==='SLN'?472:473,path:'Receiving',source:'chosen'};replan()}
let DRAWERS=null;const GRID=/^[A-Z]+\d+-[A-Z]\d+(C\d+)?$/;
async function pick(i){if(!DRAWERS){const r=await fetch('/api/drawers');DRAWERS=await r.json()}
  // A list you can tap, not a <select>: on the phone a select is a wheel of 600 full-path rows.
  $('pick'+i).innerHTML='<div class="picker"><div class="head"><input type="text" id="pf'+i+'" placeholder="filter: orb, F1-R5, RB-14…" oninput="pickList('+i+')"><button class="chip" onclick="closePick('+i+')">cancel</button></div><div id="pl'+i+'"></div></div>';
  const ah=$('allHere');if(ah)ah.disabled=true;   // the mis-tap of 2026-11-08: the picker sat right above All here
  pickList(i)}
function pickList(i){const site=PLAN.site||SITE||'';const f=($('pf'+i).value||'').trim().toLowerCase();const named=[],grid=[];
  DRAWERS.forEach(g=>{if(site&&!(g.group===site||g.group.startsWith(site+'/')))return;g.items.forEach(it=>{const path=g.group+'/'+it.name;
    if(f&&!path.toLowerCase().includes(f))return;(GRID.test(it.name)?grid:named).push({pk:it.pk,name:it.name,group:g.group,path:path})})});
  let rows=named.concat(f?grid:[]);let note='';
  if(!f&&grid.length)note='<div class="loc muted">'+grid.length+' bins hidden - type part of a bin name (F1-R5…) to see them</div>';
  if(rows.length>60){note='<div class="loc muted">'+(rows.length-60)+' more - narrow the filter</div>';rows=rows.slice(0,60)}
  $('pl'+i).innerHTML=rows.map(r=>'<div class="loc" onclick="chooseLoc('+i+','+r.pk+','+JSON.stringify(r.path).replace(/"/g,'&quot;')+')"><b>'+esc(r.name)+'</b><span class="muted">'+esc(r.group)+'</span></div>').join('')+note||'<div class="loc muted">nothing matches</div>'}
function closePick(i){$('pick'+i).innerHTML='';const ah=$('allHere');if(ah&&!PLAN.warnings.length)ah.disabled=false}
function chooseLoc(i,pk,path){PLAN.lines[i].dest={pk:pk,path:path,source:'chosen'};replan()}
async function commit(){const keep=PLAN.lines.filter(l=>l.packs>0);if(!keep.length){msg('[??] every line is 0 - nothing to book');return}
  msg('[..] booking…');let rc;try{rc=await jpost('/api/receive/commit',{plan:Object.assign({},PLAN,{lines:keep})})}catch(e){msg('[XX] '+esc(e.message)+' - nothing booked','bad');return}
  RECEIPT=rc;msg('[OK] booked','ok');
  let h='<div class="card"><b>'+esc(rc.reference)+'</b> → '+(rc.status===30?'<span class="ok">[OK] CLOSED</span>':'<span class="warnc">[!!] still open - lines outstanding</span>');
  rc.lines.forEach(l=>{const pl=(PLAN.lines.find(x=>x.line===l.line)||{});h+='<div class="line">'+(pl.name?'<div>'+esc(pl.name)+'</div>':'')+l.pieces+' pieces @ $'+l.unit+' → '+esc(l.dest_path)+' <a href="'+esc(l.url)+'">stock '+l.stock+'</a> '+(l.created?'(new row)':'(merged, was '+l.before_qty+')')+
    (pl.part?'<div class="row"><label class="chip" style="display:inline-block;background:#333;padding:8px 12px;border-radius:10px;font-size:15px">photo<input type="file" accept="image/*" capture="environment" style="display:none" onchange="snap(this,'+pl.part+','+JSON.stringify(rc.reference).replace(/"/g,'&quot;')+','+l.line+')"></label><span class="muted" id="ph'+l.line+'"></span></div>':'')+'</div>'});
  h+='<div class="muted">photo: one unit, label upright, filling the frame</div>';
  h+='<div class="row"><button class="warn" id="undoBtn" onclick="undo()">Undo</button><span class="muted" id="undoLeft"></span></div><div class="row"><button class="chip" onclick="goingBack()">going back (return requested)</button></div></div>';
  $('out').innerHTML=h;const until=new Date(rc.undo_until).getTime();clearInterval(UNDO_T);UNDO_T=setInterval(()=>{const s=Math.floor((until-Date.now())/1000);if(s<=0){clearInterval(UNDO_T);$('undoBtn').disabled=true;$('undoLeft').textContent='undo window closed - use binscan_undo.py';return}$('undoLeft').textContent=Math.floor(s/60)+':'+String(s%60).padStart(2,'0')+' left'},1000)}
async function shrink(file){ // phone photos are 3-5 MB HEIC/JPEG; send a 1600 px JPEG
  const img=await new Promise((ok,bad)=>{const i=new Image();i.onload=()=>ok(i);i.onerror=bad;i.src=URL.createObjectURL(file)});
  const k=Math.min(1,1600/Math.max(img.naturalWidth,img.naturalHeight));const c=document.createElement('canvas');
  c.width=Math.round(img.naturalWidth*k);c.height=Math.round(img.naturalHeight*k);c.getContext('2d').drawImage(img,0,0,c.width,c.height);
  URL.revokeObjectURL(img.src);return await new Promise(ok=>c.toBlob(ok,'image/jpeg',0.85))}
async function snap(inp,part,po,line){const f=inp.files[0];if(!f)return;const out=$('ph'+line);out.innerHTML=' [..] sending…';
  try{const b=await shrink(f);const fd=new FormData();fd.append('part',part);fd.append('po',po);fd.append('photo',b,'photo.jpg');
    const r=await fetch('/api/receive/photo',{method:'POST',body:fd});const d=await r.json();if(!r.ok)throw new Error(d.error||r.status);
    out.innerHTML=' <span class="ok">[OK] '+(d.mode==='image'?'now the part picture':'added to the part (it had a picture already)')+'</span>'}
  catch(e){out.innerHTML=' <span class="bad">[XX] '+esc(e.message)+'</span>'}inp.value=''}
async function undo(){msg('[..] undoing…');try{const u=await jpost('/api/receive/undo',{receipt:RECEIPT});msg('[OK] undone - '+esc(u.reference)+' back to status '+u.status,'ok');$('out').innerHTML=''}catch(e){msg('[XX] '+esc(e.message),'bad')}}
async function goingBack(){const c=RECEIPT;if(!c)return;msg('[..] marking going back…');try{const d=await jpost('/api/receive/going-back',{po:c.po});msg('[OK] '+esc(d.action)+' - '+esc(d.reference),'ok')}catch(e){msg('[XX] '+esc(e.message),'bad')}}
async function loadPending(){const r=await fetch('/api/receive/pending?site='+(SITE||''));const d=await r.json();$('pcount').textContent=d.items.length?'('+d.items.length+')':'';
  $('pend').innerHTML=d.items.length?d.items.map(it=>{if(it.kind==='overdue')return '<div class="card"><div class="warnc">[!!] '+esc(it.reference)+' is '+it.days+' days past its date - did it arrive?</div>'+cardHtml({card:it.card,decisive:[],shared:[]})+
      '<div class="muted">here: tap the order to receive it</div><div class="row" id="od'+it.po+'"><button class="chip" onclick="overdue('+it.po+',\'still-coming\')">still coming (+7 days)</button><button class="chip" onclick="overdue('+it.po+',\'lost\','+esc(JSON.stringify(it.reference))+')">never arrived</button></div></div>';
    if(it.kind==='decision')return '<div class="card"><div class="warnc">[??] '+esc(it.reference)+'</div><div>'+esc(it.question)+'</div><div class="muted"><a href="'+esc(it.url)+'">open the order</a> and answer in its note; the morning task reads it</div></div>';
    return '<div class="card"><div class="muted">[??] unsettled '+esc(it.at)+': "'+esc(it.text)+'"</div><div>'+(it.results||[]).map(r=>esc(r.reference)).join(', ')+'</div><button class="chip" onclick="$(\'text\').value='+JSON.stringify(it.text||'')+';tab(\'R\');go()">try again</button></div>'}).join(''):'<div class="muted">[OK] nothing pending</div>';
  if(d.error)$('pend').innerHTML+='<div class="bad">[XX] '+esc(d.error)+'</div>'}
let OD={};
async function overdue(po,action,ref){const box=$('od'+po);
  if(action==='lost'&&!confirm('Mark '+ref+' LOST? It leaves the open orders; a refund mail later books it RETURNED.'))return;
  box.innerHTML='<span class="muted">[..] saving…</span>';
  let d;try{d=await jpost('/api/receive/overdue',{po:po,action:action})}catch(e){box.innerHTML='<span class="bad">[XX] '+esc(e.message)+' - nothing changed</span>';return}
  OD[po]=d;box.innerHTML='<span class="ok">[OK] '+(d.action==='lost'?esc(d.reference)+' marked LOST':esc(d.reference)+' expected by '+esc(d.target_date)+'; back here if still missing 3 days after')+'</span> <button class="warn" onclick="overdueUndo('+po+')">Undo</button>'}
async function overdueUndo(po){const box=$('od'+po);box.innerHTML='<span class="muted">[..] undoing…</span>';
  try{const d=await jpost('/api/receive/overdue',{action:'undo',receipt:OD[po]});delete OD[po];loadPending()}catch(e){box.innerHTML='<span class="bad">[XX] '+esc(e.message)+'</span>'}}
loadPending();
</script></body></html>"""
