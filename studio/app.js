import {optic} from './optic.js'
const $=id=>document.getElementById(id)
const esc=v=>String(v??'—').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]))
const pretty=v=>esc(v).replaceAll('_',' ').replaceAll('-',' ').replace(/^./,c=>c.toUpperCase())
const caseName=k=>/^\d+$/.test(k)?'Sample '+k:pretty(k.split('/').pop())
const category=k=>k.includes('/')?k.split('/')[0]:k==='external'?'external':'samples'
const groups={all:'All',sqlite:'SQLite',samples:'Samples',probes:'Strict probes',challenge:'Challenge',external:'External'}
const params=new URLSearchParams(location.search)
let key,keys=[],report,group='all',serial=0,limit=50
const view=()=>location.hash.slice(1)||'home'
const refs=ids=>[...new Set(ids||[])].map(id=>'<button class="ref" data-ref="'+esc(id)+'">'+esc(id)+'</button>').join('')
const block=obj=>'<pre>'+esc(JSON.stringify(obj,null,2))+'</pre>'
const facts=items=>'<dl>'+items.map(([k,v])=>'<div><dt>'+esc(k)+'</dt><dd>'+esc(v)+'</dd></div>').join('')+'</dl>'
const empty=text=>'<p class="empty">'+esc(text)+'</p>'
function show(title,body){
  $('record').innerHTML='<h3>'+esc(title)+'</h3>'+body
  if(!$('detail').open)$('detail').showModal()
  $('detail').scrollTop=0
}
function status(s,online=false){
  $('state').textContent=s
  $('state').classList.toggle('ok',online)
}
async function api(path){
  const response=await fetch('/api/'+path,{signal:AbortSignal.timeout(65000)})
  if(!response.ok)throw Error('Check the snapshot and read budget, then try again.')
  return response.json()
}
function library(){
  $('groups').innerHTML=Object.entries(groups).filter(([g])=>g==='all'||keys.some(k=>category(k)===g)).map(([g,name])=>
    '<button data-group="'+g+'" aria-pressed="'+(g===group)+'">'+name+'</button>').join('')
  const term=$('search').value.toLowerCase().trim()
  $('cases').innerHTML=keys.filter(k=>(group==='all'||category(k)===group)&&(k+' '+caseName(k)).toLowerCase().includes(term))
    .map(k=>'<button class="row case" data-case="'+esc(k)+'"><small>'+groups[category(k)]+'</small><strong>'+caseName(k)+'</strong><span>'+(key===k?'Selected ':'')+'↗</span></button>').join('')||empty('No cases match. Change the filter or clear the search.')
}
function route(){
  const page=view(),home=['home','library'].includes(page)
  $('home').hidden=!home
  $('review').hidden=home
  $('detail').close()
  document.querySelectorAll('nav a').forEach(a=>{
    if(a.hash==='#'+(home?'home':page))a.setAttribute('aria-current','page')
    else a.removeAttribute('aria-current')
  })
  if(report&&!home){
    if(page==='timeline') timeline()
    else if(page==='evidence')evidence()
    else diagnosis()
    if(!matchMedia('(prefers-reduced-motion: reduce)').matches)
      $('content').animate([{opacity:0,transform:'translateY(12px)'},{opacity:1,transform:'none'}],{duration:280})
  }
  if(page==='library') requestAnimationFrame(()=>$('library').scrollIntoView())
  else window.scrollTo(0,0)
}
async function load(k,budget=limit){
  const seq=++serial
  key=k;limit=budget;report=null
  $('error').hidden=true
  $('save').disabled=true
  $('selected').innerHTML=groups[category(k)]+' &nbsp; / &nbsp; '+caseName(k)
  $('switcher').innerHTML='← &nbsp; '+$('selected').innerHTML
  $('snapshot').textContent='Reading snapshot…'
  $('content').innerHTML=empty('Checking the selected run…')
  $('budget').value=budget
  library()
  status('Investigating')
  const query=new URLSearchParams({case:k,budget})
  history.replaceState(null,'','?'+query+location.hash)
  try{
    const data=await api('report?'+query)
    if(seq!==serial)return
    report=data
    $('snapshot').innerHTML='<small>'+esc(data.signal.asset)+' / '+esc(data.signal.partition)+'</small><strong>'+pretty(data.signal.kind)+' signal</strong>'
    $('save').disabled=false
    status('Read only',true)
    route()
  }catch(e){
    if(seq!==serial)return
    status('Unavailable')
    $('error').hidden=false
    $('error').innerHTML='Could not read this snapshot. Check the server and input files. <button id="retry">Retry</button>'
    $('retry').onclick=()=>load(k,budget)
    $('snapshot').textContent='Snapshot unavailable'
    $('content').innerHTML=empty('No result available.')
  }
}
function diagnosis(){
  const d=report, m=d.detection.length===1?d.detection[0]:null
  const support=d.hypotheses.filter(h=>h.verdict==='supported')
  const title=support.length>1?support.length+' contributing causes':support[0]?.mechanism||d.summary
  const chain=h=>'<article><div class="line"><small>'+pretty(h.verdict)+' · '+esc(h.rule||'Unclassified')+'</small><small>'+esc(h.asset)+' / '+esc(h.run)+'</small></div>'+
    '<h4>'+esc(h.mechanism)+'</h4>'+
    (h.path?'<div class="flow">'+h.path.map(a=>'<b>'+esc(a)+'</b>').join('<i>→</i>')+'</div>':'')+
    (h.occurrence?facts([['Occurrence',h.occurrence],['Run',h.applicability],['Propagation',h.propagation],['Explains',h.explained?.join(', ')||'Unresolved']]):'')+
    '<div class="refs">'+refs(h.refs)+'</div></article>'
  $('content').innerHTML='<small class="eyebrow">'+pretty(d.status)+' &nbsp; / &nbsp; '+esc(d.signal.asset)+' · '+esc(d.signal.partition)+'</small>'+
    '<h2>'+esc(title)+'</h2>'+facts([['Severity',d.severity],['Confidence',d.confidence],['Domain',d.failure_domains.join(', ')||d.classification],['Reads',d.usage.tool_calls+' / '+limit]])+
    '<div class="split"><section><h3>What happened</h3>'+
    (m?'<p>'+esc(m.actual)+' of '+esc(m.expected)+' rows arrived. The delay was '+m.delay_minutes+' min against a '+m.sla_minutes+' min limit. '+refs([m.ref])+'</p>':empty('A single target measurement is required.'))+
    '<p>'+esc(d.rationale)+'</p>'+
    (d.first_observed?'<p>First observed at <b>'+esc(d.first_observed)+'</b>. Affected assets include '+esc(d.impact.join(', '))+'.</p>':'')+
    (d.missing.length?'<h3>Missing evidence</h3><ul>'+d.missing.map(v=>'<li>'+esc(v)+'</li>').join('')+'</ul>':'')+
    '<h3>Dependency transfers</h3>'+ (d.dependencies.map(e=>'<p>'+esc(e.src)+' → '+esc(e.dst)+' '+refs([e.ref])+'<br><small>'+(e.input_rows!=null?e.input_rows+' / '+e.expected_rows+' rows · '+esc(e.consumed_at):e.affected?'Reported impact':'No reported impact')+'</small></p>').join('')||empty('No transfers recorded.'))+
    '<a class="under" href="#timeline">Open timeline →</a></section><section><h3>Hypotheses</h3>'+
    ([...support,...d.hypotheses.filter(h=>h.verdict!=='supported')].map(chain).join('')||empty('No candidate failures to review.'))+
    '<a class="under" href="#evidence">Inspect evidence →</a></section></div>'+
    '<footer><button id="recovery">Run SQLite recovery demo ↗</button><small>Independent three-snapshot example</small></footer>'
  $('recovery').onclick=async()=>{
    show('Recovery demo',empty('Comparing snapshots…'))
    try{
      const a=await api('recovery')
      if($('detail').open)show('SQLite recovery',facts([['Duplicates',a.duplicates.length],['Recoveries',a.recoveries.length],['Conflicts',a.conflicting_observations.length]])+
        a.recoveries.map(r=>'<p>'+pretty(r.state)+' · '+r.elapsed_seconds/60+' min between observations</p>').join('')+
        a.reports.map(r=>'<p>'+esc(r.incident_id)+'<br>'+esc(r.summary)+'</p>').join('')+'<a class="under" target="_blank" href="/api/recovery">Full recovery JSON ↗</a>')
    }catch{if($('detail').open)show('Recovery demo',empty('Unable to read the SQLite examples.'))}
  }
}
function timeline(){
  const d=report
  $('content').innerHTML='<div class="heading"><h2>Timeline</h2><select id="asset" aria-label="Filter by asset"><option value="">All assets</option>'+
    [...new Set(d.timeline.map(t=>t.asset))].map(a=>'<option>'+esc(a)+'</option>').join('')+'</select></div><p>UTC · Events from the retrieved evidence</p><div id="events"></div>'
  function events(){
    $('events').innerHTML=d.timeline.filter(t=>!$('asset').value||t.asset===$('asset').value).map(t=>{
      const e=d.evidence[t.ref]
      const detail=[e.run,e.status,e.field,e.value,e.event,e.src&&e.src+' → '+e.dst,e.actual!=null?e.actual+' of '+e.expected+' rows':null,e.revision,e.code].filter(v=>v!=null).join(' · ')
      return '<button class="row event" data-ref="'+esc(t.ref)+'"><time>'+esc(t.time.slice(0,10))+'<br>'+esc(t.time.slice(11,19))+'</time><strong>'+esc(t.asset)+'<small>'+pretty(t.source)+'</small></strong><span>'+esc(detail)+'</span><small>'+esc(t.ref)+' ↗</small></button>'
    }).join('')||empty('No timed records for this investigation.')
  }
  $('asset').onchange=events;events()
}
function evidence(){
  const d=report
  $('content').innerHTML='<div class="heading"><h2>Evidence</h2><input type="search" id="filter" aria-label="Search evidence" placeholder="Search evidence"></div>'+
   '<div class="tabs" id="modes"></div><div id="ledger"></div>'
  let mode='Records'
  const sets={Records:Object.entries(d.evidence),Reads:d.trace,Decisions:d.updates,Usage:[d.usage,d.usage_policy]}
  function draw(){
    $('modes').innerHTML=Object.keys(sets).map(k=>'<button data-mode="'+k+'" aria-pressed="'+(k===mode)+'">'+k+' '+sets[k].length+'</button>').join('')
    $('ledger').innerHTML=sets[mode].map((item,i)=>{
      if(!JSON.stringify(item).toLowerCase().includes($('filter').value.toLowerCase()))return ''
      if(mode==='Records'){
        const [id,r]=item
        return '<button data-ref="'+esc(id)+'" class="row record"><small>'+esc(id)+'</small><strong>'+esc(r.source)+'.json · '+r.row+'</strong><span>'+esc([r.asset||r.src,r.run||r.dst,r.field,r.value].filter(v=>v!=null).join(' / '))+'</span><span>↗</span></button>'
      }
      const label=item.reason||item.decision||(item.opened?'Candidates · '+(item.opened.join(', ')||'none'):(i?'Read policy':'Run statistics'))
      return '<details><summary>'+ (i+1)+' &nbsp; '+esc(label)+'</summary>'+refs(item.refs)+block(item)+'</details>'
    }).join('')||empty('No matching records. Try another tab or clear the search.')
  }
  $('modes').onclick=e=>{if(e.target.dataset.mode){mode=e.target.dataset.mode;$('filter').value='';draw()}}
  $('filter').oninput=draw;draw()
}
document.addEventListener('click',e=>{
  const btn=e.target.closest('button')
  if(!btn)return
  const {ref,case:k,group:g}=btn.dataset
  if(ref&&report){
    const r=report.evidence[ref]
    show(ref+' · '+r.source+'.json',facts([['Source row',r.row],['Asset',r.asset||r.src],['Run',r.run||r.src_run]])+block(r))
  }
  if(k){location.hash='diagnosis';load(k)}
  if(g){group=g;library()}
})
$('search').oninput=library
$('rerun').onclick=()=>{if($('budget').reportValidity())load(key,Number($('budget').value))}
$('save').onclick=()=>{
  const a=document.createElement('a')
  a.href=URL.createObjectURL(new Blob([JSON.stringify(report,null,2)],{type:'application/json'}))
  a.download='Drishti-'+key.replaceAll('/','-')+'.json';a.click()
  setTimeout(()=>URL.revokeObjectURL(a.href),1000)
}
window.addEventListener('hashchange',route)
window.addEventListener('popstate',()=>{
  const url=new URLSearchParams(location.search)
  const k=url.get('case'), b=Number(url.get('budget'))
  if(keys.includes(k)&&Number.isInteger(b)&&b>=3&&b<=100&&(k!==key||b!==limit))load(k,b)
})
optic($('model'))
async function start(){
  try{
    const data=await api('cases')
    keys=data.cases
    const b=Number(params.get('budget'))
    for(const [id,step] of [['prev',-1],['next',1]])$(id).onclick=()=>load(keys[(keys.indexOf(key)+step+keys.length)%keys.length])
    route()
    await load(keys.includes(params.get('case'))?params.get('case'):data.initial,Number.isInteger(b)&&b>=3&&b<=100?b:50)
  }catch{
    status('Offline')
    $('error').hidden=false
    $('error').innerHTML='The case library is unavailable. <button id="reload">Reconnect</button>'
    $('reload').onclick=()=>location.reload()
  }
}
start()
