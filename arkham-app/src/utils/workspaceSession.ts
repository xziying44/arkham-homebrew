// 每个浏览器标签只记一个项目的位置，不保存卡牌内容、密钥或弹窗状态。
const KEY = 'arkham-workspace-view-v1'
const sections = ['workspace', 'content-package', 'language-config', 'settings', 'about']
const packageTabs = ['info', 'cards', 'encounters', 'numbering', 'export-online', 'export-physical']

interface Position {
  path: string
  section?: string
  language?: string
  file?: string
  side?: 'front' | 'back'
  frontText?: string
  backText?: string
  front?: string
  back?: string
  translation?: string
  pack?: string
  packTab?: string
}

function normalize(position: Position): Position {
  const str = (v: unknown) => typeof v === 'string' ? v : ''
  const file = str(position.file)
  const pack = str(position.pack)
  return {
    path: str(position.path), language: str(position.language),
    section: sections.find(s => s === position.section) || 'workspace',
    file: file.endsWith('.card') || /\.(png|jpe?g|webp|gif|avif|svg)$/i.test(file) ? file : '',
    side: position.side === 'back' ? 'back' : 'front',
    frontText: str(position.frontText), backText: str(position.backText),
    front: str(position.front), back: str(position.back), translation: str(position.translation),
    pack: pack.endsWith('.pack') ? pack : '',
    packTab: packageTabs.find(s => s === position.packTab) || 'info',
  }
}

export function readPosition(): Position | null {
  try {
    const raw = JSON.parse(sessionStorage.getItem(KEY) || 'null')
    return typeof raw?.path === 'string' && raw.path ? normalize(raw) : null
  } catch { return null }
}

export function startSession(path: string) {
  try {
    if (path) sessionStorage.setItem(KEY, JSON.stringify(normalize({path})))
    else sessionStorage.removeItem(KEY)
  } catch { /* 浏览器禁止存储时仍允许正常工作 */ }
}

export function remember(patch: Partial<Omit<Position, 'path'>>) {
  const previous = readPosition()
  if (!previous) return
  const next = { ...previous, ...patch }
  if (previous.file !== next.file) Object.assign(next, {side: 'front', front: '', back: '', frontText: '', backText: '', translation: ''})
  if (previous.pack !== next.pack) next.packTab = 'info'
  try { sessionStorage.setItem(KEY, JSON.stringify(normalize(next))) } catch { /* 可选功能 */ }
}

// 恢复时只核对当前服务打开的目录，不能让另一窗口切换工作区。
export function matchesWorkspace(path: string, current: string | null) {
  const clean = (value: string) => value.replace(/\\/g, '/').replace(/\/+$/, '')
  return !!path && !!current && clean(path) === clean(current)
}
