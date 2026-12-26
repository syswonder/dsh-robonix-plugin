// Owner RPC only. One conversation per DSH process, no client autostart.
import { randomUUID } from 'node:crypto'

const defaultOrigin = 'http://127.0.0.1:7860'
const sessionId = 'dsh-' + randomUUID()
let current, aborting, pending = false, output = '', target = '', failure

function resolveOrigins(clientUrl) {
  let origin = defaultOrigin
  if (typeof clientUrl === 'string' && clientUrl.trim()) {
    const parsed = new URL(clientUrl.trim())
    if (['http:', 'https:'].includes(parsed.protocol) && !parsed.username && !parsed.password) {
      origin = parsed.origin
    }
  }
  const wsOrigin = origin.replace(/^http/, 'ws')
  return { httpOrigin: origin, wsOrigin, hostLabel: origin.replace(/^https?:\/\//, '') }
}

function log(line) {
  output = (output + String(line).replace(/[\x00-\x08\x0b-\x1f\x7f]/g, '') + '\n').slice(-12000)
}

function snapshot(error = failure) {
  return { ok: !error, error, output, active: !!(current || aborting || pending),
    voice: current?.kind === 'voice' && current.socket.readyState === 1, target }
}

async function defaults(httpOrigin, updateTarget = true) {
  const res = await fetch(httpOrigin + '/api/defaults',
    { redirect: 'error', signal: AbortSignal.timeout(3500) })
  if (!res.ok) throw Error('HTTP ' + res.status)
  const {robotHost, atlasPort, userId, recordSeconds, micNodeId, micDeviceId,
    speakerNodeId, speakerDeviceId, ttsNodeId, liaisonEndpoint} = await res.json()
  if (typeof robotHost !== 'string' || !robotHost.trim() ||
      !Number.isInteger(atlasPort) || atlasPort < 1 || atlasPort > 65535)
    throw Error('Set ROBONIX_ROBOT_HOST and ROBONIX_ATLAS_PORT in robonix-client')
  if (updateTarget) target = robotHost + ':' + atlasPort
  return {robotHost, atlasPort, sessionId, userId, recordSeconds, micNodeId,
    micDeviceId, speakerNodeId, speakerDeviceId, ttsNodeId, liaisonEndpoint}
}

function open(wsOrigin, kind, payload) {
  const socket = new WebSocket(wsOrigin + '/ws/' + kind)
  const stream = {kind, socket, settings: payload.settings, turn: '', wsOrigin}
  if (kind === 'abort') aborting = stream
  else current = stream
  const timer = setTimeout(() => end('Client handshake timeout'), 8000)
  let ended = false
  function end(error) {
    if (ended) return
    ended = true
    clearTimeout(timer)
    if (current === stream) current = undefined
    if (aborting === stream) aborting = undefined
    if (error) failure = error
    log(kind + ' · ' + (error || 'done'))
    socket.close()
  }
  socket.onopen = () => {
    if (ended) return
    clearTimeout(timer)
    socket.send(JSON.stringify(payload))
    log(kind + ' · sent')
  }
  socket.onerror = () => end('WebSocket error')
  socket.onclose = () => end('Disconnected before done')
  socket.onmessage = ({data}) => {
    if (ended) return
    try {
      const m = JSON.parse(data)
      if (m.type === 'done') return end()
      if (m.type === 'error') return end(String(m.error || 'Client error'))
      const e = m.event?.pilot || m.event || m
      const match = /^turn_id=(.+)$/.exec(e.status?.message)
      if (match) {
        stream.turn = match[1]
        stream.pilotSession = e.status.sessionId || e.sessionId
      }
      const detail = e.error || e.finalText || e.textChunk || e.text || e.status?.message ||
        e.statusMessage || e.taskState?.status || e.nodeState?.status || e.message || e.detail
      log([e.kind || m.type, detail || (m.ok === false ? 'failed' : '')].filter(Boolean).join(' · '))
    } catch { end('Malformed client event') }
  }
}

export async function clientCall(action, args = {}) {
  try {
    const { httpOrigin, wsOrigin, hostLabel } = resolveOrigins(args?.clientUrl)
    if (action === 'client.system') {
      const {robotHost, atlasPort} = await defaults(httpOrigin, false)
      const host = robotHost.includes(':') && !robotHost.startsWith('[') ? '[' + robotHost + ']' : robotHost
      const atlasParam = typeof args?.atlas === 'string' && args.atlas.trim()
        ? args.atlas.trim()
        : host + ':' + atlasPort
      const res = await fetch(httpOrigin + '/api/system?atlas=' + encodeURIComponent(atlasParam),
        {redirect: 'error', signal: AbortSignal.timeout(5000)})
      if (!res.ok) throw Error('HTTP ' + res.status)
      const {atlasEndpoint, summary, providers, error} = await res.json()
      if (!summary || !Array.isArray(providers)) throw Error('Invalid Client response')
      return {ok: !error, atlasEndpoint, summary, error,
        providers: providers.slice(0, 64).map(({id, state}) => ({id, state}))}
    }
    if (action === 'client.events') return snapshot()
    if (action === 'client.finish' || action === 'client.stop') {
      if (!snapshot().voice) throw Error('No open voice stream')
      current.socket.send(JSON.stringify({type: action.slice(7)}))
      return snapshot()
    }
    if (action === 'client.abort') {
      if (!current || current.socket.readyState !== 1 || aborting) throw Error('No abortable stream')
      const {settings, turn, pilotSession, kind, socket, wsOrigin: streamWs} = current
      if (kind === 'voice') socket.send(JSON.stringify({type: 'stop'}))
      open(streamWs || wsOrigin, 'abort', {settings: {...settings, sessionId: pilotSession || sessionId}, expectedTurnId: turn})
      return snapshot()
    }
    if (snapshot().active) {
      if (action === 'client.status') return snapshot()
      throw Error('Client busy')
    }
    if (!['client.task', 'client.voice', 'client.status'].includes(action)) throw Error('Unsupported client action')
    const text = typeof args?.text === 'string' ? args.text.trim() : ''
    if (action === 'client.task' && (!text || text.length > 8192)) throw Error('Expected 1–8192 characters')
    pending = true
    failure = undefined
    target = ''
    try {
      const settings = await defaults(httpOrigin)
      if (action === 'client.status') log('robonix-client · ' + target)
      else open(wsOrigin, action.slice(7), action === 'client.task' ? {settings, text} : {settings})
    } catch (err) {
      failure = 'robonix-client ' + hostLabel + ' · ' + err.message
      log(failure)
    } finally { pending = false }
    return snapshot()
  } catch (err) { return action === 'client.system' ? {ok: false, error: err.message} : snapshot(err.message) }
}
