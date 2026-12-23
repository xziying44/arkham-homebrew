import { readFile } from 'node:fs/promises'
import assert from 'node:assert/strict'
import { createServer } from 'vite'

const vite = await createServer({
  configFile: false,
  server: { middlewareMode: true, ws: false, hmr: false, watch: null },
  optimizeDeps: { noDiscovery: true },
})
const flatten = (obj, prefix = '') => Object.entries(obj).flatMap(([key, value]) =>
  typeof value === 'string' ? [[prefix + key, value]] : flatten(value, prefix + key + '.')
)
const placeholders = value => (value.match(/\{\w+\}/g) ?? []).sort()
try {
  const { default: i18n, interfaceLanguages } = await vite.ssrLoadModule('/src/locales/index.ts')
  const entries = code => Object.fromEntries(flatten(i18n.global.getLocaleMessage(code)))
  const source = entries('zh')
  let inlineKeys
  for (const { key } of interfaceLanguages) {
    const messages = entries(key)
    assert.deepEqual(Object.keys(messages).sort(), Object.keys(source).sort(), key + ' message keys')
    for (const [name, value] of Object.entries(messages)) {
      assert(value.trim(), key + ': empty ' + name)
      assert.deepEqual(placeholders(value), placeholders(source[name]), key + ': ' + name)
    }
    if (key !== 'zh' && key !== 'en') {
      const { inline } = JSON.parse(await readFile(new URL('../src/locales/' + key + '.json', import.meta.url), 'utf8'))
      inlineKeys ??= Object.keys(inline).sort()
      assert.deepEqual(Object.keys(inline).sort(), inlineKeys, key + ' inline keys')
      for (const [name, value] of Object.entries(inline)) {
        assert(value.trim(), key + ': empty ' + name)
      }
    }
    console.log(key, Object.keys(messages).length, 'messages')
  }
  console.log(inlineKeys.length, 'additional UI labels per translated locale')
} finally {
  await vite.close()
}
