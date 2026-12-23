export type MenuIcon = {
  key: string; token: string; zh: string; en: string; label: string; shortcut: string;
};

export function matchingIcons<T extends MenuIcon>(items: T[], query: string): T[] {
  const term = query.trim().toLowerCase().replace(/^\//, '');
  if (!term) return items;
  const exact = items.find(icon => icon.shortcut === term);
  if (exact) return [exact];
  return items.filter(icon => [icon.shortcut, icon.label, icon.key, icon.token, icon.zh, icon.en]
    .some(name => name.toLowerCase().includes(term)));
}

// Only start on a newly typed slash. Do not reopen a dismissed menu when editing paths or tags.
export function iconCommand(value: string, cursor: number, inserted: string | null, start?: number) {
  if (inserted === '/' && value[cursor - 1] === '/' && !/[<:/]/.test(value[cursor - 2] || '')) {
    return { start: cursor - 1, end: cursor, query: '' };
  }
  if (start == null || cursor <= start || value[start] !== '/') return null;
  const query = value.slice(start + 1, cursor);
  return /^[a-z]*$/i.test(query) ? { start, end: cursor, query } : null;
}

// A textarea has no caret DOM node. Mirror its wrap width to anchor the popup on the current line.
export function iconAnchor(field: HTMLTextAreaElement) {
  const mirror = document.createElement('div');
  const style = getComputedStyle(field);
  Object.assign(mirror.style, {
    position: 'fixed', visibility: 'hidden', top: '0', left: '0', boxSizing: 'border-box',
    width: field.clientWidth + 'px', font: style.font, lineHeight: style.lineHeight,
    letterSpacing: style.letterSpacing, padding: style.padding, tabSize: style.tabSize,
    whiteSpace: 'pre-wrap', overflowWrap: 'break-word', wordBreak: style.wordBreak,
  });
  mirror.textContent = field.value.slice(0, field.selectionStart);
  const marker = document.createElement('span');
  marker.textContent = '\u200b';
  mirror.append(marker);
  document.body.append(mirror);
  const box = field.getBoundingClientRect();
  const x = box.left + marker.offsetLeft - field.scrollLeft;
  const top = box.top + marker.offsetTop - field.scrollTop;
  const bottom = top + parseFloat(style.lineHeight);
  mirror.remove();
  const viewport = window.visualViewport;
  const upper = top - (viewport?.offsetTop ?? 0);
  const lower = (viewport?.height ?? window.innerHeight) + (viewport?.offsetTop ?? 0) - bottom;
  const above = upper > lower;
  return { x, y: above ? top : bottom, placement: above ? 'top-start' : 'bottom-start',
    available: Math.max(76, Math.max(upper, lower) - 72) } as const;
}

export function iconMenuBounds(x: number, count: number, viewport: number) {
  const width = Math.min(viewport - 16, Math.max(226, Math.min(5, count) * 80 + 22));
  return { width, left: Math.max(8, Math.min(x, viewport - width - 8)) };
}
