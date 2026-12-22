import test from 'node:test'
import assert from 'node:assert/strict'
import {apply} from '../src/index.js'
import {normalize,request,script} from '../src/transport.js'
import {spawnSync} from 'node:child_process'

const cfg=normalize({host:'lab',project:process.cwd()})
test('read-only defaults, host/path validation and scene selection',()=>{
 assert.throws(()=>normalize({host:'-v'}))
 assert.throws(()=>request(cfg,'project.build',{},true))
 assert.throws(()=>request(cfg,'project.status',{package:'../other'},true))
 assert.throws(()=>request(cfg,'config.save',{},true))
 assert.equal(request(cfg,'sim.start',{scene:'twilight',robot:'go2'}).robot,'go2')
 assert.throws(()=>request(cfg,'sim.start',{scene:'library',robot:'go2'}))
 assert.throws(()=>request(cfg,'sim.start',{scene:'twilight',robot:'invalid'}))
 assert.equal(request(cfg,'sim.start',{scene:'twilight',time:'17:20',lamps:false}).sceneSpec.light.time,'17:20')
 assert.equal(request(cfg,'sim.goal',{liftFloor:2}).liftFloor,2)
 assert.ok(!Object.hasOwn(request(cfg,'lesson.create').files,'stargazer/logic.py'))
})
test('agent and built-in skill register',()=>{
 let skill
 const tools={}
 apply({inject:(keys,cb)=>{if(keys.includes('skills'))cb({skills:{register:v=>{skill=v}}})},tools:{register:t=>{tools[t.name]=t}}})
 assert.equal(skill.name,'robonix-dev')
 assert.equal(Object.keys(tools).length,6)
 assert.ok(tools.robonix_lesson.parameters.properties.action.enum.includes('lesson.run'))
})
test('project inventory survives bootstrap and data stays out of shell code',()=>{
 const data=request(cfg,'project.list')
 const sh=script('project.list',data)
 assert.ok(!sh.includes(cfg.project))
 const result=spawnSync('bash',['-seuo','pipefail'],{input:sh,encoding:'utf8'})
 assert.equal(result.status,0,result.stderr)
 assert.ok(JSON.parse(result.stdout).packages.includes('examples/stargazer'))
})

import {sceneStore} from '../src/scenes.js'
import {mkdtempSync,rmSync} from 'node:fs'
import {tmpdir} from 'node:os'
test('scene library and pose controls',()=>{
 const dir=mkdtempSync(tmpdir()+'/dsh-scenes-')
 try{
  const args={name:'courtyard',sceneJSON:'{"schema":"scene.v1","ground":"paving","blocks":[]}'}
  assert.throws(()=>request(cfg,'scene.save',args,true))
  assert.throws(()=>sceneStore(dir,'scene.save',{...args,name:'../bad'}))
  sceneStore(dir,'scene.save',args)
  assert.throws(()=>sceneStore(dir,'scene.save',args))
  assert.deepEqual(sceneStore(dir,'scene.list',{}).names,['courtyard'])
  assert.equal(sceneStore(dir,'scene.read',args).sceneJSON,args.sceneJSON)
  assert.equal(request(cfg,'sim.start',{scene:'custom',robot:'go2',...args,time:'16:15'}).sceneSpec.light.time,'16:15')
  sceneStore(dir,'scene.delete',args)
  assert.deepEqual(sceneStore(dir,'scene.list',{}).names,[])
  assert.throws(()=>request(cfg,'sim.place',{x:1,y:Infinity}))
  assert.throws(()=>request(cfg,'sim.place',{x:1,y:0},true))
 }finally{rmSync(dir,{recursive:true})}
})
