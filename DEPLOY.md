# 抱怨诉求表达平台 - 生产环境部署指南

## 前置条件

- Docker 24+ 和 Docker Compose V2
- 域名（已解析到服务器 IP）
- 服务器开放 80 端口

## 目录结构

```
complaint-platform/
├── backend/             # FastAPI 后端
├── frontend/            # React 前端
├── nginx/               # Nginx 配置
├── docker-compose.yml   # 生产编排
├── .env                 # 环境变量（不提交 git）
└── .env.example         # 环境变量模板
```

---

## 首次部署

### 1. 克隆代码

```bash
git clone <your-repo-url> complaint-platform
cd complaint-platform
```

### 2. 配置环境变量

```bash
cp .env.example .env
```

编辑 `.env`，**必须修改**以下项：

| 变量 | 说明 |
|------|------|
| `POSTGRES_PASSWORD` | 数据库密码，强随机值 |
| `JWT_SECRET_KEY` | JWT 密钥，至少 32 位随机字符串 |
| `MINIO_ROOT_PASSWORD` | MinIO 密码 |
| `LLM_API_KEY` | AI 审核 API Key |
| `ALLOWED_ORIGINS` | 你的域名，如 `https://complaint.example.com` |

生成随机密码示例：

```bash
openssl rand -hex 32
```

### 3. 启动服务

```bash
docker compose up -d --build
```

首次启动会构建镜像，约 3-5 分钟。

### 4. 验证

```bash
# 检查所有容器状态
docker compose ps

# 检查健康状态
curl http://localhost/health

# 查看日志
docker compose logs -f
```

访问 `http://你的域名` 即可使用。

---

## 配置 HTTPS（推荐）

使用 Certbot + Let's Encrypt：

```bash
# 安装 certbot
apt install certbot

# 获取证书
certbot certonly --standalone -d your-domain.com

# 证书路径
# /etc/letsencrypt/live/your-domain.com/fullchain.pem
# /etc/letsencrypt/live/your-domain.com/privkey.pem
```

在 `nginx/conf.d/default.conf` 中添加 SSL：

```nginx
server {
    listen 443 ssl http2;
    server_name your-domain.com;

    ssl_certificate /etc/letsencrypt/live/your-domain.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/your-domain.com/privkey.pem;

    # ... 其余配置不变
}

server {
    listen 80;
    server_name your-domain.com;
    return 301 https://$host$request_uri;
}
```

在 `docker-compose.yml` 的 nginx volumes 中挂载证书：

```yaml
volumes:
  - /etc/letsencrypt:/etc/letsencrypt:ro
```

重启：

```bash
docker compose restart nginx
```

---

## 日常运维

### 查看日志

```bash
# 所有服务
docker compose logs -f

# 指定服务
docker compose logs -f backend
docker compose logs -f nginx
```

### 重启服务

```bash
# 全部重启
docker compose restart

# 单个服务
docker compose restart backend
```

### 重启单个容器

```bash
docker compose up -d backend
```

---

## 升级

```bash
# 1. 拉取最新代码
git pull

# 2. 重新构建并启动
docker compose up -d --build

# 3. 验证
docker compose ps
curl http://localhost/health
```

---

## 回滚

```bash
# 1. 回退代码
git log --oneline          # 找到上一个正常版本
git checkout <commit-hash>

# 2. 重新部署
docker compose up -d --build

# 3. 验证
docker compose ps
```

---

## 数据备份

### PostgreSQL 备份

```bash
# 备份
docker compose exec postgres pg_dump -U postgres complaint_db > backup_$(date +%Y%m%d_%H%M%S).sql

# 恢复
cat backup_20260611_120000.sql | docker compose exec -T postgres psql -U postgres complaint_db
```

### MinIO 数据备份

```bash
# 备份（挂载卷）
docker run --rm -v complaint-platform_minio_data:/data -v $(pwd):/backup alpine \
    tar czf /backup/minio_backup_$(date +%Y%m%d).tar.gz /data

# 恢复
docker run --rm -v complaint-platform_minio_data:/data -v $(pwd):/backup alpine \
    tar xzf /backup/minio_backup_20260611.tar.gz -C /
```

---

## 故障排查

### 服务启动失败

```bash
# 查看容器状态和退出码
docker compose ps -a

# 查看详细日志
docker compose logs --tail=100 backend
```

### 数据库连接失败

```bash
# 检查 postgres 是否健康
docker compose exec postgres pg_isready -U postgres

# 检查环境变量
docker compose exec backend env | grep DATABASE
```

### API 返回 500

```bash
# 查看后端日志
docker compose logs --tail=50 backend

# 进入容器调试
docker compose exec backend bash
```

### 前端白屏

```bash
# 检查前端容器是否正常
docker compose exec frontend wget -qO- http://localhost/

# 检查 nginx 配置
docker compose exec nginx nginx -t
```

### 磁盘空间不足

```bash
# 清理未使用的镜像
docker image prune -a

# 清理未使用的卷
docker volume prune

# 查看磁盘使用
docker system df
```

---

## 环境变量说明

| 变量 | 必填 | 默认值 | 说明 |
|------|------|--------|------|
| `POSTGRES_DB` | ✅ | `complaint_db` | 数据库名 |
| `POSTGRES_USER` | ✅ | `postgres` | 数据库用户 |
| `POSTGRES_PASSWORD` | ✅ | - | 数据库密码 |
| `JWT_SECRET_KEY` | ✅ | - | JWT 签名密钥 |
| `JWT_ALGORITHM` | ❌ | `HS256` | JWT 算法 |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | ❌ | `15` | Access Token 有效期 |
| `REFRESH_TOKEN_EXPIRE_DAYS` | ❌ | `7` | Refresh Token 有效期 |
| `MINIO_ROOT_USER` | ✅ | `minioadmin` | MinIO 用户 |
| `MINIO_ROOT_PASSWORD` | ✅ | - | MinIO 密码 |
| `MINIO_BUCKET` | ❌ | `complaint-images` | 存储桶名 |
| `LLM_API_KEY` | ✅ | - | AI 审核 API Key |
| `LLM_API_BASE` | ❌ | - | AI API 地址 |
| `LLM_MODEL` | ❌ | - | AI 模型名 |
| `DEEPSEEK_API_KEY` | ❌ | - | DeepSeek Key（可选） |
| `ALLOWED_ORIGINS` | ✅ | - | CORS 域名（逗号分隔） |
| `NGINX_PORT` | ❌ | `80` | Nginx 对外端口 |
