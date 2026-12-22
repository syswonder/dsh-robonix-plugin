import test from 'node:test'
import assert from 'node:assert/strict'
import { clientCall as call } from '../src/client-link.js'

test('owner client bridge uses fixed endpoints and isolated session', async t => {
  const sockets = []
  const config = {robotHost:'robot', atlasPort:50051, atlasEndpoint:'stale:1', sessionId:'browser'}
  const original = globalThis.WebSocket
  t.after(() => { globalThis.WebSocket = original })
  t.mock.method(globalThis, 'fetch', async (url, options) => {
    assert.equal(url, 'http://127.0.0.1:7860/api/defaults')
    assert.equal(options.redirect, 'error')
    return Response.json(config)
  })
  globalThis.WebSocket = class {
    sent = []
    constructor(url) {
      this.url = url
      sockets.push(this)
      queueMicrotask(() => { this.readyState = 1; this.onopen() })
    }
    send(data) { this.sent.push(JSON.parse(data)) }
    receive(m) { this.onmessage({data:JSON.stringify(m)}) }
    close() { this.onclose() }
  }
  assert.equal((await call('client.status')).target, 'robot:50051')
  assert.equal(sockets.length, 0)
  assert.equal((await call('client.task',{text:' '})).ok, false)
  const request = call('client.task',{text:' hello ',robotHost:'other'})
  assert.equal((await call('client.voice')).ok, false)
  assert.equal((await request).active, true)
  const [task] = sockets
  assert.equal(task.url, 'ws://127.0.0.1:7860/ws/task')
  const {settings,text} = task.sent[0]
  assert.equal(text, 'hello')
  assert.equal(settings.robotHost,'robot')
  assert.equal(settings.atlasEndpoint, undefined)
  assert.match(settings.sessionId,/^dsh-/)
  task.receive({type:'pilot_event',event:{status:{message:'turn_id=123',sessionId:'pilot'}}})
  task.receive({type:'pilot_event',event:{finalText:'hello back'}})
  assert.match((await call('client.events')).output,/hello back/)
  await call('client.abort')
  const abort = sockets[1]
  assert.equal(abort.url, 'ws://127.0.0.1:7860/ws/abort')
  assert.equal(abort.sent[0].expectedTurnId,'123')
  assert.equal(abort.sent[0].settings.sessionId,'pilot')
  abort.receive({type:'done'})
  task.receive({type:'done'})
  assert.equal((await call('client.events')).active,false)
  await call('client.voice')
  const voice = sockets[2]
  assert.equal(voice.url,'ws://127.0.0.1:7860/ws/voice')
  assert.deepEqual(voice.sent[0],{settings})
  voice.receive({type:'voice_event',event:{kind:'asr_final',text:'你好'}})
  assert.equal((await call('client.finish')).voice,true)
  assert.match((await call('client.stop')).output,/你好/)
  assert.deepEqual(voice.sent.slice(1),[{type:'finish'},{type:'stop'}])
  voice.receive({type:'error',error:'mic unavailable'})
  assert.equal((await call('client.events')).error,'mic unavailable')
  config.robotHost = ''
  assert.equal((await call('client.voice')).ok,false)
  assert.equal(sockets.length,3)
})
