#!/usr/bin/env node
// Standard stdio MCP (Model Context Protocol) server for Robonix 1.2 development.
// Works natively with Codex, Claude Code, Antigravity, Qoder, Trae, Cursor, and any MCP host.
import { readFileSync } from 'node:fs'
import { createInterface } from 'node:readline'
import { call, loadConfig, normalize } from '../src/transport.js'
import { clientCall } from '../src/client-link.js'
import { toolDefinitions } from '../src/index.js'

const pkg = JSON.parse(readFileSync(new URL('../package.json', import.meta.url), 'utf8'))

export function resolveMcpConfig(env = process.env) {
  const base = loadConfig()
  const hasOverride = [
    'ROBONIX_MODE', 'ROBONIX_HOST', 'ROBONIX_USER', 'ROBONIX_PORT', 'ROBONIX_DISTRO',
    'ROBONIX_PROJECT', 'ROBONIX_ATLAS', 'ROBONIX_RBNX', 'ROBONIX_HOME',
    'ROBONIX_CLIENT_URL', 'ROBONIX_SIM_PYTHON', 'ROBONIX_AGENT_WRITE'
  ].some(k => env[k] !== undefined && env[k] !== '')
  if (!hasOverride) return base
  const freshTarget = Boolean(env.ROBONIX_MODE || env.ROBONIX_HOST || env.ROBONIX_PROJECT)
  const merged = freshTarget ? { mode: env.ROBONIX_MODE || (env.ROBONIX_HOST ? 'ssh' : (process.platform === 'win32' ? 'wsl' : 'local')) } : { ...base }
  if (env.ROBONIX_HOST) merged.host = env.ROBONIX_HOST
  if (env.ROBONIX_USER) merged.user = env.ROBONIX_USER
  if (env.ROBONIX_PORT) merged.port = env.ROBONIX_PORT
  if (env.ROBONIX_DISTRO) merged.distro = env.ROBONIX_DISTRO
  if (env.ROBONIX_PROJECT) merged.project = env.ROBONIX_PROJECT
  if (env.ROBONIX_ATLAS) merged.atlas = env.ROBONIX_ATLAS
  if (env.ROBONIX_RBNX) merged.rbnx = env.ROBONIX_RBNX
  if (env.ROBONIX_HOME) merged.robonix_home = env.ROBONIX_HOME
  if (env.ROBONIX_CLIENT_URL) merged.clientUrl = env.ROBONIX_CLIENT_URL
  if (env.ROBONIX_SIM_PYTHON) merged.simPython = env.ROBONIX_SIM_PYTHON
  if (env.ROBONIX_AGENT_WRITE !== undefined && env.ROBONIX_AGENT_WRITE !== '') {
    merged.agentWrite = /^(1|true|yes|on)$/i.test(env.ROBONIX_AGENT_WRITE)
  }
  return normalize(merged)
}

export function createMcpServer(env = process.env) {
  async function dispatch(action, args = {}, agent = true, signal) {
    const cfg = resolveMcpConfig(env)
    if (action.startsWith('client.')) {
      return clientCall(action, { ...args, clientUrl: args?.clientUrl || cfg.clientUrl })
    }
    return call(action, args, agent, signal, cfg)
  }

  const tools = toolDefinitions(dispatch)
  const toolMap = new Map(tools.map(t => [t.name, t]))

  const resources = [
    {
      uri: 'robonix://guide/developer',
      name: 'Robonix 1.2 Developer Guide',
      mimeType: 'text/markdown',
      path: new URL('../knowledge/developer.md', import.meta.url)
    },
    {
      uri: 'robonix://guide/contributing',
      name: 'Robonix Contributing Guide',
      mimeType: 'text/markdown',
      path: new URL('../knowledge/contributing.md', import.meta.url)
    },
    {
      uri: 'robonix://guide/simulation',
      name: 'Robonix Simulation Guide',
      mimeType: 'text/markdown',
      path: new URL('../knowledge/simulation.md', import.meta.url)
    }
  ]

  async function handleRequest(msg) {
    const { id, method, params = {} } = msg || {}
    if (!method || typeof method !== 'string') {
      return id !== undefined ? { jsonrpc: '2.0', id, error: { code: -32600, message: 'Invalid request' } } : null
    }
    if (method === 'notifications/initialized' || method === 'notifications/cancelled') {
      return null
    }
    try {
      if (method === 'initialize') {
        const protocolVersion = typeof params.protocolVersion === 'string' ? params.protocolVersion : '2024-11-05'
        return {
          jsonrpc: '2.0',
          id,
          result: {
            protocolVersion,
            capabilities: { tools: { listChanged: false }, resources: { listChanged: false } },
            serverInfo: { name: 'robonix-mcp', version: pkg.version },
            instructions: 'Robonix 1.2 developer & live-robot MCP server. Start with robonix_runtime (env.probe) or robonix_robot (robot.doctor / robot.inspect) to inspect the host and live Atlas.'
          }
        }
      }
      if (method === 'ping') {
        return { jsonrpc: '2.0', id, result: {} }
      }
      if (method === 'tools/list') {
        return {
          jsonrpc: '2.0',
          id,
          result: {
            tools: tools.map(t => ({
              name: t.name,
              description: t.description,
              inputSchema: t.parameters
            }))
          }
        }
      }
      if (method === 'tools/call') {
        const tool = toolMap.get(params.name)
        if (!tool) {
          return { jsonrpc: '2.0', id, error: { code: -32602, message: 'Unknown tool: ' + params.name } }
        }
        const text = await tool.execute(params.arguments || {}, {})
        return {
          jsonrpc: '2.0',
          id,
          result: { content: [{ type: 'text', text: String(text) }], isError: false }
        }
      }
      if (method === 'resources/list') {
        return {
          jsonrpc: '2.0',
          id,
          result: {
            resources: resources.map(({ uri, name, mimeType }) => ({ uri, name, mimeType }))
          }
        }
      }
      if (method === 'resources/read') {
        const entry = resources.find(r => r.uri === params.uri)
        if (!entry) {
          return { jsonrpc: '2.0', id, error: { code: -32602, message: 'Unknown resource: ' + params.uri } }
        }
        return {
          jsonrpc: '2.0',
          id,
          result: {
            contents: [{ uri: entry.uri, mimeType: entry.mimeType, text: readFileSync(entry.path, 'utf8') }]
          }
        }
      }
      return id !== undefined
        ? { jsonrpc: '2.0', id, error: { code: -32601, message: 'Method not found: ' + method } }
        : null
    } catch (err) {
      return id !== undefined
        ? {
            jsonrpc: '2.0',
            id,
            result: { content: [{ type: 'text', text: JSON.stringify({ ok: false, error: err.message }) }], isError: true }
          }
        : null
    }
  }

  return { handleRequest, tools }
}

if (import.meta.url === `file://${process.argv[1]}` || process.argv[1]?.endsWith('robonix-mcp.js') || process.argv[1]?.endsWith('robonix-mcp')) {
  process.stdout.on('error', err => { if (err.code === 'EPIPE') process.exit(0) })
  const server = createMcpServer(process.env)
  const rl = createInterface({ input: process.stdin, crlfDelay: Infinity })
  rl.on('line', async line => {
    const trimmed = line.trim()
    if (!trimmed) return
    let msg
    try {
      msg = JSON.parse(trimmed)
    } catch {
      process.stdout.write(JSON.stringify({ jsonrpc: '2.0', id: null, error: { code: -32700, message: 'Parse error' } }) + '\n')
      return
    }
    const response = await server.handleRequest(msg)
    if (response) process.stdout.write(JSON.stringify(response) + '\n')
  })
}
