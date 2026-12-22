import { spawn } from 'node:child_process'
import { readFileSync, mkdirSync, renameSync, writeFileSync } from 'node:fs'
import { homedir } from 'node:os'
import { join } from 'node:path'
import { createHash, randomUUID } from 'node:crypto'

const dir = join(homedir(), '.config', 'robonix-dsh')
const file = join(dir,'connection.json')
const defaults = { host:'',project:'',rbnx:'rbnx',manifest:'robonix_manifest.yaml',simPython:'',package:'',codegen_scope:'',robonix_home:'',agentWrite:false }
export const actions = ['connect','sim.status','sim.start','sim.stop','sim.goal','sim.reset','sim.pause','sim.resume','sim.frame','runtime.status','runtime.start','runtime.stop','runtime.logs','project.start','project.stop','project.status','project.logs','project.list','runtime.build','project.validate','project.new','project.test','project.build','project.codegen']
const readOnly = new Set(['project.status','project.logs','project.list','connect','sim.status','sim.frame','runtime.status','runtime.logs'])
export function normalize(input) {
 const cfg={...defaults}
 for(const k of Object.keys(defaults)){
  if(k==='agentWrite'){cfg[k]=input[k]===true;continue}
  const v=String(input[k]??'').trim()
  if(v.length>512||/[\x00-\x1f]/.test(v))throw Error('Invalid '+k)
  if(v)cfg[k]=v
 }
 if(!/^[a-zA-Z0-9][a-zA-Z0-9._-]{0,99}$/.test(cfg.host))throw Error('请填写 ~/.ssh/config 中的 SSH 主机别名')
 return cfg
}
function load(){
 try{return normalize(JSON.parse(readFileSync(file,'utf8')))}
 catch(e){if(e.code==='ENOENT')return {...defaults};throw e}
}
export function request(cfg,action,args={},agent=false){
 if(!actions.includes(action)) throw Error('Unknown action')
 if(!cfg.host) throw Error('请先在连接设置中配置 SSH 主机')
 if(agent && !readOnly.has(action)&&!cfg.agentWrite)throw Error('Agent 写入权限未开启，请在 Robonix 连接设置中授权。')
 const data={...cfg}
 for(const key of ['package','manifest'])if(args[key]){
   if(typeof args[key]!=='string'||args[key].length>300||!/^\w[\w./-]*$/.test(args[key])||args[key].split('/').includes('..'))throw Error('Invalid path')
   data[key]=args[key]
 }
 delete data.host
 delete data.agentWrite
 if(action==='sim.goal'){
  if(!Number.isFinite(args.x)||!Number.isFinite(args.y))throw Error('Invalid goal')
  Object.assign(data,{x:args.x,y:args.y})
 }
 if(action==='sim.start'){
  if(!['indoor','library'].includes(args.scene??'library'))throw Error('Unknown scene')
  data.scene=args.scene??'library'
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
 const worker=action.startsWith('sim.')?'simulation':'runtime'
 const src=readFileSync(new URL('../remote/'+worker+'.py',import.meta.url))
 const id=createHash('sha256').update(src).digest('hex')
 return ["exec python3 - <<'PY'",'import base64,os,pathlib,sys,tempfile','os.umask(0o077)',
  'root=pathlib.Path.home()/".local/state/robonix-dsh/workers"','root.mkdir(parents=True,exist_ok=True)',
  'file=root/"'+worker+'-'+id+'.py"',
  'if not file.exists():',
  ' with tempfile.NamedTemporaryFile(dir=root,delete=False) as f:f.write(base64.b64decode("'+src.toString('base64')+'"))',
  ' os.replace(f.name,file)',
  'r,w=os.pipe()','os.write(w,base64.b64decode("'+Buffer.from(JSON.stringify(data)).toString('base64')+'"))','os.close(w)','os.dup2(r,0)',
  'os.execv(sys.executable,[sys.executable,"-B",str(file),"'+action+'"])','PY',''].join('\n')
}
function sshb(host,script,timeout,signal){
 return new Promise((resolve,reject)=>{
  const opts=['-T','-o','BatchMode=yes','-o','ForwardAgent=no','-o','ClearAllForwardings=yes','-o','StrictHostKeyChecking=yes','-o','ConnectTimeout=7','-o','ControlMaster=auto','-o','ControlPersist=45','-o','ControlPath=~/.ssh/robonix-%C','-o','UserKnownHostsFile=~/.ssh/known_hosts ~/.config/robonix-dsh/known_hosts']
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
   return {ok:true,config:cfg,output:'已保存'}
  }
  const cfg=load()
  if(action==='config.get'&&!agent)return {ok:true,config:cfg}
  const data=request(cfg,action,args,agent)
  return await sshb(cfg.host,script(action,data),action.startsWith('project.')||action==='runtime.build'?600000:90000,signal)
 }catch(e){return {ok:false,error:e.message}}
}
