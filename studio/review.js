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
const more=(label,value)=>'<details><summary>'+safe(label)+'</summary><pre>'+safe(JSON.stringify(value,null,2))+'</pre></details>'
export async function intake(accept){
  const area=el('intake')
  area.innerHTML=`<small class="eyebrow">01 / Evidence sources</small><h2>Investigate</h2>
  <div class="split"><section><h3>Bring a snapshot</h3>
  <p>Choose a ZIP, combined JSON or a set of named files. Include signal.json and metrics.json. Add runs, manifests and transfers to establish the cause.</p>
  <p>Use pseudonymous IDs. Normalized evidence and decisions stay in the local journal. Free text provides leads only.</p>
  <a class="under" href="/example.json" download="incident.json">Download an example ↓</a>
  <form id="bundle"><input aria-label="Incident files" id="files" type="file" multiple required>
  <button class="solid">Investigate files →</button></form>
  <h3>Read a live batch</h3><p>Capture the latest committed partition from the local telemetry store or the sources configured at launch. Each capture is frozen.</p>
  <button class="outline" id="capture">Capture latest batch →</button><p id="feedback" role="status"></p></section>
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
    el('recent').innerHTML=data.map(r=>'<a class="journal" href="'+openReview(r.id)+'"><small>'+safe(r.state)+' · v'+r.version+' · '+r.id.slice(0,6)+'</small><br>'+safe(r.incident)+'</a>').join('')||'<p>No saved reviews yet.</p>'
  }catch{el('recent').textContent='Local history unavailable.'}
}
export function observationText(d) {
  if(d.detection.length!==1)return 'A single target measurement is required.'
  const m=d.detection[0]
  if(m.comparison && !['volume','freshness','volume_or_freshness','unspecified'].includes(d.signal.kind)) {
    const rule={max:'maximum',min:'minimum',equal:'expected'}[m.comparison]
    return d.signal.kind+' · '+m.metric_id+' measured '+m.observed+' '+m.unit+' · '+rule+' '+m.limit+' '+m.unit
  }
  return m.actual==null?'Missing delivery measurement':m.actual+' of '+m.expected+' rows arrived. The delay was '+m.delay_minutes+' min against a '+m.sla_minutes+' min limit.'
}
export function workbench(d,approval,refs,accept){
  const r=d.recommendation, a=d.approval, pending=a.status==='PENDING'
  const link=approval?'remediation':'approval'
  const heading=approval?'Engineering review':'Remediation'
  const observed=d.detection.length===1?d.detection[0]:null
  const observation=observed?safe(d.signal.asset)+' · '+safe(observationText(d))+' · '+refs([observed.ref]):'Observation incomplete'
  const plans=r.plans.map(p=>`<article class="plan">
    <small>${safe(p.asset)} / ${safe(p.run)} · ${safe(p.rule)} · ${safe(p.revision||'Revision unknown')}</small>
    <h3>${safe(p.strategies[0].action)}</h3>
    <p>${safe(p.selection_reason)}</p>
    ${(p.source_locations||[]).map(x=>note('Source location',x.repository_id+' / '+x.file_id+' · '+x.inspection)).join('')}<details><summary>Evidence for this recommendation</summary><p>${safe(p.why)}. ${refs(p.refs)}</p></details>
    ${note('Before proceeding',p.preconditions)}
    <details ${approval?'':'open'}><summary>Risk, impact, validation and rollback</summary>
    ${note('Risk',p.risks.join(' '))}${note('Affected path',p.impact.join(', '))}
    ${note('Validation',p.validation.join('. '))}${note('Rollback',p.rollback)}</details>
    ${p.projection?'<details><summary>Predicted outcome · no simulation executed</summary>'+Object.entries(p.projection).map(([k,v])=>note(k.replaceAll('_',' '),v)).join('')+'</details>':''}
    ${note('Assumptions',p.assumptions.join(' '))}
    ${note('Potential exposure',p.blast_radius.potential.join(', ')||'No additional consumers in the exported graph')}
    ${p.contract_gap?note('Gap to the alert threshold',p.contract_gap.gap+' '+p.contract_gap.unit+' · '+p.contract_gap.assumption):''}
    <details><summary>Ranked responses</summary><ol>${p.strategies.map(x=>'<li><b>'+safe(x.action)+'</b><p>'+safe(x.reason)+'</p>'+note(x.eligible?'Prerequisite':'Withheld',x.condition)+refs(x.refs)+'</li>').join('')}</ol></details>
    </article>`).join('')
  el('content').innerHTML=`<div class="workbench"><small class="eyebrow">v${d.version} / ${safe(a.status)} · No change applied</small>
  <h2>${heading}</h2><div class="split"><section>
  <h3>${safe(d.summary)}</h3>
  <p>${safe(d.confidence)} confidence · ${safe(d.severity)} severity · ${d.usage.tool_calls} reads</p>
  <p class="measure">${observation}</p>
  <p>${safe(r.disposition)}. ${safe(r.reason)}</p>
  ${(r.missing||d.missing).map(v=>'<p>'+safe(v)+'</p>').join('')}${plans}
  ${note('Potential downstream exposure',d.downstream.join(', ')||'No additional assets observed')}
  ${d.advisor.context_leads.map(x=>note('Unverified context',x)).join('')}
  ${more('Model and hypothesis checks',d.advisor)}
  <a class="under" href="#evidence">Inspect source records →</a></section>
  <section><h3>${approval?'Record a decision':'Handoff'}</h3>
  <p>Applies only to this snapshot. Approval records the decision and stops. No changes can run.</p>
  ${approval&&pending?`<div class="choices">
  <label>Reviewer <select id="who"><option>Reviewer A</option><option>Reviewer B</option><option>Reviewer C</option></select></label>
  <label>Reason <select id="why"><option>Evidence reviewed</option><option>Missing evidence</option><option>Risk concern</option><option>Check alternative</option><option>Increase budget</option></select></label>
  <details><summary>Reinvestigation settings</summary><label>Next read budget <input id="nextBudget" type="number" min="3" max="100" value="${Math.min(100,Math.max(50,d.usage_policy.read_limit+10))}"></label>
  <p>For reinvestigation only, select a complete replacement JSON or ZIP for this same alert, partition and observation time.</p><input type="file" id="revised" aria-label="Revised evidence"></details>
  <div class="buttons">${d.confidence==='high'&&['Proposed change','No change'].includes(r.disposition)?'<button class="solid" data-decision="APPROVED">Approve</button>':'<p>Approval withheld until evidence is sufficient.</p>'}
  <button class="outline" data-decision="REJECTED">Reject</button>
  <button class="outline" data-decision="RETURNED">Request reinvestigation</button></div><p role="status" id="decisionMessage"></p></div>`:''}
  ${a.history.map(x=>'<a class="journal" href="'+openReview(x.package_id)+'">v'+x.version+' · '+safe(x.decision)+' · '+safe(x.reviewer)+'<br>'+safe(x.reason)+' · '+safe(x.at)+'</a>').join('')}
  ${a.next_package?'<a class="under" href="'+openReview(a.next_package)+'">View revision →</a>':''}
  <p><a class="under" href="#${link}">${approval?'Compare options':'Open approval'} →</a></p>
  <div class="buttons"><button class="outline" id="html">Offline HTML ↓</button><button class="outline" id="trace">Trace ↓</button></div>
  <p class="stamp">${safe(d.incident_id)}<br>Created ${safe(d.created)}<br>Package ${safe(d.package_id)}</p></section></div></div>`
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
