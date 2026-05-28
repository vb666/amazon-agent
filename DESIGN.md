# Amazon 跨境电商运营 Agent - 技术设计文档

> **项目名称**: Amazon 跨境电商智能运营 Agent  
> **版本**: v1.0.0  
> **创建日期**: 2026-05-27  
> **最后更新**: 2026-05-27  
> **文档状态**: 技术评审通过

---

## 目录

1. [项目概述](#1-项目概述)
2. [需求汇总](#2-需求汇总)
3. [技术架构](#3-技术架构)
4. [功能模块设计](#4-功能模块设计)
5. [数据库设计](#5-数据库设计)
6. [API 接口设计](#6-api-接口设计)
7. [前端界面设计](#7-前端界面设计)
8. [开发计划](#8-开发计划)
9. [部署方案](#9-部署方案)
10. [风险评估](#10-风险评估)

---

## 1. 项目概述

### 1.1 项目背景

随着跨境电商的快速发展，Amazon 卖家面临选品调研、标题优化、图片制作、Listing 上架等大量重复性工作。本项目旨在打造一个智能化的运营 Agent，通过 AI 技术自动化处理这些任务，提升运营效率。

### 1.2 项目目标

- **选品智能化**: 自动采集 1688/阿里国际站商品数据，结合 Amazon 竞品分析
- **标题爆款化**: AI 生成高转化率标题，自动植入热门关键词
- **图片批量化**: 模板化生成主图、场景图、信息图等全类型商品图
- **上架自动化**: RPA 模拟 Amazon 后台操作，支持人工审核流程
- **运营数据化**: 实时监控库存、价格、评价等关键指标

### 1.3 目标用户

- Amazon 家居厨房品类卖家
- 小型运营团队（3-10人）
- 日处理 SKU 规模：50-500个

---

## 2. 需求汇总

### 2.1 业务需求

| 维度 | 需求描述 |
|------|----------|
| **角色定位** | 选品调研 + 上架一体化 |
| **目标品类** | 家居厨房 |
| **目标站点** | 美国站 (amazon.com) |
| **标题策略** | 竞品分析 + AI扩写结合，多语言自动适配，自动埋词 |
| **图片需求** | 全类型（主图/场景/卖点/尺寸/A+），模板套图方式 |
| **数据来源** | 1688采集，含变体/定价/物流 |
| **上架流程** | 自动为主 + 人工审核，含UPC/品类审核/变体/FBA |
| **运营监控** | 库存监控 + 价格跟踪 + Review监控 |
| **AI能力** | 多模型混合（Claude + GPT-4） |
| **部署方式** | 本地运行，Web管理后台 |
| **账号管理** | 支持多个Amazon店铺 |

### 2.2 非功能需求

| 类型 | 要求 |
|------|------|
| 性能 | 单任务处理时间 < 30秒 |
| 并发 | 支持 10+ 并发任务 |
| 可用性 | 本地部署，99% 可用性 |
| 安全性 | API Key 加密存储，操作日志审计 |
| 扩展性 | 模块化设计，便于添加新平台 |

---

## 3. 技术架构

### 3.1 整体架构图

```
┌─────────────────────────────────────────────────────────────────────┐
│                    前端展示层 (React + Ant Design Pro)                │
│  ┌───────────┐ ┌───────────┐ ┌───────────┐ ┌───────────┐           │
│  │  Dashboard │ │  选品中心  │ │  标题工坊  │ │  图片工坊  │           │
│  └───────────┘ └───────────┘ └───────────┘ └───────────┘           │
│  ┌───────────┐ ┌───────────┐ ┌───────────┐                         │
│  │  上架管理  │ │  运营监控  │ │  系统设置  │                         │
│  └───────────┘ └───────────┘ └───────────┘                         │
└─────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────┐
│                     API 网关层 (Nginx + FastAPI)                     │
│    路由分发 │ 请求限流 │ 身份认证 │ 日志记录 │ 跨域处理              │
└─────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────┐
│                      业务逻辑层 (FastAPI)                           │
│  ┌───────────────┐ ┌───────────────┐ ┌───────────────┐             │
│  │   选品服务     │ │   AI 服务     │ │   图片服务     │             │
│  │  ProductService│ │   AIService   │ │  ImageService  │             │
│  └───────────────┘ └───────────────┘ └───────────────┘             │
│  ┌───────────────┐ ┌───────────────┐ ┌───────────────┐             │
│  │   上架服务     │ │   监控服务     │ │   用户服务     │             │
│  │ ListingService │ │ MonitorService│ │  UserService   │             │
│  └───────────────┘ └───────────────┘ └───────────────┘             │
└─────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────┐
│                    任务调度层 (Celery + Redis)                       │
│  ┌─────────────────────────────────────────────────────────────┐   │
│  │  采集任务 │ AI生成任务 │ 图片处理任务 │ 上架任务 │ 监控任务    │   │
│  └─────────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────────┘
                                    │
        ┌───────────────┬───────────┼───────────┬───────────────┐
        ▼               ▼           ▼           ▼               ▼
┌─────────────┐ ┌─────────────┐ ┌─────────────┐ ┌─────────────┐
│  数据采集层  │ │   AI 服务层  │ │   存储层     │ │   外部服务   │
│             │ │             │ │             │ │             │
│ • 1688      │ │ • Claude    │ │ • PostgreSQL│ │ • Amazon    │
│ • Alibaba   │ │ • GPT-4     │ │ • Redis     │ │ • SMTP      │
│ • Amazon    │ │ • 本地模型   │ │ • MinIO/OSS │ │ • 短信服务   │
└─────────────┘ └─────────────┘ └─────────────┘ └─────────────┘
```

### 3.2 技术栈选型

| 层级 | 技术选型 | 版本 | 说明 |
|------|----------|------|------|
| **前端** | React | 18.x | 主框架 |
| | Ant Design / Pro Components | 5.x / 2.x | UI 组件库 |
| | ECharts | 5.x | 数据可视化 |
| | Zustand | 4.x | 状态管理 |
| **后端** | Python | 3.11+ | 运行环境 |
| | FastAPI | 0.100+ | Web 框架 |
| | SQLAlchemy | 2.x | ORM |
| | Celery | 5.x | 任务队列 |
| | Pydantic | 2.x | 数据校验 |
| **数据库** | PostgreSQL | 15.x | 主数据库 |
| | Redis | 7.x | 缓存/消息队列 |
| | MinIO | Latest | 对象存储（图片） |
| **AI 服务** | Claude API | 3.5 | 文本生成主力 |
| | OpenAI API | GPT-4 | 备选/对比 |
| **采集** | Selenium | 4.x | 浏览器自动化 |
| | Playwright | Latest | 备选方案 |
| | BeautifulSoup4 | 4.x | HTML 解析 |
| **RPA** | Selenium | 4.x | Amazon 操作 |
| | PyAutoGUI | Latest | 辅助操作 |
| **部署** | Docker | 24.x | 容器化（可选） |
| | Uvicorn | Latest | ASGI 服务器 |

### 3.3 目录结构

```
amazon-agent/
├── DESIGN.md                    # 本文档
├── README.md                    # 项目说明
├── docker-compose.yml           # Docker 编排
├── .env.example                 # 环境变量示例
│
├── doc/                         # 文档目录
│   ├── api/                     # API 文档
│   │   └── endpoints.md
│   ├── database/                # 数据库文档
│   │   └── schema.md
│   └── guides/                  # 使用指南
│       ├── deployment.md
│       ├── user-guide.md
│       └── developer-guide.md
│
├── prototype/                   # 产品原型
│   ├── wireframes/              # 线框图
│   └── screenshots/             # 效果图
│
├── project/                     # 项目源代码
│   ├── frontend/                # 前端代码
│   │   ├── src/
│   │   │   ├── components/      # 通用组件
│   │   │   ├── pages/           # 页面组件
│   │   │   ├── services/        # API 服务
│   │   │   ├── stores/          # 状态管理
│   │   │   ├── utils/           # 工具函数
│   │   │   └── layouts/         # 布局组件
│   │   ├── public/
│   │   ├── package.json
│   │   └── vite.config.ts
│   │
│   └── backend/                 # 后端代码
│       ├── app/
│       │   ├── api/             # API 路由
│       │   │   ├── v1/
│       │   │   │   ├── endpoints/
│       │   │   │   │   ├── products.py
│       │   │   │   │   ├── titles.py
│       │   │   │   │   ├── images.py
│       │   │   │   │   ├── listings.py
│       │   │   │   │   ├── monitors.py
│       │   │   │   │   └── users.py
│       │   │   │   └── router.py
│       │   │   └── deps.py
│       │   ├── core/            # 核心模块
│       │   │   ├── config.py
│       │   │   ├── security.py
│       │   │   └── celery_app.py
│       │   ├── models/          # 数据模型
│       │   │   ├── product.py
│       │   │   ├── sku.py
│       │   │   ├── title.py
│       │   │   ├── image.py
│       │   │   ├── listing.py
│       │   │   └── monitor.py
│       │   ├── schemas/         # Pydantic 模型
│       │   ├── services/        # 业务服务
│       │   │   ├── product_service.py
│       │   │   ├── ai_service.py
│       │   │   ├── image_service.py
│       │   │   ├── listing_service.py
│       │   │   └── monitor_service.py
│       │   ├── tasks/           # Celery 任务
│       │   │   ├── crawl_tasks.py
│       │   │   ├── ai_tasks.py
│       │   │   ├── image_tasks.py
│       │   │   └── listing_tasks.py
│       │   └── utils/           # 工具函数
│       ├── alembic/             # 数据库迁移
│       ├── tests/               # 测试代码
│       ├── requirements.txt
│       └── main.py
│
├── database/                    # 数据库脚本
│   └── init.sql                 # 初始化脚本（含种子数据）
│
└── utils/                       # 项目工具包
    ├── crawlers/                # 采集器
    │   ├── alibaba_crawler.py
    │   └── amazon_crawler.py
    ├── rpa/                     # RPA 脚本
    │   └── amazon_rpa.py
    └── templates/               # 图片模板
        ├── main_image/
        ├── scene_image/
        ├── info_image/
        └── size_chart/
```

---

## 4. 功能模块设计

### 4.1 选品采集中心

#### 4.1.1 功能概述

自动采集 1688/阿里国际站商品数据，结合 Amazon 竞品分析，提供选品决策支持。

#### 4.1.2 功能清单

| 功能 | 优先级 | 描述 |
|------|--------|------|
| 1688 商品采集 | P0 | 采集商品主图、详情、价格、SKU、供应商信息 |
| 阿里国际站采集 | P1 | 采集国际站商品数据（英文） |
| Amazon 竞品分析 | P0 | 采集 BSR 排名、评价数、价格、销量预估 |
| 关键词挖掘 | P0 | 导入 Helium10/Jungle Scout 数据 |
| 选品评分 | P1 | AI 综合评估市场容量、竞争度、利润率 |
| 数据导出 | P1 | 支持 CSV/Excel 导出 |

#### 4.1.3 数据流程

```
[1688/阿里国际站] → Selenium采集 → 数据清洗 → 存储数据库
                                            ↓
[Amazon] → 竞品数据采集 → 数据关联 → 选品评分 → 选品列表
                                            ↓
[Helium10] → 关键词导入 → 关键词库 → 与商品关联
```

#### 4.1.4 采集字段定义

**1688 商品字段：**
```python
class AlibabaProduct(BaseModel):
    product_id: str          # 商品ID
    title: str               # 商品标题
    price_range: dict        # 价格区间 {min, max, unit}
    moq: int                 # 最小起订量
    images: List[str]        # 主图URL列表
    detail_images: List[str] # 详情图URL列表
    specs: dict              # 规格参数
    supplier: dict           # 供应商信息 {name, location, years}
    category: str            # 类目
    description: str         # 商品描述
```

**Amazon 竞品字段：**
```python
class AmazonCompetitor(BaseModel):
    asin: str                # ASIN码
    title: str               # 标题
    brand: str               # 品牌
    price: float             # 价格
    rating: float            # 评分
    review_count: int        # 评价数
    bsr_rank: int            # BSR排名
    category: str            # 类目
    main_image: str          # 主图URL
    bullet_points: List[str] # 五点描述
    estimated_sales: int     # 预估月销量
```

---

### 4.2 爆款标题工坊

#### 4.2.1 功能概述

基于竞品分析和 AI 能力，自动生成高转化率的 Amazon Listing 标题，支持多语言和关键词优化。

#### 4.2.2 功能清单

| 功能 | 优先级 | 描述 |
|------|--------|------|
| 竞品标题分析 | P0 | 拆解 Top 卖家标题结构、关键词分布 |
| AI 标题生成 | P0 | Claude/GPT 混合生成多版本标题 |
| 关键词埋词 | P0 | 自动植入高搜索量关键词 |
| 多语言适配 | P1 | 根据站点自动生成本地化标题 |
| 标题评分 | P1 | AI 评估标题质量（可读性、关键词密度等） |
| A/B 测试建议 | P2 | 推荐最佳标题组合 |
| 标题模板 | P1 | 预设标题公式模板 |

#### 4.2.3 标题生成 Prompt 设计

```python
TITLE_GENERATION_PROMPT = """
你是一位 Amazon Listing 优化专家，擅长撰写高转化率的商品标题。

## 任务
根据以下信息，生成 5 个不同风格的 Amazon 商品标题。

## 商品信息
- 产品类型：{product_type}
- 核心卖点：{selling_points}
- 目标关键词：{target_keywords}
- 竞品标题参考：{competitor_titles}

## 标题规则
1. 长度控制在 150-200 字符
2. 核心关键词前置
3. 包含品牌名（如有）
4. 突出差异化卖点
5. 符合 Amazon 标题规范
6. 避免违规词汇（如 best, #1 等）

## 输出格式
每个标题附带：
- 标题文本
- 预估评分（1-10）
- 优化建议
"""
```

#### 4.2.4 标题模板库

| 模板类型 | 公式示例 |
|----------|----------|
| 功能导向 | [Brand] + [Product] + [Key Feature] + [Benefit] + [Size/Color] |
| 场景导向 | [Brand] + [Product] + [Use Case] + [Material] + [Size] |
| 问题导向 | [Brand] + [Solution] + [Product] + [Feature] + [Spec] |
| 品质导向 | [Brand] + [Premium/Material] + [Product] + [Feature] + [Warranty] |

---

### 4.3 图片工坊

#### 4.3.1 功能概述

基于模板系统，批量生成 Amazon 商品图片，支持主图、场景图、信息图、尺寸图、A+ Content 等全类型。

#### 4.3.2 功能清单

| 功能 | 优先级 | 描述 |
|------|--------|------|
| 主图生成 | P0 | 白底产品图 + 模板套用 |
| 场景图生成 | P1 | 产品 + 生活场景背景 |
| 卖点信息图 | P1 | 模板 + 文字标注 + 图标 |
| 尺寸对比图 | P1 | 自动计算生成规格对比 |
| A+ Content | P2 | 图文模块组合排版 |
| 模板管理 | P0 | 内置模板 + 自定义模板上传 |
| 批量处理 | P0 | 一次处理多 SKU 图片 |
| 图片预览 | P0 | 实时预览效果 |

#### 4.3.3 图片模板系统

```
模板结构：
├── main_image/              # 主图模板
│   ├── white_bg_basic.json  # 纯白底基础款
│   ├── white_bg_shadow.json # 白底阴影款
│   └── lifestyle_basic.json # 生活场景基础款
├── scene_image/             # 场景图模板
│   ├── kitchen_scene.json   # 厨房场景
│   ├── living_room.json     # 客厅场景
│   └── outdoor_scene.json   # 户外场景
├── info_image/              # 信息图模板
│   ├── feature_highlight.json # 卖点高亮
│   ├── comparison_chart.json  # 对比图表
│   └── specification.json     # 规格参数
└── size_chart/              # 尺寸图模板
    ├── table_format.json      # 表格格式
    └── visual_format.json     # 可视化格式
```

**模板配置示例：**
```json
{
  "template_id": "main_white_bg_001",
  "name": "纯白底主图",
  "type": "main_image",
  "size": {"width": 2000, "height": 2000},
  "background": "#FFFFFF",
  "layers": [
    {
      "type": "product",
      "position": {"x": 200, "y": 200},
      "size": {"width": 1600, "height": 1600},
      "fit": "contain"
    }
  ],
  "output_format": "PNG",
  "quality": 95
}
```

#### 4.3.4 图片处理流程

```
原始产品图 → 背景移除 → 主体提取 → 模板匹配 → 图层合成 → 文字渲染 → 输出
     │           │           │           │           │           │
     ▼           ▼           ▼           ▼           ▼           ▼
  Pillow     rembg/U2Net   轮廓检测    模板引擎    PIL合成     PIL文字
```

---

### 4.4 智能上架引擎

#### 4.4.1 功能概述

自动化 Amazon Listing 创建流程，支持人工审核环节，包含 UPC 管理、变体处理、FBA 货件计划等功能。

#### 4.4.2 功能清单

| 功能 | 优先级 | 描述 |
|------|--------|------|
| Listing 草稿生成 | P0 | 自动生成完整 Listing 数据 |
| 人工审核工作流 | P0 | 待审核/通过/拒绝状态管理 |
| UPC 码管理 | P0 | 自动生成/导入 UPC/EAN 码 |
| 变体关系处理 | P1 | 父子变体关系自动创建 |
| 品类审核申请 | P1 | 自动提交品类审核申请 |
| FBA 货件计划 | P1 | 自动计算尺寸重量生成货件 |
| RPA 上架操作 | P0 | Selenium 模拟 Amazon 后台操作 |
| 上架日志 | P0 | 完整操作日志记录 |

#### 4.4.3 上架状态机

```
                    ┌─────────────────────────────────────────┐
                    │                                         │
                    ▼                                         │
┌─────────┐    ┌─────────┐    ┌─────────┐    ┌─────────┐    │
│  草稿   │───▶│ 待审核  │───▶│ 审核通过 │───▶│ 上架中  │────┤
└─────────┘    └─────────┘    └─────────┘    └─────────┘    │
                    │              │              │          │
                    │              ▼              ▼          │
                    │         ┌─────────┐    ┌─────────┐    │
                    └────────▶│ 审核拒绝 │    │ 上架成功 │────┘
                              └─────────┘    └─────────┘
                                   │              │
                                   ▼              ▼
                              ┌─────────┐    ┌─────────┐
                              │ 返回修改 │    │ 上架失败 │
                              └─────────┘    └─────────┘
```

#### 4.4.4 RPA 操作流程

```python
class AmazonRPA:
    """Amazon Seller Central RPA 操作类"""
    
    def login(self, store_id: str):
        """登录 Amazon Seller Central"""
        # 1. 读取店铺 Cookie
        # 2. 设置 User-Agent
        # 3. 访问登录页面
        # 4. 填写账号密码
        # 5. 处理两步验证
        # 6. 保存登录状态
    
    def create_listing(self, listing_data: dict):
        """创建新 Listing"""
        # 1. 进入库存管理页面
        # 2. 点击"添加商品"
        # 3. 选择品类
        # 4. 填写基本信息
        #    - Title
        #    - Brand
        #    - Manufacturer
        #    - Price
        # 5. 填写变体信息
        # 6. 上传图片
        # 7. 填写描述和五点
        # 8. 设置关键词
        # 9. 提交保存
    
    def upload_images(self, asin: str, images: List[str]):
        """上传商品图片"""
        # 1. 进入图片管理页面
        # 2. 逐张上传图片
        # 3. 设置图片顺序
        # 4. 等待处理完成
    
    def create_fba_shipment(self, sku: str, quantity: int):
        """创建 FBA 货件计划"""
        # 1. 进入 FBA 货件页面
        # 2. 选择商品
        # 3. 填写数量
        # 4. 设置包装信息
        # 5. 选择物流方式
        # 6. 提交货件计划
```

---

### 4.5 运营监控中心

#### 4.5.1 功能概述

实时监控店铺运营数据，包括库存、价格、评价等关键指标，支持告警通知。

#### 4.5.2 功能清单

| 功能 | 优先级 | 描述 |
|------|--------|------|
| 库存监控 | P0 | FBA 库存数量预警 |
| 价格跟踪 | P1 | 竞品价格变动监控 |
| Review 监控 | P1 | 新评价实时提醒 |
| 销量预估 | P2 | 基于 BSR 排名估算 |
| 数据看板 | P0 | 关键指标可视化 |
| 告警通知 | P1 | 邮件/短信/钉钉通知 |
| 定时任务 | P0 | 定时采集数据 |

#### 4.5.3 监控指标定义

| 指标 | 采集频率 | 告警阈值 |
|------|----------|----------|
| FBA 库存 | 每小时 | < 50 件 |
| 竞品价格 | 每 6 小时 | 变动 > 10% |
| 新 Review | 每 30 分钟 | 评分 < 3 星 |
| BSR 排名 | 每 2 小时 | 下降 > 20% |
| Buy Box | 每小时 | 失去 Buy Box |

---

## 5. 数据库设计

### 5.1 ER 图

```
┌─────────────────────────────────────────────────────────────────────────┐
│                            数据库 ER 图                                 │
├─────────────────────────────────────────────────────────────────────────┤
│                                                                         │
│  ┌──────────────┐       ┌──────────────┐       ┌──────────────┐        │
│  │   stores     │       │   products   │       │    skus      │        │
│  │──────────────│       │──────────────│       │──────────────│        │
│  │ id           │◀──┐   │ id           │◀──┐   │ id           │        │
│  │ name         │   │   │ store_id     │───┤   │ product_id   │──┐     │
│  │ marketplace  │   │   │ title_cn     │   │   │ sku          │  │     │
│  │ seller_id    │   │   │ title_en     │   │   │ color        │  │     │
│  │ api_key      │   │   │ category     │   │   │ size         │  │     │
│  │ status       │   │   │ brand        │   │   │ price        │  │     │
│  └──────┬───────┘   │   │ status       │   │   │ cost         │  │     │
│         │           │   └──────┬───────┘   │   │ stock        │  │     │
│         │           │          │           │   │ upc          │  │     │
│         │           │          ▼           │   └──────┬───────┘  │     │
│         │           │   ┌──────────────┐   │          │          │     │
│         │           │   │   titles     │   │          ▼          │     │
│         │           │   │──────────────│   │   ┌──────────────┐  │     │
│         │           │   │ id           │   │   │   images     │  │     │
│         │           │   │ product_id   │───┤   │──────────────│  │     │
│         │           │   │ content      │   │   │ id           │  │     │
│         │           │   │ language     │   │   │ sku_id       │◀─┘     │
│         │           │   │ score        │   │   │ type         │        │
│         │           │   │ is_used      │   │   │ url          │        │
│         │           │   └──────────────┘   │   └──────────────┘        │
│         │           │                      │                           │
│         │           │   ┌──────────────┐   │   ┌──────────────┐        │
│         │           │   │  listings    │   │   │   monitors   │        │
│         │           │   │──────────────│   │   │──────────────│        │
│         │           │   │ id           │   │   │ id           │        │
│         │           │   │ sku_id       │───┤   │ sku_id       │        │
│         │           │   │ status       │   │   │ type         │        │
│         │           │   │ review_note  │   │   │ value        │        │
│         │           │   │ amazon_asin  │   │   │ threshold    │        │
│         │           │   │ published_at │   │   │ alerted_at   │        │
│         │           │   └──────────────┘   │   └──────────────┘        │
│         │           │                      │                           │
│         │           └──────────────────────┘                           │
│         │                                                              │
│         │   ┌──────────────┐       ┌──────────────────┐                │
│         │   │  pipelines   │       │ pipeline_stages  │                │
│         │   │──────────────│       │──────────────────│                │
│         └──▶│ id           │◀──┐   │ id               │                │
│             │ product_id   │   └──▶│ pipeline_id      │                │
│             │ store_id     │       │ stage_name       │                │
│             │ status       │       │ status           │                │
│             │ current_stage│       │ input_data       │                │
│             │ context      │       │ output_data      │                │
│             └──────────────┘       └──────────────────┘                │
│                                                                        │
│  ┌──────────────┐   ┌──────────────────┐   ┌──────────────────┐       │
│  │    users     │   │ operation_logs   │   │ system_settings  │       │
│  │──────────────│   │──────────────────│   │──────────────────│       │
│  │ id           │   │ id               │   │ id               │       │
│  │ username     │   │ user_id          │   │ category         │       │
│  │ password_hash│   │ action           │   │ data             │       │
│  │ email        │   │ resource_type    │   │ updated_at       │       │
│  │ role         │   │ details          │   └──────────────────┘       │
│  │ is_active    │   │ ip_address       │                               │
│  └──────────────┘   │ created_at       │                               │
│                     └──────────────────┘                               │
│                                                                        │
│  ┌──────────────┐   ┌──────────────┐   ┌──────────────┐               │
│  │  keywords    │   │  task_logs   │   │image_templates│              │
│  │  (独立表)    │   │  (独立表)    │   │   (独立表)    │               │
│  └──────────────┘   └──────────────┘   └──────────────┘               │
│                                                                        │
└────────────────────────────────────────────────────────────────────────┘
```

### 5.2 核心表结构

#### 5.2.1 stores（店铺表）

```sql
CREATE TABLE stores (
    id              BIGSERIAL PRIMARY KEY,
    name            VARCHAR(100) NOT NULL,
    marketplace     VARCHAR(20) NOT NULL DEFAULT 'US',
    seller_id       VARCHAR(50) NOT NULL,
    api_key         TEXT,
    api_secret      TEXT,
    refresh_token   TEXT,
    status          VARCHAR(20) DEFAULT 'active',
    created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_stores_status ON stores(status);
```

#### 5.2.2 products（商品表）

```sql
CREATE TABLE products (
    id              BIGSERIAL PRIMARY KEY,
    store_id        BIGINT REFERENCES stores(id),
    spu             VARCHAR(50) UNIQUE,
    title_cn        VARCHAR(500),
    title_en        VARCHAR(500),
    category        VARCHAR(200),
    sub_category    VARCHAR(200),
    brand           VARCHAR(100),
    description     TEXT,
    selling_points  JSONB,
    source_url      VARCHAR(500),
    source_platform VARCHAR(20),
    status          VARCHAR(20) DEFAULT 'draft',
    created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_products_store ON products(store_id);
CREATE INDEX idx_products_status ON products(status);
CREATE INDEX idx_products_spu ON products(spu);
```

#### 5.2.3 skus（SKU 表）

```sql
CREATE TABLE skus (
    id              BIGSERIAL PRIMARY KEY,
    product_id      BIGINT REFERENCES products(id),
    sku             VARCHAR(50) UNIQUE NOT NULL,
    color           VARCHAR(50),
    size            VARCHAR(50),
    material        VARCHAR(50),
    style           VARCHAR(50),
    price           DECIMAL(10,2),
    cost            DECIMAL(10,2),
    shipping_cost   DECIMAL(10,2),
    profit_margin   DECIMAL(5,2),
    stock           INTEGER DEFAULT 0,
    fba_stock       INTEGER DEFAULT 0,
    upc             VARCHAR(20),
    ean             VARCHAR(20),
    weight          DECIMAL(10,3),
    length          DECIMAL(10,2),
    width           DECIMAL(10,2),
    height          DECIMAL(10,2),
    status          VARCHAR(20) DEFAULT 'active',
    created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_skus_product ON skus(product_id);
CREATE INDEX idx_skus_sku ON skus(sku);
CREATE INDEX idx_skus_status ON skus(status);
```

#### 5.2.4 titles（标题表）

```sql
CREATE TABLE titles (
    id              BIGSERIAL PRIMARY KEY,
    product_id      BIGINT REFERENCES products(id),
    content         VARCHAR(500) NOT NULL,
    language        VARCHAR(10) DEFAULT 'en',
    version         INTEGER DEFAULT 1,
    score           DECIMAL(3,1),
    keywords        JSONB,
    source          VARCHAR(20),
    is_used         BOOLEAN DEFAULT FALSE,
    created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_titles_product ON titles(product_id);
CREATE INDEX idx_titles_language ON titles(language);
```

#### 5.2.5 images（图片表）

```sql
CREATE TABLE images (
    id              BIGSERIAL PRIMARY KEY,
    sku_id          BIGINT REFERENCES skus(id),
    type            VARCHAR(20) NOT NULL,
    url             VARCHAR(500) NOT NULL,
    template_id     VARCHAR(50),
    sort_order      INTEGER DEFAULT 0,
    width           INTEGER,
    height          INTEGER,
    file_size       INTEGER,
    status          VARCHAR(20) DEFAULT 'active',
    created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_images_sku ON images(sku_id);
CREATE INDEX idx_images_type ON images(type);
```

#### 5.2.6 listings（上架记录表）

```sql
CREATE TABLE listings (
    id              BIGSERIAL PRIMARY KEY,
    sku_id          BIGINT REFERENCES skus(id),
    title_id        BIGINT REFERENCES titles(id),
    status          VARCHAR(20) DEFAULT 'draft',
    review_note     TEXT,
    reviewer_id     BIGINT,
    reviewed_at     TIMESTAMP,
    amazon_asin     VARCHAR(20),
    amazon_url      VARCHAR(500),
    published_at    TIMESTAMP,
    error_message   TEXT,
    retry_count     INTEGER DEFAULT 0,
    created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_listings_sku ON listings(sku_id);
CREATE INDEX idx_listings_status ON listings(status);
CREATE INDEX idx_listings_asin ON listings(amazon_asin);
```

#### 5.2.7 monitors（监控记录表）

```sql
CREATE TABLE monitors (
    id              BIGSERIAL PRIMARY KEY,
    sku_id          BIGINT REFERENCES skus(id),
    type            VARCHAR(20) NOT NULL,
    value           JSONB,
    threshold       JSONB,
    is_alerted      BOOLEAN DEFAULT FALSE,
    alerted_at      TIMESTAMP,
    created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_monitors_sku ON monitors(sku_id);
CREATE INDEX idx_monitors_type ON monitors(type);
CREATE INDEX idx_monitors_created ON monitors(created_at);
```

#### 5.2.8 keywords（关键词库）

```sql
CREATE TABLE keywords (
    id              BIGSERIAL PRIMARY KEY,
    word            VARCHAR(200) NOT NULL,
    search_volume   INTEGER,
    competition     VARCHAR(20),
    cpc             DECIMAL(10,2),
    category        VARCHAR(100),
    source          VARCHAR(20),
    created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_keywords_word ON keywords(word);
CREATE INDEX idx_keywords_volume ON keywords(search_volume DESC);
```

#### 5.2.9 image_templates（图片模板表）

```sql
CREATE TABLE image_templates (
    id              VARCHAR(50) PRIMARY KEY,
    name            VARCHAR(100) NOT NULL,
    type            VARCHAR(20) NOT NULL,
    category        VARCHAR(50),
    config          JSONB NOT NULL,
    preview_url     VARCHAR(500),
    is_builtin      BOOLEAN DEFAULT TRUE,
    created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_templates_type ON image_templates(type);
```

#### 5.2.10 users（用户表）

```sql
CREATE TABLE users (
    id              BIGSERIAL PRIMARY KEY,
    username        VARCHAR(50) UNIQUE NOT NULL,
    password_hash   VARCHAR(255) NOT NULL,
    email           VARCHAR(100) UNIQUE,
    role            VARCHAR(20) NOT NULL DEFAULT 'viewer',
    is_active       BOOLEAN DEFAULT TRUE,
    created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_users_role ON users(role);
```

#### 5.2.11 operation_logs（操作日志表）

```sql
CREATE TABLE operation_logs (
    id              BIGSERIAL PRIMARY KEY,
    user_id         VARCHAR(50) NOT NULL,
    action          VARCHAR(50) NOT NULL,
    resource_type   VARCHAR(100) NOT NULL,
    resource_id     VARCHAR(100),
    details         JSONB,
    ip_address      VARCHAR(50),
    user_agent      VARCHAR(500),
    created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP NOT NULL
);

CREATE INDEX ix_operation_logs_user_id ON operation_logs(user_id);
CREATE INDEX ix_operation_logs_action ON operation_logs(action);
CREATE INDEX ix_operation_logs_created_at ON operation_logs(created_at);
CREATE INDEX ix_operation_logs_user_action ON operation_logs(user_id, action);
```

#### 5.2.12 system_settings（系统设置表）

```sql
CREATE TABLE system_settings (
    id              BIGSERIAL PRIMARY KEY,
    category        VARCHAR(50) UNIQUE NOT NULL,
    data            TEXT,
    updated_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE UNIQUE INDEX idx_system_settings_category ON system_settings(category);
```

#### 5.2.13 pipelines（流水线表）

```sql
CREATE TABLE pipelines (
    id              BIGSERIAL PRIMARY KEY,
    product_id      BIGINT REFERENCES products(id),
    input_type      VARCHAR(20) NOT NULL,
    input_value     VARCHAR(500) NOT NULL,
    store_id        BIGINT REFERENCES stores(id),
    status          VARCHAR(20) DEFAULT 'pending',
    current_stage   VARCHAR(20),
    context         JSONB DEFAULT '{}',
    created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    completed_at    TIMESTAMP
);

CREATE INDEX idx_pipelines_status ON pipelines(status);
CREATE INDEX idx_pipelines_product ON pipelines(product_id);
```

#### 5.2.14 pipeline_stages（流水线阶段表）

```sql
CREATE TABLE pipeline_stages (
    id              BIGSERIAL PRIMARY KEY,
    pipeline_id     BIGINT REFERENCES pipelines(id) NOT NULL,
    stage_name      VARCHAR(20) NOT NULL,
    status          VARCHAR(20) DEFAULT 'pending',
    input_data      JSONB DEFAULT '{}',
    output_data     JSONB DEFAULT '{}',
    error_message   TEXT,
    started_at      TIMESTAMP,
    completed_at    TIMESTAMP,
    retry_count     INTEGER DEFAULT 0
);

CREATE INDEX idx_pipeline_stages_pipeline ON pipeline_stages(pipeline_id);
CREATE INDEX idx_pipeline_stages_status ON pipeline_stages(status);
```

---

## 6. API 接口设计

### 6.1 API 规范

- **基础路径**: `/api/v1`
- **认证方式**: JWT Token
- **请求格式**: JSON
- **响应格式**: JSON

### 6.2 统一响应格式

```json
{
    "code": 200,
    "message": "success",
    "data": {},
    "timestamp": 1716806400
}
```

### 6.3 核心接口列表

#### 6.3.1 商品管理

| 方法 | 路径 | 描述 |
|------|------|------|
| GET | /api/v1/products | 获取商品列表 |
| POST | /api/v1/products | 创建商品 |
| GET | /api/v1/products/{id} | 获取商品详情 |
| PUT | /api/v1/products/{id} | 更新商品 |
| DELETE | /api/v1/products/{id} | 删除商品 |
| POST | /api/v1/products/crawl | 触发采集任务 |
| GET | /api/v1/products/{id}/skus | 获取商品 SKU 列表 |

#### 6.3.2 标题管理

| 方法 | 路径 | 描述 |
|------|------|------|
| POST | /api/v1/titles/generate | AI 生成标题 |
| GET | /api/v1/titles/{product_id} | 获取标题列表 |
| PUT | /api/v1/titles/{id} | 更新标题 |
| POST | /api/v1/titles/{id}/select | 选择使用标题 |
| GET | /api/v1/titles/keywords | 获取关键词库 |

#### 6.3.3 图片管理

| 方法 | 路径 | 描述 |
|------|------|------|
| POST | /api/v1/images/generate | 批量生成图片 |
| GET | /api/v1/images/{sku_id} | 获取 SKU 图片 |
| DELETE | /api/v1/images/{id} | 删除图片 |
| GET | /api/v1/templates | 获取模板列表 |
| POST | /api/v1/templates | 上传自定义模板 |
| GET | /api/v1/templates/{id}/preview | 预览模板效果 |

#### 6.3.4 上架管理

| 方法 | 路径 | 描述 |
|------|------|------|
| POST | /api/v1/listings | 创建上架任务 |
| GET | /api/v1/listings | 获取上架列表 |
| PUT | /api/v1/listings/{id}/approve | 审核通过 |
| PUT | /api/v1/listings/{id}/reject | 审核拒绝 |
| POST | /api/v1/listings/{id}/publish | 触发上架 |
| GET | /api/v1/listings/{id}/logs | 获取操作日志 |

#### 6.3.5 监控管理

| 方法 | 路径 | 描述 |
|------|------|------|
| GET | /api/v1/monitors/dashboard | 获取监控看板数据 |
| GET | /api/v1/monitors/alerts | 获取告警列表 |
| POST | /api/v1/monitors/settings | 设置监控阈值 |
| GET | /api/v1/monitors/history/{sku_id} | 获取监控历史 |

#### 6.3.6 店铺管理

| 方法 | 路径 | 描述 |
|------|------|------|
| GET | /api/v1/stores | 获取店铺列表 |
| POST | /api/v1/stores | 添加店铺 |
| GET | /api/v1/stores/{id} | 获取店铺详情 |
| PUT | /api/v1/stores/{id} | 更新店铺配置 |
| DELETE | /api/v1/stores/{id} | 删除店铺 |
| POST | /api/v1/stores/{id}/test | 测试店铺连接 |

#### 6.3.7 用户管理

| 方法 | 路径 | 描述 |
|------|------|------|
| GET | /api/v1/users/me | 获取当前用户信息 |
| PUT | /api/v1/users/me/password | 修改密码 |
| GET | /api/v1/users | 用户列表（管理员） |
| POST | /api/v1/users | 创建用户（管理员） |
| PUT | /api/v1/users/{id} | 更新用户（管理员） |
| DELETE | /api/v1/users/{id} | 删除用户（管理员） |

#### 6.3.8 智能流水线

| 方法 | 路径 | 描述 |
|------|------|------|
| POST | /api/v1/pipeline/start | 启动流水线 |
| GET | /api/v1/pipeline/list | 列出所有流水线 |
| GET | /api/v1/pipeline/{id} | 查询流水线状态 |
| GET | /api/v1/pipeline/{id}/events | SSE 实时事件流 |
| POST | /api/v1/pipeline/{id}/approve | 审核阶段 |
| POST | /api/v1/pipeline/{id}/retry | 重试失败阶段 |
| POST | /api/v1/pipeline/{id}/cancel | 取消流水线 |

#### 6.3.9 AI 图片生成

| 方法 | 路径 | 描述 |
|------|------|------|
| POST | /api/v1/image-gen/generate | AI 生成图片（火山引擎） |
| POST | /api/v1/image-gen/product | 生成商品图片 |
| POST | /api/v1/image-gen/batch | 批量生成三类商品图片 |

#### 6.3.10 数据看板

| 方法 | 路径 | 描述 |
|------|------|------|
| GET | /api/v1/dashboard/summary | 全模块汇总数据 |
| GET | /api/v1/dashboard/recent-activity | 最近活动 |
| GET | /api/v1/dashboard/inventory-trend | 库存趋势 |
| GET | /api/v1/dashboard/category-distribution | 类目分布 |
| GET | /api/v1/dashboard/listing-status | 上架状态分布 |
| GET | /api/v1/dashboard/keyword-volume | 关键词搜索量排行 |

#### 6.3.11 CrewAI Agent

| 方法 | 路径 | 描述 |
|------|------|------|
| POST | /api/v1/crew/research | 选品调研 |
| POST | /api/v1/crew/optimize-titles | 标题优化 |
| POST | /api/v1/crew/design-images | 图片设计 |
| POST | /api/v1/crew/full-process | 完整流程 |

#### 6.3.12 浏览器/RPA 自动化

| 方法 | 路径 | 描述 |
|------|------|------|
| POST | /api/v1/browser/login | 浏览器自动登录 |
| POST | /api/v1/browser/create-listing | 浏览器自动创建 Listing |
| POST | /api/v1/rpa/login | RPA 登录 Amazon |
| POST | /api/v1/rpa/create-listing | RPA 创建 Listing |
| POST | /api/v1/rpa/upload-images | RPA 上传图片 |

#### 6.3.13 数据采集

| 方法 | 路径 | 描述 |
|------|------|------|
| POST | /api/v1/crawl/1688 | 采集 1688 商品数据 |
| POST | /api/v1/crawl/amazon | 采集 Amazon 竞品数据 |
| POST | /api/v1/crawl/test | 测试采集器 |

#### 6.3.14 合规校验

| 方法 | 路径 | 描述 |
|------|------|------|
| POST | /api/v1/validator/title | 校验标题合规性 |
| POST | /api/v1/validator/bullet-points | 校验五点描述 |
| POST | /api/v1/validator/search-terms | 校验搜索词 |
| POST | /api/v1/validator/listing | 综合校验 Listing |

#### 6.3.15 系统设置

| 方法 | 路径 | 描述 |
|------|------|------|
| GET | /api/v1/settings/{category} | 获取设置 |
| PUT | /api/v1/settings/{category} | 保存设置 |
| DELETE | /api/v1/settings/{category} | 重置设置 |
| POST | /api/v1/settings/test-ai | 测试 AI 连接 |

#### 6.3.16 操作日志

| 方法 | 路径 | 描述 |
|------|------|------|
| GET | /api/v1/audit/logs | 查询操作日志 |
| GET | /api/v1/audit/actions | 获取操作类型列表 |

#### 6.3.17 1688 登录

| 方法 | 路径 | 描述 |
|------|------|------|
| POST | /api/v1/account/login-1688 | 打开 Chrome 登录 1688 |
| POST | /api/v1/account/confirm-login-1688 | 确认登录，保存 Cookie |
| GET | /api/v1/account/status-1688 | 检查 1688 登录状态 |

---

## 7. 前端界面设计

### 7.1 设计风格

**风格**: 数据仪表盘风（类似 Grafana）

**配色方案**:
- 主色：`#3B82F6`（蓝色）
- 成功：`#10B981`（绿色）
- 警告：`#F59E0B`（橙色）
- 错误：`#EF4444`（红色）
- 背景：`#F8FAFC`（浅灰）
- 深色：`#1E293B`（深蓝灰）

**设计特点**:
- 深色/浅色主题切换
- 卡片式布局
- 数据可视化优先
- 清晰的信息层级
- 微交互动效

### 7.2 页面规划

#### 7.2.1 Dashboard（首页）

```
┌─────────────────────────────────────────────────────────────────┐
│  [Logo] Amazon Agent                    [用户] [设置] [通知]     │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  ┌─────────────┐ ┌─────────────┐ ┌─────────────┐ ┌───────────┐ │
│  │  今日新增    │ │  待审核     │ │  已上架     │ │  告警数    │ │
│  │    128      │ │     23      │ │    1,024    │ │     5     │ │
│  │  ↑ 12%      │ │  ↓ 8%      │ │  ↑ 15%     │ │  ↑ 2     │ │
│  └─────────────┘ └─────────────┘ └─────────────┘ └───────────┘ │
│                                                                 │
│  ┌─────────────────────────────┐ ┌─────────────────────────────┐ │
│  │      上架趋势图             │ │      品类分布图             │ │
│  │   📈                       │ │   🥧                       │ │
│  │   [7天] [30天] [90天]      │ │                            │ │
│  └─────────────────────────────┘ └─────────────────────────────┘ │
│                                                                 │
│  ┌─────────────────────────────┐ ┌─────────────────────────────┐ │
│  │      待办事项               │ │      最近操作               │ │
│  │   □ 审核 Listing #1024     │ │   ✓ SKU-001 上架成功       │ │
│  │   □ 处理库存预警            │ │   ⏳ SKU-002 生成图片中    │ │
│  │   □ 回复差评               │ │   ⚠ SKU-003 价格异常      │ │
│  └─────────────────────────────┘ └─────────────────────────────┘ │
└─────────────────────────────────────────────────────────────────┘
```

#### 7.2.2 核心页面清单

| 页面 | 路由 | 功能 |
|------|------|------|
| Dashboard | / | 数据概览、待办事项、快捷入口 |
| 选品中心 | /products | 采集任务、选品列表、评分排序 |
| 标题工坊 | /titles | 标题生成、版本对比、关键词分析 |
| 图片工坊 | /images | 模板选择、批量生成、预览下载 |
| 上架管理 | /listings | 审核队列、上架进度、历史记录 |
| 运营监控 | /monitors | 库存/价格/Review 实时看板 |
| 店铺管理 | /stores | 店铺列表、配置管理 |
| 系统设置 | /settings | API配置、模板管理、账号管理 |

---

## 8. 开发计划

### 8.1 里程碑规划

| 阶段 | 时间 | 交付物 | 验收标准 |
|------|------|--------|----------|
| **Phase 1** | Week 1-3 | 基础框架 + 选品采集 | 能采集 1688 数据并展示 |
| **Phase 2** | Week 4-7 | 标题工坊 + 图片工坊 | 能生成标题和图片 |
| **Phase 3** | Week 8-10 | 上架引擎 + 审核流 | 能自动上架 Listing |
| **Phase 4** | Week 11-13 | 监控 + 优化 + 上线 | 完整系统上线运行 |

### 8.2 Phase 1 详细计划（Week 1-3）

| 任务 | 负责 | 工时 | 依赖 |
|------|------|------|------|
| 项目初始化（前端脚手架） | 前端 | 2天 | 无 |
| 项目初始化（后端脚手架） | 后端 | 2天 | 无 |
| 数据库设计与迁移 | 后端 | 1天 | 无 |
| 用户认证模块 | 全栈 | 2天 | 脚手架 |
| 1688 采集模块 | 后端 | 3天 | 数据库 |
| Amazon 竞品采集 | 后端 | 2天 | 数据库 |
| 选品列表页面 | 前端 | 2天 | API |
| 选品详情页面 | 前端 | 1天 | API |
| 联调测试 | 全栈 | 2天 | 全部 |

### 8.3 人力需求

| 角色 | 人数 | 职责 |
|------|------|------|
| 前端开发 | 1-2 | React 页面开发 |
| 后端开发 | 1-2 | Python 服务开发 |
| AI 工程师 | 1 | Prompt 工程、模型调优 |
| 测试 | 1 | 功能测试、性能测试 |

---

## 9. 部署方案

### 9.1 本地部署架构

```
┌─────────────────────────────────────────────────────────────────┐
│                     本地开发/运行环境                            │
│                                                                 │
│  ┌─────────────────┐     ┌─────────────────┐                    │
│  │   前端服务       │     │   后端服务       │                    │
│  │  React + Vite   │     │  FastAPI + Uvicorn│                   │
│  │  Port: 1003     │────▶│  Port: 2001      │                    │
│  └─────────────────┘     └─────────────────┘                    │
│                                   │                             │
│           ┌───────────────────────┼───────────────────────┐     │
│           ▼                       ▼                       ▼     │
│  ┌─────────────────┐     ┌─────────────────┐     ┌───────────┐ │
│  │   PostgreSQL    │     │     Redis       │     │   MinIO   │ │
│  │   Port: 5432    │     │   Port: 6379    │     │ Port: 9000│ │
│  └─────────────────┘     └─────────────────┘     └───────────┘ │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

### 9.2 环境变量配置

```env
# 数据库
DATABASE_URL=postgresql://user:password@localhost:5432/amazon_agent
REDIS_URL=redis://localhost:6379/0

# MinIO
MINIO_ENDPOINT=localhost:9000
MINIO_ACCESS_KEY=minioadmin
MINIO_SECRET_KEY=minioadmin
MINIO_BUCKET=amazon-agent

# AI 服务
CLAUDE_API_KEY=sk-ant-xxx
OPENAI_API_KEY=sk-xxx

# 应用
APP_ENV=development
APP_DEBUG=true
SECRET_KEY=your-secret-key
JWT_SECRET=your-jwt-secret
```

### 9.3 启动脚本

**Windows (start.bat):**
```batch
@echo off
echo Starting Amazon Agent...

echo Starting PostgreSQL...
pg_ctl start

echo Starting Redis...
redis-server

echo Starting MinIO...
minio server data

echo Starting Backend...
cd project/backend
python -m uvicorn main:app --reload --port 2001

echo Starting Frontend...
cd project/frontend
npm run dev

echo All services started!
pause
```

**Linux/Mac (start.sh):**
```bash
#!/bin/bash
echo "Starting Amazon Agent..."

# 启动后端
cd project/backend
python -m uvicorn main:app --reload --port 2001 &

# 启动前端
cd project/frontend
npm run dev &

echo "All services started!"
```

---

## 10. 风险评估

### 10.1 技术风险

| 风险 | 等级 | 应对措施 |
|------|------|----------|
| Amazon 反爬/反 RPA | 高 | 使用代理 IP、模拟真实行为、添加随机延迟 |
| 1688 页面结构变更 | 中 | 采集器模块化设计、快速适配变更 |
| AI API 限流/故障 | 中 | 多模型切换、本地模型备份、重试机制 |
| 图片生成质量 | 中 | 模板优化、人工审核环节 |
| 并发性能 | 低 | 异步任务队列、数据库优化 |

### 10.2 业务风险

| 风险 | 等级 | 应对措施 |
|------|------|----------|
| Amazon 账号封禁 | 高 | 合规操作、人工审核、操作频率控制 |
| AI 内容违规 | 高 | 违禁词库、内容审核、人工复核 |
| 数据隐私 | 中 | 加密存储、访问控制、日志审计 |

### 10.3 合规提醒

1. **遵守 Amazon 服务条款**: RPA 操作需谨慎，避免触发反作弊机制
2. **广告法合规**: AI 生成内容需过滤违禁词（如 "最好"、"第一" 等）
3. **知识产权**: 确保采集的图片有合法使用权
4. **数据保护**: 用户数据加密存储，API Key 安全管理

---

## 附录

### A. 术语表

| 术语 | 说明 |
|------|------|
| ASIN | Amazon Standard Identification Number |
| BSR | Best Sellers Rank |
| FBA | Fulfillment by Amazon |
| FBM | Fulfillment by Merchant |
| UPC | Universal Product Code |
| EAN | European Article Number |
| A+ Content | Amazon 品牌增强内容 |
| Listing | Amazon 商品详情页 |
| SKU | Stock Keeping Unit |
| SPU | Standard Product Unit |

### B. 参考资料

- [Amazon SP-API 文档](https://developer-docs.amazon.com/sp-api/)
- [Amazon Listing 规范](https://sellercentral.amazon.com/help/hub/reference/G201842060)
- [1688 开放平台](https://open.1688.com/)
- [Claude API 文档](https://docs.anthropic.com/claude)
- [OpenAI API 文档](https://platform.openai.com/docs)

---

**文档版本历史**

| 版本 | 日期 | 修改人 | 修改内容 |
|------|------|--------|----------|
| v1.0.0 | 2026-05-27 | Crow5 | 初始版本 |

---

*本文档由 Crow5 智能体生成*
