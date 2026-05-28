# Amazon 跨境电商智能运营 Agent

> 一站式跨境电商运营解决方案：选品采集 → AI标题生成 → 图片批量制作 → 自动上架 → 运营监控

---

## 项目概述

本项目是一个面向 Amazon 卖家的智能运营 Agent，通过 AI 技术自动化处理选品调研、标题优化、图片制作、Listing 上架等重复性工作，大幅提升运营效率。

### 核心功能

- **选品采集中心**: 1688/阿里国际站商品采集，Amazon 竞品分析
- **爆款标题工坊**: AI 生成高转化率标题，自动植入热门关键词
- **图片工坊**: 模板化生成主图、场景图、信息图等全类型商品图
- **智能上架引擎**: RPA 自动上架，支持人工审核流程
- **运营监控中心**: 库存、价格、Review 实时监控告警
- **数据看板**: 跨模块数据汇总与可视化分析
- **智能流水线**: 多阶段自动化流程，串联选品到上架全链路

### 目标用户

- Amazon 家居厨房品类卖家
- 小型运营团队（3-10人）
- 日处理 SKU 规模：50-500个

<!-- PLACEHOLDER_SCREENSHOTS -->

---

## 技术栈

| 层级 | 技术 | 版本 |
|------|------|------|
| **前端** | React | 18.x |
| | Ant Design / Ant Design Pro | 5.x / 2.x |
| | ECharts | 5.x |
| | TypeScript | 5.x |
| | Vite | 5.x |
| **后端** | Python | 3.11+ |
| | FastAPI | 0.104+ |
| | SQLAlchemy | 2.x |
| | Celery | 5.x |
| | Pydantic | 2.x |
| **数据库** | PostgreSQL | 15.x |
| | Redis | 7.x |
| | MinIO (对象存储) | Latest |
| **AI 文本生成** | 小米 MiMo | mimo-1 |
| | Anthropic Claude | 3.5 Sonnet |
| | OpenAI GPT-4 | GPT-4 |
| **AI 图片生成** | 火山引擎 doubao-seedream | 5.0 |
| **Agent 框架** | CrewAI | 0.28+ |
| | LangChain | 0.1+ |
| **采集** | Playwright | 1.x |
| | BeautifulSoup4 | 4.x |
| **RPA** | Selenium | 4.x |
| **部署** | Docker / Docker Compose | 24.x |

---

## 快速开始

### 环境要求

- Python 3.11+ (推荐使用 Conda 环境)
- Node.js 18+
- PostgreSQL 15+
- Redis 7+
- (可选) Docker & Docker Compose

### 方式一：Docker 部署（推荐）

```bash
# 1. 克隆项目
git clone <repository-url>
cd amazon-agent

# 2. 配置环境变量
cp .env.example .env
# 编辑 .env 填入 API Key 等配置

# 3. 一键启动所有服务
docker-compose up --build
```

启动完成后访问：
- 前端: http://localhost:1003
- 后端 API: http://localhost:2001
- API 文档: http://localhost:2001/docs

### 方式二：手动部署

#### 1. 环境配置

```bash
# 创建 Conda 环境
conda create -n amazon-agent python=3.11 -y
conda activate amazon-agent
```

#### 2. 安装后端依赖

```bash
cd project/backend
pip install -r requirements.txt
```

#### 3. 安装前端依赖

```bash
cd project/frontend
npm install
```

#### 4. 配置环境变量

```bash
# 在项目根目录
cp .env.example .env
# 编辑 .env 填入配置（见下方环境变量说明）
```

#### 5. 初始化数据库

```bash
# 确保 PostgreSQL 已启动
psql -U postgres -f database/init.sql
```

#### 6. 启动服务

**Windows:**
```bash
# 使用一键启动脚本
start.bat

# 或手动启动
cd project\backend
python -m uvicorn main:app --reload --host 0.0.0.0 --port 2001

# 新终端
cd project\frontend
npm run dev
```

**Linux/Mac:**
```bash
# 使用启动脚本
chmod +x start.sh
./start.sh

# 或手动启动
cd project/backend
python -m uvicorn main:app --reload --host 0.0.0.0 --port 2001 &

cd project/frontend
npm run dev &
```

### 访问地址

| 服务 | 地址 |
|------|------|
| 前端 | http://localhost:1003 |
| 后端 API | http://localhost:2001 |
| Swagger 文档 | http://localhost:2001/docs |
| ReDoc 文档 | http://localhost:2001/redoc |

---

## 项目结构

```
amazon-agent/
├── .env.example              # 环境变量模板
├── CLAUDE.md                 # AI Agent 指令文档
├── DESIGN.md                 # 技术设计文档
├── README.md                 # 项目说明（本文件）
├── docker-compose.yml        # Docker 编排配置
├── start.bat                 # Windows 启动脚本
├── start.sh                  # Linux/Mac 启动脚本
│
├── doc/                      # 文档目录
│   ├── api/                  # API 文档
│   │   └── endpoints.md
│   ├── database/             # 数据库文档
│   │   └── schema.md
│   ├── guides/               # 使用指南
│   │   ├── deployment.md
│   │   ├── user-guide.md
│   │   └── developer-guide.md
│   └── amazon-listing-rules.md
│
├── prototype/                # 产品原型
│   ├── wireframes/           # 线框图
│   └── screenshots/          # 效果图
│
├── project/                  # 项目源代码
│   ├── frontend/             # 前端代码
│   │   ├── src/
│   │   │   ├── components/   # 通用组件
│   │   │   ├── pages/        # 页面组件
│   │   │   ├── services/     # API 服务
│   │   │   ├── stores/       # 状态管理
│   │   │   ├── layouts/      # 布局组件
│   │   │   ├── hooks/        # 自定义 Hooks
│   │   │   ├── contexts/     # React Context
│   │   │   ├── i18n/         # 国际化
│   │   │   ├── assets/       # 静态资源
│   │   │   └── utils/        # 工具函数
│   │   ├── public/
│   │   ├── Dockerfile
│   │   ├── package.json
│   │   └── vite.config.ts
│   │
│   └── backend/              # 后端代码
│       ├── app/
│       │   ├── api/          # API 路由
│       │   ├── core/         # 核心配置
│       │   ├── crew/         # CrewAI Agent
│       │   ├── models/       # 数据模型
│       │   ├── schemas/      # Pydantic 模型
│       │   ├── services/     # 业务服务
│       │   ├── tasks/        # Celery 异步任务
│       │   ├── utils/        # 工具函数
│       │   └── validators/   # 数据校验
│       ├── alembic/          # 数据库迁移
│       ├── tests/            # 测试代码
│       ├── Dockerfile
│       ├── requirements.txt
│       └── main.py
│
├── database/                 # 数据库脚本
│   └── init.sql              # 初始化脚本
│
└── utils/                    # 项目工具包
    ├── crawlers/             # 采集器（1688/Amazon）
    └── rpa/                  # RPA 脚本
```

### 关键文件说明

| 文件 | 说明 |
|------|------|
| `project/backend/main.py` | 后端入口，FastAPI 应用配置 |
| `project/backend/app/core/config.py` | 应用配置管理 |
| `project/backend/app/api/` | API 路由定义 |
| `project/backend/app/services/` | 业务逻辑层 |
| `project/backend/app/tasks/` | Celery 异步任务 |
| `project/frontend/src/App.tsx` | 前端路由配置 |
| `project/frontend/src/pages/` | 页面组件 |
| `project/frontend/src/services/` | API 调用封装 |
| `database/init.sql` | 数据库初始化脚本 |
| `.env.example` | 环境变量模板 |

---

## API 文档

### Swagger UI

启动后端服务后，访问 http://localhost:2001/docs 查看交互式 API 文档，支持在线调试。

### API 模块概览

| 模块 | 前缀 | 说明 |
|------|------|------|
| 认证 | `/api/v1/auth` | 登录、令牌刷新 |
| 用户管理 | `/api/v1/users` | 用户 CRUD（管理员） |
| 店铺管理 | `/api/v1/stores` | Amazon 店铺配置 |
| 商品管理 | `/api/v1/products` | 商品 CRUD、采集、导出 |
| 标题管理 | `/api/v1/titles` | AI 标题生成与管理 |
| 关键词管理 | `/api/v1/keywords` | 关键词库管理与导入导出 |
| 图片管理 | `/api/v1/images` | 图片生成与模板 |
| AI图片生成 | `/api/v1/image-gen` | 火山引擎 AI 图片 |
| 上架管理 | `/api/v1/listings` | Listing 审核与发布 |
| 监控管理 | `/api/v1/monitors` | 库存/价格/Review 监控 |
| 数据看板 | `/api/v1/dashboard` | 跨模块数据汇总 |
| 智能流水线 | `/api/v1/pipeline` | 多阶段自动化流程 |
| CrewAI Agent | `/api/v1/crew` | 多 Agent 协作 |
| 浏览器自动化 | `/api/v1/browser` | Selenium 自动化 |
| RPA 自动化 | `/api/v1/rpa` | RPA 脚本操作 |
| 数据采集 | `/api/v1/crawl` | 1688/Amazon 采集 |
| 合规校验 | `/api/v1/validator` | Listing 合规检查 |
| 1688登录 | `/api/v1/account` | 1688 Cookie 管理 |
| 系统设置 | `/api/v1/settings` | 系统参数配置 |
| 操作日志 | `/api/v1/audit` | 审计日志查询 |

### 认证方式

除登录接口外，所有 API 需在请求头携带 Bearer Token：

```
Authorization: Bearer <access_token>
```

**获取 Token:**
```bash
curl -X POST http://localhost:2001/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username": "admin", "password": "admin123"}'
```

默认管理员账号：`admin` / `admin123`（首次登录自动创建）

### 响应格式

```json
{
  "code": 200,
  "message": "success",
  "data": {},
  "timestamp": 1716806400
}
```

---

## 开发指南

### 开发环境设置

```bash
# 后端开发模式（热重载）
cd project/backend
python -m uvicorn main:app --reload --host 0.0.0.0 --port 2001

# 前端开发模式（热重载）
cd project/frontend
npm run dev
```

### 运行测试

```bash
# 后端测试
cd project/backend
pytest

# 前端构建检查
cd project/frontend
npm run build
```

### 代码结构说明

**后端架构:**
- `app/api/` - API 路由层，处理 HTTP 请求
- `app/services/` - 业务逻辑层，核心业务处理
- `app/models/` - SQLAlchemy 数据模型
- `app/schemas/` - Pydantic 数据校验模型
- `app/tasks/` - Celery 异步任务
- `app/core/` - 配置、安全、数据库连接等

**前端架构:**
- `src/pages/` - 页面组件（按功能模块划分）
- `src/components/` - 可复用的通用组件
- `src/services/` - API 调用封装
- `src/stores/` - 状态管理
- `src/layouts/` - 布局组件

---

## 部署

### Docker 部署

```bash
# 构建并启动所有服务
docker-compose up --build -d

# 查看日志
docker-compose logs -f

# 停止服务
docker-compose down
```

**Docker Compose 服务:**
- `postgres` - PostgreSQL 数据库 (端口 5432)
- `redis` - Redis 缓存 (端口 6379)
- `minio` - MinIO 对象存储 (端口 9000/9001)
- `backend` - FastAPI 后端 (端口 2001)
- `frontend` - React 前端 (端口 1003)

### 手动部署

参考上方"快速开始 - 方式二：手动部署"部分。

### 环境变量

| 变量 | 说明 | 默认值 |
|------|------|--------|
| `APP_ENV` | 运行环境 | `development` |
| `APP_PORT` | 后端端口 | `2001` |
| `SECRET_KEY` | 应用密钥 | - |
| `JWT_SECRET` | JWT 密钥 | - |
| `DATABASE_URL` | 数据库连接 | `postgresql://...` |
| `REDIS_URL` | Redis 连接 | `redis://...` |
| `MIMO_API_KEY` | MiMo API 密钥 | - |
| `VOLCENGINE_API_KEY` | 火山引擎 API 密钥 | - |
| `CLAUDE_API_KEY` | Claude API 密钥 | - |
| `OPENAI_API_KEY` | OpenAI API 密钥 | - |

完整配置请参考 `.env.example` 文件。

---

## 贡献指南

### 代码风格

- **Python**: 遵循 PEP 8 规范，使用 type hints
- **TypeScript**: 遵循 ESLint 规则
- **命名**: 使用有意义的变量名和函数名

### Commit 规范

```
<type>(<scope>): <subject>

# 示例
feat(titles): 添加 AI 标题生成功能
fix(crawler): 修复 1688 采集器分页问题
docs(readme): 更新项目文档
refactor(api): 重构商品管理接口
```

**Type 类型:**
- `feat`: 新功能
- `fix`: Bug 修复
- `docs`: 文档更新
- `style`: 代码格式调整
- `refactor`: 代码重构
- `test`: 测试相关
- `chore`: 构建/工具链更新

### Pull Request

1. Fork 项目并创建功能分支
2. 确保代码通过测试
3. 更新相关文档
4. 提交 PR 并描述变更内容

---

## 许可证

本项目仅供学习交流使用，请勿用于商业用途。

---

**文档**
- [更新日志](./CHANGELOG.md)
- [技术设计文档](./DESIGN.md)
- [API 接口文档](./doc/api/endpoints.md)
- [数据库设计](./doc/database/schema.md)
- [部署指南](./doc/guides/deployment.md)
- [用户指南](./doc/guides/user-guide.md)
- [开发者指南](./doc/guides/developer-guide.md)
- [Amazon Listing 规则](./doc/amazon-listing-rules.md)
