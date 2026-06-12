# ==================== 构建阶段 ====================
FROM docker.m.daocloud.io/library/node:20-alpine AS builder

WORKDIR /app

# 安装依赖（利用缓存层，使用淘宝镜像源）
COPY package.json package-lock.json* ./
RUN npm config set registry https://registry.npmmirror.com \
    && npm ci --production=false

# 复制源码并构建
COPY . .
RUN npm run build

# ==================== 生产阶段 ====================
FROM nginx:alpine AS production

# 复制构建产物
COPY --from=builder /app/dist /usr/share/nginx/html

# 复制 nginx 配置（由 docker-compose 挂载，此处为默认值）
COPY nginx.conf /etc/nginx/conf.d/default.conf

# 非 root 用户（nginx:alpine 默认已配置）
EXPOSE 80

HEALTHCHECK --interval=30s --timeout=5s --start-period=5s --retries=3 \
    CMD wget -qO- http://localhost/health || exit 1

CMD ["nginx", "-g", "daemon off;"]
