import { createI18n } from 'vue-i18n'
import zh from './zh'
import en from './en'
import traditional from './zh-CHT.json'
import ja from './ja.json'
import ru from './ru.json'
import pl from './pl.json'

// UI preferences never change the language or internal values of a .card file.
export const interfaceLanguages = [
  { key: 'zh', label: '简体中文', lang: 'zh-Hans' },
  { key: 'zh-CHT', label: '繁體中文', lang: 'zh-Hant' },
  { key: 'en', label: 'English', lang: 'en' },
  { key: 'ja', label: '日本語', lang: 'ja' },
  { key: 'ru', label: 'Русский', lang: 'ru' },
  { key: 'pl', label: 'Polski', lang: 'pl' },
]

const messages = {
  zh, en, 'zh-CHT': traditional.messages, ja: ja.messages, ru: ru.messages, pl: pl.messages,
}
const inline: Record<string, Record<string, string>> = {
  'zh-CHT': traditional.inline, ja: ja.inline, ru: ru.inline, pl: pl.inline,
}

const i18n = createI18n({
  legacy: false,
  locale: 'zh',
  fallbackLocale: 'en',
  messages,
  globalInjection: true,
})

export default i18n

export function setLanguage(code: string) {
  const option = interfaceLanguages.find(item => item.key === code) ?? interfaceLanguages[0]
  i18n.global.locale.value = option.key as keyof typeof messages
  document.documentElement.lang = option.lang
  document.title = i18n.global.t('home.title') + ' by.小小银同学'
}

export const getCurrentLanguage = () => i18n.global.locale.value

// Legacy bilingual labels and field definitions use their Chinese string as a
// stable lookup key. These strings can contain literal card tags and braces.
export function uiText(zh: string, en: string) {
  const locale = getCurrentLanguage()
  return inline[locale]?.[zh] ?? (locale.startsWith('zh') ? zh : en)
}
