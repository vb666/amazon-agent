# API Endpoints Reference

> Amazon 跨境电商智能运营 Agent - RESTful API 说明

---

## 概述

- **Base URL**: `http://localhost:2001/api/v1`
- **认证方式**: Bearer Token (JWT)
- **请求格式**: application/json
- **响应格式**: application/json
- **Swagger 文档**: http://localhost:2001/docs
- **ReDoc 文档**: http://localhost:2001/redoc

## 统一响应格式

```json
{ "code": 200, "message": "success", "data": { ... } }
```

分页响应:

```json
{
    "code": 200,
    "data": {
        "items": [],
        "total": 100,
        "page": 1,
        "page_size": 20,
        "pages": 5
    }
}
```

---

## 1. 认证 `/api/v1/auth`

| Method | Path | Description |
|--------|------|-------------|
| POST | `/login` | 用户登录，返回 access_token + refresh_token |
| POST | `/refresh` | 刷新访问令牌 |
| POST | `/change-password` | 修改当前用户密码 |
| GET | `/me` | 获取当前用户信息 |

**POST /login**

```json
// Body
{ "username": "admin", "password": "admin123" }

// Response
{
  "code": 200,
  "data": {
    "access_token": "eyJ...",
    "refresh_token": "eyJ...",
    "token_type": "bearer",
    "expires_in": 86400,
    "must_change_password": false
  }
}
```

---

## 2. 用户管理 `/api/v1/users`

| Method | Path | Description | Role |
|--------|------|-------------|------|
| GET | `/me` | 获取当前用户信息 | any |
| PUT | `/me/password` | 修改密码 | any |
| GET | `/` | 用户列表（分页） | admin |
| POST | `/` | 创建用户 | admin |
| PUT | `/{user_id}` | 更新用户 | admin |
| DELETE | `/{user_id}` | 删除用户 | admin |

**POST /**

```json
// Body
{ "username": "op1", "password": "pass123", "role": "operator", "email": "op1@example.com" }

// Response
{ "code": 200, "data": { "id": 2, "username": "op1", "role": "operator", ... } }
```

---

## 3. 店铺管理 `/api/v1/stores`

| Method | Path | Description |
|--------|------|-------------|
| GET | `/` | 获取店铺列表 |
| POST | `/` | 创建店铺 |
| GET | `/{store_id}` | 获取店铺详情 |
| PUT | `/{store_id}` | 更新店铺 |
| DELETE | `/{store_id}` | 删除店铺 |
| POST | `/{store_id}/test` | 测试店铺连接 |

**POST /**

```json
// Body
{ "name": "US Store", "seller_id": "A1B2C3", "marketplace": "US", "region": "NA" }

// Response
{ "code": 200, "data": { "id": 1, "name": "US Store", ... } }
```

---

## 4. 商品管理 `/api/v1/products`

| Method | Path | Description | Role |
|--------|------|-------------|------|
| GET | `/` | 商品列表（分页、筛选） | any |
| POST | `/` | 创建商品 | admin/operator |
| GET | `/export` | 导出 CSV | any |
| GET | `/{product_id}` | 商品详情 | any |
| PUT | `/{product_id}` | 更新商品 | admin/operator |
| DELETE | `/{product_id}` | 删除商品 | admin/operator |
| POST | `/crawl` | 触发采集任务 | admin/operator |

**GET /**

```json
// Query: ?page=1&page_size=20&status=draft&category=Kitchen&keyword=杯子
{
  "code": 200,
  "data": {
    "items": [{ "id": 1, "spu": "SPU001", "title_cn": "...", "title_en": "...", ... }],
    "total": 100, "page": 1, "page_size": 20, "pages": 5
  }
}
```

**POST /crawl**

```json
// Body
{ "urls": ["https://1688.com/xxx"], "store_id": 1, "source": "1688" }
// Response
{ "code": 200, "data": { "task_id": "abc-123", "status": "pending" } }
```

---

## 5. 标题管理 `/api/v1/titles`

| Method | Path | Description |
|--------|------|-------------|
| POST | `/generate` | AI 生成标题（异步任务） |
| GET | `/{product_id}` | 获取商品标题列表 |
| PUT | `/{title_id}` | 更新标题 |
| POST | `/{title_id}/select` | 选用标题 |

**POST /generate**

```json
// Body
{
  "product_id": 1, "product_type": "kitchen",
  "selling_points": ["BPA-free", "dishwasher safe"],
  "target_keywords": ["water bottle", "gym"],
  "count": 5, "language": "en"
}
// Response
{ "code": 200, "data": { "task_id": "abc-123", "status": "pending" } }
```

---

## 6. 关键词管理 `/api/v1/keywords`

| Method | Path | Description |
|--------|------|-------------|
| GET | `/` | 关键词列表（分页、筛选） |
| POST | `/` | 添加关键词 |
| POST | `/import` | 批量导入关键词（CSV/Excel） |
| GET | `/import/preview` | 预览导入文件 |
| GET | `/export` | 导出关键词 CSV |
| PUT | `/{keyword_id}` | 更新关键词 |
| DELETE | `/{keyword_id}` | 删除关键词 |

---

## 7. 图片管理 `/api/v1/images`

| Method | Path | Description |
|--------|------|-------------|
| POST | `/generate` | 批量生成图片（异步任务） |
| GET | `/{sku_id}` | 获取 SKU 图片列表 |
| DELETE | `/{image_id}` | 删除图片 |
| GET | `/templates/list` | 获取图片模板列表 |
| POST | `/templates` | 创建图片模板 |

---

## 8. AI 图片生成 `/api/v1/image-gen`

| Method | Path | Description |
|--------|------|-------------|
| POST | `/generate` | AI 生成图片（火山引擎） |
| POST | `/product` | 生成商品图片（主图/场景图/信息图） |
| POST | `/batch` | 批量生成三类商品图片 |

**POST /generate**

```json
// Body
{ "prompt": "white water bottle on kitchen counter", "width": 1024, "height": 1024, "num_images": 1 }
// Response
{ "code": 200, "data": { "images": ["/static/images/file/xxx.png"], "count": 1 } }
```

---

## 9. 上架管理 `/api/v1/listings`

| Method | Path | Description | Role |
|--------|------|-------------|------|
| GET | `/` | 上架任务列表 | any |
| POST | `/` | 创建上架任务 | admin/operator |
| GET | `/export` | 导出 CSV | any |
| GET | `/{listing_id}` | 上架任务详情 | any |
| PUT | `/{listing_id}/approve` | 审核通过 | admin/operator |
| PUT | `/{listing_id}/reject` | 审核拒绝 | admin/operator |
| POST | `/{listing_id}/publish` | 触发上架 | admin/operator |

**PUT /{id}/approve**

```json
// Body
{ "note": "审核通过，可以上架" }
```

**POST /{id}/publish**

```json
// Response
{ "code": 200, "data": { "task_id": "task_jkl012", "status": "publishing" } }
```

---

## 10. 监控管理 `/api/v1/monitors`

| Method | Path | Description |
|--------|------|-------------|
| GET | `/dashboard` | 监控看板数据 |
| GET | `/export` | 导出监控数据 CSV |
| GET | `/alerts` | 告警列表 |
| POST | `/settings` | 设置监控阈值 |
| GET | `/history/{sku_id}` | 监控历史 |
| POST | `/alerts/{id}/acknowledge` | 确认告警 |
| POST | `/alerts/{id}/dismiss` | 忽略告警 |
| POST | `/alerts/{id}/escalate` | 升级告警 |

**GET /dashboard**

```json
// Response
{
  "code": 200,
  "data": {
    "summary": { "total_skus": 156, "low_stock": 12, "price_alerts": 5, "negative_reviews": 3 },
    "recent_activity": [...],
    "inventory_trend": [...],
    "category_distribution": [...],
    "listing_status_distribution": [...]
  }
}
```

---

## 11. 数据看板 `/api/v1/dashboard`

| Method | Path | Description |
|--------|------|-------------|
| GET | `/summary` | 全模块汇总数据 |
| GET | `/recent-activity` | 最近活动（跨模块） |
| GET | `/inventory-trend` | 库存趋势 |
| GET | `/category-distribution` | 类目分布 |
| GET | `/listing-status` | 上架状态分布 |
| GET | `/keyword-volume` | 关键词搜索量排行 |

**GET /summary**

```json
// Response
{
  "code": 200,
  "data": {
    "total_products": 150, "total_skus": 500, "active_listings": 80,
    "pending_reviews": 12, "low_stock_skus": 5, "price_alerts": 3, "negative_reviews": 2
  }
}
```

---

## 12. 智能流水线 `/api/v1/pipeline`

| Method | Path | Description |
|--------|------|-------------|
| POST | `/start` | 启动流水线 |
| GET | `/list` | 列出所有流水线 |
| GET | `/{pipeline_id}` | 查询流水线状态 |
| GET | `/{pipeline_id}/events` | SSE 实时事件流 |
| POST | `/{pipeline_id}/approve` | 审核阶段 |
| POST | `/{pipeline_id}/retry` | 重试失败阶段 |
| POST | `/{pipeline_id}/cancel` | 取消流水线 |

**POST /start**

```json
// Body
{ "input_type": "asin", "input_value": "B08XYZ", "store_id": 1 }
// Response
{ "code": 200, "data": { "id": 1, "status": "running", "stages": [...] } }
```

---

## 13. CrewAI Agent `/api/v1/crew`

| Method | Path | Description |
|--------|------|-------------|
| POST | `/research` | 选品调研 |
| POST | `/optimize-titles` | 标题优化 |
| POST | `/design-images` | 图片设计 |
| POST | `/full-process` | 完整流程（选品到上架） |

---

## 14. 浏览器自动化 `/api/v1/browser`

| Method | Path | Description |
|--------|------|-------------|
| POST | `/login` | 浏览器自动登录 Amazon |
| POST | `/create-listing` | 浏览器自动创建 Listing |
| POST | `/publish` | 浏览器自动发布 Listing |
| GET | `/status/{asin}` | 获取 Listing 状态 |

---

## 15. RPA 自动化 `/api/v1/rpa`

| Method | Path | Description |
|--------|------|-------------|
| POST | `/login` | RPA 登录 Amazon |
| POST | `/create-listing` | RPA 创建 Listing |
| POST | `/upload-images` | RPA 上传图片 |
| GET | `/status/{asin}` | 获取 Listing 状态 |

---

## 16. 数据采集 `/api/v1/crawl`

| Method | Path | Description |
|--------|------|-------------|
| POST | `/1688` | 采集 1688 商品数据 |
| POST | `/amazon` | 采集 Amazon 竞品数据 |
| POST | `/test` | 测试采集器 |

**POST /1688**

```json
// Body
{ "urls": ["https://detail.1688.com/offer/xxx.html"], "store_id": 1 }
// Response
{ "code": 200, "data": { "results": [...], "total": 1, "success": 1, "failed": 0 } }
```

---

## 17. 合规校验 `/api/v1/validator`

| Method | Path | Description |
|--------|------|-------------|
| POST | `/title` | 校验标题合规性 |
| POST | `/bullet-points` | 校验五点描述 |
| POST | `/search-terms` | 校验搜索词 |
| POST | `/listing` | 综合校验 Listing |

**POST /listing**

```json
// Body
{
  "title": "Premium Water Bottle BPA-Free 32oz",
  "bullets": ["BPA-free material", "Dishwasher safe", ...],
  "search_terms": "water bottle gym sports",
  "marketplace": "US"
}
// Response
{ "code": 200, "data": { "valid": true, "errors": [], "warnings": [...] } }
```

---

## 18. 1688 登录 `/api/v1/account`

| Method | Path | Description |
|--------|------|-------------|
| POST | `/login-1688` | 打开 Chrome 登录 1688 |
| POST | `/confirm-login-1688` | 确认登录，保存 Cookie |
| GET | `/status-1688` | 检查 1688 登录状态 |

---

## 19. 系统设置 `/api/v1/settings`

| Method | Path | Description | Role |
|--------|------|-------------|------|
| GET | `/{category}` | 获取设置 | admin |
| PUT | `/{category}` | 保存设置 | admin |
| DELETE | `/{category}` | 重置设置 | admin |
| POST | `/test-ai` | 测试 AI 连接 | admin |

---

## 20. 操作日志审计 `/api/v1/audit`

| Method | Path | Description |
|--------|------|-------------|
| GET | `/logs` | 查询操作日志（分页、筛选） |
| GET | `/actions` | 获取操作类型列表 |

**GET /logs**

```json
// Query: ?user_id=1&action=CREATE&start_date=2026-01-01&page=1&page_size=50
```

---

## 21. 静态文件 `/api/v1/static`

| Method | Path | Description |
|--------|------|-------------|
| GET | `/images/file/{filename}` | 获取生成的图片 |
| GET | `/images/list` | 列出所有生成的图片 |

---

## 22. 系统级接口

| Method | Path | Description |
|--------|------|-------------|
| GET | `/health` | 健康检查 |
| GET | `/api/v1/metrics` | 性能指标（仅管理员） |
| GET | `/` | 根路径（欢迎信息） |
| WS | `/ws` | WebSocket 实时通信 |

---

## 错误码

| Code | Description |
|------|-------------|
| 200 | 成功 |
| 400 | 请求参数错误 |
| 401 | 未认证 |
| 403 | 无权限 |
| 404 | 资源不存在 |
| 409 | 数据冲突（重复） |
| 413 | 请求体过大 |
| 422 | 参数验证失败 |
| 429 | 请求过于频繁 |
| 500 | 服务器内部错误 |
