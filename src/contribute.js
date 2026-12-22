import {readFileSync} from 'node:fs'

const guide=readFileSync(new URL('../knowledge/contributing.md',import.meta.url),'utf8')
const bases={robonix:'dev','robonix-client':'main'}
const stages=['plan','validate','pr']
const fields=['title','problem','reproduction','change','validation','risks','issue','branch']

export function contribution(input){
 const {target,stage}=input
 if(!Object.hasOwn(bases,target)||!stages.includes(stage))throw Error('Unknown project or stage')
 const base=bases[target]
 const checks=target==='robonix'
   ?['make build','make check','cargo test --workspace --all-targets']
   :['.venv/bin/python -m unittest discover -s tests -v',...(input.frontend===false?[]:['cd frontend && npm ci && npm run build && npm run test:visual'])]
 const result={repository:'syswonder/'+target,base,stage,guide,checks:[
   'git status --short','git diff --check',...checks,
   'git diff --check origin/'+base+'...HEAD',
   'python3 scripts/check_commit_authorship.py --base origin/'+base+' --head HEAD'
 ],executed:false,submitted:false}
 if(stage!=='pr')return result
 const text=k=>typeof input[k]==='string'?input[k].trim():''
 const gaps=fields.filter(k=>k!=='issue'&&!text(k))
 if(!/^[a-z]+(\([^)]+\))?!?: [^\n]+$/.test(text('title')))gaps.push('Conventional Commit title')
 if(['main','dev'].includes(text('branch')))gaps.push('Use a topic branch')
 if(input.testsPassed!==true)gaps.push('Verify the fix and include actual results')
 if(input.reviewed!==true)gaps.push('Human review of complete diff and authorship')
 return {...result,gaps,title:text('title'),head:text('branch'),
  body:[['Problem','problem'],['Reproduction','reproduction'],['Change','change'],['Validation','validation'],['Risks and rollback','risks'],['Related issue','issue']]
   .filter(([,k])=>k!=='issue'||text(k)).map(([label,k])=>'## '+label+'\n\n'+(text(k)||'[pending]')).join('\n\n')}
}

export const contributeTool={
 name:'robonix_contribute',
 description:'Guide source development in syswonder/robonix or robonix-client. Choose plan, validate or pr for project conventions, build checks and a draft with missing evidence. Use DSH workspace tools for edits, testing and authorized Git operations. No automatic execution or publication. Never supply secrets.',
 parameters:{type:'object',additionalProperties:false,required:['target','stage'],properties:{
  target:{type:'string',enum:Object.keys(bases)},stage:{type:'string',enum:stages},
  frontend:{type:'boolean'},testsPassed:{type:'boolean'},reviewed:{type:'boolean'},
  ...Object.fromEntries(fields.map(k=>[k,{type:'string'}]))
 }},
 output:{schema:{type:'string'},render:(_,value)=>[{type:'text',text:value}]},
 async execute(input){return JSON.stringify(contribution(input))}
}
