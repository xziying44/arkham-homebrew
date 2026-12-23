export interface AISettings {
  workspace: string
  revision: string
  provider: 'off' | 'local' | 'cloud'
  baseUrl: string
  model: string
  hasKey: boolean
  instructions: string
  prompts: Record<string, string>
}

export interface TranslationInput {
  text: string
  role: 'title' | 'rules' | 'trait' | 'flavor'
  terms?: Record<string, string>
}

export interface TranslationResult {
  translations: string[]
  cached: number
  sent: number
  tokens: number | null
}

// Avoid logging request headers, credentials, or card text via HTTP debug interceptors.
async function request<T>(path: string, method = 'GET', data?: object): Promise<T> {
  const response = await fetch('/api/ai/' + path, {
    method, cache: 'no-store', signal: AbortSignal.timeout(path === 'settings' ? 15000 : 105000), headers: { 'Content-Type': 'application/json', 'X-Card-Editor': '1' },
    body: data ? JSON.stringify(data) : undefined,
  })
  const payload = await response.json()
  if (!response.ok || payload.code !== 0) throw new Error(payload.msg || 'AI 服务不可用')
  return payload.data as T
}
export function getAISettings() {
  return request<AISettings>('settings')
}
export function saveAISettings(settings: AISettings & { apiKey?: string; clearKey?: boolean }) {
  const { revision, provider, baseUrl, model, instructions, apiKey, clearKey } = settings
  return request<AISettings>('settings', 'PUT', { revision, provider, baseUrl, model, instructions, apiKey, clearKey })
}
export function testAISettings(revision: string) {
  return request<{ok: boolean}>('test', 'POST', { revision })
}
export function translateFields(settings: AISettings, source: string, target: string, fields: TranslationInput[]) {
  return request<TranslationResult>('translate', 'POST', { revision: settings.revision, source, target, fields })
}
