import { isIP } from 'node:net'
import {sceneStore} from './scenes.js'
import { spawn } from 'node:child_process'
import { readFileSync, mkdirSync, renameSync, writeFileSync } from 'node:fs'
import { homedir } from 'node:os'
import { join } from 'node:path'
import { createHash, randomUUID } from 'node:crypto'

const dir = join(homedir(), '.config', 'robonix-dsh')
const file = join(dir,'connection.json')
const profilesFile = join(dir,'profiles.json')
const defaults = { mode:'ssh',distro:'',host:'',user:'',port:'',project:'',rbnx:'rbnx',manifest:'robonix_manifest.yaml',simPython:'',package:'',codegen_scope:'',robonix_home:'',atlas:'',clientUrl:'',agentWrite:false }
export const actions = [
 'env.probe',
 'robot.doctor','robot.inspect','robot.caps','robot.tools','robot.contracts','robot.describe','robot.channels','robot.logs','robot.ask',
 'dev.list','dev.inspect','dev.create','dev.read','dev.write','dev.patch','dev.build','dev.run','dev.stop',
 'scene.list','scene.save','scene.read','scene.delete',
 'sim.place','connect','sim.catalog','sim.status','sim.start','sim.stop','sim.goal','sim.reset','sim.pause','sim.resume','sim.frame',
 'runtime.status','runtime.start','runtime.stop','runtime.logs','runtime.build',
 'project.start','project.stop','project.status','project.logs','project.list','project.validate','project.new','project.test','project.build','project.codegen'
]
const readOnly = new Set([
 'env.probe',
 'robot.doctor','robot.inspect','robot.caps','robot.tools','robot.contracts','robot.describe','robot.channels','robot.logs',
 'dev.list','dev.read','dev.inspect',
 'scene.list','scene.read',
 'project.status','project.logs','project.list','project.validate',
 'connect','sim.catalog','sim.status','sim.frame',
 'runtime.status','runtime.logs'
])

function validateAtlas(raw){
 const v=String(raw||'').trim().replace(/^https?:\/\//,'').replace(/\/+$/,'')
 if(!v)return ''
 if(v.length>260||/[\s\x00-\x1f]/.test(v))throw Error('Invalid Atlas endpoint')
 const idx=v.lastIndexOf(':')
 if(idx<=0)throw Error('Atlas endpoint must be host:port (e.g. localhost:50051)')
 const port=v.slice(idx+1)
 if(!/^[1-9][0-9]{0,4}$/.test(port)||Number(port)>65535)throw Error('Atlas port must be between 1 and 65535')
 const host=v.slice(0,idx).replace(/^\[|\]$/g,'')
 if(!isIP(host)&&(!/^[a-zA-Z0-9][a-zA-Z0-9._-]{0,252}$/.test(host)||/^[0-9.]+$/.test(host)))throw Error('Invalid Atlas host')
 return v
}

function validateClientUrl(raw){
 const v=String(raw||'').trim().replace(/\/+$/,'')
 if(!v)return ''
 let parsed
 try{parsed=new URL(v)}catch{throw Error('Invalid Client URL')}
 if(!['http:','https:'].includes(parsed.protocol)||parsed.username||parsed.password)throw Error('Client URL must be http:// or https:// without credentials')
 return parsed.origin
}

export function normalize(input) {
 const cfg={...defaults}
 for(const k of Object.keys(defaults)){
  if(k==='agentWrite'){cfg[k]=input[k]===true;continue}
  const v=String(input[k]??'').trim()
  if(v.length>512||/[\x00-\x1f]/.test(v))throw Error('Invalid '+k)
  if(v)cfg[k]=v
 }
 if(!['ssh','local','wsl'].includes(cfg.mode))throw Error('Invalid development environment')
 if(cfg.mode==='ssh'){
  if(!isIP(cfg.host)&&(!/^[a-zA-Z0-9][a-zA-Z0-9._-]{0,252}$/.test(cfg.host)||/^[0-9.]+$/.test(cfg.host)))throw Error('Enter an IP address, hostname or SSH alias')
  if(cfg.user&&!/^[a-zA-Z0-9_][a-zA-Z0-9_.-]{0,63}$/.test(cfg.user))throw Error('Invalid SSH username')
  if(cfg.port&&(!/^[1-9][0-9]{0,4}$/.test(cfg.port)||Number(cfg.port)>65535))throw Error('SSH port must be between 1 and 65535')
 }else{
  cfg.host=cfg.user=cfg.port=''
  if(cfg.mode==='wsl'&&cfg.distro&&!/^[A-Za-z0-9_][A-Za-z0-9_. -]{0,127}$/.test(cfg.distro))throw Error('Invalid WSL distribution')
 }
 if(cfg.mode!=='wsl')cfg.distro=''
 if(cfg.atlas)cfg.atlas=validateAtlas(cfg.atlas)
 if(cfg.clientUrl)cfg.clientUrl=validateClientUrl(cfg.clientUrl)
 return cfg
}
export function loadConfig(){
 try{return normalize(JSON.parse(readFileSync(file,'utf8')))}
 catch(e){if(e.code==='ENOENT')return {...defaults};throw e}
}
function loadProfiles(){
 try{
  const parsed=JSON.parse(readFileSync(profilesFile,'utf8'))
  if(!parsed||typeof parsed!=='object'||Array.isArray(parsed))return {}
  const out={}
  for(const [name,raw] of Object.entries(parsed)){
   if(typeof name==='string'&&/^[\w .:-]{1,48}$/.test(name)){
    try{out[name]=normalize(raw)}catch{}
   }
  }
  return out
 }catch(e){if(e.code==='ENOENT')return {};throw e}
}
function saveProfiles(map){
 mkdirSync(dir,{recursive:true,mode:0o700})
 const tmp=profilesFile+'.'+randomUUID()
 writeFileSync(tmp,JSON.stringify(map,null,2),{mode:0o600})
 renameSync(tmp,profilesFile)
}
export function request(cfg,action,args={},agent=false){
 if(!actions.includes(action)) throw Error('Unknown action')
 if(!cfg.host&&!['local','wsl'].includes(cfg.mode)) throw Error('Choose a development environment in Target settings first')
 if(agent && !readOnly.has(action)&&!cfg.agentWrite)throw Error('Enable agent writes in Robonix Settings.')
 if(action.startsWith('dev.')){
   const data={rbnx:cfg.rbnx,robonix_home:cfg.robonix_home,simPython:cfg.simPython}
   if(action==='dev.list')return data
   if(typeof args.name!=='string'||!/^[a-z][a-z0-9_]{2,31}$/.test(args.name))throw Error('Invalid workspace name')
   data.name=args.name
   if(action==='dev.create'){
     if(!args.template||typeof args.template!=='string'||args.template.startsWith('/')||args.template.split('/').includes('..'))throw Error('Choose a project-relative template directory')
     data.template=args.template
     data.project=cfg.project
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
 if(args.atlas!==undefined&&args.atlas!=='')data.atlas=validateAtlas(args.atlas)
 delete data.mode
 delete data.distro
 delete data.host
 delete data.user
 delete data.port
 delete data.agentWrite
 delete data.clientUrl
 if(action==='robot.contracts'&&args.prefix){
   if(typeof args.prefix!=='string'||!/^[A-Za-z0-9_./-]{1,128}$/.test(args.prefix))throw Error('Invalid contract prefix')
   data.prefix=args.prefix
 }
 if(action==='robot.describe'&&args.provider){
   if(typeof args.provider!=='string'||!/^[A-Za-z0-9_./:-]{1,128}$/.test(args.provider))throw Error('Invalid provider id')
   data.provider=args.provider
 }
 if(action==='robot.logs'){
   if(args.listTags===true)data.listTags=true
   if(args.tag){
     if(typeof args.tag!=='string'||!/^[A-Za-z0-9_.:/-]{1,128}$/.test(args.tag))throw Error('Invalid log tag')
     data.tag=args.tag
   }
   if(args.level){
     if(!['debug','info','warn','error'].includes(String(args.level).toLowerCase()))throw Error('Invalid log level')
     data.level=String(args.level).toLowerCase()
   }
   if(args.logDir){
     if(typeof args.logDir!=='string'||args.logDir.length>300||args.logDir.startsWith('/')||args.logDir.split('/').includes('..'))throw Error('Invalid log directory')
     data.logDir=args.logDir
   }
 }
 if(action==='robot.ask'){
   const prompt=typeof args.prompt==='string'?args.prompt.trim():''
   if(!prompt||prompt.length>4096)throw Error('Prompt must be 1–4096 characters')
   data.prompt=prompt
 }
 if((action==='sim.start'||action==='sim.frame')&&typeof args.fast==='boolean')data.fast=args.fast
 if(action==='sim.frame'&&typeof args.camera==='string')data.camera=args.camera
 if(action==='sim.place'){
   const {x,y,yaw=0}=args
   if(![x,y,yaw].every(Number.isFinite))throw Error('Invalid pose')
   Object.assign(data,{x,y,yaw})
 }
 if(action==='sim.goal'){
  if(Number.isSafeInteger(args.liftFloor))data.liftFloor=args.liftFloor
  else{
    if(!Number.isFinite(args.x)||!Number.isFinite(args.y))throw Error('Invalid goal')
    Object.assign(data,{x:args.x,y:args.y})
  }
 }
 if(action==='sim.start'){
  if(!args.robot||typeof args.robot!=='string')throw Error('Choose a mobile robot from sim.catalog')
  data.robot=args.robot
  data.scene='custom'
  data.sceneName=args.savedScene
  {
    data.sceneSpec=typeof args.sceneJSON==='string'?JSON.parse(args.sceneJSON):args.sceneSpec
    if(args.time||typeof args.lamps==='boolean'){
      data.sceneSpec.light??={}
      if(args.time)data.sceneSpec.light.time=args.time
      if(typeof args.lamps==='boolean')data.sceneSpec.light.lamps=args.lamps
    }
    if(!data.sceneSpec||JSON.stringify(data.sceneSpec).length>32000)throw Error('Expected scene.v1 JSON')
  }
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
export function sshTarget({host,user,port}){
 return [...(user?['-l',user]:[]),...(port?['-p',port]:[]),'--',host]
}
// Both the request worker and the persistent camera reader use this route.
// Pass argument arrays directly, without cmd.exe or a local shell string.
export function workerCommand(cfg,reader,platform=process.platform){
 const argv=reader?['python3','-u','-c',reader]:['bash','-seuo','pipefail']
 if(cfg.mode==='local'){
  if(platform==='win32')throw Error('Choose WSL or SSH on Windows')
  return argv
 }
 if(cfg.mode==='wsl'){
  if(platform!=='win32')throw Error('WSL requires a Windows DSH server')
  const distribution=cfg.distro?['--distribution',cfg.distro]:[]
  return [join(process.env.SystemRoot||'C:/Windows','System32','wsl.exe'),...distribution,'--cd','~','--exec',...argv]
 }
 const remote=reader?"python3 -u -c '"+reader+"'":'bash -seuo pipefail'
 const windows=platform==='win32'
 const ssh=windows?join(process.env.SystemRoot||'C:/Windows','System32','OpenSSH','ssh.exe'):'/usr/bin/ssh'
 const options=windows?opts.filter((v,i)=>!/^Control/.test(v)&&!(v==='-o'&&/^Control/.test(opts[i+1]))):opts
 return [ssh,...options,...sshTarget(cfg),remote]
}
function startWorker(cfg,reader,options={}){
 const [file,...args]=workerCommand(cfg,reader)
 if(cfg.mode==='local'||cfg.mode==='wsl'){
  const env={}
  for(const key of ['HOME','PATH','USER','LOGNAME','LANG','LC_ALL','TMPDIR','SystemRoot','USERPROFILE','LOCALAPPDATA','TEMP','TMP','SystemDrive','XDG_RUNTIME_DIR','DISPLAY','WAYLAND_DISPLAY','CUDA_VISIBLE_DEVICES','ROBONIX_ATLAS','ROBONIX_HOME']){
   if(process.env[key]!==undefined)env[key]=process.env[key]
  }
  options={...options,env,cwd:homedir(),windowsHide:true}
 }
 return spawn(file,args,options)
}
function nextFrame(cfg,camera='auto',fly,drive,fast){
 const line=JSON.stringify(['sim.frame',{camera,fly,drive,fast}])+'\n'
 const target=JSON.stringify([cfg.mode,cfg.distro,...sshTarget(cfg)])
 if(stream?.target!==target)stream?.close()
 if(!stream){
  const reader = `import sys,socket,os
os.chdir(os.path.expanduser("~/.local/state/robonix-dsh"))
path="simulation.sock"
for line in sys.stdin.buffer:
 with socket.socket(socket.AF_UNIX) as s:
  s.settimeout(15)
  s.connect(path)
  s.sendall(line)
  while chunk:=s.recv(65536):
   sys.stdout.buffer.write(chunk)
  sys.stdout.buffer.write(bytes([10]))`
  const child=startWorker(cfg,reader)
  const pending=[]
  let buf='',err='',idle
  const channel=stream={target,close(message){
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
function runWorker(cfg,script,timeout,signal){
 return new Promise((resolve,reject)=>{
  const child=startWorker(cfg,null,{timeout,signal})
  let out='',err=''
  child.stdout.on('data',b=>{out+=b;if(out.length>2000000)child.kill()})
  child.stderr.on('data',b=>{err=(err+b).slice(-1000)})
  child.on('error',reject)
  child.stdin.on('error',()=>{})
  child.on('close',code=>{
   if(code!==0)return reject(Error(err||'Worker interrupted or timed out'))
   try{resolve(JSON.parse(out.trim().split('\n').at(-1)))}catch{reject(Error('Invalid response from worker'))}
  })
  child.stdin.end(script)
 })
}
export async function call(action,args={},agent=false,signal,configOverride=null){
 try{
  if(action==='config.save'&&!agent){
   const cfg=normalize(args)
   workerCommand(cfg)
   mkdirSync(dir,{recursive:true,mode:0o700})
   const tmp=file+'.'+randomUUID()
   writeFileSync(tmp,JSON.stringify(cfg,null,2),{mode:0o600});renameSync(tmp,file)
   stream?.close()
   return {ok:true,config:cfg,output:'Saved'}
  }
  if(action==='profile.list'&&!agent){
   return {ok:true,profiles:loadProfiles()}
  }
  if(action==='profile.save'&&!agent){
   const name=String(args.name||'').trim()
   if(!/^[\w .:-]{1,48}$/.test(name))throw Error('Invalid profile name')
   const cfg=normalize(args.config||args)
   workerCommand(cfg)
   const profiles=loadProfiles()
   profiles[name]=cfg
   saveProfiles(profiles)
   return {ok:true,profiles,name,config:cfg,output:'Saved profile '+name}
  }
  if(action==='profile.delete'&&!agent){
   const name=String(args.name||'').trim()
   const profiles=loadProfiles()
   delete profiles[name]
   saveProfiles(profiles)
   return {ok:true,profiles,output:'Deleted profile '+name}
  }
  const cfg=configOverride?normalize(configOverride):loadConfig()
  if(action==='config.get'&&!agent)return {ok:true,config:cfg,profiles:loadProfiles(),platform:process.platform}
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
  if(action==='sim.frame'&&!agent)return await nextFrame(cfg,data.camera,args.fly,args.drive,data.fast)
  if(action==='sim.stop')stream?.close()
  const timeout=action.startsWith('project.')||action==='dev.build'||action==='runtime.build'?600000:action==='robot.ask'?130000:90000
  const result=await runWorker(cfg,script(action,data),timeout,signal)
  if(action==='connect')result.mode=cfg.mode
  return result
 }catch(e){return {ok:false,error:e.message}}
}
