// Run with node qa_packages.cjs checked-reports. No browser or external requests.
const fs = require('node:fs')
const path = require('node:path')
const assert = require('node:assert/strict')
const source = fs.readFileSync('studio/review.js','utf8')
const elements = new Map()
global.document = {
  getElementById(id) {
    if(!elements.has(id)) elements.set(id,{})
    return elements.get(id)
  },
  querySelectorAll() {return []}
}
async function run() {
  const ui = await import('data:text/javascript;base64,'+Buffer.from(source).toString('base64'))
  const root = process.argv[2] || 'round2-reports'
  const cases = JSON.parse(fs.readFileSync(path.join(root,'usage.json'))).incidents
  for(const {case:key} of cases) {
    const d = JSON.parse(fs.readFileSync(path.join(root,key,'approval.json')))
    for(const gate of [false,true]) {
      ui.workbench(d,gate,refs=>refs.map(id=>ui.recordTitle(d.evidence[id])).join(' '),()=>{})
      const view = elements.get('content').innerHTML
      assert.doesNotMatch(view, /<pre>|anon_|\bE[0-9]+\b|Handoff/,key)
      assert.ok(!/undefined|\[object Object\]/.test(view),key)
      assert.equal(view.includes('data-decision="APPROVED"'),gate && d.confidence==='high' && ['Proposed change','No change'].includes(d.recommendation.disposition))
      if(d.recommendation.plans.length)assert.ok(view.includes('Compare other options'))
    }
  }
  console.log('Rendered both views for',cases.length,'packages')
}
run().catch(e=>{console.error(e);process.exitCode=1})
