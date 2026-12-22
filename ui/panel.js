// The host provides the transport and isolates these styles inside a shadow root.
export function mount(root, call) {
  const paths = {
    robot: 'M12 3v4M5 7h14a2 2 0 0 1 2 2v9a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V9a2 2 0 0 1 2-2ZM8 12v3m8-3v3M1 12v3m22-3v3',
    sim: 'M3 7l9-5 9 5v10l-9 5-9-5ZM3 7l9 5 9-5m-9 5v10M7.5 4.5l9 5',
    run: 'M2 12h5L10 4l4 16 3-8h5',
    code: 'M7 6l-6 6 6 6m10-12 6 6-6 6M14 3l-4 18',
    host: 'M3 3h18v7H3zM3 14h18v7H3ZM7 6.5h1m-1 11h1',
    play: 'M6 3l14 9-14 9Z', stop: 'M5 5h14v14H5Z',
    pause: 'M8 5v14m8-14v14', reset: 'M4 10a8 8 0 1 1 1 7m-1-7V4m0 6h6',
    cam: 'M3 6h12v12H3ZM15 10l6-4v12l-6-4',
    map: 'M3 5l6-3 6 3 6-3v16l-6 3-6-3-6 3ZM9 2v16m6-13v16',
    plus: 'M12 4v16M4 12h16', check: 'M4 12l5 5L20 6',
    log: 'M5 6l6 6-6 6m8 0h7'
  }
  function element(parent, tag, cls, label) {
    const e = document.createElement(tag)
    if (cls) e.className = cls
    if (label != null) e.textContent = label
    parent.append(e)
    return e
  }
  const box = (parent,cls) => element(parent,'div',cls)
  const span = (parent,label,cls) => element(parent,'span',cls,label)
  function icon(parent,name) {
    const ns = 'http://www.w3.org/2000/svg'
    const svg = document.createElementNS(ns,'svg')
    svg.setAttribute('viewBox','0 0 24 24')
    svg.setAttribute('aria-hidden','true')
    const path = document.createElementNS(ns,'path')
    path.setAttribute('d',paths[name])
    svg.append(path)
    parent.append(svg)
  }
  function button(parent,label,action,symbol,cls) {
    const b = element(parent,'button',cls)
    b.type = 'button'
    if (symbol) icon(b,symbol)
    span(b,label)
    b.onclick = action
    return b
  }
  function card(parent,title,symbol) {
    const section = box(parent,'card')
    const head = box(section,'row head')
    icon(head,symbol)
    element(head,'strong','grow',title)
    return {section,head}
  }
  const ui = box(root,'rbnx')
  const header = box(ui,'row brand')
  const logo=element(header,'img','wordmark')
  logo.src=wordmark
  logo.alt='Robonix'
  const nav = element(header,'nav','grow')
  const host = button(header,'未连接',()=>show('config'),'host','host')
  const main = element(ui,'main')
  const alert = box(main,'notice')
  alert.setAttribute('role','alert')
  const pages = {}, tabs = {}
  let active, alive = true, busy = true, timer, generation = 0, polling = false
  let state = {}, dragging, projection, connected = false
  function show(id) {
    active = id
    for (const key of Object.keys(pages)) {
      pages[key].hidden = key !== id
      tabs[key].setAttribute('aria-pressed',String(key === id))
    }
    if (id === 'sim') { draw(); schedule(0) }
    terminal.section.hidden=true; if (id === 'run' && connected && !busy) inventory()
  }
  for (const [id,label,symbol] of [['sim','仿真'],['run','管理'],['config','设置']]) {
    pages[id] = box(main,'page')
    tabs[id] = button(nav,label,()=>show(id),symbol)
  }
  function field(parent,title,key,placeholder) {
    const label = element(parent,'label','field')
    span(label,title)
    const input = element(label,'input')
    input.name = key
    input.spellcheck = false
    input.placeholder = placeholder || ''
    return input
  }
  const settings = card(pages.config,'远程开发环境','host')
  const fields = box(settings.section,'fields')
  const inputs = {}
  let saved = {}
  for (const [key,title,hint] of [
    ['host','SSH 主机别名','~/.ssh/config 中的 Host'],
    ['project','远端项目目录','项目根目录'],
    ['robonix_home','Robonix 主目录','~/.robonix'],['package','包目录（相对项目）','.'],
    ['manifest','Manifest 相对路径'],['rbnx','rbnx 命令路径'],['simPython','仿真 Python 解释器']
  ]) inputs[key] = field(fields,title,key,hint)
  const scope = element(fields,'label','field')
  span(scope,'代码生成范围')
  const select = inputs.codegen_scope = element(scope,'select')
  element(select,'option',null,'默认 · rbnx codegen').value = ''
  element(select,'option',null,'仅当前包 · robonix-codegen').value = 'package'
  span(scope,'仅当前包模式读取 capabilities 下的契约，输出至 rbnx-build/package-proto。','caption')
  const permission = element(settings.section,'label','permission row')
  const write = element(permission,'input')
  write.type = 'checkbox'
  span(permission,'允许智能体执行写操作')
  const configActions = box(settings.section,'row actions')
  button(configActions,'保存配置',()=>save(false),'check')
  button(configActions,'保存并连接',()=>save(true),'host','primary')
  async function save(connect) {
    const args = {...saved,agentWrite:write.checked}
    for (const [key,input] of Object.entries(inputs)) args[key] = input.value.trim()
    args.package ||= '.'
    const result = await command('config.save',args)
    if (result?.ok) saved = result.config || args
    if (result?.ok && connect && alive && (await command('connect'))?.ok && alive) show('sim')
  }
  const frameNotice = box(pages.sim,'notice')
  frameNotice.setAttribute('role','status')
  const controls = box(pages.sim,'row toolbar')
  const simBadge = span(controls,'状态未知','badge')
  const scene = span(controls,'','grow scene')
  const simAction = id => () => command('sim.'+id)
  const picker = element(controls,'select')
  picker.setAttribute('aria-label','仿真场景')
  element(picker,'option',null,'室内 · 内置').value = 'indoor'
  element(picker,'option',null,'图书馆 · EOW TIAGo').value = 'library'
  element(picker,'option',null,'星空夜场 · 室外至二楼').value='twilight'
  picker.value='twilight'
  const start = button(controls,'启动仿真',()=>command('sim.start',{scene:picker.value}),'play','primary')
  const pause = button(controls,'暂停',simAction('pause'),'pause')
  const resume = button(controls,'继续',simAction('resume'),'play','primary')
  const reset = button(controls,'重置',simAction('reset'),'reset')
  const stop = button(controls,'停止',simAction('stop'),'stop','danger')
  button(controls,'刷新',simAction('status'),'run')
  const poster=box(pages.sim,'poster')
  const cover=element(poster,'img')
  const posterLabel=element(poster,'strong')
  span(poster,'场景预览','preview')
  picker.onchange=()=>{
    cover.src=previews[picker.value]
    posterLabel.textContent={library:'图书馆',indoor:'室内测试场',twilight:'星空夜场'}[picker.value]
  }
  picker.onchange()
  const views = box(pages.sim,'views')
  const rgb = card(views,'机器人视角','cam')
  const camera=element(controls,'select','camera')
  camera.setAttribute('aria-label','相机视角')
  for(const [label,val] of [['自动视角','auto'],['全景','observer'],['第一视角','head_camera']])element(camera,'option',null,label).value=val
  const engine=span(rgb.head,'','caption')
  const screen = box(rgb.section,'screen')
  const img = element(screen,'img')
  img.alt = '机器人相机画面'
  img.hidden = true
  const placeholder = box(screen,'empty')
  icon(placeholder,'cam')
  const hint = span(placeholder,'等待仿真画面')
  const plan = card(views,'导航地图','map')
  span(plan.head,'XY / m','caption')
  const canvas = element(plan.section,'canvas')
  canvas.setAttribute('aria-label','俯视地图，点击或拖动设置导航目标')
  const metrics = box(pages.sim,'metrics')
  const values = ['位置 X','位置 Y','航向角','仿真时间'].map(label=>{
    const group = box(metrics)
    span(group,label)
    return element(group,'strong',null,'—')
  })
  metrics.append(engine)
  const target = box(pages.sim,'row goal')
  const goal = span(target,'目标未设置','grow')
  span(target,'在地图上点击或拖动设置目标','caption')
  const expand=button(plan.head,'放大',()=>{expand.lastChild.textContent=views.classList.toggle('big')?'缩小':'放大'})
  const travel=box(pages.sim,'travel')
  const routeHead=box(travel,'row')
  element(routeHead,'strong','grow','星空夜场接引')
  const where=span(routeHead,'','caption')
  const route=box(travel,'rail')
  const stops=['街边','一楼大厅','电梯','二楼会场'].map(t=>span(route,t))
  const drive=box(travel,'row')
  button(drive,'呼梯',()=>command('sim.goal',{liftFloor:1}))
  button(drive,'去二楼',()=>command('sim.goal',{liftFloor:2}))
  const chat=box(pages.sim,'chat')
  const ch=box(chat,'row')
  element(ch,'strong','grow','Robonix Client')
  const dest=span(ch,'','caption')
  const link=button(ch,'连接',()=>robot('status'))
  const transcript=element(chat,'div','events')
  const composer=box(chat,'row composer')
  const message=element(composer,'input','grow')
  message.placeholder='向机器人下发任务'
  const voice=button(composer,'语音',()=>robot(capturing?'finish':'voice'))
  const send=button(composer,'发送',()=>robot('task'),null,'primary')
  const abort=button(composer,'中断',()=>robot(capturing?'stop':'abort'),null,'danger')
  message.onkeydown=e=>{if(!e.isComposing&&e.key==='Enter')send.click()}
  let captureTimer,capturing=false,online=false,live=false
  function clientState(){
    composer.hidden=!online
    abort.hidden=!live
    send.hidden=live
    message.disabled=live
    voice.hidden=live&&!capturing
    voice.lastChild.textContent=capturing?'结束录音':'语音'
    link.lastChild.textContent=online?'刷新':'连接'
  }
  async function robot(op){
    if(op==='task'&&!message.value.trim())return
    clearTimeout(captureTimer)
    const res=await request('client.'+op,{text:op==='task'?message.value.trim():''})
    if(!alive)return
    if(op==='status')online=res.ok
    if(op==='task'&&res.ok)message.value=''
    dest.textContent=res.target||'本机 · 7860'
    transcript.textContent=res.error||res.output||''
    transcript.scrollTop=transcript.scrollHeight
    live=!!res.active;capturing=!!res.voice
    clientState()
    if(live)captureTimer=setTimeout(()=>robot('events'),550)
  }
  dest.textContent='本机 · 7860'
  clientState()
  const source=card(pages.run,'源码','code')
  button(source.head,'刷新',inventory)
  const rev=element(source.section,'div','path')
  const history=box(pages.sim,'history')
  element(history,'strong',null,'最近操作')
  const feed=box(history)
  let last='',pendingFeed=false
  async function sync(){
    if(!alive||pendingFeed||document.hidden)return
    pendingFeed=true
    try{
      const r=await request('activity',{})
      if(!alive||!r.ok)return
      const items=r.entries.filter(e=>e.agent||!['connect','config.save'].includes(e.action)).slice(0,4)
      history.hidden=!items.length
      const key=JSON.stringify(items)
      if(last===key)return
      last=key;feed.replaceChildren()
      for(const e of items){
        const row=box(feed,'entry')
        element(row,'time',null,new Date(e.time).toTimeString().slice(0,8))
        span(row,e.agent?'DSH':'手动')
        const label={'lesson.run':'执行跨层接引','lesson.create':'创建技能包','lesson.write':'编写技能逻辑','project.test':'运行测试','project.build':'构建功能包','sim.start':'加载场景','sim.status':'读取仿真状态','project.list':'读取项目','sim.goal':'设定目标','sim.reset':'重置场景','sim.pause':'暂停仿真','sim.stop':'停止仿真','sim.resume':'继续仿真','runtime.status':'读取部署状态'}[e.action]||e.action
        element(row,'span',null,label).title=e.action
        span(row,e.state)
      }
      if(!busy&&active==='sim'&&items.some(e=>e.agent&&e.action.startsWith('sim.')&&e.state==='完成')){
        const s=await request('sim.status',{})
        if(alive&&s.ok&&!busy){render(s);schedule(0)}
      }
    }finally{pendingFeed=false}
  }
  const feedTimer=setInterval(sync,1250)
  history.hidden=true
  const runtime = card(pages.run,'机器人部署','run')
  const runtimeBadge = span(runtime.head,'状态未知','badge')
  const manifests=element(runtime.section,'select','pick')
  manifests.setAttribute('aria-label','部署清单')
  const runtimeControls = box(runtime.section,'row actions')
  for (const [id,label,symbol,cls] of [['build','构建','sim'],['start','启动','play','primary'],['stop','停止','stop','danger'],['status','状态','run'],['logs','查看日志','log']])
    button(runtimeControls,label,()=>command('runtime.'+id),symbol,cls)
  const project = card(pages.run,'功能包','code')
  const packages=element(project.section,'select','pick')
  packages.setAttribute('aria-label','功能包')
  async function inventory(){
    const r=await command('project.list')
    if(!r?.ok)return
    terminal.section.hidden=true
    rev.textContent=[saved.project,r.branch,r.revision,r.dirty?'有未提交修改':''].filter(Boolean).join('  ·  ')
    for(const [el,k,list] of [[packages,'package',r.packages],[manifests,'manifest',r.manifests]]){
      el.replaceChildren()
      for(const val of new Set([saved[k]||'',...list])) element(el,'option',null,val||'请选择').value=val
      el.onchange=async()=>{
        const result=await command('config.save',{...saved,[k]:el.value})
        if(result?.ok){saved=result.config;inputs[k].value=saved[k];await command('connect');terminal.section.hidden=true}
        else el.value=saved[k]||''
      }
    }
    const rstatus=await command('runtime.status');if(rstatus?.ok)terminal.section.hidden=true
  }
  const tools = box(project.section,'row actions')
  const more=element(project.section,'details','create')
  element(more,'summary',null,'接口开发与测试')
  const advanced=box(more,'row actions')
  for (const [id,label,symbol] of [['validate','校验','check'],['codegen','生成代码','code'],['build','构建','sim'],['test','测试','check'],['start','启动','play'],['stop','停止','stop'],['status','状态','run'],['logs','日志','log']])
    button(['validate','codegen','test'].includes(id)?advanced:tools,label,()=>command('project.'+id),symbol,id==='start'?'primary':id==='stop'?'danger':'')
  const create = {section:element(pages.run,'details','create')}
  element(create.section,'summary',null,'新建原语、服务或技能')
  const form = box(create.section,'row actions')
  const kind = element(form,'select')
  kind.setAttribute('aria-label','组件类型')
  for (const type of ['primitive','service','skill']) element(kind,'option',null,type)
  const name = element(form,'input','grow')
  name.placeholder = '组件名称'
  name.setAttribute('aria-label','组件名称')
  button(form,'创建',()=>{
    if (!name.value.trim()) { name.focus(); return }
    command('project.new',{name:name.value.trim(),kind:kind.value})
  },'plus','primary')
  const terminal = card(main,'命令输出','log')
  const actionLabel = span(terminal.head,'','caption')
  const output = element(terminal.section,'pre')
  output.setAttribute('aria-live','polite')
  terminal.section.hidden = true
  function draw() {
    projection = null
    const w = canvas.clientWidth, h = canvas.clientHeight
    if (!w || !h) return
    const ratio = Math.min(2,window.devicePixelRatio || 1)
    canvas.width = w*ratio
    canvas.height = h*ratio
    const ctx = canvas.getContext('2d')
    ctx.scale(ratio,ratio)
    const style = getComputedStyle(ui)
    const color = key => style.getPropertyValue('--'+key).trim()
    ctx.fillStyle = color('muted')
    ctx.font = '13px system-ui'
    ctx.textAlign = 'center'
    if (!state.bounds || !state.running) {
      ctx.fillText('等待地图数据',w/2,h/2)
      return
    }
    const [left,bottom,right,top] = state.bounds
    const scale = Math.min((w-32)/(right-left),(h-32)/(top-bottom))
    if (!(scale>0 && Number.isFinite(scale))) return
    const ox = w/2-(left+right)*scale/2, oy = h/2+(top+bottom)*scale/2
    const X = x=>ox+x*scale, Y = y=>oy-y*scale
    projection = (x,y)=>[Math.max(left,Math.min(right,(x-ox)/scale)),Math.max(bottom,Math.min(top,(oy-y)/scale))]
    ctx.strokeStyle = color('line')
    ctx.strokeRect(X(left),Y(top),(right-left)*scale,(top-bottom)*scale)
    const step = Math.max(1,Math.ceil(12/scale))
    ctx.beginPath()
    for (let x=Math.ceil(left/step)*step;x<right;x+=step) {ctx.moveTo(X(x),Y(bottom));ctx.lineTo(X(x),Y(top))}
    for (let y=Math.ceil(bottom/step)*step;y<top;y+=step) {ctx.moveTo(X(left),Y(y));ctx.lineTo(X(right),Y(y))}
    ctx.stroke()
    ctx.fillStyle = color('block')
    for (const [x,y,width,height] of state.obstacles || [])
      ctx.fillRect(X(x-width/2),Y(y+height/2),width*scale,height*scale)
    const px = X(state.x), py = Y(state.y)
    const dest = dragging || state.goal
    if (dest) {
      const x = X(dest[0]), y = Y(dest[1])
      ctx.strokeStyle = ctx.fillStyle = color('green')
      ctx.lineWidth = 2
      ctx.beginPath(); ctx.setLineDash([4,4]); ctx.moveTo(px,py); ctx.lineTo(x,y); ctx.stroke()
      ctx.setLineDash([])
      ctx.beginPath(); ctx.arc(x,y,8,0,2*Math.PI); ctx.stroke()
      ctx.beginPath(); ctx.arc(x,y,4,0,2*Math.PI); ctx.fill()
    }
    ctx.translate(px,py)
    ctx.rotate(-state.yaw)
    ctx.fillStyle = color('accent')
    ctx.strokeStyle = color('card')
    ctx.lineWidth = 2
    ctx.beginPath(); ctx.moveTo(13,0);ctx.lineTo(-9,9);ctx.lineTo(-5,0);ctx.lineTo(-9,-9);ctx.closePath()
    ctx.fill();ctx.stroke()
  }
  function move(event) {
    const rect = canvas.getBoundingClientRect()
    dragging = projection(event.clientX-rect.left,event.clientY-rect.top)
    draw()
  }
  canvas.onpointerdown = event=>{
    if (!projection || busy || event.button !== 0 || !event.isPrimary) return
    canvas.setPointerCapture(event.pointerId)
    move(event)
  }
  canvas.onpointermove = e=>{ if (dragging && e.isPrimary && projection) move(e) }
  canvas.onpointercancel = ()=>{ dragging = null; draw() }
  canvas.onpointerup = e=>{
    if (!dragging || !e.isPrimary) return
    const [x,y] = dragging
    dragging = null
    command('sim.goal',{x,y})
  }
  const resize = new ResizeObserver(draw)
  resize.observe(canvas)
  function render(s) {
    state = s
    const running = !!s.running; engine.textContent=s.renderer==='filament'?'Filament · '+s.device.replace('NVIDIA GeForce ',''):''; views.hidden=metrics.hidden=target.hidden=!running
    camera.hidden=!running||!s.preset
    poster.hidden=running
    travel.hidden=!running||!s.lift||!s.preset
    if(!travel.hidden){
      where.textContent=s.lift.floor+' F  ·  '+(s.lift.moving?'运行中':s.lift.door==='open'?'门已开':s.lift.door==='closed'?'门已关':'开关门中')
      const phase=s.x>5.2?2:s.z>2?3:s.x>2?1:0
      stops.forEach((e,i)=>e.className=i===phase?'current':i<phase?'past':'')
    }
    start.hidden = picker.hidden = running
    pause.hidden = !running || !!s.paused
    resume.hidden = !running || !s.paused
    reset.hidden = stop.hidden = !running
    simBadge.textContent = running ? (s.paused?'已暂停':'运行中') : s.running === false?'已停止':'状态未知'
    simBadge.classList.toggle('live',running && !s.paused)
    scene.textContent = running ? (s.scene==='library'?'图书馆':s.scene==='custom'?'TIAGo':'室内') : ''
    if (!running) {
      frameNotice.textContent = ''
      dragging = null
      img.hidden = true
      img.removeAttribute('src')
    } else if (s.image) {
      img.src = 'data:image/jpeg;base64,'+s.image
      img.hidden = false
    }
    placeholder.hidden = !img.hidden
    hint.textContent = running ? '正在获取画面…' : '启动仿真后显示画面'
    const fmt = (n,unit,d=2)=>Number.isFinite(n)?(Math.abs(n)<0.5*10**-d ? 0 : n).toFixed(d)+unit:'—'
    const data = [fmt(s.x,' m'),fmt(s.y,' m'),fmt(s.yaw*180/Math.PI,'°',1),fmt(s.time,' s',1)]
    values.forEach((el,i)=>el.textContent = running ? data[i] : '—')
    goal.textContent = running && s.goal ? '目标  '+s.goal.map(n=>fmt(n,' m')).join('  /  ') : '目标未设置'
    draw()
  }
  async function request(id,args) {
    try {
      const res = await call(id,args)
      return res || {ok:false,error:'服务未返回数据'}
    } catch (err) { return {ok:false,error:String(err)} }
  }
  function schedule(delay) {
    clearTimeout(timer)
    if (!alive || active !== 'sim' || !state.running || busy) return
    timer = setTimeout(async ()=>{
      if (polling || document.hidden) return schedule(400)
      polling = true
      const current = generation
      const res = await request('sim.frame',{camera:camera.value})
      polling = false
      if (!alive || current !== generation) return
      if (res.ok) {
        frameNotice.textContent = res.warning || ''
        render(res)
      } else {
        frameNotice.textContent = res.error || '画面获取失败'
        placeholder.hidden = false
        img.hidden = true
        hint.textContent = '画面已中断'
      }
      schedule(res.ok ? (state.paused?700:100) : 2500)
    },delay)
  }
  function lock(value) {
    busy = value
    for (const e of main.querySelectorAll('button,input,select')) e.disabled = value
  }
  async function command(id,args={}) {
    if (busy || !alive) return
    generation++
    clearTimeout(timer)
    lock(true)
    alert.textContent = ''
    terminal.section.hidden = id.startsWith('sim.')||id==='connect'
    if(id==='sim.start')simBadge.textContent='加载中…'
    actionLabel.textContent = id
    output.textContent = '正在执行…'
    const res = await request(id,args)
    if (!alive) return
    if (!res.ok) alert.textContent = res.error || '执行失败'
    output.textContent = res.output || res.error || (res.ok?'执行完成':'执行失败')
    if ((id === 'config.save' && res.ok) || id === 'connect') {
      connected = id === 'connect' && res.ok
      host.lastChild.textContent = connected ? 'SSH' : '未连接'
      host.classList.toggle('live',connected)
      render({})
      runtimeBadge.textContent = '状态未知'
      runtimeBadge.classList.remove('live')
    }
    if (res.ok && id.startsWith('runtime.') && typeof res.running === 'boolean') {
      runtimeBadge.textContent = res.running ? '运行中' : '已停止'
      runtimeBadge.classList.toggle('live',res.running)
    }
    if (id === 'connect' && connected) {
      const status = await request('sim.status',{})
      if (!alive) return
      if (status.ok) render(status)
      else alert.textContent = status.error || '无法读取仿真状态'
    }
    if (id.startsWith('sim.') && res.ok) {
      render(res)
      terminal.section.hidden = !res.output
    }
    lock(false);clientState()
    if(id==='connect'||id.startsWith('sim.'))terminal.section.hidden=true
    schedule(0)
    return res
  }
  render({})
  show('sim')
  lock(true)
  request('config.get',{}).then(async res=>{
    if (!alive) return
    lock(false)
    if (!res.ok) {
      alert.textContent = res.error || '配置读取失败'
      show('config')
      return
    }
    saved = res.config
    for (const [key,e] of Object.entries(inputs)) e.value = res.config[key] || ''
    select.value = saved.codegen_scope === 'package' ? 'package' : ''
    write.checked = res.config.agentWrite === true
    if (!inputs.host.value || !inputs.project.value) show('config')
    else if (active === 'sim') await command('connect')
  })
  return ()=>{
    alive = false
    clearTimeout(timer)
    clearInterval(feedTimer);clearTimeout(captureTimer);resize.disconnect()
    ui.remove()
  }
}
