// Optional isolated end-to-end suite. No existing browser profile or external page.
const {chromium}=require('playwright')
const assert=require('node:assert/strict')
const {spawn,execFileSync}=require('node:child_process')
const fs=require('node:fs'),os=require('node:os'),path=require('node:path')
const temp=fs.mkdtempSync(path.join(os.tmpdir(),'drishti-qa-'))
const python=process.env.QA_PYTHON||'python'
const model=process.env.QA_MODEL
const db=path.join(temp,'batch.sqlite')
const produce=name=>execFileSync(python,['producer.py',name,'--rows','92','--db',db])
const server=spawn(python,['-u','server.py','--port','0','--journal',path.join(temp,'journal.sqlite'),
  '--telemetry',db,...(model?['--model',model,'--model-calls',process.env.QA_CAP||'2']:[])],{stdio:['ignore','pipe','inherit']})
const ready=new Promise((ok,fail)=>{
  server.stdout.once('data',x=>ok(x.toString().match(/http:\/\/127\.0\.0\.1:\d+\//)[0]))
  server.once('exit',()=>fail(Error('test server stopped')))
})
;(async()=>{
  let browser
  try{
    const url=await ready
    browser=await chromium.launch({headless:true,...(process.env.QA_EXECUTABLE?{executablePath:process.env.QA_EXECUTABLE}:{}),...(process.platform==='win32'?{channel:process.env.QA_BROWSER||'chrome'}:{})})
    for(const width of [1366,390]){
      const page=await browser.newPage({viewport:{width,height:850},reducedMotion:'reduce'})
      const errors=[]
      page.on('pageerror',e=>errors.push(e.message))
      page.setDefaultTimeout(model?25000:8500)
      await page.goto(url+'#approval',{waitUntil:'domcontentloaded',timeout:11000})
      const click=selector=>page.locator(selector).click()
      await page.locator('[data-decision=APPROVED]').waitFor()
      produce('fanout')
      const before=fs.readFileSync(db)
      const capture=async()=>{
        await click('nav a[href="#investigate"]')
        const [res]=await Promise.all([page.waitForResponse(r=>r.url().endsWith('/api/capture')),click('#capture')])
        assert.ok(res.ok())
        await page.getByText('Captured evidence',{exact:false}).waitFor()
        return res.json()
      }
      const batch=await capture()
      assert.deepEqual(batch.classes,['F3'])
      assert.ok(batch.advisor.calls <= (model ? Number(process.env.QA_CAP||2) : 0))
      assert.equal(batch.detection[0].expected,92)
      assert.ok(Object.values(batch.evidence).some(e=>e.field==='join_rows'&&e.value===115))
      await click('nav a[href="#approval"]')
      await page.locator('[data-decision=APPROVED]').waitFor()
      const checkPage=async name=>{
        assert.equal(await page.locator('body').evaluate(b=>b.scrollWidth<=innerWidth+1),true,name)
        assert.equal(await page.locator('#content pre,#record pre').count(),0)
        assert.doesNotMatch(await page.locator('#content').innerText(),/anon_|\bE[0-9]+\b|Handoff|undefined|\[object Object\]/)
        if(process.env.QA_SHOTS) await page.screenshot({path:path.join(process.env.QA_SHOTS,name+width+'.png')})
      }
      await checkPage('approval')
      if(width===390){
        await click('#jumpNext')
        assert.ok(await page.locator('.next').evaluate(e=>e.contains(document.activeElement)))
      }
      await page.getByText('How Drishti checked this').click()
      await page.getByText(model ? /[12] accepted/ : /No AI request/).first().waitFor()
      for(const pageName of ['diagnosis','timeline','evidence']){
        await click('nav a[href="#'+pageName+'"]')
        await page.locator(({diagnosis:'.diagnostic',timeline:'#events',evidence:'#ledger'})[pageName]+' [data-ref]:visible').first().waitFor()
        await checkPage(pageName)
        if(pageName==='evidence'){
          for(const mode of ['Reads','Decisions','Usage']){
            await click('[data-mode="'+mode+'"]')
            await page.locator('#ledger details > summary').first().click()
            await checkPage(mode)
          }
        }
        if(pageName==='diagnosis'){
          await page.getByText('115 rows after merging',{exact:false}).first().click()
          await page.locator('#detail[open] .readable').waitFor()
          assert.doesNotMatch(await page.locator('#record').innerText(),/anon_|join_rows/)
          await checkPage('detail')
          await page.keyboard.press('Escape')
        }
      }
      await click('nav a[href="#approval"]')
      await page.locator('[data-decision=APPROVED]').waitFor()
      if(process.env.QA_SHOTS) await page.screenshot({path:path.join(process.env.QA_SHOTS,'review'+width+'.png')})
      assert.equal(await page.locator('body').evaluate(b=>b.scrollWidth<=innerWidth+1),true)
      await click('a[href="#remediation"] >> nth=0')
      await page.locator('.plan').first().waitFor()
      await checkPage('fix')
      await click('.plan summary >> nth=0')
      await click('.plan [data-ref] >> nth=0')
      await page.keyboard.press('Escape')
      await page.locator('#budget').fill('3')
      await click('#rerun')
      await page.getByText('Investigate further.',{exact:false}).waitFor()
      await click('nav a[href="#approval"]')
      assert.equal(await page.locator('[data-decision=APPROVED]').count(),0)
      await click('[data-decision=RETURNED]')
      await page.locator('[data-decision=APPROVED]').waitFor()
      await click('[data-decision=APPROVED]')
      await page.getByText(/v2 \/ APPROVED/i).waitFor()
      await page.reload()
      await page.getByText(/v2 \/ APPROVED/i).waitFor()
      await click('.downloads summary')
      const exports={}
      for(const id of ['html','trace','save']){
        const [download]=await Promise.all([page.waitForEvent('download'),click('#'+id)])
        assert.ok(fs.statSync(await download.path()).size>200)
        exports[id]=fs.readFileSync(await download.path(),'utf8')
      }
      const approval=JSON.parse(exports.save)
      assert.equal(approval.approval.status,'APPROVED')
      assert.equal(approval.approval.applied,false)
      assert.equal(approval.incident_id,batch.incident_id)
      assert.equal(approval.snapshot_digest,batch.snapshot_digest)
      assert.match(exports.html,/APPROVED/)
      assert.ok(exports.html.includes(approval.package_id))
      assert.deepEqual(JSON.parse(exports.trace).trace,approval.trace)
      assert.deepEqual(fs.readFileSync(db),before)
      if(model)assert.ok(approval.trace.some(t=>t.model_hypotheses))
      produce('healthy')
      const healthy=await capture()
      assert.equal(healthy.recommendation.disposition,'No change')
      await click('nav a[href="#approval"]')
      await page.locator('[data-decision=APPROVED]').waitFor()
      await click('nav a[href="#investigate"]')
      const example=await page.request.get(url+'example.json')
      await page.locator('#files:visible').setInputFiles({name:'test.json',mimeType:'application/json',buffer:await example.body()})
      await click('#bundle button')
      await page.getByText('Captured evidence',{exact:false}).waitFor()
      await click('nav a[href="#approval"]')
      await click('[data-decision=REJECTED]')
      await page.getByText(/v1 \/ REJECTED/i).waitFor()
      for(const [variant,status] of [['breach','diagnosed'],['late','inconclusive']]){
        await click('nav a[href="#investigate"]')
        // The prior route retains a hidden file input until hashchange renders the new form.
        await page.locator('#files:visible').waitFor()
        const name='drift_index-'+variant+'.json'
        await page.locator('#files:visible').setInputFiles({name,mimeType:'application/json',buffer:fs.readFileSync(path.join(__dirname,'examples',name))})
        const [response]=await Promise.all([page.waitForResponse(r=>r.url().endsWith('/api/import')),click('#bundle button')]).catch(async e=>{
          console.log(await page.locator('#intake').evaluate(x=>[x.dataset.busy,x.innerText.slice(0,600),document.querySelector('#files').files.length]),errors)
          throw e
        })
        assert.ok(response.ok())
        const result=await response.json()
        assert.equal(result.status,status)
        assert.equal(result.approval.applied,false)
        if(variant==='late')assert.equal(result.recommendation.plans.length,0)
        await page.getByText('Captured evidence',{exact:false}).waitFor()
        console.log(variant,status,result.advisor.calls,result.advisor.tokens,result.usage.tool_calls)
      }
      assert.deepEqual(errors,[])
      console.log('PASS approval, import, exports, rejection, reload, viewport',width)
      await page.close()
    }
  }finally{
    if(browser)await browser.close()
    server.kill()
  }
})().catch(e=>{console.error(e);process.exitCode=1})
