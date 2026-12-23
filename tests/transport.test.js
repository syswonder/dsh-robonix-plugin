import test from 'node:test'
import assert from 'node:assert/strict'
import fs from 'node:fs'
import cp from 'node:child_process'
import { syncBuiltinESMExports } from 'node:module'
import { EventEmitter } from 'node:events'
import { PassThrough } from 'node:stream'
import { call, request, normalize, sshTarget, workerCommand } from '../src/transport.js'

test('simulation quality accepts only boolean overrides', () => {
 for(const action of ['sim.start','sim.frame']){
  for(const fast of [true,false,'true',undefined]){
   assert.equal(request({host:'robot'},action,{fast,robot:'mobile',sceneSpec:{blocks:[]}}).fast,typeof fast==='boolean'?fast:undefined)
  }
 }
})

test('pipelined frames stay ordered, bounded, and never replay on failure', async t => {
 const children=[]
 t.mock.timers.enable({apis:['setTimeout']})
 t.mock.method(fs,'readFileSync',()=> '{"host":"robot"}')
 t.mock.method(cp,'spawn',()=>{
  const child=Object.assign(new EventEmitter(),{
   stdin:new PassThrough(),stdout:new PassThrough(),stderr:new PassThrough(),
   kill(){this.killed=true}
  })
  children.push(child)
  return child
 })
 syncBuiltinESMExports()
 t.after(()=>{t.mock.restoreAll();syncBuiltinESMExports()})
 const drive={x:1}
 const a=call('sim.frame',{camera:'observer',fast:true,drive})
 const b=call('sim.frame',{fast:false})
 assert.equal((await call('sim.frame')).error,'Frame queue full')
 assert.equal(children.length,1)
 const [first]=children
 await new Promise(resolve=>setImmediate(resolve))
 assert.deepEqual(first.stdin.read(first.stdin.readableLength).toString().trim().split('\n').map(s=>JSON.parse(s)),[
  ['sim.frame',{camera:'observer',drive,fast:true}],
  ['sim.frame',{camera:'auto',fast:false}]
 ])
 first.stdout.write('{"id":')
 first.stdout.write('1}\n{"id":2}\n')
 assert.deepEqual(await Promise.all([a,b]),[{id:1},{id:2}])
 const c=call('sim.frame',{drive})
 t.mock.timers.tick(19000)
 const d=call('sim.frame')
 t.mock.timers.tick(1000)
 for(const frame of await Promise.all([c,d]))assert.equal(frame.error,'Frame timeout')
 assert.equal(first.killed,true)
 assert.equal(children.length,1)
 const e=call('sim.frame')
 assert.equal(children.length,2)
 assert.deepEqual(JSON.parse(children[1].stdin.read().toString()),['sim.frame',{camera:'auto'}])
 first.stdout.write('{"id":3}\n')
 children[1].stdout.write('{"id":4}\n')
 assert.deepEqual(await e,{id:4})
 t.mock.timers.tick(4000)
 assert.equal(children[1].killed,true)
 const pair=[call('sim.frame'),call('sim.frame')]
 children[2].stdout.write('invalid\n')
 for(const frame of await Promise.all(pair))assert.equal(frame.error,'Malformed frame')
})

test('SSH address and optional overrides stay separate from remote payloads', () => {
 assert.deepEqual(sshTarget(normalize({host:'my_lab'})),['--','my_lab'])
 for(const host of ['192.0.2.5','2001:db8::5','lab.example.org']){
  const cfg=normalize({host,user:'dev',port:2222})
  assert.deepEqual(sshTarget(cfg),['-l','dev','-p','2222','--',host])
  const payload=request(cfg,'project.list')
  for(const key of ['host','user','port'])assert.ok(!(key in payload))
 }
 for(const bad of [{port:0},{port:65536},{port:'1 -v'},{user:'-v'},{host:'999.1.1.1'},{host:'u@host'}])
  assert.throws(()=>normalize({host:'lab',...bad}))
})

test('local and WSL run the same workers without SSH or shell interpolation',()=>{
 const local=normalize({mode:'local',host:'old',project:'/tmp'})
 assert.equal(local.host,'')
 assert.deepEqual(workerCommand(local,null,'linux'),['bash','-seuo','pipefail'])
 assert.deepEqual(workerCommand(local,'reader','darwin'),['python3','-u','-c','reader'])
 assert.throws(()=>workerCommand(local,null,'win32'))
 const wsl=normalize({mode:'wsl',distro:'Ubuntu-24.04'})
 assert.throws(()=>workerCommand(wsl,null,'darwin'))
 const args=workerCommand(wsl,null,'win32')
 assert.match(args[0],/wsl\.exe$/)
 assert.deepEqual(args.slice(1),['--distribution','Ubuntu-24.04','--cd','~','--exec','bash','-seuo','pipefail'])
 assert.deepEqual(workerCommand({...wsl,distro:''},'reader','win32').slice(1),['--cd','~','--exec','python3','-u','-c','reader'])
 for(const distro of ['--help','bad;command','a\nb'])assert.throws(()=>normalize({mode:'wsl',distro}))
 assert.throws(()=>normalize({mode:'unknown'}))
 assert.throws(()=>request(local,'project.build',{},true),/agent writes/)
 assert.equal(normalize({host:'lab'}).mode,'ssh')
 assert.equal(request(wsl,'project.list').distro,undefined)
})

test('local mode connects and inventories an isolated project without a host', {skip:process.platform==='win32'},async t=>{
 const {tmpdir}=await import('node:os')
 const {join}=await import('node:path')
 const home=fs.mkdtempSync(join(tmpdir(),'dsh-local-'))
 t.after(()=>fs.rmSync(home,{recursive:true,force:true}))
 const script=`
  import {call} from './src/transport.js'
  import assert from 'node:assert/strict'
  const cfg={mode:'local',project:process.env.HOME}
  assert.equal((await call('config.save',cfg)).ok,true)
  assert.equal((await call('connect')).mode,'local')
  const result=await call('project.list',{},true)
  assert.deepEqual(result.packages,[],JSON.stringify(result))
  assert.equal((await call('dev.list',{},true)).ok,true)
  assert.equal((await call('sim.status',{},true)).running,false)
  assert.equal((await call('config.save',{mode:'ssh',host:'different'},true)).ok,false)
  assert.equal((await call('config.get')).config.mode,'local')
 `
 cp.execFileSync(process.execPath,['--input-type=module','-e',script],{env:{...process.env,HOME:home},timeout:15000})
})
