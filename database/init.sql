-- =============================================
-- Amazon 跨境电商智能运营 Agent - 数据库初始化脚本
-- =============================================

-- 创建数据库
-- CREATE DATABASE amazon_agent WITH ENCODING='UTF8';

-- 使用数据库
-- \c amazon_agent;

-- 启用 UUID 扩展
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- =============================================
-- 1. 店铺表
-- =============================================
CREATE TABLE IF NOT EXISTS stores (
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

CREATE INDEX IF NOT EXISTS idx_stores_status ON stores(status);
CREATE UNIQUE INDEX IF NOT EXISTS idx_stores_seller_id ON stores(seller_id, marketplace);

COMMENT ON TABLE stores IS 'Amazon 店铺配置表';

-- =============================================
-- 2. 商品表
-- =============================================
CREATE TABLE IF NOT EXISTS products (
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

CREATE INDEX IF NOT EXISTS idx_products_store ON products(store_id);
CREATE INDEX IF NOT EXISTS idx_products_status ON products(status);
CREATE UNIQUE INDEX IF NOT EXISTS idx_products_spu ON products(spu);

COMMENT ON TABLE products IS '商品主表';

-- =============================================
-- 3. SKU 表
-- =============================================
CREATE TABLE IF NOT EXISTS skus (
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

CREATE INDEX IF NOT EXISTS idx_skus_product ON skus(product_id);
CREATE UNIQUE INDEX IF NOT EXISTS idx_skus_sku ON skus(sku);
CREATE INDEX IF NOT EXISTS idx_skus_status ON skus(status);

COMMENT ON TABLE skus IS '商品SKU变体表';

-- =============================================
-- 4. 标题表
-- =============================================
CREATE TABLE IF NOT EXISTS titles (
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

CREATE INDEX IF NOT EXISTS idx_titles_product ON titles(product_id);
CREATE INDEX IF NOT EXISTS idx_titles_language ON titles(language);
CREATE INDEX IF NOT EXISTS idx_titles_is_used ON titles(is_used);

COMMENT ON TABLE titles IS '标题版本表';

-- =============================================
-- 5. 图片表
-- =============================================
CREATE TABLE IF NOT EXISTS images (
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

CREATE INDEX IF NOT EXISTS idx_images_sku ON images(sku_id);
CREATE INDEX IF NOT EXISTS idx_images_type ON images(type);

COMMENT ON TABLE images IS '商品图片表';

-- =============================================
-- 6. 上架记录表
-- =============================================
CREATE TABLE IF NOT EXISTS listings (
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

CREATE INDEX IF NOT EXISTS idx_listings_sku ON listings(sku_id);
CREATE INDEX IF NOT EXISTS idx_listings_status ON listings(status);
CREATE INDEX IF NOT EXISTS idx_listings_asin ON listings(amazon_asin);

COMMENT ON TABLE listings IS '上架任务表';

-- =============================================
-- 7. 监控记录表
-- =============================================
CREATE TABLE IF NOT EXISTS monitors (
    id              BIGSERIAL PRIMARY KEY,
    sku_id          BIGINT REFERENCES skus(id),
    type            VARCHAR(20) NOT NULL,
    value           JSONB,
    threshold       JSONB,
    is_alerted      BOOLEAN DEFAULT FALSE,
    alerted_at      TIMESTAMP,
    created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_monitors_sku ON monitors(sku_id);
CREATE INDEX IF NOT EXISTS idx_monitors_type ON monitors(type);
CREATE INDEX IF NOT EXISTS idx_monitors_created ON monitors(created_at);

COMMENT ON TABLE monitors IS '监控数据表';

-- =============================================
-- 8. 关键词库
-- =============================================
CREATE TABLE IF NOT EXISTS keywords (
    id              BIGSERIAL PRIMARY KEY,
    word            VARCHAR(200) NOT NULL,
    search_volume   INTEGER,
    competition     VARCHAR(20),
    cpc             DECIMAL(10,2),
    category        VARCHAR(100),
    source          VARCHAR(20),
    created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_keywords_word ON keywords(word);
CREATE INDEX IF NOT EXISTS idx_keywords_volume ON keywords(search_volume DESC);

COMMENT ON TABLE keywords IS '关键词库';

-- =============================================
-- 9. 图片模板表
-- =============================================
CREATE TABLE IF NOT EXISTS image_templates (
    id              VARCHAR(50) PRIMARY KEY,
    name            VARCHAR(100) NOT NULL,
    type            VARCHAR(20) NOT NULL,
    category        VARCHAR(50),
    config          JSONB NOT NULL,
    preview_url     VARCHAR(500),
    is_builtin      BOOLEAN DEFAULT TRUE,
    created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_templates_type ON image_templates(type);

COMMENT ON TABLE image_templates IS '图片模板表';

-- =============================================
-- 10. 任务日志表
-- =============================================
CREATE TABLE IF NOT EXISTS task_logs (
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

CREATE INDEX IF NOT EXISTS idx_task_logs_task_id ON task_logs(task_id);
CREATE INDEX IF NOT EXISTS idx_task_logs_status ON task_logs(status);
CREATE INDEX IF NOT EXISTS idx_task_logs_created ON task_logs(created_at);

COMMENT ON TABLE task_logs IS '异步任务日志表';

-- =============================================
-- 插入默认图片模板
-- =============================================
INSERT INTO image_templates (id, name, type, category, config, is_builtin) VALUES
('main_white_bg_001', '纯白底主图', 'main', '家居', '{"size":{"width":2000,"height":2000},"background":"#FFFFFF","layers":[{"type":"product","position":{"x":200,"y":200},"size":{"width":1600,"height":1600},"fit":"contain"}]}', true),
('main_shadow_001', '白底阴影主图', 'main', '通用', '{"size":{"width":2000,"height":2000},"background":"#FFFFFF","shadow":true}', true),
('scene_kitchen_001', '厨房场景图', 'scene', '家居', '{"size":{"width":2000,"height":2000},"background":"kitchen_modern.jpg"}', true),
('scene_living_001', '客厅场景图', 'scene', '家居', '{"size":{"width":2000,"height":2000},"background":"living_room.jpg"}', true),
('info_feature_001', '卖点高亮图', 'info', '通用', '{"size":{"width":2000,"height":2000},"max_points":5,"icon_style":"circle"}', true),
('info_comparison_001', '对比图表', 'info', '通用', '{"size":{"width":2000,"height":2000},"columns":3}', true),
('size_table_001', '尺寸表格图', 'size', '通用', '{"size":{"width":2000,"height":2000},"style":"table"}', true),
('size_visual_001', '可视化尺寸图', 'size', '通用', '{"size":{"width":2000,"height":2000},"style":"visual"}', true);

-- =============================================
-- 完成
-- =============================================
SELECT 'Database initialization completed!' AS status;
