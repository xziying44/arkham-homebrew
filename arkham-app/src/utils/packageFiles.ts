import type { TreeOption } from '../api/types';

// The package creator always writes to the workspace root. A nested workspace can
// have a ContentPackage folder of its own and must not shadow that directory.
export function packageFiles(root: TreeOption) {
  const folder = root.children?.find(child =>
    child.type === 'directory' && child.label === 'ContentPackage');
  return (folder?.children ?? []).filter((file): file is TreeOption & { path: string } =>
    file.type !== 'directory' && !!file.path && file.label.endsWith('.pack'));
}

export type CardSelection = { path: string; type: 'directory' | 'card' };

export function selectedCardPaths(items: CardSelection[], root?: TreeOption) {
  const folders = new Map<string, TreeOption>();
  function index(node: TreeOption) {
    if (node.path) folders.set(node.path, node);
    for (const child of node.children ?? []) {
      if (child.type === 'directory') index(child);
    }
  }
  if (root) index(root);

  const paths = new Set<string>();
  function collect(node: TreeOption) {
    for (const child of node.children ?? []) {
      if (child.type === 'directory') collect(child);
      else if (child.path && (child.type === 'card' || /\.card$/i.test(child.label))) paths.add(child.path);
    }
  }
  for (const item of items) {
    if (item.type === 'card') paths.add(item.path);
    else {
      const folder = folders.get(item.path);
      if (!folder) throw new Error('Missing folder: ' + item.path);
      collect(folder);
    }
  }
  return [...paths];
}
