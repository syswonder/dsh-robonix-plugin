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
 const sceneSpec={schema:'scene.v1',ground:'paving',blocks:[]}
 const data=request(cfg,'sim.start',{sceneSpec,robot:'other_base',time:'17:20'})
 assert.equal(data.robot,'other_base')
 assert.equal(data.sceneSpec.light.time,'17:20')
 assert.throws(()=>request(cfg,'sim.start',{sceneSpec}))
 assert.equal(request(cfg,'sim.goal',{liftFloor:7}).liftFloor,7)
 assert.throws(()=>request(cfg,'lesson.create'))
})
test('agent and built-in skill register',()=>{
 let skill
 const tools={}
 apply({inject:(keys,cb)=>{if(keys.includes('skills'))cb({skills:{register:v=>{skill=v}}})},tools:{register:t=>{tools[t.name]=t}}})
 assert.equal(skill.name,'robonix-dev')
 assert.equal(Object.keys(tools).length,9)
 assert.ok(tools.robonix_robot.parameters.properties.action.enum.includes('robot.inspect'))
 assert.ok(tools.robonix_robot.parameters.properties.action.enum.includes('robot.tools'))
 assert.ok(tools.robonix_runtime.parameters.properties.action.enum.includes('env.probe'))
 assert.deepEqual(tools.robonix_client.parameters.properties.action.enum,['client.system'])
 assert.equal(tools.robonix_lesson,undefined)
 assert.ok(tools.robonix_sim.parameters.properties.action.enum.includes('sim.catalog'))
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

test('Client system uses configured Atlas, omits chat and never dispatches tasks',async t=>{
 const {clientCall}=await import('../src/client-link.js')
 const seen=[]
 t.mock.method(globalThis,'fetch',async url=>{
   seen.push(url)
   if(url.endsWith('/defaults'))return Response.json({robotHost:'robot.local',atlasPort:50055})
   return Response.json({atlasEndpoint:'robot.local:50055',summary:{active:1},providers:[{id:'nav',state:'ACTIVE',details:'private'}]})
 })
 const result=await clientCall('client.system')
 assert.deepEqual(seen,['http://127.0.0.1:7860/api/defaults','http://127.0.0.1:7860/api/system?atlas=robot.local%3A50055'])
 assert.deepEqual(result.providers,[{id:'nav',state:'ACTIVE'}])
 assert.equal(result.output,undefined)
 globalThis.fetch=async()=>{throw Error('offline')}
 assert.deepEqual(await clientCall('client.system'),{ok:false,error:'offline'})
})

test('ordinary development does not load a tutorial or preselect a sample scene', async()=>{
 const tools={}
 let guide
 apply({inject:(keys,cb)=>{if(keys.includes('skills'))cb({skills:{register:v=>{guide=v.content}}})},tools:{register:t=>{tools[t.name]=t}}})
 assert.doesNotMatch(guide,/lesson\.create|skills\/stargazer|next_action|campus_relay/)
 const docs=query=>tools.robonix_docs.execute({query})
 for(const key of ['scene','skill','配送','电梯','simulation','development']){
  assert.doesNotMatch(await docs(key),/lesson\.create|skills\/stargazer|dev\.create/)
 }
 assert.throws(()=>request(cfg,'sim.start'))
})

test('the desktop bundle parses before installation',()=>{
 const check=spawnSync(process.execPath,['--check','client.js'],{encoding:'utf8'})
 assert.equal(check.status,0,check.stderr)
})

test('the installed runtime has no scenario or robot-specific entry points',async()=>{
 const {readFileSync}=await import('node:fs')
 const pkg=JSON.parse(readFileSync('package.json','utf8'))
 assert.ok(!pkg.files.some(f=>/^(kit|examples)(\/|$)/.test(f)))
 for(const file of ['client.js','src/index.js','src/transport.js','remote/dev.py','remote/runtime.py','remote/simulation.py','knowledge/developer.md']){
  assert.doesNotMatch(readFileSync(file,'utf8'),/\b(tiago|go2|stargazer|campus_relay)\b|lesson\.(create|run)|Same skill verified/i,file)
 }
})
