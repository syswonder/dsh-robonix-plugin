import {sceneStore} from './scenes.js'
import { spawn } from 'node:child_process'
import { readdirSync, readFileSync, mkdirSync, renameSync, writeFileSync } from 'node:fs'
import { homedir } from 'node:os'
import { join } from 'node:path'
import { createHash, randomUUID } from 'node:crypto'

const dir = join(homedir(), '.config', 'robonix-dsh')
const file = join(dir,'connection.json')
const defaults = { host:'',project:'',rbnx:'rbnx',manifest:'robonix_manifest.yaml',simPython:'',package:'',codegen_scope:'',robonix_home:'',agentWrite:false }
export const actions = ['dev.list','dev.inspect','dev.create','dev.read','dev.write','dev.patch','dev.build','dev.run','dev.stop','scene.list','scene.save','scene.read','scene.delete','sim.place','lesson.run','lesson.create','lesson.write','lesson.check','connect','sim.status','sim.start','sim.stop','sim.goal','sim.reset','sim.pause','sim.resume','sim.frame','runtime.status','runtime.start','runtime.stop','runtime.logs','project.start','project.stop','project.status','project.logs','project.list','runtime.build','project.validate','project.new','project.test','project.build','project.codegen']
const readOnly = new Set(['dev.list','dev.read','dev.inspect','scene.list','scene.read','project.status','project.logs','project.list','connect','sim.status','sim.frame','runtime.status','runtime.logs'])
export function normalize(input) {
 const cfg={...defaults}
 for(const k of Object.keys(defaults)){
  if(k==='agentWrite'){cfg[k]=input[k]===true;continue}
  const v=String(input[k]??'').trim()
  if(v.length>512||/[\x00-\x1f]/.test(v))throw Error('Invalid '+k)
  if(v)cfg[k]=v
 }
 if(!/^[a-zA-Z0-9][a-zA-Z0-9._-]{0,99}$/.test(cfg.host))throw Error('Enter an SSH alias from ~/.ssh/config')
 return cfg
}
function load(){
 try{return normalize(JSON.parse(readFileSync(file,'utf8')))}
 catch(e){if(e.code==='ENOENT')return {...defaults};throw e}
}
export function request(cfg,action,args={},agent=false){
 if(!actions.includes(action)) throw Error('Unknown action')
 if(!cfg.host) throw Error('Configure SSH in Settings first')
 if(agent && !readOnly.has(action)&&!cfg.agentWrite)throw Error('Enable agent writes in Robonix Settings.')
 if(action.startsWith('dev.')){
   const data={rbnx:cfg.rbnx,robonix_home:cfg.robonix_home,simPython:cfg.simPython}
   if(action==='dev.list')return data
   if(typeof args.name!=='string'||!/^[a-z][a-z0-9_]{2,31}$/.test(args.name))throw Error('Invalid workspace name')
   data.name=args.name
   if(action==='dev.create'){
     const root=new URL('../kit/',import.meta.url)
     data.kit=Object.fromEntries(readdirSync(root,{recursive:true}).filter(k=>/\.(py|yaml|json|toml|srv|msg|sh|urdf)$/.test(k)).map(k=>[k,readFileSync(new URL(k,root),'utf8')]))
   }
   if(action==='dev.run')data.robot=args.robot
   if(['dev.write','dev.read','dev.patch'].includes(action))data.file=args.file
   if(action==='dev.write'||action==='dev.patch')data.content=args.content
   if(action==='dev.patch')data.before=args.before
   return data
 }
 const data={...cfg}
 for(const key of ['package','manifest'])if(args[key]){
   if(typeof args[key]!=='string'||args[key].length>300||!/^\w[\w./-]*$/.test(args[key])||args[key].split('/').includes('..'))throw Error('Invalid path')
   data[key]=args[key]
 }
 delete data.host
 delete data.agentWrite
 if((action==='sim.start'||action==='sim.frame')&&typeof args.fast==='boolean')data.fast=args.fast
 if(action==='sim.frame'&&['observer','head_camera','auto'].includes(args.camera))data.camera=args.camera
 if(action==='sim.place'){
   const {x,y,yaw=0}=args
   if(![x,y,yaw].every(Number.isFinite))throw Error('Invalid pose')
   Object.assign(data,{x,y,yaw})
 }
 if(action==='sim.goal'){
  if([1,2].includes(args.liftFloor))data.liftFloor=args.liftFloor
  else{
    if(!Number.isFinite(args.x)||!Number.isFinite(args.y))throw Error('Invalid goal')
    Object.assign(data,{x:args.x,y:args.y})
  }
 }
 if(action==='sim.start'){
  if(!['indoor','library','twilight','custom'].includes(args.scene??'library'))throw Error('Unknown scene')
  data.scene=args.scene??'library'
  if(args.robot!==undefined){
   if(!['custom','twilight'].includes(data.scene)||!['tiago','go2'].includes(args.robot))throw Error('Choose tiago or go2 for twilight or custom')
   data.robot=args.robot
  }
  if(data.scene==='twilight'){
    data.scene='custom'
    data.preset='twilight'
    data.sceneSpec=JSON.parse(readFileSync(new URL('../examples/twilight/scene.json',import.meta.url)))
    if(args.time)data.sceneSpec.light.time=args.time
    if(typeof args.lamps==='boolean')data.sceneSpec.light.lamps=args.lamps
  }else if(data.scene==='custom'){
    data.sceneSpec=typeof args.sceneJSON==='string'?JSON.parse(args.sceneJSON):args.sceneSpec
    if(args.time||typeof args.lamps==='boolean'){
      data.sceneSpec.light??={}
      if(args.time)data.sceneSpec.light.time=args.time
      if(typeof args.lamps==='boolean')data.sceneSpec.light.lamps=args.lamps
    }
    if(!data.sceneSpec||JSON.stringify(data.sceneSpec).length>32000)throw Error('Expected scene.v1 JSON')
  }
 }
 if(action==='lesson.create'){
   const base=new URL('../examples/stargazer/',import.meta.url)
   data.files={}
   data.files['scripts/waypoints.json']=readFileSync(new URL('scripts/waypoints.json',base),'utf8')
   for(const file of readdirSync(base,{recursive:true})){
     if(!/^(scripts|stargazer|capabilities|tests)\/.*\.(sh|py|toml|msg|srv)$|^package_manifest.yaml$/.test(file)||file==='stargazer/logic.py')continue
     data.files[file]=readFileSync(new URL(file,base),'utf8')
   }
 }
 if(action==='lesson.write'){
   if(typeof args.code!=='string'||args.code.length>4096)throw Error('Expected Python source')
   data.code=args.code
 }
 if(action==='lesson.check'){
   Object.assign(data,{stage:args.stage,floor:args.floor,moving:args.moving,door:args.door})
 }
 if(action==='project.new'){
  if(!/^[a-zA-Z][\w-]{0,63}$/.test(args.name||'')||!['skill','primitive','service'].includes(args.kind))throw Error('Invalid package')
  data.name=args.name;data.kind=args.kind
 }
 return data
}
// Only constant Python and Base64 data cross the remote shell boundary.
export function script(action,data){
 if(action==='connect')return "python3 - <<'PY'\nimport json,socket,platform\nprint(json.dumps(dict(ok=True,hostname=socket.gethostname(),output=platform.platform())))\nPY\n"
 const worker=action.startsWith('dev.')?'dev':action.startsWith('sim.')?'simulation':'runtime'
 const src=readFileSync(new URL('../remote/'+worker+'.py',import.meta.url))
 const id=createHash('sha256').update(src).digest('hex')
 return ["exec python3 - <<'PY'",'import base64,os,pathlib,sys,tempfile','os.umask(0o077)',
  'root=pathlib.Path.home()/".local/state/robonix-dsh/workers"','root.mkdir(parents=True,exist_ok=True)',
  'file=root/"'+worker+'-'+id+'.py"',
  'if not file.exists():',
  ' with tempfile.NamedTemporaryFile(dir=root,delete=False) as f:f.write(base64.b64decode("'+src.toString('base64')+'"))',
  ' os.replace(f.name,file)',
  'f=tempfile.TemporaryFile()','f.write(base64.b64decode("'+Buffer.from(JSON.stringify(data)).toString('base64')+'"))','f.seek(0)','os.dup2(f.fileno(),0,inheritable=True)',
  'os.execv(sys.executable,[sys.executable,"-B",str(file),"'+action+'"])','PY',''].join('\n')
}
const opts=['-T','-o','BatchMode=yes','-o','ForwardAgent=no','-o','ClearAllForwardings=yes','-o','StrictHostKeyChecking=yes','-o','ConnectTimeout=7','-o','ControlMaster=auto','-o','ControlPersist=45','-o','ControlPath=~/.ssh/robonix-%C','-o','UserKnownHostsFile=~/.ssh/known_hosts ~/.config/robonix-dsh/known_hosts']
// Two explicit requests can overlap network transfer and rendering. The
// bridge processes each command once, in order. Never replay drive inputs.
let stream
function nextFrame(host,camera='auto',fly,drive,fast){
 const line=JSON.stringify(['sim.frame',{camera,fly,drive,fast}])+'\n'
 if(stream?.host!==host)stream?.close()
 if(!stream){
  const reader = `import sys,socket,os
path=os.path.expanduser("~/.local/state/robonix-dsh/simulation.sock")
for line in sys.stdin.buffer:
 with socket.socket(socket.AF_UNIX) as s:
  s.settimeout(15)
  s.connect(path)
  s.sendall(line)
  while chunk:=s.recv(65536):
   sys.stdout.buffer.write(chunk)
  sys.stdout.buffer.write(bytes([10]))`
  const child=spawn('/usr/bin/ssh',[...opts,'--',host,"python3 -u -c '"+reader+"'"])
  const pending=[]
  let buf='',err='',idle
  const channel=stream={host,close(message){
   if(channel!==stream)return
   stream=null
   clearTimeout(idle)
   child.kill()
   for(const request of pending){
    clearTimeout(request.timer)
    request.reject(Error(message||err||'Frame channel closed'))
   }
   pending.length=0
  },send(line){
   if(pending.length>=2)return Promise.reject(Error('Frame queue full'))
   clearTimeout(idle)
   return new Promise((resolve,reject)=>{
    const timer=setTimeout(()=>channel.close('Frame timeout'),20000)
    timer.unref()
    pending.push({resolve,reject,timer})
    try{child.stdin.write(line)}catch(e){channel.close(e.message)}
   })
  }}
  child.on('error',e=>channel.close(e.message))
  child.on('close',()=>channel.close())
  child.stdin.on('error',e=>channel.close(e.message))
  child.stderr.on('data',b=>{err=(err+b).slice(-500)})
  child.stdout.setEncoding('utf8').on('data',chunk=>{
   if(channel!==stream)return
   const parts=chunk.split('\n')
   for(let i=0;i<parts.length;i++){
    buf+=parts[i]
    if(buf.length>3000000)return channel.close('Oversized frame')
    if(i===parts.length-1)break
    if(!pending.length)return channel.close('Unexpected frame')
    let frame
    try{frame=JSON.parse(buf)}catch{return channel.close('Malformed frame')}
    const request=pending.shift()
    clearTimeout(request.timer)
    request.resolve(frame)
    buf=''
   }
   if(!pending.length){
    if(buf)return channel.close('Unexpected frame')
    idle=setTimeout(()=>channel.close(),4000)
    idle.unref()
   }
  })
 }
 return stream.send(line)
}
function sshb(host,script,timeout,signal){
 return new Promise((resolve,reject)=>{
  const child=spawn('/usr/bin/ssh',[...opts,'--',host,'bash -seuo pipefail'],{timeout,signal})
  let out='',err=''
  child.stdout.on('data',b=>{out+=b;if(out.length>2000000)child.kill()})
  child.stderr.on('data',b=>{err=(err+b).slice(-1000)})
  child.on('error',reject)
  child.stdin.on('error',()=>{})
  child.on('close',code=>{
   if(code!==0)return reject(Error(err||'SSH interrupted or timed out'))
   try{resolve(JSON.parse(out.trim().split('\n').at(-1)))}catch{reject(Error('Invalid response from remote worker'))}
  })
  child.stdin.end(script)
 })
}
export async function call(action,args={},agent=false,signal){
 try{
  if(action==='config.save'&&!agent){
   const cfg=normalize(args)
   mkdirSync(dir,{recursive:true,mode:0o700})
   const tmp=file+'.'+randomUUID()
   writeFileSync(tmp,JSON.stringify(cfg,null,2),{mode:0o600});renameSync(tmp,file)
   return {ok:true,config:cfg,output:'Saved'}
  }
  const cfg=load()
  if(action==='config.get'&&!agent)return {ok:true,config:cfg}
  const scenes=join(dir,'scenes')
  if(action.startsWith('scene.')){
   request(cfg,action,args,agent)
   if(agent&&action==='scene.delete')throw Error('Delete scenes in the panel')
   return sceneStore(scenes,action,args)
  }
  if(action==='sim.start'&&args.savedScene){
    const {sceneJSON}=sceneStore(scenes,'scene.read',{name:args.savedScene})
    args={...args,scene:'custom',sceneJSON}
  }
  const data=request(cfg,action,args,agent)
  if(action==='sim.frame'&&!agent)return await nextFrame(cfg.host,data.camera,args.fly,args.drive,data.fast)
  if(action==='sim.stop')stream?.close()
  return await sshb(cfg.host,script(action,data),action.startsWith('project.')||action==='dev.build'||action==='runtime.build'||action==='lesson.run'?600000:90000,signal)
 }catch(e){return {ok:false,error:e.message}}
}
