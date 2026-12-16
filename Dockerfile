# syntax=docker/dockerfile:1

FROM python:3.12-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    TZ=Asia/Shanghai \
    ARKHAM_CONFIG_DIR=/data \
    ARKHAM_WORKSPACE=/workspace

# 时区数据（日志/时间格式化使用本地时间）
RUN apt-get update \
    && apt-get install -y --no-install-recommends tzdata \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# 先装依赖，利用 Docker layer 缓存
COPY requirements-docker.txt ./
RUN pip install --no-cache-dir -r requirements-docker.txt

# 非 root 运行；UID/GID 与宿主机用户保持一致，避免工作区文件权限问题
ARG APP_UID=1000
ARG APP_GID=1000
RUN groupadd -g "${APP_GID}" app \
    && useradd -u "${APP_UID}" -g "${APP_GID}" -M -d /app -s /usr/sbin/nologin app \
    && mkdir -p /data /workspace \
    && chown -R "${APP_UID}:${APP_GID}" /data /workspace

# 应用代码与资源（fonts/images/cardback/static 等）
COPY --chown=${APP_UID}:${APP_GID} . .

USER ${APP_UID}:${APP_GID}

EXPOSE 5000

HEALTHCHECK --interval=30s --timeout=5s --start-period=60s --retries=3 \
    CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:5000/api/status', timeout=3).read()"]

CMD ["python", "server.py"]
