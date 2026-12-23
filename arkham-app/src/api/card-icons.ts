import { httpClient } from './http-client'

export type IconKind = 'footer' | 'encounter'
export type IconOption = { label: string, value: string }
export type IconLayout = { scale: number, x: number, y: number }
export type IconSource = { value: string } | { filename: string, svg: string }
type IconResult = { value: string, filename: string, preview: string, layout: IconLayout }
const url = '/api/card-icons'

export async function listIcons(kind: IconKind) {
  const res = await httpClient.get<{ options: IconOption[] }>(url, { params: { kind } })
  return res.data.data!.options
}

export async function previewIcon(kind: IconKind, source: IconSource) {
  const res = await httpClient.post<IconResult>(url, { kind, ...source })
  return res.data.data!
}

export async function saveIcon(kind: IconKind, source: IconSource, layout: IconLayout) {
  const res = await httpClient.put<IconResult>(url, { kind, ...source, layout })
  return res.data.data!.value
}

export async function exportIcon(path: string) {
  if (!/\.svg$/i.test(path)) return path
  const res = await httpClient.post<{ path: string }>(url + '/export', { path })
  return res.data.data!.path
}
