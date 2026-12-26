import test from 'node:test'
import assert from 'node:assert/strict'
import { createMcpServer, resolveMcpConfig } from '../bin/robonix-mcp.js'
import { buildMcpEntry, buildCodexTomlBlock } from '../bin/robonix-agent.js'
import { normalize, request } from '../src/transport.js'

test('MCP server exposes all Robonix 1.2 tools and knowledge resources', async () => {
  const server = createMcpServer({
    ROBONIX_MODE: 'local',
    ROBONIX_PROJECT: process.cwd(),
    ROBONIX_ATLAS: '192.168.1.50:50051'
  })

  const init = await server.handleRequest({ jsonrpc: '2.0', id: 1, method: 'initialize', params: { protocolVersion: '2025-03-26' } })
  assert.equal(init.result.serverInfo.name, 'robonix-mcp')
  assert.equal(init.result.protocolVersion, '2025-03-26')

  const list = await server.handleRequest({ jsonrpc: '2.0', id: 2, method: 'tools/list' })
  const names = list.result.tools.map(t => t.name)
  for (const expected of ['robonix_robot', 'robonix_project', 'robonix_runtime', 'robonix_client', 'robonix_docs', 'robonix_contribute']) {
    assert.ok(names.includes(expected), 'missing tool ' + expected)
  }

  const docs = await server.handleRequest({
    jsonrpc: '2.0',
    id: 3,
    method: 'tools/call',
    params: { name: 'robonix_docs', arguments: { query: 'rbnx logs' } }
  })
  assert.equal(docs.result.isError, false)
  assert.match(docs.result.content[0].text, /rbnx logs/)

  const resList = await server.handleRequest({ jsonrpc: '2.0', id: 4, method: 'resources/list' })
  assert.equal(resList.result.resources.length, 3)

  const guide = await server.handleRequest({
    jsonrpc: '2.0',
    id: 5,
    method: 'resources/read',
    params: { uri: 'robonix://guide/developer' }
  })
  assert.match(guide.result.contents[0].text, /robonix_robot/)
})

test('MCP env overrides resolve cleanly and validate Atlas and Client URLs', () => {
  const cfg = resolveMcpConfig({
    ROBONIX_MODE: 'ssh',
    ROBONIX_HOST: 'jetson-orin',
    ROBONIX_PROJECT: '/home/robot/robonix',
    ROBONIX_ATLAS: '192.168.10.22:50051',
    ROBONIX_CLIENT_URL: 'http://127.0.0.1:7860',
    ROBONIX_AGENT_WRITE: 'false'
  })
  assert.equal(cfg.mode, 'ssh')
  assert.equal(cfg.host, 'jetson-orin')
  assert.equal(cfg.atlas, '192.168.10.22:50051')
  assert.equal(cfg.agentWrite, false)

  // Read-only robot inspection allowed without agentWrite; robot.ask blocked
  const inspectPayload = request(cfg, 'robot.inspect', { atlas: '10.0.0.5:50051' }, true)
  assert.equal(inspectPayload.atlas, '10.0.0.5:50051')
  assert.throws(() => request(cfg, 'robot.ask', { prompt: 'hello' }, true), /agent writes/)
  assert.throws(() => normalize({ host: 'lab', atlas: 'bad-no-port' }))
  assert.throws(() => normalize({ host: 'lab', clientUrl: 'ftp://evil' }))
})

test('robonix-agent builds valid MCP entries and Codex TOML config blocks', () => {
  const entry = buildMcpEntry({ mode: 'ssh', host: 'robot.local', project: '~/robonix', atlas: 'robot.local:50051' })
  assert.equal(entry.command, 'node')
  assert.match(entry.args[0], /bin\/robonix-mcp\.js$/)
  assert.equal(entry.env.ROBONIX_HOST, 'robot.local')
  assert.equal(entry.env.ROBONIX_ATLAS, 'robot.local:50051')

  const toml = buildCodexTomlBlock({ mode: 'local', project: '/work/robonix', write: true })
  assert.match(toml, /\[mcp_servers\.robonix\]/)
  assert.match(toml, /ROBONIX_AGENT_WRITE = "1"/)
})
