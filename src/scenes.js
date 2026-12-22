import {mkdirSync, readdirSync, readFileSync, writeFileSync, unlinkSync} from 'node:fs'
import {join} from 'node:path'

export function sceneStore(dir, action, args) {
  const valid = /^[\p{L}\p{N}_-]{1,48}$/u
  mkdirSync(dir,{recursive:true,mode:0o700})
  if(action==='scene.list')return {ok:true,names:readdirSync(dir,{withFileTypes:true})
    .filter(f=>f.isFile()&&f.name.endsWith('.json')).map(f=>f.name.slice(0,-5)).filter(n=>valid.test(n)).sort()}
  const {name}=args
  if(typeof name!=='string'||!valid.test(name))throw Error('Expected a scene name of 1–48 letters, digits, underscores or hyphens')
  const file=join(dir,name+'.json')
  if(action==='scene.save'){
    const spec=JSON.parse(args.sceneJSON)
    const text=JSON.stringify(spec)
    if(spec?.schema!=='scene.v1'||!Array.isArray(spec.blocks)||spec.blocks.length>64||text.length>32000)
      throw Error('Expected a scene.v1 document with up to 64 blocks')
    writeFileSync(file,text,{flag:'wx',mode:0o600})
  }else if(action==='scene.delete'){
    unlinkSync(file)
  }else if(action==='scene.read'){
    return {ok:true,name,sceneJSON:readFileSync(file,'utf8')}
  }else throw Error('Unknown scene action')
  return {ok:true,name}
}
