// Work with the space left after navigation, including a resized or collapsed file tree.
export function previewLayout(width: number, height: number, preferRows: boolean,
                              columnFraction?: number, rowFraction?: number) {
  const canSplit = width >= 810
  const rows = !canSplit || preferRows
  const axis = rows ? height : width
  const min = rows ? Math.min(220, Math.floor(height * .4)) : 310
  // Keep the editor and its save bar usable at either end of the splitter.
  const max = Math.max(min, axis - (rows ? 300 : 490) - 6)
  const fraction = rows ? rowFraction : columnFraction
  const target = fraction && fraction > 0 && fraction < 1
    ? axis * fraction
    : rows ? height * .43 : Math.max(width * .46, width - 780)
  return { rows, canSplit, min, max, size: Math.max(min, Math.min(max, Math.round(target))) }
}
