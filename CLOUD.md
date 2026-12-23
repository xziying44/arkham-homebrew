# 云端开发

仓库已包含构建好的前端。使用 Linux 和 Python，在仓库根目录启动服务。

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-docker.txt
mkdir -p workspace data/config
export ARKHAM_WORKSPACE="$PWD/workspace"
export ARKHAM_CONFIG_DIR="$PWD/data/config"
ARKHAM_HOST=127.0.0.1 ARKHAM_PORT=5000 ARKHAM_DEBUG=0 .venv/bin/python server.py
```

在云端开发环境私密转发 5000 端口。个人配置、卡牌工作区和模板数据保存在独立目录中，默认不提交到 Git。

修改前端时使用 Node.js 22 或更新版本，在另一个终端从仓库根目录执行以下命令。

```sh
cd arkham-app
npm ci
npm run dev
```

Vite 开发服务器将 API 代理到本机 5000 端口。更新服务使用的静态页面时，在 arkham-app 下运行 npm run build -- --outDir ../static。在仓库根目录运行 `.venv/bin/python -m compileall -q server.py bin localizer` 检查后端语法。
