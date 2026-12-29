// Local workflow. Input fields never provide a system path, query or executable operation.
const el=id=>document.getElementById(id)
const safe=x=>String(x??'').replace(/[&<>"']/g,k=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[k]))
export async function request(path,payload){
  const response=await fetch('/api/'+path,payload?{method:'POST',headers:{'Content-Type':'application/json','X-Drishti':'review'},body:JSON.stringify(payload)}:{})
  const data=await response.json()
  if(!response.ok)throw Error(data.error||'Unable to open review')
  return data
}
function download(name,data,type='application/json'){
  const link=document.createElement('a')
  link.href=URL.createObjectURL(new Blob([type==='application/json'?JSON.stringify(data,null,2):data],{type}))
  link.download=name
  link.click()
  setTimeout(()=>URL.revokeObjectURL(link.href),1500)
}
const openReview=id=>'?review='+encodeURIComponent(id)+'#approval'
const note=(label,value)=>'<p><b>'+safe(label)+'</b><br>'+safe(value)+'</p>'

export async function intake(accept){
  const area=el('intake')
  area.innerHTML=`<small class="eyebrow">01 / Evidence sources</small><h2>Investigate</h2>
  <div class="split"><section><h3>Check the latest batch</h3>
  <p>Start here to check the newest data from the connected source. No upload needed.</p>
  <button class="solid" id="capture">Capture latest batch →</button>
  <h3>Or upload incident data</h3>
  <p>Use a JSON file or ZIP. Remove personal details and secrets first. This device saves a copy of the review.</p>
  <details class="fold"><summary>What files do I need?</summary>
  <p>Use the example format or include signal.json and metrics.json. Add the processing history, selected inputs and transfers to help explain the cause.</p>
  <a class="under" href="/example.json" download="incident.json">Download an example ↓</a></details>
  <form id="bundle"><input aria-label="Incident files" id="files" type="file" multiple required>
  <button class="outline">Investigate files →</button></form>
  <p id="feedback" role="status"></p></section>
  <section><h3>Recent reviews</h3><div id="recent"></div></section></div>`
  async function submit(path){
    const status=el('feedback')
    if(!status||area.dataset.busy==='1')return
    area.dataset.busy='1'
    status.textContent='Reading evidence…'
    try{
      const payload={budget:50}
      if(path==='import'){
        const files=[...el('files').files]
        if(files.length>32||files.reduce((x,f)=>x+f.size,0)>6000000)throw Error('Choose at most 32 files totalling 6 MB.')
        payload.files=await Promise.all(files.map(async f=>{
          const bytes=new Uint8Array(await f.arrayBuffer())
          let raw=''
          for(let i=0;i<bytes.length;i+=16384)raw+=String.fromCharCode(...bytes.subarray(i,i+16384))
          return {name:f.name,data:btoa(raw)}
        }))
      }
      const result=await request(path,payload)
      if(!area.hidden&&status.isConnected)accept(result,'diagnosis')
    }catch(e){status.textContent=e.message}
    finally{area.dataset.busy='0'}
  }
  el('bundle').onsubmit=e=>{e.preventDefault();submit('import')}
  el('capture').onclick=()=>submit('capture')
  try{
    const data=await request('recent')
    el('recent').innerHTML=data.map(r=>'<a class="journal" href="'+openReview(r.id)+'"><small>'+safe(r.state)+' · v'+r.version+' · '+'Review '+(data.indexOf(r)+1)+'</small><br>'+safe(words(r.incident.split('/')[0]))+' · '+safe(clean(r.incident.split('/').pop()))+'</a>').join('')||'<p>No saved reviews yet.</p>'
  }catch{el('recent').textContent='Local history unavailable.'}
}
export function observationText(d) {
  if(d.detection.length!==1)return 'A single target measurement is required.'
  const m=d.detection[0]
  if(m.comparison && !['volume','freshness','volume_or_freshness','unspecified'].includes(d.signal.kind)) {
    const rule={max:'maximum',min:'minimum',equal:'expected'}[m.comparison]
    return words(m.metric_id)+' measured '+m.observed+' '+m.unit+' · '+rule+' '+m.limit+' '+m.unit
  }
  return m.actual==null?'Missing delivery measurement':m.actual+' of '+m.expected+' rows arrived. Delay: '+m.delay_minutes+' min. Allowed: '+m.sla_minutes+' min.'
}
// Only the presentation changes. Retain original IDs and receipts in exports.
const labels = new Map(Object.entries({
  ingest:'Data intake',transform:'Processing',report:'Report',signal:'Alert',metrics:'Measurements',
  profiles:'Data checks',runs:'Processing history',manifests:'Selected inputs',effects:'Observed impact',
  code:'Software version',edges:'Data transfers',changes:'Settings',logs:'Activity log',history:'Past incidents',
  join_rows:'Rows after merging',input_rows:'Rows received',rows_before:'Rows before processing',
  rows_after:'Rows after processing',unique_required:'One match required',preserve_rows:'Keep all rows',
  asset:'Step',partition:'Batch',run:'Attempt',src_run:'Sending attempt',dst_run:'Receiving attempt',
  src:'From',dst:'To',time:'Time',sla_minutes:'Time limit in minutes',delay_minutes:'Delay in minutes',
  tool_calls:'Evidence checks',read_limit:'Maximum checks',elapsed_ms:'Time taken in milliseconds',
  local_model_calls:'Local AI requests',tokens:'AI tokens used',lost_rows:'Rows held back',
  quarantine:'Rows held for review',actual:'Rows delivered',expected:'Rows expected',volume:'Row count'
}))
export const words=x=>labels.get(x)||String(x??'Unknown').replace(/anon_[a-z0-9]+/gi,'private ID').replaceAll('_',' ').replace(/^./,c=>c.toUpperCase())
export const clean=x=>String(x??'').replace(/anon_[a-z0-9]+/gi,'private ID').replace(/\bE\d+\b/g,'source record')
const causes=new Map(Object.entries({
  F1:'Processing took too long',F1b:'The job waited too long to start',F2:'Required columns were missing',
  F2b:'Some values had the wrong format',F3:'The merge created extra rows',F3b:'Processing removed required rows',
  F4:'A service reported errors',F4b:'The service reached its usage limit',F5:'Sign-in credentials expired',
  F5b:'An access rule blocked the request',F6:'The job ran out of memory',F6b:'There was too little disk space',
  F7:'The service received too many requests',F7b:'The service failed to respond after retries',
  F8:'Too many values were missing',F8b:'Too many entries shared the same key',F8c:'A quality measure exceeded its limit',
  F9:'The application failed after an update',F9b:'A required software component was out of date'
}))
export const cause=h=>causes.get(h.rule)||clean(h.mechanism||h.hypothesis||'Other possible cause')
export function headline(d){
  const found=d.hypotheses.filter(h=>h.verdict==='supported')
  if(d.status==='false alarm')return 'The alert was a false alarm'
  if(d.status==='partial')return 'Only part of the issue is explained'
  if(d.status!=='diagnosed')return 'We need more evidence'
  return found.length===1?cause(found[0]):found.length?found.length+' causes found':'Issue confirmed'
}
export function recordTitle(r){
  if(r.event)return words(r.event)+(r.lost_rows!=null?' · '+r.lost_rows+' rows':'')
  if(r.actual!=null)return r.actual+' of '+r.expected+' rows delivered'
  if(r.observed!=null)return words(r.metric_id)+' · '+r.observed+' '+r.unit
  if(r.src)return words(r.src)+' → '+words(r.dst)
  if(r.field==='join_rows')return r.value+' rows after merging'
  if(r.field==='input_rows')return r.value+' incoming rows'
  if(r.field)return words(r.field)+(r.value!=null?' · '+(['unique_required','preserve_rows'].includes(r.field)?(Number(r.value)===1?'Yes':'No'):clean(r.value)):'')
  if(r.status)return words(r.asset)+' · '+(r.status==='ok'?'Completed':words(r.status))
  return words(r.source)+(r.asset?' · '+words(r.asset):'')
}
export function rows(data){
  return '<dl class="readable">'+Object.entries(data).filter(([,v])=>v!=null&&!(typeof v==='string'&&/^anon_[a-z0-9]+$/i.test(v))).map(([k,v])=>{
    const value=typeof v==='boolean'?(v?'Yes':'No'):typeof v==='object'?
      (Array.isArray(v)?v.map(x=>typeof x==='object'&&x?rows(x):safe(clean(x))).join(' · ')||'None':rows(v)):
      safe(/^\d{4}-\d\d-\d\dT/.test(v)&&Number.isFinite(Date.parse(v))?new Date(v).toLocaleString('en-GB',{timeZone:'UTC'})+' UTC':clean(v))
    return '<div><dt>'+safe(words(k))+'</dt><dd>'+value+'</dd></div>'
  }).join('')+'</dl>'
}
function aiSummary(a){
  const accepted=(a.rounds||[]).filter(x=>x.status==='selected')
  const msg=!a.calls?'Drishti used its built-in checks. No AI request was made.':
    accepted.length?'AI helped choose what to check. Drishti verified the evidence separately.':'Drishti used its built-in checks because the AI returned no usable choice.'
  return `<details class="fold"><summary>How Drishti checked this</summary><p>${msg}</p>
    ${note('AI requests',a.calls+' made · '+accepted.length+' accepted')}
    ${accepted.map(x=>note('Source chosen',words(x.source)+(x.source===x.default_source?' · Same as the default choice':''))).join('')}
    ${(a.suggestions||[]).map(x=>note('AI suggestion · '+x.status,cause(x))).join('')}
    ${a.context_leads.map(x=>note('Additional context',clean(x))).join('')}</details>`
}
export function workbench(d,approval,refs,accept){
  const r=d.recommendation, a=d.approval, pending=a.status==='PENDING'

  const plans=r.plans.map(p=>{
    const merge=p.rule==='F3'
    const action=merge?'Make sure each incoming row matches exactly one entry before merging.':clean(p.strategies[0].action)
    return `<article class="plan">
    <small class="eyebrow">Suggested fix · ${safe(words(p.asset))}</small>
    <h3>${safe(action)}</h3>
    <p>${safe(merge?'Check which matches are valid before removing any duplicates.':clean(p.preconditions))}</p>
    <details class="fold"><summary>Why this fix?</summary>${refs(p.refs)}
    ${note('Reason',merge?'The merge produced more rows than it received. Each row should have matched only once.':clean(p.why))}${note('Check before proceeding',merge?'Confirm which fields link the two tables, how to choose the correct match and whether any rows have no match.':clean(p.preconditions))}
    ${(p.source_locations||[]).map(x=>note('Source location',clean(x.repository_id+' / '+x.file_id+' · '+x.inspection))).join('')}</details>
    <details class="fold"><summary>Risks and who is affected</summary>
    ${note('What could go wrong',p.risks.map(clean).join(' '))}${note('Affected steps',p.impact.map(words).join(', '))}
    ${note('Other steps at risk',[...new Set([...p.blast_radius.potential,...d.downstream])].map(words).join(', ')||'None identified in these records')}</details>
    <details class="fold"><summary>How to check the fix and undo it</summary>
    ${note('Check the result',p.validation.map(clean).join('. '))}${note('If the check fails',clean(p.rollback))}</details>
    <details class="fold"><summary>Expected result and assumptions</summary>
    ${p.projection?'<p>Estimate only. No changes were made.</p>'+rows(p.projection):''}
    ${note('What must be true',p.assumptions.map(clean).join(' '))}
    ${p.contract_gap?note('Distance from the limit',p.contract_gap.gap+' '+p.contract_gap.unit+' · '+clean(p.contract_gap.assumption)):''}</details>
    <details class="fold"><summary>Compare other options</summary><ol>${p.strategies.map(x=>'<li><b>'+safe(clean(x.action))+'</b><p>'+safe(clean(x.reason))+'</p>'+note(x.eligible?'Requirement':'Why this is on hold',clean(x.condition))+refs(x.refs)+'</li>').join('')}</ol></details>
    </article>`
  }).join('')
  el('content').innerHTML=`<div class="workbench"><small class="eyebrow">v${d.version} / ${safe(a.status)} · No changes made</small>
  <button class="jump under" id="jumpNext">${approval?(pending?"Go to decision":"View history"):"Go to approval"} ↓</button>
  <h2>${approval?'Approval':'Remediation'}</h2>
  <div class="split guide"><section>
  <h3>${safe(headline(d))}</h3>
  <p class="measure">${safe(clean(observationText(d)))}</p>
  ${!plans||r.disposition!=='Proposed change'?note(r.disposition+'.',clean(r.reason)):''}
  ${[...new Set([...(r.missing||[]),...d.missing])].map(v=>note('Still needed',clean(v))).join('')}${plans}
  ${aiSummary(d.advisor)}
  <a class="under" href="#evidence">View all evidence →</a></section>
  <section class="next" tabindex="-1"><h3>${approval?(pending?'Your decision':'Review history'):'Next step'}</h3>
  <p>${approval?'Your choice is saved for this review only. Drishti cannot apply changes.':pending?'Check the risks, then approve, reject or ask for another investigation.':'See the decision recorded for this review.'}</p>
  ${!approval?'<a class="solid" href="#approval">Review decision →</a>':''}

  ${approval&&pending?`<div class="choices">
  <label>Reviewer <select id="who"><option>Reviewer A</option><option>Reviewer B</option><option>Reviewer C</option></select></label>
  <label>Reason <select id="why"><option>Evidence reviewed</option><option>Missing evidence</option><option>Risk concern</option><option>Check alternative</option><option>Increase budget</option></select></label>
  <details><summary>Options for another investigation</summary><label>Maximum evidence checks <input id="nextBudget" type="number" min="3" max="100" value="${Math.min(100,Math.max(50,d.usage_policy.read_limit+10))}"></label>
  <p>Optional: upload updated evidence for the same alert, batch and time. Leave this blank to check the existing data again.</p><input type="file" id="revised" aria-label="Revised evidence"></details>
  <div class="buttons">${d.confidence==='high'&&['Proposed change','No change'].includes(r.disposition)?'<button class="solid" data-decision="APPROVED">Approve</button>':'<p>Approval withheld until evidence is sufficient.</p>'}
  <button class="outline" data-decision="REJECTED">Reject</button>
  <button class="outline" data-decision="RETURNED">Request reinvestigation</button></div><p role="status" id="decisionMessage"></p></div>`:''}
  ${a.history.map(x=>'<a class="journal" href="'+openReview(x.package_id)+'">v'+x.version+' · '+safe(x.decision)+' · '+safe(x.reviewer)+'<br>'+safe(x.reason)+' · '+safe(x.at)+'</a>').join('')}
  ${a.next_package?'<a class="under" href="'+openReview(a.next_package)+'">View revision →</a>':''}
  ${approval?'<p><a class="under" href="#remediation">Compare options →</a></p>':''}
  <details class="fold downloads"><summary>Download reports</summary>
  <div class="buttons"><button class="outline" id="html">Offline HTML ↓</button><button class="outline" id="trace">Trace ↓</button></div>
  <small>Review saved ${safe(new Date(d.created).toLocaleString())}</small></details></section></div></div>`
  el('jumpNext').onclick=()=>{
    const panel=el('content').querySelector('.next')
    panel.focus({preventScroll:true})
    panel.scrollIntoView({block:'start'})
  }
  el('trace').onclick=()=>download(d.package_id+'-trace.json',{package_id:d.package_id,incident_id:d.incident_id,hypotheses:d.hypotheses,trace:d.trace,updates:d.updates,evidence:d.evidence,usage:d.usage,advisor:d.advisor})
  el('html').onclick=async()=>{
    const res=await fetch('/api/html?id='+d.package_id)
    if(res.ok)download(d.package_id+'.html',await res.text(),'text/html')
  }
  for(const btn of document.querySelectorAll('[data-decision]'))btn.onclick=async()=>{
    if(!el('nextBudget').reportValidity())return
    const buttons=[...document.querySelectorAll('[data-decision]')]
    buttons.forEach(b=>b.disabled=true)
    const message=el('decisionMessage')
    message.textContent='Recording review…'
    try{
      const payload={id:d.package_id,decision:btn.dataset.decision,reviewer:el('who').value,reason:el('why').value,budget:Number(el('nextBudget').value)}
      const file=el('revised').files[0]
      if(file){
        if(payload.decision!=='RETURNED')throw Error('Use Request reinvestigation to review revised evidence.')
        if(file.size>6000000)throw Error('Choose a file below 6 MB.')
        const bytes=new Uint8Array(await file.arrayBuffer())
        let raw=''
        for(let i=0;i<bytes.length;i+=16384)raw+=String.fromCharCode(...bytes.subarray(i,i+16384))
        payload.files=[{name:file.name,data:btoa(raw)}]
      }
      const next=await request('decision',payload)
      if(message.isConnected)accept(next,'approval')
    }catch(e){message.textContent=e.message;buttons.forEach(b=>b.disabled=false)}
  }
}
