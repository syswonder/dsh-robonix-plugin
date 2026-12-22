const zh = {
  "Offline": "未连接",
  "Simulation": "仿真",
  "Manage": "管理",
  "Settings": "设置",
  "Remote workspace": "远程开发环境",
  "Project directory": "远端项目目录",
  "Project root": "项目根目录",
  "Package path relative to project": "包目录（相对项目）",
  "Code generation": "代码生成范围",
  "Allow agent writes": "允许智能体执行写操作",
  "Save": "保存配置",
  "Connect": "连接",
  "Unknown": "状态未知",
  "Scene": "仿真场景",
  "Indoor": "室内",
  "Library": "图书馆",
  "Start": "启动",
  "Pause": "暂停",
  "Resume": "继续",
  "Reset": "重置",
  "Stop": "停止",
  "Refresh": "刷新",
  "Preview": "场景预览",
  "Indoor arena": "室内测试场",
  "Camera": "机器人视角",
  "View": "相机视角",
  "Auto": "自动视角",
  "Overview": "全景",
  "First person": "第一视角",
  "Robot camera": "机器人相机画面",
  "Waiting for camera": "等待仿真画面",
  "Map": "导航地图",
  "Click or drag to set a goal": "俯视地图，点击或拖动设置导航目标",
  "Yaw": "航向角",
  "Time": "仿真时间",
  "No goal": "目标未设置",
  "Click or drag on the map": "在地图上点击或拖动设置目标",
  "Expand": "放大",
  "Shrink": "缩小",
  "Send a task to the robot": "向机器人下发任务",
  "Voice": "语音",
  "Send": "发送",
  "Cancel": "中断",
  "Stop recording": "结束录音",
  "Source": "源码",
  "Recent activity": "最近操作",
  "Manual": "手动",
  "Run skill": "运行技能",
  "Create skill": "创建技能包",
  "Write policy": "编写技能逻辑",
  "Run tests": "运行测试",
  "Build package": "构建功能包",
  "Load scene": "加载场景",
  "Read simulation": "读取仿真状态",
  "Read project": "读取项目",
  "Set goal": "设定目标",
  "Reset scene": "重置场景",
  "Pause simulation": "暂停仿真",
  "Stop simulation": "停止仿真",
  "Resume simulation": "继续仿真",
  "Read deployment": "读取部署状态",
  "Done": "执行完成",
  "Deployment": "机器人部署",
  "Manifest": "部署清单",
  "Build": "构建",
  "Status": "状态",
  "Logs": "日志",
  "Package": "功能包",
  "Uncommitted changes": "有未提交修改",
  "Select": "请选择",
  "Interfaces and tests": "接口开发与测试",
  "Validate": "校验",
  "Generate": "生成代码",
  "Test": "测试",
  "New primitive, service or skill": "新建原语、服务或技能",
  "Component type": "组件类型",
  "Component name": "组件名称",
  "Create": "创建",
  "Output": "命令输出",
  "Waiting for map": "等待地图数据",
  "Paused": "已暂停",
  "Running": "运行中",
  "Stopped": "已停止",
  "Loading frame…": "正在获取画面…",
  "Start a scene to view the camera": "启动仿真后显示画面",
  "Empty response": "服务未返回数据",
  "Frame request failed": "画面获取失败",
  "Stream interrupted": "画面已中断",
  "Loading…": "加载中…",
  "Running…": "正在执行…",
  "Failed": "失败",
  "Status unavailable": "无法读取仿真状态",
  "Cannot read configuration": "配置读取失败",
  "SSH host alias": "SSH 主机别名",
  "Host in ~/.ssh/config": "~/.ssh/config 中的 Host",
  "Robonix home": "Robonix 主目录",
  "Manifest relative path": "部署清单相对路径",
  "rbnx executable": "rbnx 命令路径",
  "Simulation Python": "仿真 Python 解释器",
  "Default · rbnx codegen": "默认 · rbnx codegen",
  "Package only · robonix-codegen": "仅当前包 · robonix-codegen",
  "Read capabilities contracts and generate bindings in rbnx-build/package-proto.": "读取 capabilities 下的契约，输出至 rbnx-build/package-proto。",
  "Indoor · Built-in": "室内 · 内置",
  "Library · TIAGo": "图书馆 · TIAGo",
  "Street · TIAGo": "街区 · TIAGo",
  "Street · Go2": "街区 · Go2",
  "Two floors · TIAGo": "双层建筑 · TIAGo",
  "Two floors · Go2": "双层建筑 · Go2",
  "Interaction mode": "操作模式",
  "Navigate": "导航",
  "Fly camera": "自由视角",
  "Place robot": "放置机器人",
  "Heading in degrees": "航向角（度）",
  "Simulation viewport": "仿真画面",
  "Drag to look · WASD move · Q/E down/up": "拖动转向 · WASD 移动 · Q/E 升降",
  "Click map to place · Heading °": "点击地图放置 · 航向角 °",
  "Map goal · Click view for WASD · Space brakes": "点击画面后用 WASD 驾驶，空格停车",
  "Scene library": "场景库",
  "Saved scenes": "已保存场景",
  "Robot": "机器人",
  "New scene name": "新场景名称",
  "Scene JSON": "场景 JSON",
  "Select a scene": "选择场景",
  "Save as": "另存为",
  "Saved ": "已保存 ",
  "Run scene": "运行场景",
  "Delete": "删除",
  "Delete saved scene “": "删除已保存的场景“",
  "Local · 7860": "本机 · 7860",
  "Save scene": "保存场景",
  "Read scene": "读取场景",
  "List scenes": "查看场景",
  "Delete scene": "删除场景",
  "Goal  ": "目标  ",
  "Requested": "已请求"
}
// The host provides the transport and isolates these styles inside a shadow root.
export function mount(root, call) {
  const chinese = /^zh/i.test(document.documentElement.lang)
  const t = key => chinese && Object.hasOwn(zh,key) ? zh[key] : key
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
  const host = button(header,t('Offline'),()=>show('config'),'host','host')
  const main = element(ui,'main')
  const alert = box(main,'notice')
  alert.setAttribute('role','alert')
  const pages = {}, tabs = {}
  let active, alive = true, busy = true, timer, generation = 0, polling = false
  let state = {}, dragging, projection, connected = false
  function show(id) {
    if(active==='sim')release()
    active = id
    for (const key of Object.keys(pages)) {
      pages[key].hidden = key !== id
      tabs[key].setAttribute('aria-pressed',String(key === id))
    }
    if (id === 'sim') { draw(); schedule(0) }
    terminal.section.hidden=true; if (id === 'run' && connected && !busy) inventory()
  }
  for (const [id,label,symbol] of [['sim',t('Simulation')],['run',t('Manage')],['config',t('Settings')]]) {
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
  const settings = card(pages.config,t('Remote workspace'),'host')
  const fields = box(settings.section,'fields')
  const inputs = {}
  let saved = {}
  for (const [key,title,hint] of [
    ['host',t('SSH host alias'),t('Host in ~/.ssh/config')],
    ['project',t('Project directory'),t('Project root')],
    ['robonix_home',t('Robonix home'),'~/.robonix'],['package',t('Package path relative to project'),'.'],
    ['manifest',t('Manifest relative path')],['rbnx',t('rbnx executable')],['simPython',t('Simulation Python')]
  ]) inputs[key] = field(fields,title,key,hint)
  const scope = element(fields,'label','field')
  span(scope,t('Code generation'))
  const select = inputs.codegen_scope = element(scope,'select')
  element(select,'option',null,t('Default · rbnx codegen')).value = ''
  element(select,'option',null,t('Package only · robonix-codegen')).value = 'package'
  span(scope,t('Read capabilities contracts and generate bindings in rbnx-build/package-proto.'),'caption')
  const permission = element(settings.section,'label','permission row')
  const write = element(permission,'input')
  write.type = 'checkbox'
  span(permission,t('Allow agent writes'))
  const configActions = box(settings.section,'row actions')
  button(configActions,t('Save'),()=>save(false),'check')
  button(configActions,t('Connect'),()=>save(true),'host','primary')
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
  const simBadge = span(controls,t('Unknown'),'badge')
  const scene = span(controls,'','grow scene')
  const simAction = id => () => command('sim.'+id)
  const picker = element(controls,'select')
  picker.setAttribute('aria-label',t('Scene'))
  element(picker,'option',null,t('Indoor · Built-in')).value = 'indoor'
  element(picker,'option',null,t('Library · TIAGo')).value = 'library'
  element(picker,'option',null,t('Street · TIAGo')).value='twilight'
  element(picker,'option',null,t('Street · Go2')).value='go2'
  picker.value='twilight'
  const start = button(controls,t('Start'),()=>command('sim.start',picker.value==='go2'?{scene:'twilight',robot:'go2'}:{scene:picker.value}),'play','primary')
  const pause = button(controls,t('Pause'),simAction('pause'),'pause')
  const resume = button(controls,t('Resume'),simAction('resume'),'play','primary')
  const reset = button(controls,t('Reset'),simAction('reset'),'reset')
  const stop = button(controls,t('Stop'),simAction('stop'),'stop','danger')
  button(controls,t('Refresh'),simAction('status'),'run')
  const poster=box(pages.sim,'poster')
  const cover=element(poster,'img')
  const posterLabel=element(poster,'strong')
  span(poster,t('Preview'),'preview')
  picker.onchange=()=>{
    cover.src=previews[picker.value==='go2'?'twilight':picker.value]
    posterLabel.textContent={library:t('Library'),indoor:t('Indoor arena'),twilight:t('Two floors · TIAGo'),go2:t('Two floors · Go2')}[picker.value]
  }
  picker.onchange()
  const views = box(pages.sim,'views')
  const rgb = card(views,t('Camera'),'cam')
  const camera=element(controls,'select','camera')
  camera.setAttribute('aria-label',t('View'))
  for(const [label,val] of [[t('Auto'),'auto'],[t('Overview'),'observer'],[t('First person'),'head_camera']])element(camera,'option',null,label).value=val
  const engine=span(rgb.head,'','caption')
  const screen = box(rgb.section,'screen')
  const img = element(screen,'img')
  img.alt = t('Robot camera')
  img.hidden = true
  const placeholder = box(screen,'empty')
  icon(placeholder,'cam')
  const hint = span(placeholder,t('Waiting for camera'))
  const plan = card(views,t('Map'),'map')
  span(plan.head,'XY / m','caption')
  const canvas = element(plan.section,'canvas')
  canvas.setAttribute('aria-label',t('Click or drag to set a goal'))
  const metrics = box(pages.sim,'metrics')
  const values = ['X','Y',t('Yaw'),t('Time')].map(label=>{
    const group = box(metrics)
    span(group,label)
    return element(group,'strong',null,'—')
  })
  metrics.append(engine)
  const target = box(pages.sim,'row goal')
  const goal = span(target,t('No goal'),'grow')
  span(target,t('Click or drag on the map'),'caption')
  const expand=button(plan.head,t('Expand'),()=>{expand.lastChild.textContent=views.classList.toggle('big')?t('Shrink'):t('Expand')})
  const toolsRow=box(pages.sim,'row drive')
  const mode=element(toolsRow,'select')
  mode.setAttribute('aria-label',t('Interaction mode'))
  for(const [key,title] of [['nav',t('Navigate')],['fly',t('Fly camera')],['place',t('Place robot')]])
    element(mode,'option',null,title).value=key
  const help=span(toolsRow,'','caption grow')
  const heading=element(toolsRow,'input')
  heading.type='number';heading.value='0';heading.title=t('Heading in degrees')
  heading.setAttribute('aria-label',heading.title)
  const keys=new Set()
  let fly, pointer, braking=false, previous=0
  screen.tabIndex=0
  screen.setAttribute('aria-label',t('Simulation viewport'))
  img.draggable=false
  function release(){
    if(keys.size&&mode.value==='nav')braking=true
    keys.clear();pointer=null
  }
  screen.onblur=release
  window.addEventListener('blur',release)
  document.addEventListener('visibilitychange',release)
  mode.onchange=()=>{
    release()
    heading.hidden=mode.value!=='place'
    help.textContent=mode.value==='fly'?t('Drag to look · WASD move · Q/E down/up'):mode.value==='place'?t('Click map to place · Heading °'):t('Map goal · Click view for WASD · Space brakes')
    camera.disabled=mode.value==='fly'
    if(mode.value==='fly')fly=[state.x-2.5,state.y,1.6+(state.z||0),0,-.32]
  }
  mode.onchange()
  screen.onpointerdown=e=>{
    screen.focus({preventScroll:true})
    if(mode.value==='fly'){
      screen.setPointerCapture(e.pointerId)
      pointer=[e.clientX,e.clientY]
    }
  }
  screen.onpointermove=e=>{
    if(!pointer)return
    fly[3]-=(e.clientX-pointer[0])*.006
    fly[4]=Math.max(-1.53,Math.min(1.53,fly[4]-(e.clientY-pointer[1])*.006))
    pointer=[e.clientX,e.clientY]
  }
  screen.onpointerup=screen.onpointercancel=()=>{pointer=null}
  screen.onkeydown=e=>{
    if(e.ctrlKey||e.metaKey||e.altKey||!['KeyW','KeyS','KeyA','KeyD','KeyQ','KeyE','Space'].includes(e.code))return
    e.preventDefault();e.stopPropagation()
    if(e.code==='Space'){release();braking=true;return}
    if(mode.value!=='place'&&(!state.paused||mode.value==='fly'))keys.add(e.code)
  }
  screen.onkeyup=e=>{
    if(keys.delete(e.code)&&mode.value==='nav'&&!keys.size)braking=true
  }
  function frameArgs(){
    const now=performance.now(),dt=Math.min(.12,(now-previous)/1000)
    previous=now
    const args={camera:camera.value}
    const axis=(a,b)=>Number(keys.has('Key'+a))-Number(keys.has('Key'+b))
    const forward=axis('W','S'),left=axis('A','D')
    if(braking){args.drive=[0,0];braking=false}
    if(mode.value==='fly'){
      const c=Math.cos(fly[3]),s=Math.sin(fly[3]),v=2*dt
      fly[0]+=v*(forward*c-left*s);fly[1]+=v*(forward*s+left*c)
      fly[2]+=v*axis('E','Q')
      args.fly=fly.slice()
      args.camera='head_camera'
    }else if(mode.value==='nav'&&!state.paused&&(forward||left))args.drive=[forward*.36,left*.9]
    return args
  }
  const library=element(pages.sim,'details','library')
  element(library,'summary',null,t('Scene library'))
  const catalog=box(library,'row')
  const savedScenes=element(catalog,'select','grow')
  savedScenes.setAttribute('aria-label',t('Saved scenes'))
  const model=element(catalog,'select')
  model.setAttribute('aria-label',t('Robot'))
  for(const name of ['TIAGo','Go2'])element(model,'option',null,name).value=name.toLowerCase()
  const title=element(library,'input')
  title.placeholder=t('New scene name')
  const spec=element(library,'textarea')
  spec.setAttribute('aria-label',t('Scene JSON'))
  spec.value=JSON.stringify({schema:'scene.v1',ground:'paving',light:{time:'17:45',lamps:true},blocks:[{block:'plant',name:'fern',at:[3,1.5]}]},null,2)
  const actions=box(library,'row')
  const feedback=span(library,'','caption')
  async function local(action,args={}){
    const r=await request('scene.'+action,args)
    feedback.textContent=r.ok?'':r.error
    return r
  }
  async function refreshScenes(preferred=savedScenes.value){
    const r=await local('list')
    if(!r.ok)return
    savedScenes.replaceChildren()
    element(savedScenes,'option',null,t('Select a scene')).value=''
    for(const name of r.names)element(savedScenes,'option',null,name).value=name
    if(r.names.includes(preferred))savedScenes.value=preferred
  }
  library.ontoggle=()=>{if(library.open)refreshScenes()}
  savedScenes.onchange=async()=>{
    const name=savedScenes.value
    if(!name)return
    const r=await local('read',{name})
    if(r.ok){title.value=name;spec.value=JSON.stringify(JSON.parse(r.sceneJSON),null,2)}
  }
  button(actions,t('Save as'),async()=>{
    const name=title.value.trim()
    if((await local('save',{name,sceneJSON:spec.value})).ok){await refreshScenes(name);feedback.textContent=t('Saved ')+name}
  })
  button(actions,t('Run scene'),()=>command('sim.start',{scene:'custom',sceneJSON:spec.value,robot:model.value}),'play','primary')
  button(actions,t('Refresh'),()=>refreshScenes())
  button(actions,t('Delete'),async()=>{
    const name=savedScenes.value
    if(name&&confirm(t('Delete saved scene “')+name+'”?')&&(await local('delete',{name})).ok)await refreshScenes()
  },null,'danger')
  const chat=box(pages.sim,'chat')
  const ch=box(chat,'row')
  element(ch,'strong','grow','Robonix Client')
  const dest=span(ch,'','caption')
  const link=button(ch,t('Connect'),()=>robot('status'))
  const transcript=element(chat,'div','events')
  const composer=box(chat,'row composer')
  const message=element(composer,'input','grow')
  message.placeholder=t('Send a task to the robot')
  const voice=button(composer,t('Voice'),()=>robot(capturing?'finish':'voice'))
  const send=button(composer,t('Send'),()=>robot('task'),null,'primary')
  const abort=button(composer,t('Cancel'),()=>robot(capturing?'stop':'abort'),null,'danger')
  message.onkeydown=e=>{if(!e.isComposing&&e.key==='Enter')send.click()}
  let captureTimer,capturing=false,online=false,live=false
  function clientState(){
    composer.hidden=!online
    abort.hidden=!live
    send.hidden=live
    message.disabled=live
    voice.hidden=live&&!capturing
    voice.lastChild.textContent=capturing?t('Stop recording'):t('Voice')
    link.lastChild.textContent=online?t('Refresh'):t('Connect')
  }
  async function robot(op){
    if(op==='task'&&!message.value.trim())return
    clearTimeout(captureTimer)
    const res=await request('client.'+op,{text:op==='task'?message.value.trim():''})
    if(!alive)return
    if(op==='status')online=res.ok
    if(op==='task'&&res.ok)message.value=''
    dest.textContent=res.target||t('Local · 7860')
    transcript.textContent=res.error||res.output||''
    transcript.scrollTop=transcript.scrollHeight
    live=!!res.active;capturing=!!res.voice
    clientState()
    if(live)captureTimer=setTimeout(()=>robot('events'),550)
  }
  dest.textContent=t('Local · 7860')
  clientState()
  const source=card(pages.run,t('Source'),'code')
  button(source.head,t('Refresh'),inventory)
  const rev=element(source.section,'div','path')
  const history=box(pages.sim,'history')
  element(history,'strong',null,t('Recent activity'))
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
      if(library.open&&items.some(e=>e.action==='scene.save'))refreshScenes()
      for(const e of items){
        const row=box(feed,'entry')
        element(row,'time',null,new Date(e.time).toTimeString().slice(0,8))
        span(row,e.agent?'DSH':t('Manual'))
        const label={'scene.save':t('Save scene'),'scene.read':t('Read scene'),'scene.list':t('List scenes'),'scene.delete':t('Delete scene'),'sim.place':t('Place robot'),'lesson.run':t('Run skill'),'lesson.create':t('Create skill'),'lesson.write':t('Write policy'),'project.test':t('Run tests'),'project.build':t('Build package'),'sim.start':t('Load scene'),'sim.status':t('Read simulation'),'project.list':t('Read project'),'sim.goal':t('Set goal'),'sim.reset':t('Reset scene'),'sim.pause':t('Pause simulation'),'sim.stop':t('Stop simulation'),'sim.resume':t('Resume simulation'),'runtime.status':t('Read deployment')}[e.action]||e.action
        element(row,'span',null,label).title=e.action
        span(row,t(e.state))
      }
      if(!busy&&active==='sim'&&items.some(e=>e.agent&&e.action.startsWith('sim.')&&e.state==='Done')){
        const s=await request('sim.status',{})
        if(alive&&s.ok&&!busy){render(s);schedule(0)}
      }
    }finally{pendingFeed=false}
  }
  const feedTimer=setInterval(sync,1250)
  history.hidden=true
  const runtime = card(pages.run,t('Deployment'),'run')
  const runtimeBadge = span(runtime.head,t('Unknown'),'badge')
  const manifests=element(runtime.section,'select','pick')
  manifests.setAttribute('aria-label',t('Manifest'))
  const runtimeControls = box(runtime.section,'row actions')
  for (const [id,label,symbol,cls] of [['build',t('Build'),'sim'],['start',t('Start'),'play','primary'],['stop',t('Stop'),'stop','danger'],['status',t('Status'),'run'],['logs',t('Logs'),'log']])
    button(runtimeControls,label,()=>command('runtime.'+id),symbol,cls)
  const project = card(pages.run,t('Package'),'code')
  const packages=element(project.section,'select','pick')
  packages.setAttribute('aria-label',t('Package'))
  async function inventory(){
    const r=await command('project.list')
    if(!r?.ok)return
    terminal.section.hidden=true
    rev.textContent=[saved.project,r.branch,r.revision,r.dirty?t('Uncommitted changes'):''].filter(Boolean).join('  ·  ')
    for(const [el,k,list] of [[packages,'package',r.packages],[manifests,'manifest',r.manifests]]){
      el.replaceChildren()
      for(const val of new Set([saved[k]||'',...list])) element(el,'option',null,val||t('Select')).value=val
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
  element(more,'summary',null,t('Interfaces and tests'))
  const advanced=box(more,'row actions')
  for (const [id,label,symbol] of [['validate',t('Validate'),'check'],['codegen',t('Generate'),'code'],['build',t('Build'),'sim'],['test',t('Test'),'check'],['start',t('Start'),'play'],['stop',t('Stop'),'stop'],['status',t('Status'),'run'],['logs',t('Logs'),'log']])
    button(['validate','codegen','test'].includes(id)?advanced:tools,label,()=>command('project.'+id),symbol,id==='start'?'primary':id==='stop'?'danger':'')
  const create = {section:element(pages.run,'details','create')}
  element(create.section,'summary',null,t('New primitive, service or skill'))
  const form = box(create.section,'row actions')
  const kind = element(form,'select')
  kind.setAttribute('aria-label',t('Component type'))
  for (const type of ['primitive','service','skill']) element(kind,'option',null,type)
  const name = element(form,'input','grow')
  name.placeholder = t('Component name')
  name.setAttribute('aria-label',t('Component name'))
  button(form,t('Create'),()=>{
    if (!name.value.trim()) { name.focus(); return }
    command('project.new',{name:name.value.trim(),kind:kind.value})
  },'plus','primary')
  const terminal = card(main,t('Output'),'log')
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
      ctx.fillText(t('Waiting for map'),w/2,h/2)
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
    if(mode.value==='place')command('sim.place',{x,y,yaw:Number(heading.value)*Math.PI/180})
    else command('sim.goal',{x,y})
  }
  const resize = new ResizeObserver(draw)
  resize.observe(canvas)
  function render(s) {
    state = s
    const running = !!s.running; engine.textContent=s.renderer==='filament'?'Filament · '+s.device.replace('NVIDIA GeForce ',''):''; views.hidden=metrics.hidden=target.hidden=!running
    toolsRow.hidden=!running
    camera.hidden=!running||!s.preset||mode.value==='fly'
    if(!running||s.paused&&mode.value==='nav')release()
    poster.hidden=running
    start.hidden = picker.hidden = running
    pause.hidden = !running || !!s.paused
    resume.hidden = !running || !s.paused
    reset.hidden = stop.hidden = !running
    simBadge.textContent = running ? (s.paused?t('Paused'):t('Running')) : s.running === false?t('Stopped'):t('Unknown')
    simBadge.classList.toggle('live',running && !s.paused)
    scene.textContent = running ? (s.scene==='library'?t('Library'):s.scene==='custom'?(s.robot==='go2'?'Go2':'TIAGo'):t('Indoor')) : ''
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
    hint.textContent = running ? t('Loading frame…') : t('Start a scene to view the camera')
    const fmt = (n,unit,d=2)=>Number.isFinite(n)?(Math.abs(n)<0.5*10**-d ? 0 : n).toFixed(d)+unit:'—'
    const data = [fmt(s.x,' m'),fmt(s.y,' m'),fmt(s.yaw*180/Math.PI,'°',1),fmt(s.time,' s',1)]
    values.forEach((el,i)=>el.textContent = running ? data[i] : '—')
    goal.textContent = running && s.goal ? t('Goal  ')+s.goal.map(n=>fmt(n,' m')).join('  /  ') : t('No goal')
    draw()
  }
  async function request(id,args) {
    try {
      const res = await call(id,args)
      return res || {ok:false,error:t('Empty response')}
    } catch (err) { return {ok:false,error:String(err)} }
  }
  function schedule(delay) {
    clearTimeout(timer)
    if (!alive || active !== 'sim' || !state.running || busy) return
    timer = setTimeout(async ()=>{
      if (polling || document.hidden) return schedule(400)
      polling = true
      const current = generation
      const res = await request('sim.frame',frameArgs())
      polling = false
      if (!alive || current !== generation) return
      if (res.ok) {
        frameNotice.textContent = res.warning || ''
        render(res)
      } else {
        frameNotice.textContent = res.error || t('Frame request failed')
        placeholder.hidden = false
        img.hidden = true
        hint.textContent = t('Stream interrupted')
      }
      schedule(res.ok ? (state.paused?700:0) : 2500)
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
    if(['sim.reset','sim.stop','sim.start'].includes(id)){release();mode.value='nav';mode.onchange()}
    if(id==='sim.start')simBadge.textContent=t('Loading…')
    actionLabel.textContent = id
    output.textContent = t('Running…')
    const res = await request(id,args)
    if (!alive) return
    if (!res.ok) alert.textContent = res.error || t('Failed')
    output.textContent = res.output || res.error || (res.ok?t('Done'):t('Failed'))
    if ((id === 'config.save' && res.ok) || id === 'connect') {
      connected = id === 'connect' && res.ok
      host.lastChild.textContent = connected ? 'SSH' : t('Offline')
      host.classList.toggle('live',connected)
      render({})
      runtimeBadge.textContent = t('Unknown')
      runtimeBadge.classList.remove('live')
    }
    if (res.ok && id.startsWith('runtime.') && typeof res.running === 'boolean') {
      runtimeBadge.textContent = res.running ? t('Running') : t('Stopped')
      runtimeBadge.classList.toggle('live',res.running)
    }
    if (id === 'connect' && connected) {
      const status = await request('sim.status',{})
      if (!alive) return
      if (status.ok) render(status)
      else alert.textContent = status.error || t('Status unavailable')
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
      alert.textContent = res.error || t('Cannot read configuration')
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
    window.removeEventListener('blur',release)
    document.removeEventListener('visibilitychange',release)
    alive = false
    clearTimeout(timer)
    clearInterval(feedTimer);clearTimeout(captureTimer);resize.disconnect()
    ui.remove()
  }
}
