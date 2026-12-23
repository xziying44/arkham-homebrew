#!/usr/bin/env bash
# 一键流程：更新代码 → 构建前端(static/) → 构建镜像 → 启动容器
#
# 用法：
#   bash bin/dev-docker.sh              # 全部执行
#   bash bin/dev-docker.sh --no-pull    # 跳过 git pull
#   bash bin/dev-docker.sh --skip-web   # 跳过前端构建（只重建镜像+启动）
#
# 说明：项目 Dockerfile 通过 `COPY . .` 携带已构建的 static/，
#       因此修改前端源码后必须先重新构建前端，再 docker compose build。
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

DO_PULL=1
DO_WEB=1
for arg in "$@"; do
  case "$arg" in
    --no-pull) DO_PULL=0 ;;
    --skip-web) DO_WEB=0 ;;
    -h|--help)
      sed -n '2,12p' "$0"
      exit 0
      ;;
    *) echo "未知参数: $arg" >&2; exit 1 ;;
  esac
done

if [[ $DO_PULL -eq 1 ]]; then
  echo "==> [1/4] 更新代码"
  git pull --ff-only || echo "⚠️  git pull 失败（可能有本地改动），继续"
else
  echo "==> [1/4] 跳过 git pull"
fi

if [[ $DO_WEB -eq 1 ]]; then
  echo "==> [2/4] 构建前端"
  if [[ -d arkham-app ]]; then
    if [[ -d arkham-app/node_modules ]]; then
      (cd arkham-app && npm run build)
    else
      (cd arkham-app && npm install && npm run build)
    fi
    rm -rf static/assets static/index.html
    cp -r arkham-app/dist/assets static/assets
    cp -r arkham-app/dist/official-icons static/
    cp arkham-app/dist/index.html static/index.html
    echo "    已部署到 static/"
  else
    echo "⚠️  未找到 arkham-app/，跳过前端构建"
  fi
else
  echo "==> [2/4] 跳过前端构建"
fi

echo "==> [3/4] 构建 Docker 镜像"
docker compose build

echo "==> [4/4] 启动容器"
docker compose up -d

echo
echo "==> 当前状态"
docker compose ps
echo
echo "Web: http://127.0.0.1:5000"
