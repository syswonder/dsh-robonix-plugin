import test from 'node:test'
import assert from 'node:assert/strict'
import fs from 'node:fs'
import cp from 'node:child_process'
import { syncBuiltinESMExports } from 'node:module'
import { EventEmitter } from 'node:events'
import { PassThrough } from 'node:stream'
import { call, request, normalize, sshTarget } from '../src/transport.js'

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
