# 抱怨诉求表达平台

帮助普通人表达现实中的不满、吐槽和诉求，但要求用户不仅抱怨，还可以提出改进建议。

## 🌟 核心理念

- **情绪宣泄** - 提供安全的空间表达不满
- **理性表达** - 鼓励建设性的批评
- **结构化诉求** - 强制要求改进建议
- **不制造对立** - 聚焦问题而非攻击
- **不做舆论平台** - 专注个人诉求表达

## 🚀 技术栈

### 前端
- React 18
- TypeScript
- TailwindCSS
- Vite
- React Router
- React Query
- Zustand

### 后端
- FastAPI (Python 3.11+)
- SQLAlchemy (异步)
- PostgreSQL
- Redis
- MinIO (S3兼容)
- Celery

### 部署
- Docker Compose
- Nginx
- GitHub Actions CI/CD

## 📦 项目结构

```
complaint-platform/
├── frontend/          # 前端React应用
├── backend/           # 后端FastAPI服务
├── nginx/             # Nginx配置
├── scripts/           # 部署脚本
├── docker-compose.yml # Docker编排
└── .env.example       # 环境变量示例
```

## 🛠️ 快速开始

### 前置要求

- Docker & Docker Compose
- Node.js 18+ (本地开发)
- Python 3.11+ (本地开发)

### 使用Docker启动

1. 克隆项目
```bash
git clone <repository-url>
cd complaint-platform
```

2. 复制环境变量
```bash
cp .env.example .env
```

3. 修改环境变量
```bash
# 编辑.env文件，配置数据库密码、JWT密钥等
vim .env
```

4. 启动服务
```bash
docker-compose up -d
```

5. 访问应用
- 前端: http://localhost
- 后端API: http://localhost/api/v1
- API文档: http://localhost/docs
- MinIO控制台: http://localhost:9001

### 本地开发

#### 后端

```bash
cd backend

# 安装依赖
pip install poetry
poetry install

# 运行数据库迁移
poetry run alembic upgrade head

# 启动开发服务器
poetry run uvicorn app.main:app --reload --port 8000
```

#### 前端

```bash
cd frontend

# 安装依赖
npm install

# 启动开发服务器
npm run dev
```

## 📚 API文档

启动后端服务后访问：
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## 🧪 测试

### 后端测试

```bash
cd backend
poetry run pytest
```

### 前端测试

```bash
cd frontend
npm run test
```

## 📦 部署

### 生产环境部署

```bash
# 使用生产环境配置
docker-compose -f docker-compose.prod.yml up -d
```

### 环境变量

| 变量名 | 说明 | 默认值 |
|--------|------|--------|
| POSTGRES_DB | 数据库名 | complaint_db |
| POSTGRES_USER | 数据库用户 | postgres |
| POSTGRES_PASSWORD | 数据库密码 | postgres123 |
| JWT_SECRET_KEY | JWT密钥 | change-me |
| XIAOMI_API_KEY | 小米AI API密钥 | - |

<img width="2556" height="1464" alt="image" src="https://github.com/user-attachments/assets/69c3bb60-ec1d-4827-88e4-48ef59dedcab" />
<img width="2557" height="1475" alt="image" src="https://github.com/user-attachments/assets/a70b3396-0c26-4586-9f67-bc54345750cb" />
AI建议生成需自行配置LLM
<img width="2559" height="1477" alt="image" src="https://github.com/user-attachments/assets/700004d9-7712-4b7c-8ae4-4ac919138ca3" />
内置审核系统
<img width="2541" height="1405" alt="image" src="https://github.com/user-attachments/assets/888b0650-8f05-4225-81c5-6539cd72d875" />
支持导出诉求建议书
<img width="2559" height="1465" alt="image" src="https://github.com/user-attachments/assets/0eaa1d1c-5d2a-4236-81cd-9dc8678f7eed" />

## 🤝 贡献

欢迎提交Issue和Pull Request！

## 📄 许可证

MIT License
