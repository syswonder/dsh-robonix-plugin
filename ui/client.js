const {createElement:h,useRef,useEffect}=require('react')
const id='robonix'
function Icon(){const mask='url('+mark+') center / contain no-repeat';return h('span',{'aria-hidden':true,style:{display:'inline-block',width:18,height:17,flexShrink:0,backgroundColor:'currentColor',WebkitMask:mask,mask}})}
function apply(ctx){
 const connection=ctx.get('connection')
 function Panel(){
  const ref=useRef(null)
  useEffect(()=>{
    const el=ref.current, shadow=el.shadowRoot||el.attachShadow({mode:'open'})
    const style=document.createElement('style'),root=document.createElement('div')
    if(typeof FontFace!=='undefined' && !Array.from(document.fonts).some(face=>face.family==='DM Sans')){
      const font=new FontFace('DM Sans',dmSource,{weight:'100 1000'})
      document.fonts.add(font)
      font.load().catch(()=>document.fonts.delete(font))
    }
    style.textContent=styles
    root.style.cssText='height:100%;min-height:0;display:flex;flex-direction:column'
    shadow.replaceChildren(style,root)
    const abort=new AbortController()
    const dispatch=async(action,args={})=>{
     const result=await connection.rpc.call('/robonix','dispatch',{action,args},abort.signal)
     if(!result.ok)throw Error(result.error.message)
     return result.value
    }
    let cleanup=mount(root,dispatch)
    const language=new MutationObserver(()=>{
      cleanup?.()
      root.replaceChildren()
      cleanup=mount(root,dispatch)
    })
    language.observe(document.documentElement,{attributes:true,attributeFilter:['lang']})
    return ()=>{language.disconnect();abort.abort();cleanup?.();shadow.replaceChildren()}
  },[])
  return h('div',{ref,style:{width:'100%',height:'100%',flex:1,minHeight:0,minWidth:0,overflow:'auto'}})
 }

 function Launcher(){
   useEffect(()=>{
     ctx.layout.selectPanel(null)
     requestAnimationFrame(()=>ctx.sidebarRight.openTab(id))
   },[])
   return null
 }
 ctx.slots.inject('main',()=>ctx.slots.register({name:'main',key:id},Launcher))
 ctx.slots.inject('sidebar.panellist',()=>ctx.slots.register({name:'sidebar.panellist',id,order:5,label:()=>'Robonix'},Icon))
 ctx.effect(()=>ctx.sidebarRightTabs.register({
   id,kind:id,multiple:false,priority:'extension',title:()=>'Robonix',
   guide:[{id:'open',order:12,title:()=>'Robonix',description:()=>/^zh/i.test(document.documentElement.lang)?'技能开发、真机/Atlas 调试与仿真预览':'Develop skills, debug live robots via Atlas, and preview simulation',icon:Icon}]
 }), 'robonix.tab')
 for(const [name,view] of [['sidebar.right.pane.tab',Panel],['sidebar.right.pane.tab.title',()=>h('span',{style:{display:'inline-flex',alignItems:'center',gap:6}},h(Icon),'Robonix')]]){
   ctx.effect(()=>ctx.slots.inject(name,()=>ctx.slots.register({name,key:id,inject:()=>({})},view)),name)
 }
}
return {inject:['slots','connection','sidebarRightTabs','sidebarRight','layout'],apply}
