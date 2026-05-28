# 数据库设计文档

> Amazon 跨境电商智能运营 Agent - 数据库 Schema 定义

---

## 概述

- **数据库**: PostgreSQL 15+
- **字符集**: UTF-8
- **时区**: UTC

---

## 表结构定义

### 1. stores（店铺表）

管理 Amazon 店铺配置信息。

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

COMMENT ON TABLE stores IS 'Amazon 店铺配置表';
COMMENT ON COLUMN stores.marketplace IS '站点：US/UK/DE/JP';
COMMENT ON COLUMN stores.status IS '状态：active/inactive/suspended';
```

**索引:**
```sql
CREATE INDEX idx_stores_status ON stores(status);
CREATE UNIQUE INDEX idx_stores_seller_id ON stores(seller_id, marketplace);
```

---

### 2. products（商品表）

存储商品基础信息。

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

COMMENT ON TABLE products IS '商品主表';
COMMENT ON COLUMN products.spu IS '标准产品单元ID';
COMMENT ON COLUMN products.selling_points IS '核心卖点，JSON数组';
COMMENT ON COLUMN products.source_platform IS '来源平台：1688/alibaba/manual';
COMMENT ON COLUMN products.status IS '状态：draft/processing/ready/published';
```

**索引:**
```sql
CREATE INDEX idx_products_store ON products(store_id);
CREATE INDEX idx_products_status ON products(status);
CREATE UNIQUE INDEX idx_products_spu ON products(spu);
```

---

### 3. skus（SKU 表）

存储商品变体信息。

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

COMMENT ON TABLE skus IS '商品SKU变体表';
COMMENT ON COLUMN skus.price IS '售价（美元）';
COMMENT ON COLUMN skus.cost IS '成本（人民币）';
COMMENT ON COLUMN skus.weight IS '重量（kg）';
COMMENT ON COLUMN skus.length/width/height IS '尺寸（cm）';
```

**索引:**
```sql
CREATE INDEX idx_skus_product ON skus(product_id);
CREATE UNIQUE INDEX idx_skus_sku ON skus(sku);
CREATE INDEX idx_skus_status ON skus(status);
```

---

### 4. titles（标题表）

存储 AI 生成的标题版本。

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

COMMENT ON TABLE titles IS '标题版本表';
COMMENT ON COLUMN titles.score IS 'AI评分（1-10）';
COMMENT ON COLUMN titles.keywords IS '包含的关键词数组';
COMMENT ON COLUMN titles.source IS '生成来源：claude/gpt4/manual';
```

**索引:**
```sql
CREATE INDEX idx_titles_product ON titles(product_id);
CREATE INDEX idx_titles_language ON titles(language);
CREATE INDEX idx_titles_is_used ON titles(is_used);
```

---

### 5. images（图片表）

存储商品图片信息。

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

COMMENT ON TABLE images IS '商品图片表';
COMMENT ON COLUMN images.type IS '图片类型：main/scene/info/size/a_plus';
COMMENT ON COLUMN images.template_id IS '使用的模板ID';
```

**索引:**
```sql
CREATE INDEX idx_images_sku ON images(sku_id);
CREATE INDEX idx_images_type ON images(type);
```

---

### 6. listings（上架记录表）

管理 Listing 上架流程。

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

COMMENT ON TABLE listings IS '上架任务表';
COMMENT ON COLUMN listings.status IS '状态：draft/pending_review/approved/publishing/published/failed';
```

**索引:**
```sql
CREATE INDEX idx_listings_sku ON listings(sku_id);
CREATE INDEX idx_listings_status ON listings(status);
CREATE INDEX idx_listings_asin ON listings(amazon_asin);
```

---

### 7. monitors（监控记录表）

存储运营监控数据。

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

COMMENT ON TABLE monitors IS '监控数据表';
COMMENT ON COLUMN monitors.type IS '监控类型：inventory/price/review/bsr';
```

**索引:**
```sql
CREATE INDEX idx_monitors_sku ON monitors(sku_id);
CREATE INDEX idx_monitors_type ON monitors(type);
CREATE INDEX idx_monitors_created ON monitors(created_at);
```

---

### 8. keywords（关键词库）

存储关键词数据。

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

COMMENT ON TABLE keywords IS '关键词库';
COMMENT ON COLUMN keywords.search_volume IS '月搜索量';
COMMENT ON COLUMN keywords.competition IS '竞争度：low/medium/high';
```

**索引:**
```sql
CREATE INDEX idx_keywords_word ON keywords(word);
CREATE INDEX idx_keywords_volume ON keywords(search_volume DESC);
```

---

### 9. image_templates（图片模板表）

存储图片模板配置。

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

COMMENT ON TABLE image_templates IS '图片模板表';
COMMENT ON COLUMN image_templates.type IS '类型：main/scene/info/size/a_plus';
```

---

### 10. task_logs（任务日志表）

记录异步任务执行日志。

```sql
CREATE TABLE task_logs (
    id              BIGSERIAL PRIMARY KEY,
    task_id         VARCHAR(100) NOT NULL,
    task_type       VARCHAR(50) NOT NULL,
    status          VARCHAR(20) NOT NULL,
    params          JSONB,
    result          JSONB,
    error           TEXT,
    started_at      TIMESTAMP,
    completed_at    TIMESTAMP,
    created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

COMMENT ON TABLE task_logs IS '异步任务日志表';
```

**索引:**
```sql
CREATE INDEX idx_task_logs_task_id ON task_logs(task_id);
CREATE INDEX idx_task_logs_status ON task_logs(status);
CREATE INDEX idx_task_logs_created ON task_logs(created_at);
```

---

## 种子数据

```sql
-- 插入默认图片模板
INSERT INTO image_templates (id, name, type, category, config, is_builtin) VALUES
('main_white_bg_001', '纯白底主图', 'main', '家居', '{"size":{"width":2000,"height":2000},"background":"#FFFFFF"}', true),
('scene_kitchen_001', '厨房场景图', 'scene', '家居', '{"size":{"width":2000,"height":2000},"background":"kitchen_modern.jpg"}', true),
('info_feature_001', '卖点高亮图', 'info', '通用', '{"size":{"width":2000,"height":2000},"max_points":5}', true),
('size_table_001', '尺寸表格图', 'size', '通用', '{"size":{"width":2000,"height":2000},"style":"table"}', true);
```

---

---

### 11. users（用户表）

管理系统用户和角色权限。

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

COMMENT ON TABLE users IS '系统用户表';
COMMENT ON COLUMN users.role IS '角色：admin/operator/viewer';
COMMENT ON COLUMN users.is_active IS '是否启用';
```

**索引:**
```sql
CREATE UNIQUE INDEX idx_users_username ON users(username);
CREATE UNIQUE INDEX idx_users_email ON users(email);
CREATE INDEX idx_users_role ON users(role);
```

---

### 12. operation_logs（操作日志表）

记录用户操作用于审计追踪。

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

COMMENT ON TABLE operation_logs IS '操作日志审计表';
COMMENT ON COLUMN operation_logs.action IS '操作类型：CREATE/UPDATE/DELETE/LOGIN/LOGOUT';
COMMENT ON COLUMN operation_logs.resource_type IS '资源类型（请求路径）';
COMMENT ON COLUMN operation_logs.details IS '操作详情（JSON格式）';
```

**索引:**
```sql
CREATE INDEX ix_operation_logs_user_id ON operation_logs(user_id);
CREATE INDEX ix_operation_logs_action ON operation_logs(action);
CREATE INDEX ix_operation_logs_created_at ON operation_logs(created_at);
CREATE INDEX ix_operation_logs_user_action ON operation_logs(user_id, action);
```

---

### 13. system_settings（系统设置表）

存储可配置的系统参数。

```sql
CREATE TABLE system_settings (
    id              BIGSERIAL PRIMARY KEY,
    category        VARCHAR(50) UNIQUE NOT NULL,
    data            TEXT,
    updated_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

COMMENT ON TABLE system_settings IS '系统设置表';
COMMENT ON COLUMN system_settings.category IS '设置类别：ai/proxy/notify/monitor';
COMMENT ON COLUMN system_settings.data IS 'JSON 格式的设置数据';
```

**索引:**
```sql
CREATE UNIQUE INDEX idx_system_settings_category ON system_settings(category);
```

---

### 14. pipelines（流水线表）

管理智能流水线任务。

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

COMMENT ON TABLE pipelines IS '智能流水线主表';
COMMENT ON COLUMN pipelines.input_type IS '输入类型：keyword/url/asin';
COMMENT ON COLUMN pipelines.status IS '状态：pending/running/paused/completed/failed/cancelled';
COMMENT ON COLUMN pipelines.current_stage IS '当前阶段：research/title/image/validate/publish';
COMMENT ON COLUMN pipelines.context IS '阶段间共享数据';
```

**索引:**
```sql
CREATE INDEX idx_pipelines_status ON pipelines(status);
CREATE INDEX idx_pipelines_product ON pipelines(product_id);
CREATE INDEX idx_pipelines_store ON pipelines(store_id);
CREATE INDEX idx_pipelines_created ON pipelines(created_at);
```

---

### 15. pipeline_stages（流水线阶段表）

记录流水线各阶段的执行详情。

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

COMMENT ON TABLE pipeline_stages IS '流水线阶段表';
COMMENT ON COLUMN pipeline_stages.stage_name IS '阶段名称：research/title/image/validate/publish';
COMMENT ON COLUMN pipeline_stages.status IS '状态：pending/running/completed/failed/skipped/waiting_approval';
```

**索引:**
```sql
CREATE INDEX idx_pipeline_stages_pipeline ON pipeline_stages(pipeline_id);
CREATE INDEX idx_pipeline_stages_status ON pipeline_stages(status);
CREATE INDEX idx_pipeline_stages_name ON pipeline_stages(stage_name);
```

---

## 完整 ER 关系图

```
users (独立表，通过 user_id 关联 operation_logs)

stores 1──N products 1──N skus 1──N images
                  │       │          │
                  │       │          └──N listings
                  │       │
                  │       └──N monitors
                  │
                  └──N titles ──── listings
                  │
                  └──N pipelines 1──N pipeline_stages

stores 1──N pipelines

keywords (独立表)
image_templates (独立表)
task_logs (独立表)
operation_logs (独立表)
system_settings (独立表)
```

---

*由 Crow5 智能体生成*
