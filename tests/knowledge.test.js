import test from 'node:test'
import assert from 'node:assert/strict'
import { lookup } from '../src/knowledge.js'

test('offline knowledge includes pinned upstream citations', () => {
  for (const [query, expected] of [
    ['', 'RTDL'], ['怎么编写技能', 'template-rbnx'], ['Python SKILL', 'on_activate'],
    ['开发规范', 'make check'], ['运行时', 'deployment.lock'],
    ['Client 连接', '7870'], ['排查日志', 'rbnx logs'], ['契约', 'capabilities/lib/'],
  ]) {
    const answer = lookup(query)
    assert.ok(answer.includes(expected), query)
    assert.match(answer, /https:\/\/github\.com\/syswonder\/robonix\/blob\/[a-f0-9]{40}\//)
  }
})

test('unknown requests return topic suggestions', () => {
  assert.match(lookup('unrelated'), /未匹配到条目/)
})
