import {test} from 'node:test'
import assert from 'node:assert/strict'
import {spawnSync} from 'node:child_process'
import {mkdtempSync,rmSync} from 'node:fs'
import {tmpdir} from 'node:os'
import {join} from 'node:path'
import {request,script} from '../src/transport.js'
const cfg={host:'fake',rbnx:'true',simPython:'/usr/bin/python3',robonix_home:''}
test('workspace creation has no prewritten skill, job or run artifacts',()=>{
 const data=request(cfg,'dev.create',{name:'dispatch'})
 for(const k of ['skill/package_manifest.yaml','soma.go2.yaml','navigation/provider.py','primitive/provider.py','mission.py'])assert.ok(data.kit[k])
 for(const k of ['skill/provider.py','skill/policy.py','job.json'])assert.equal(data.kit[k],undefined)
 assert.throws(()=>request(cfg,'dev.inspect',{name:'../outside'}))
 for(const a of ['create','build','write','patch','run','stop'])assert.throws(()=>request(cfg,'dev.'+a,{name:'dispatch'},true))
})
test('read-only remote inventory and missing workspace errors',t=>{
 const home=mkdtempSync(join(tmpdir(),'dev-test-'))
 t.after(()=>rmSync(home,{recursive:true,force:true}))
 function invoke(action){
   const data=request(cfg,action,{name:'dispatch'},true)
   const p=spawnSync('bash',['-se'],{env:{...process.env,HOME:home},input:script(action,data),encoding:'utf8'})
   assert.equal(p.status,0,p.stderr)
   return JSON.parse(p.stdout)
 }
 assert.deepEqual(invoke('dev.list'),{ok:true,workspaces:[]})
 assert.equal(invoke('dev.inspect').ok,false)
})
test('dev tool payloads keep patches and runs separate from configuration',()=>{
 const c={...cfg,agentWrite:true}
 const edit={name:'campus',file:'skill/provider.py',before:'def guide',content:'def guide',robot:'tiago',host:'other',rbnx:'untrusted'}
 const data=request(c,'dev.patch',edit,true)
 assert.equal(data.before,edit.before)
 assert.equal(data.file,edit.file)
 assert.equal(data.rbnx,c.rbnx)
 assert.equal(data.host,undefined)
 assert.equal(data.robot,undefined)
 const run=request(c,'dev.run',edit,true)
 assert.equal(run.robot,'tiago')
 assert.equal(run.file,undefined)
 assert.equal(run.content,undefined)
})

import {contribution} from '../src/contribute.js'
test('source guidance distinguishes client and runtime and never publishes',()=>{
 const core=contribution({target:'robonix',stage:'validate'})
 const client=contribution({target:'robonix-client',stage:'pr',branch:'main'})
 assert.equal(core.base,'dev')
 assert.ok(core.checks.includes('make check'))
 assert.equal(client.base,'main')
 assert.ok(client.checks.some(c=>c.includes('test:visual')))
 assert.ok(client.gaps.includes('validation'))
 assert.ok(client.body.includes('## Reproduction'))
 assert.equal(client.submitted,false)
 assert.equal(core.executed,false)
 assert.throws(()=>contribution({target:'unknown',stage:'plan'}))
})
