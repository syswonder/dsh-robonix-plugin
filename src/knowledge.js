import { readFileSync } from 'node:fs'

const { revision, topics } = JSON.parse(readFileSync(new URL('../knowledge/index.json', import.meta.url), 'utf8'))
const base = 'https://github.com/syswonder/robonix/blob/' + revision + '/'

export function lookup(query = '') {
  const input = String(query).toLowerCase()
  const words = new Set(input.match(/[a-z0-9_.-]+/g))
  const ranked = topics.map(topic => {
    let score = input.includes(topic.title.toLowerCase()) ? 4 : 0
    for (const key of topic.keywords.split(' ')) {
      if (words.has(key) || (/\p{Script=Han}/u.test(key) && input.includes(key))) score++
    }
    return { topic, score }
  }).filter(item => item.score).sort((a, b) => b.score - a.score)

  const header = 'Robonix dev @ ' + revision + '（离线文档，实际部署请现场核对）'
  if (!ranked.length && !/^\s*(robonix)?\s*$/i.test(input)) {
    return header + '\n未匹配到条目。可查询 ' + topics.map(t => t.title).join('、')
  }
  const results = ranked.length ? ranked.slice(0, 3).map(item => item.topic) : [topics[0]]
  return [header, ...results.map(t => [t.title, t.text, ...t.sources.map(path => base + path)].join('\n'))].join('\n\n')
}
