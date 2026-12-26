#!/usr/bin/env node
// Universal Robonix 1.2 AI coding agent setup CLI.
// Connects Robonix MCP + robonix-dev Skill to DSH, Codex, Claude Code, Antigravity, Qoder, Trae, and Cursor.
import { existsSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs'
import { spawnSync } from 'node:child_process'
import { homedir } from 'node:os'
import { dirname, join, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
import { call, loadConfig } from '../src/transport.js'

const pkgRoot = resolve(dirname(fileURLToPath(import.meta.url)), '..')
const mcpEntry = join(pkgRoot, 'bin', 'robonix-mcp.js')
const skillSrc = join(pkgRoot, 'skills', 'robonix-dev', 'SKILL.md')

const AGENTS = ['dsh', 'claude', 'codex', 'antigravity', 'qoder', 'trae', 'cursor']

function usage() {
  console.log(`robonix-agent — Connect Robonix 1.2 (real robot + sim) to your daily AI coding agent

Usage:
  robonix-agent setup <agent|all> [options]   Configure MCP server + robonix-dev Skill
  robonix-agent print <agent> [options]       Print copy-paste MCP config without writing files
  robonix-agent target [options]              Save default target (~/.config/robonix-dsh/connection.json)
  robonix-agent doctor                        Probe configured target and Atlas reachability

Supported agents:
  dsh          DeepSeek Harness Desktop / CLI (official IDE plugin)
  claude       Claude Code (.mcp.json + ~/.claude/skills/robonix-dev/SKILL.md)
  codex        OpenAI Codex (~/.codex/config.toml + ~/.agents/skills/robonix-dev/SKILL.md)
  antigravity  Google Antigravity (~/.gemini/antigravity/mcp_config.json + ~/.agents/skills/robonix-dev/SKILL.md)
  qoder        Qoder (.qoder/mcp.json + .qoder/rules/robonix.md + .agents/skills/robonix-dev/SKILL.md)
  trae         Trae (.trae/mcp.json + .trae/rules/robonix.md + .agents/skills/robonix-dev/SKILL.md)
  cursor       Cursor (.cursor/mcp.json + .cursor/rules/robonix.mdc)

Options:
  --mode <local|ssh|wsl>   Execution mode (default: local on Linux/macOS, ssh if --host set)
  --host <host>            SSH host / IP / alias (e.g. jetson-orin or work_pc)
  --user <user>            SSH username (optional)
  --port <port>            SSH port (optional)
  --project <dir>          Robonix repo or package directory on the target host
  --atlas <host:port>      Live Atlas endpoint (default: localhost:50051, or <robot-ip>:50051)
  --write                  Enable agent writes (build/start/test/ask) in MCP env
  --workspace <dir>        Project directory for workspace-scoped configs (.mcp.json/.qoder/.trae/.cursor)
  --dry-run                Show planned changes without writing files
`)
}

function parseArgs(argv) {
  const opts = { _: [] }
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i]
    if (a === '--dry-run' || a === '--write' || a === '-h' || a === '--help') {
      opts[a.replace(/^-+/, '')] = true
    } else if (a.startsWith('--') && i + 1 < argv.length) {
      opts[a.slice(2)] = argv[++i]
    } else {
      opts._.push(a)
    }
  }
  return opts
}

function mcpEnv(opts) {
  const env = {}
  if (opts.mode) env.ROBONIX_MODE = opts.mode
  if (opts.host) env.ROBONIX_HOST = opts.host
  if (opts.user) env.ROBONIX_USER = opts.user
  if (opts.port) env.ROBONIX_PORT = opts.port
  if (opts.project) env.ROBONIX_PROJECT = opts.project
  if (opts.atlas) env.ROBONIX_ATLAS = opts.atlas
  if (opts.write) env.ROBONIX_AGENT_WRITE = '1'
  return env
}

export function buildMcpEntry(opts = {}) {
  const env = mcpEnv(opts)
  const entry = { command: 'node', args: [mcpEntry] }
  if (Object.keys(env).length) entry.env = env
  return entry
}

export function buildCodexTomlBlock(opts = {}) {
  const env = mcpEnv(opts)
  const lines = [
    '# >>> robonix-mcp >>>',
    '[mcp_servers.robonix]',
    'command = "node"',
    `args = [${JSON.stringify(mcpEntry)}]`
  ]
  if (Object.keys(env).length) {
    lines.push('[mcp_servers.robonix.env]')
    for (const [k, v] of Object.entries(env)) lines.push(`${k} = ${JSON.stringify(v)}`)
  }
  lines.push('# <<< robonix-mcp <<<')
  return lines.join('\n')
}

function mergeJsonMcpFile(filePath, serverEntry, dryRun) {
  let doc = {}
  if (existsSync(filePath)) {
    try { doc = JSON.parse(readFileSync(filePath, 'utf8')) } catch { doc = {} }
  }
  doc.mcpServers = { ...(doc.mcpServers || {}), robonix: serverEntry }
  const out = JSON.stringify(doc, null, 2) + '\n'
  if (dryRun) {
    console.log(`[dry-run] write ${filePath}\n${out}`)
    return
  }
  mkdirSync(dirname(filePath), { recursive: true })
  writeFileSync(filePath, out, 'utf8')
  console.log(`Updated ${filePath}`)
}

function installSkill(destPath, dryRun) {
  const content = readFileSync(skillSrc, 'utf8')
  if (dryRun) {
    console.log(`[dry-run] install skill -> ${destPath}`)
    return
  }
  mkdirSync(dirname(destPath), { recursive: true })
  writeFileSync(destPath, content, 'utf8')
  console.log(`Installed skill -> ${destPath}`)
}

function installRule(destPath, frontmatter, dryRun) {
  const body = readFileSync(skillSrc, 'utf8').replace(/^---[\s\S]*?---\s*/, '')
  const text = (frontmatter ? frontmatter + '\n\n' : '') + body
  if (dryRun) {
    console.log(`[dry-run] write rule -> ${destPath}`)
    return
  }
  mkdirSync(dirname(destPath), { recursive: true })
  writeFileSync(destPath, text, 'utf8')
  console.log(`Installed rule -> ${destPath}`)
}

function setupDsh(opts) {
  const dshCandidates = [
    '/Applications/DeepSeek Harness.app/Contents/Resources/runtime/cli/bin/dsh',
    'dsh'
  ]
  const dshBin = dshCandidates.find(c => c === 'dsh' ? spawnSync('which', ['dsh']).status === 0 : existsSync(c))
  if (!dshBin) {
    console.log('DSH CLI not found. Install DeepSeek Harness Desktop first, then run:')
    console.log(`  dsh plugin --profile desktop add ${pkgRoot}`)
    return
  }
  if (opts['dry-run']) {
    console.log(`[dry-run] npm run build && npm pack && "${dshBin}" plugin --profile desktop add <tarball>`)
    return
  }
  const build = spawnSync('npm', ['run', 'build'], { cwd: pkgRoot, stdio: 'inherit' })
  if (build.status !== 0) process.exit(build.status || 1)
  const pack = spawnSync('npm', ['pack', '--silent'], { cwd: pkgRoot, encoding: 'utf8' })
  if (pack.status !== 0) { console.error(pack.stderr); process.exit(pack.status || 1) }
  const tarball = join(pkgRoot, pack.stdout.trim().split('\n').at(-1))
  const profile = dshBin.includes('DeepSeek Harness.app') ? ['--profile', 'desktop'] : []
  const res = spawnSync(dshBin, ['plugin', ...profile, 'add', tarball], { stdio: 'inherit' })
  if (res.status !== 0) process.exit(res.status || 1)
  console.log('Installed dsh-robonix-plugin into DeepSeek Harness. Restart DSH Desktop to load the updated panel.')
}

function setupAgent(agent, opts) {
  const home = homedir()
  const ws = resolve(opts.workspace || process.cwd())
  const entry = buildMcpEntry(opts)
  const dry = !!opts['dry-run']

  if (agent === 'dsh') return setupDsh(opts)
  if (agent === 'claude') {
    mergeJsonMcpFile(join(ws, '.mcp.json'), entry, dry)
    installSkill(join(home, '.claude', 'skills', 'robonix-dev', 'SKILL.md'), dry)
    installSkill(join(home, '.agents', 'skills', 'robonix-dev', 'SKILL.md'), dry)
    return
  }
  if (agent === 'codex') {
    const tomlPath = join(home, '.codex', 'config.toml')
    const block = buildCodexTomlBlock(opts)
    const existing = existsSync(tomlPath) ? readFileSync(tomlPath, 'utf8') : ''
    const cleaned = existing.replace(/# >>> robonix-mcp >>>[\s\S]*?# <<< robonix-mcp <<<\n?/g, '').trimEnd()
    const next = (cleaned ? cleaned + '\n\n' : '') + block + '\n'
    if (dry) console.log(`[dry-run] write ${tomlPath}\n${block}`)
    else {
      mkdirSync(dirname(tomlPath), { recursive: true })
      writeFileSync(tomlPath, next, 'utf8')
      console.log(`Updated ${tomlPath}`)
    }
    installSkill(join(home, '.agents', 'skills', 'robonix-dev', 'SKILL.md'), dry)
    return
  }
  if (agent === 'antigravity') {
    mergeJsonMcpFile(join(home, '.gemini', 'antigravity', 'mcp_config.json'), entry, dry)
    installSkill(join(home, '.agents', 'skills', 'robonix-dev', 'SKILL.md'), dry)
    return
  }
  if (agent === 'qoder') {
    mergeJsonMcpFile(join(ws, '.qoder', 'mcp.json'), entry, dry)
    installRule(join(ws, '.qoder', 'rules', 'robonix.md'), '', dry)
    installSkill(join(ws, '.agents', 'skills', 'robonix-dev', 'SKILL.md'), dry)
    return
  }
  if (agent === 'trae') {
    mergeJsonMcpFile(join(ws, '.trae', 'mcp.json'), entry, dry)
    installRule(join(ws, '.trae', 'rules', 'robonix.md'), '', dry)
    installSkill(join(ws, '.agents', 'skills', 'robonix-dev', 'SKILL.md'), dry)
    return
  }
  if (agent === 'cursor') {
    mergeJsonMcpFile(join(ws, '.cursor', 'mcp.json'), entry, dry)
    installRule(join(ws, '.cursor', 'rules', 'robonix.mdc'), '---\ndescription: Robonix 1.2 robot & skill development workflow\nalwaysApply: false\n---', dry)
    return
  }
  console.error(`Unknown agent: ${agent}. Expected one of: ${AGENTS.join(', ')}, all`)
  process.exit(1)
}

async function main() {
  const opts = parseArgs(process.argv.slice(2))
  const [cmd, target] = opts._
  if (!cmd || opts.h || opts.help) { usage(); return }

  if (cmd === 'print') {
    if (!target || !AGENTS.includes(target)) { console.error(`Choose one of: ${AGENTS.join(', ')}`); process.exit(1) }
    if (target === 'codex') console.log(buildCodexTomlBlock(opts))
    else if (target === 'dsh') console.log(`dsh plugin --profile desktop add ${pkgRoot}`)
    else console.log(JSON.stringify({ mcpServers: { robonix: buildMcpEntry(opts) } }, null, 2))
    return
  }

  if (cmd === 'target') {
    const cur = loadConfig()
    const next = {
      ...cur,
      mode: opts.mode || (opts.host ? 'ssh' : cur.mode || 'local'),
      host: opts.host ?? cur.host,
      user: opts.user ?? cur.user,
      port: opts.port ?? cur.port,
      project: opts.project ?? cur.project,
      atlas: opts.atlas ?? cur.atlas,
      agentWrite: opts.write ? true : cur.agentWrite
    }
    const res = await call('config.save', next, false)
    console.log(JSON.stringify(res, null, 2))
    if (!res.ok) process.exit(1)
    return
  }

  if (cmd === 'doctor') {
    const probe = await call('env.probe', {}, false)
    console.log(JSON.stringify(probe, null, 2))
    if (!probe.ok) process.exit(1)
    return
  }

  if (cmd === 'setup') {
    if (!target) { usage(); process.exit(1) }
    if (opts.host || opts.project || opts.atlas || opts.mode) {
      const cur = loadConfig()
      const next = {
        ...cur,
        mode: opts.mode || (opts.host ? 'ssh' : cur.mode || 'local'),
        host: opts.host ?? cur.host,
        user: opts.user ?? cur.user,
        port: opts.port ?? cur.port,
        project: opts.project ?? cur.project,
        atlas: opts.atlas ?? cur.atlas,
        agentWrite: opts.write ? true : cur.agentWrite
      }
      if (!opts['dry-run']) await call('config.save', next, false)
    }
    const list = target === 'all' ? AGENTS : [target]
    for (const a of list) setupAgent(a, opts)
    return
  }

  usage()
  process.exit(1)
}

if (import.meta.url === `file://${process.argv[1]}` || process.argv[1]?.endsWith('robonix-agent.js') || process.argv[1]?.endsWith('robonix-agent')) {
  main()
}
