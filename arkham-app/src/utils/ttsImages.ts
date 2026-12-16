// The editor serves these URLs only while the source workspace is open.
export function isStagedImage(value?: string) {
  return !!value && /^https?:\/\/[^/]+\/api\/image-host\/steam\//i.test(value)
}

export function isLocalImage(value?: string) {
  return isStagedImage(value) || !!value?.startsWith('file:///')
}

export function isRemoteImage(value?: string) {
  if (!value || isStagedImage(value)) return false
  try {
    const url = new URL(value)
    return ['http:', 'https:'].includes(url.protocol) && !['steamcommunity.com', 'www.steamcommunity.com'].includes(url.hostname)
  } catch {
    return false
  }
}
