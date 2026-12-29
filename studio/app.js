import {request,intake,workbench,observationText,words,clean,cause,headline,recordTitle,rows} from './review.js'
import {optic} from './optic.js'
const $=id=>document.getElementById(id)
const esc=v=>String(v??'—').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]))
const pretty=v=>esc(v).replaceAll('_',' ').replaceAll('-',' ').replace(/^./,c=>c.toUpperCase())
// Presentation labels for bundled demos only. Reports come from the investigation API.
const topics=['A late delivery','A missing column','Unexpected extra rows','A service interruption','A blocked sign-in','A memory spike','Too many requests','Blank fields','An application crash','An alert on a healthy report','Two possible runs','A recorded run selection','Two failing paths','An unfamiliar error']
const titles={'sqlite/fanout':'The empty parcel report','sqlite/dropped':'Missing records','sqlite/duplicate':'Repeated parcel IDs','sqlite/healthy':'An on-time delivery','sqlite/nulls':'Missing field values','sqlite/recovered':'A report returns to normal','sqlite/retry_failure':'A failed retry','sqlite/schema':'A change in column names',external:'Your connected snapshot'}
const caseName=k=>k.startsWith('import/')?'Captured evidence':esc(titles[k]||(/^\d+$/.test(k)&&topics[Number(k)-1])||k.split('/').pop().replace(/[_-]/g,' ').replace(/^./,c=>c.toUpperCase()))
const category=k=>k.includes('/')?k.split('/')[0]:k==='external'?'external':'samples'
const groups={intro:'Start here',sqlite:'Database runs',samples:'Everyday alerts',probes:'Evidence checks',challenge:'Complex cases',external:'Your data',all:'All'}
const guides={intro:'Try these three examples first. Each one teaches a different part of an investigation.',sqlite:'Explore how real database queries work on simulated parcel records.',samples:'Compare typical pipeline problems, false alarms and uncertain findings.',probes:'See how the conclusion changes when a record is missing or the timing is wrong.',challenge:'Explore trickier situations with retries, competing explanations or misleading signals.',external:'Inspect the snapshot you supplied when starting Drishti.',all:'Browse every available snapshot or search by topic or ID.'}
const intro={'sqlite/fanout':'Follow 60 parcel records through a merge and find out why none arrived.','10':'See how Drishti checks whether an alert needs action.','11':'Find out what happens when the evidence points to two different runs.'}
let pageIndex=0
const params=new URLSearchParams(location.search)
let key,keys=[],report,group='intro',serial=0,limit=50
const view=()=>location.hash.slice(1)||'home'
const refs=ids=>{
  const list=[...new Set(ids||[])].filter(id=>Object.hasOwn(report.evidence,id))
  const button=id=>'<button class="ref" data-ref="'+esc(id)+'">'+esc(recordTitle(report.evidence[id]))+' ↗</button>'
  if(list.length<=2)return list.map(button).join(' ')
  const priority=id=>['join_rows','input_rows'].includes(report.evidence[id].field)&&report.evidence[id].value!=null?0:1
  list.sort((a,b)=>priority(a)-priority(b))
  return '<div class="proof">'+list.slice(0,2).map(button).join(' ')+'<details><summary>More records ('+(list.length-2)+')</summary>'+list.slice(2).map(button).join(' ')+'</details></div>'
}
const safeVerdict=v=>v==='supported'?'Supported by evidence':v==='refuted'?'Ruled out':esc(words(v))
const noteImpact=d=>d.impact.length?'<p>Affected steps · '+esc(d.impact.map(words).join(', '))+'</p>':''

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
  const term=$('search').value.toLowerCase().trim()
  const available=Object.keys(groups).filter(g=>g==='all'||g==='intro'||keys.some(k=>category(k)===g))
  if(!$('groups').children.length&&keys.length)$('groups').innerHTML=available.map(g=>'<button data-group="'+g+'">'+groups[g]+'</button>').join('')
  for(const tab of $('groups').children)tab.setAttribute('aria-pressed',tab.dataset.group===group)
  const list=group==='intro'?['sqlite/fanout','10','11'].filter(k=>keys.includes(k)):keys.filter(k=>(group==='all'||category(k)===group)&&(k+' '+caseName(k)+' '+groups[category(k)]+' '+(intro[k]||guidance(k))).toLowerCase().includes(term))
  const first=pageIndex*5
  $('guide').textContent=guides[group]
  $('cases').innerHTML=list.slice(first,first+5).map(k=>
    '<button class="row case" data-case="'+esc(k)+'"><small>'+groups[category(k)]+(/^[0-9]+$/.test(k)?' / '+esc(k):'')+'</small><div><strong>'+caseName(k)+'</strong><div class="detail">'+esc(intro[k]||guidance(k))+'</div></div><span>Open ↗</span></button>').join('')||empty('No matching cases. Try a different search.')
  $('range').textContent=list.length?(first+1)+'–'+Math.min(first+5,list.length)+' of '+list.length:'0 cases'
  $('prev').disabled=!pageIndex
  $('next').disabled=first+5>=list.length
  $('pager').hidden=list.length<=5
}
const questions={
  "01": "Did the first step finish before the delivery deadline?",
  "02": "Did the incoming file include every column the next step needs?",
  "03": "Did combining two tables create more rows than expected?",
  "04": "Was the upstream service healthy when the request failed?",
  "05": "Were the credentials still valid when the pipeline tried to connect?",
  "06": "How much memory could the transformation use?",
  "07": "Did repeated requests exceed the service limit?",
  "08": "How many blank values did the data rules allow?",
  "09": "Compare the crash time with the latest code change.",
  "12": "Can a record identifying the chosen run settle a tie?",
  "13": "Could failures on separate paths both affect the report?",
  "14": "What can Drishti establish about a problem it has never seen?",
  "dropped": "Did all the records that entered the pipeline reach the output?",
  "duplicate": "Does each parcel appear only once?",
  "healthy": "Does the final count match the expected delivery?",
  "nulls": "Which fields were left empty?",
  "recovered": "Compare the latest delivery with the earlier alert.",
  "retry_failure": "Which attempt supplied the report?",
  "schema": "Does the table still contain the columns the report needs?",
  "after-cutoff": "Should records created after the investigation count?",
  "before-completion": "Could the downstream step have used an unfinished run?",
  "conflicting-limit": "Which delivery rule applies when two limits disagree?",
  "contradictory-selection": "What if two records name different runs as the source?",
  "equal-count-does-not-explain-failure": "Can a matching row count explain a separate error?",
  "healthy-on-sla": "Does arriving exactly at the deadline count as late?",
  "historical-decoy": "Can an old failure explain a new alert?",
  "lone-attempt-no-manifest": "Is one visible attempt enough to prove which run supplied the data?",
  "lone-attempt-wrong-id": "Does the only visible attempt match the recorded run ID?",
  "missing-target": "Can the alert be checked without a measurement for the report?",
  "missing-transfer": "Is there proof the data reached the next step?",
  "newest-failure-is-unrelated": "Did the latest error affect this delivery?",
  "one-over-limit": "What changes when a measurement crosses the limit by one?",
  "one-unresolved-branch": "How much can be explained when one path is unclear?",
  "other-partition-limit": "Does a rule for a different batch apply here?",
  "parallel-independent-faults": "Which separate failures contributed to the same alert?",
  "selected-retry": "Did the report use the original run or the retry?",
  "two-possible-producers": "Can either of two possible sources be ruled out?",
  "unaffected-shortcut": "Could the report have bypassed the broken step?",
  "unaffected-shortcut-reordered": "Does rearranging the records change the answer?",
  "untrusted-description": "Can a misleading note change what the measurements show?",
  "conflicting-contract": "What if the data rules disagree?",
  "different-mechanism": "Does the observed problem match the suspected failure?",
  "effect-after-consumption": "Could a later change affect data already used?",
  "effect-before-observation": "Did the change occur before the report was measured?",
  "effect-from-old-run": "Does this measurement belong to the current run?",
  "healthy-contract": "Did the delivery meet the agreed requirements?",
  "insufficient-transfer-delay": "Was the transfer slow enough to explain the delay?",
  "late-full-transfer": "What if all the records arrived, but arrived late?",
  "manifest-mismatch": "Do the recorded source and the observed run match?",
  "missing-contract": "Can we judge delivery without a stated requirement?",
  "missing-manifest": "Which run supplied the report if the selection record is missing?",
  "no-effects": "Is there evidence the failure changed the final report?",
  "observed-quarantine": "Did a quality check hold back some records?",
  "quarantine-does-not-explain-delay": "Can a reduction in row count explain a late delivery?",
  "recorded-timeout-delay": "Does the recorded timeout account for the delay?",
  "too-short-to-explain-delay": "Could a brief interruption explain the entire delay?",
  "two-explanations-one-denial": "Which explanation fits the access denial?",
  "unknown-signal": "What can be checked when the alert type is unfamiliar?",
  "unmapped-observation": "Can this observation be linked to the affected report?",
  "volume-healthy": "Did the expected number of records arrive?"
}
function guidance(k){
  return questions[k.split('/').pop()]||'Explore the evidence from this snapshot.'
}
function route(){
  const page=view(),home=['home','how','example'].includes(page)
  $('home').hidden=!home
  $('library').hidden=page!=='library'
  $('intake').hidden=page!=='investigate'
  if(page==='investigate')intake(accept)
  $('review').hidden=home||page==='library'||page==='investigate'
  $('detail').close()
  document.querySelectorAll('nav a').forEach(a=>{
    if(a.hash==='#'+(home?'home':page))a.setAttribute('aria-current','page')
    else a.removeAttribute('aria-current')
  })
  if(report&&!$('review').hidden){
    if(page==='timeline') timeline()
    else if(page==='evidence')evidence()
    else if(page==='approval'||page==='remediation')workbench(report,page==='approval',refs,accept)
    else diagnosis()
    if(!matchMedia('(prefers-reduced-motion: reduce)').matches)
      $('content').animate([{opacity:0,transform:'translateY(12px)'},{opacity:1,transform:'none'}],{duration:280})
  }
  if(home&&page!=='home') $(page).scrollIntoView()
  else window.scrollTo({top:0,behavior:home?'smooth':'instant'})
}
function accept(d,page){
  ++serial
  key=d.source_key;limit=d.usage_policy.read_limit;report=d
  $('error').hidden=true
  $('budget').value=limit
  $('switcher').innerHTML='← &nbsp; '+caseName(key)
  $('save').disabled=false
  status('Read only',true)
  history.replaceState(null,'','?review='+d.package_id+'#'+page)
  route()
}
async function load(k,budget=limit){
  const seq=++serial
  key=k;limit=budget;report=null
  $('error').hidden=true
  $('save').disabled=true
  $('switcher').innerHTML='← &nbsp; '+caseName(k)
  $('content').innerHTML=empty('Checking the selected run…')
  $('budget').value=budget
  library()
  status('Investigating')
  const query=new URLSearchParams({case:k,budget})
  history.replaceState(null,'','?'+query+location.hash)
  try{
    const data=await request('open',{case:k,budget})
    if(seq!==serial)return
    accept(data,view())
  }catch(e){
    if(seq!==serial)return
    status('Unavailable')
    $('error').hidden=false
    $('error').innerHTML='Could not read this snapshot. Check the server and input files. <button id="retry">Retry</button>'
    $('retry').onclick=()=>load(k,budget)
    $('content').innerHTML=empty('No result available.')
  }
}
function diagnosis(){
  const d=report
  const support=d.hypotheses.filter(h=>h.verdict==='supported')
  const other=d.hypotheses.filter(h=>h.verdict!=='supported')
  const chain=h=>`<article class="reason"><small>${safeVerdict(h.verdict)} · ${esc(words(h.asset))}</small>
    <h4>${esc(cause(h))}</h4>
    ${h.path?.length?'<p>'+h.path.map(a=>esc(words(a))).join(' → ')+'</p>':''}
    ${refs(h.refs)}</article>`
  const join=support.find(h=>h.rule==='F3')
  const measures=(join?.refs||[]).map(id=>d.evidence[id]).filter(r=>r&&r.asset===join.asset&&r.run===join.run)
  const value=field=>measures.find(r=>r.field===field&&r.value!=null)?.value
  const input=value('input_rows'),output=value('join_rows')
  const extra=output>input?`<p>Each incoming row should match once. The merge turned <b>${esc(input)}</b> rows into <b>${esc(output)}</b>, adding <b>${output-input}</b> extra rows.${measures.some(r=>r.event==='quarantine')?' The affected rows were held back.':''}</p>`:''
  $('content').innerHTML=`<div class="diagnostic"><small class="eyebrow">${esc(words(d.status))} · ${esc(words(d.signal.asset))}</small>
    <h2>${esc(headline(d))}</h2>
    ${facts([['Severity',d.severity],['Confidence',d.confidence],['Area',clean(d.failure_domains.join(', ')||d.classification)],['Checks used',d.usage.tool_calls+' of '+limit]])}
    <div class="split guide"><section><h3>What happened</h3>
    <p>${esc(clean(observationText(d)))}</p>${extra}
    ${d.missing.length?'<h4>What we still need</h4><ul>'+d.missing.map(v=>'<li>'+esc(clean(v))+'</li>').join('')+'</ul>':''}
    <p><a class="solid" href="#remediation">See next steps →</a></p>
    <details class="fold"><summary>How serious is it?</summary><p>${esc(clean(d.rationale))}</p>${noteImpact(d)}</details>
    <details class="fold"><summary>How the data moved</summary>
    ${d.dependencies.map(e=>'<p>'+esc(words(e.src))+' → '+esc(words(e.dst))+' · '+(e.input_rows!=null?esc(e.input_rows)+' of '+esc(e.expected_rows)+' rows':e.affected?'Affected':'No reported impact')+'</p>'+refs([e.ref])).join('')||empty('No transfers recorded.')}
    <p><a class="under" href="#timeline">Open timeline →</a></p></details></section>
    <section><h3>What the evidence shows</h3>
    ${support.map(chain).join('')||'<p>No cause has been confirmed.</p>'}
    ${other.length?'<details class="fold"><summary>Other explanations checked ('+other.length+')</summary>'+other.map(chain).join('')+'</details>':''}
    <p><a class="under" href="#evidence">View all evidence →</a></p></section></div></div>
    <footer><button id="recovery">Explore a recovery example →</button><small>Separate demo with three snapshots</small></footer>`

  $('recovery').onclick=async()=>{
    show('Recovery demo',empty('Comparing snapshots…'))
    try{
      const a=await api('recovery')
      if($('detail').open)show('SQLite recovery',facts([['Duplicates',a.duplicates.length],['Recoveries',a.recoveries.length],['Conflicts',a.conflicting_observations.length]])+
        a.recoveries.map(r=>'<p>'+pretty(r.state)+' · '+r.elapsed_seconds/60+' min between observations</p>').join('')+
        a.reports.map(r=>'<p>'+esc(clean(r.summary))+'</p>').join(''))
    }catch{if($('detail').open)show('Recovery demo',empty('Unable to read the SQLite examples.'))}
  }
}
function timeline(){
  const d=report
  $('content').innerHTML='<div class="heading"><h2>Timeline</h2><select id="asset" aria-label="Filter by asset"><option value="">All assets</option>'+
    [...new Set(d.timeline.map(t=>t.asset))].map(a=>'<option value="'+esc(a)+'">'+esc(words(a))+'</option>').join('')+'</select></div><p>UTC · Events from the retrieved evidence</p><div id="events"></div>'
  function events(){
    $('events').innerHTML=d.timeline.filter(t=>!$('asset').value||t.asset===$('asset').value).map(t=>{
      const e=d.evidence[t.ref]
      return '<button class="row event" data-ref="'+esc(t.ref)+'"><time>'+esc(t.time.slice(0,10))+'<br>'+esc(t.time.slice(11,19))+'</time><strong>'+esc(words(t.asset))+'<small>'+esc(words(t.source))+'</small></strong><span>'+esc(recordTitle(e))+'</span><small>View →</small></button>'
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
      if(!(JSON.stringify(item)+(mode==='Records'?recordTitle(item[1]):'')).toLowerCase().includes($('filter').value.toLowerCase()))return ''
      if(mode==='Records'){
        const [id,r]=item
        return '<button data-ref="'+esc(id)+'" class="row record"><small>'+esc(words(r.source))+'</small><strong>'+esc(words(r.asset||r.src||r.source))+'</strong><span>'+esc(recordTitle(r))+'</span><span>View →</span></button>'
      }
      const label=mode==='Reads'?words(item.tool):mode==='Usage'?(i?'Check limits':'Investigation statistics'):item.decision||'Possible causes'
      const {refs:links,ranking,model_hypotheses,opened,...fields}=item
      if(fields.filters && !Object.keys(fields.filters).length)delete fields.filters
      if(fields.tool)fields.tool=words(fields.tool)
      if(fields.asset)fields.asset=words(fields.asset)
      if(fields.reason==='Identify reported asset and partition')fields.reason='Find the affected step and batch'
      if(fields.decision===label)delete fields.decision
      if(fields.reason==='Compare possible producers')fields.reason='Check which step supplied the data'
      return '<details class="fold"><summary>'+ (i+1)+' &nbsp; '+esc(label==='Compare possible producers'?'Check which step supplied the data':clean(label))+'</summary>'+refs(links)+rows(fields)+'</details>'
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
    const {source,row,asset,field,value,...details}=r
    show(recordTitle(r),'<p class="origin">'+esc(words(source))+' · Source row '+esc(row)+'</p>'+
      rows({asset:asset?words(asset):null,...details,field:field?words(field):null,value}))
  }
  if(k){location.hash='diagnosis';load(k,btn.closest('#example')?50:limit)}
  if(g){group=g;pageIndex=0;$('search').value='';library()}
})
$('search').oninput=()=>{pageIndex=0;group=$('search').value?'all':'intro';library()}
$('rerun').onclick=()=>{if($('budget').reportValidity())load(key,Number($('budget').value))}
$('save').onclick=()=>{
  const a=document.createElement('a')
  a.href=URL.createObjectURL(new Blob([JSON.stringify(report,null,2)],{type:'application/json'}))
  a.download='Drishti-'+report.package_id+'.json';a.click()
  setTimeout(()=>URL.revokeObjectURL(a.href),1000)
}
window.addEventListener('hashchange',route)
window.addEventListener('popstate',()=>{
  const url=new URLSearchParams(location.search)
  const k=url.get('case'), b=Number(url.get('budget'))
  const review=url.get('review')
  if(review&&review!==report?.package_id){
    const n=++serial
    request('package?id='+encodeURIComponent(review)).then(d=>{if(n===serial)accept(d,view())}).catch(()=>status('Unavailable'))
    return
  }
  if(keys.includes(k)&&Number.isInteger(b)&&b>=3&&b<=100&&(k!==key||b!==limit))load(k,b)
})
optic($('model'))
async function start(){
  try{
    const data=await api('cases')
    keys=data.cases
    const b=Number(params.get('budget'))
    for(const [id,step] of [['prev',-1],['next',1]])$(id).onclick=()=>{pageIndex+=step;library();$('groups').scrollIntoView({block:'start'})}
    route()
    if(params.has('review')){
      const prior=await request('package?id='+encodeURIComponent(params.get('review')))
      library()
      accept(prior,view())
    }
    else await load(keys.includes(params.get('case'))?params.get('case'):data.initial,Number.isInteger(b)&&b>=3&&b<=100?b:50)
  }catch{
    status('Offline')
    $('error').hidden=false
    $('error').innerHTML='The case library is unavailable. <button id="reload">Reconnect</button>'
    $('reload').onclick=()=>location.reload()
  }
}
start()
const steps=[...$('steps').children]
function focusLayer(i){
  steps.forEach((el,n)=>el.setAttribute('aria-expanded',n===i))
  $('how').dataset.stage=i
}
steps.forEach((el,i)=>el.onclick=()=>focusLayer(i))
focusLayer(0)
const motion=matchMedia('(prefers-reduced-motion: reduce)')
const stack=document.querySelector('.stack')
const assembly=stack.querySelector('.assembly')
const counts=[60,75,0]
const lines=['60 records entered the pipeline. Each parcel should appear exactly once.','Some parcels matched more than one row in a second table. The merge produced 15 extra rows.','The merge broke the one-row-per-parcel rule. The run failed, leaving the report empty.']
$('dots').innerHTML='<i></i>'.repeat(75)
const walk=[...$('walk').children]
walk.forEach((button,i)=>button.onclick=()=>{
  walk.forEach((el,n)=>el.setAttribute('aria-pressed',n===i))
  $('count').dataset.phase=i
  $('count').querySelector('b').textContent=counts[i]
  $('count').querySelector('small').textContent=['Incoming records','Rows after merge','Rows delivered'][i]
  $('explain').textContent=lines[i]
})
const reveal=new IntersectionObserver(entries=>{
  for(const entry of entries)if(entry.isIntersecting)entry.target.classList.add('shown')
},{threshold:.12})
document.querySelectorAll('.scene,.ending').forEach(el=>reveal.observe(el))
function depth(){
  if(motion.matches||$('home').hidden)return
  const r=stack.getBoundingClientRect()
  const t=Math.max(0,Math.min(1,(innerHeight-r.top)/(innerHeight*.62)))
  assembly.style.setProperty('--gap',(5+t*21)+'%')
}
window.addEventListener('scroll',depth,{passive:true})
window.addEventListener('resize',depth)
depth()
const ring=document.createElement('div')
ring.id='focusRing'
document.body.append(ring)
document.addEventListener('pointermove',e=>{
  if(e.pointerType!=='mouse'||motion.matches)return
  ring.style.transform='translate3d('+e.clientX+'px,'+e.clientY+'px,0)'
  ring.classList.toggle('target',!!e.target.closest('button,a,summary,canvas'))
  ring.hidden=!!e.target.closest('input,dialog')
  if(!stack.offsetWidth||stack.getBoundingClientRect().top>innerHeight)return
  assembly.style.transform='rotateY('+((e.clientX/innerWidth-.5)*23)+'deg) rotateX('+((.5-e.clientY/innerHeight)*15)+'deg)'
})
document.documentElement.onpointerleave=()=>ring.hidden=true

