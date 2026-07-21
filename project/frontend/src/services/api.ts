import axios, { AxiosRequestConfig, CancelTokenSource, AxiosError } from 'axios'
import { getHolderMessage, getHolderNotification } from '../utils/antdHolder'
import { parseBackendError, logError, shouldRetry, delay, ErrorContext } from '../utils/errorHandler'

// ─── Shared API Types ─────────────────────────────────────────────────────────

/** Standard paginated list query params */
export interface PaginationParams {
  page?: number
  page_size?: number
}

/** Standard paginated list response data */
export interface PaginatedResponse<T> {
  items: T[]
  total: number
  page: number
  page_size: number
  pages: number
}

/** Store create/update payload */
export interface StorePayload {
  name: string
  marketplace: string
  seller_id: string
  api_key?: string
  api_secret?: string
  refresh_token?: string
}

/** Product list query params */
export interface ProductListParams extends PaginationParams {
  status?: string
  category?: string
  keyword?: string
}

/** Product create payload */
export interface ProductPayload {
  title_cn: string
  title_en?: string
  category: string
  sub_category?: string
  brand?: string
  description?: string
  selling_points?: string[]
  source_url?: string
  source_platform?: string
  store_id?: number
}

/** Listing list query params */
export interface ListingListParams extends PaginationParams {
  status?: string
  store_id?: number
}

/** Listing review request */
export interface ListingReviewPayload {
  note?: string
}

/** Title generation request */
export interface TitleGenerateParams {
  product_id: number
  product_type: string
  selling_points: string[]
  target_keywords: string[]
  language?: string
  count?: number
}

/** Title update payload */
export interface TitleUpdatePayload {
  content: string
}

/** Keyword list query params */
export interface KeywordListParams extends PaginationParams {
  category?: string
}

/** Keyword create payload */
export interface KeywordPayload {
  keyword: string
  category?: string
  search_volume?: number
  competition?: string
}

/** Alert list query params */
export interface AlertListParams {
  type?: string
  status?: string
  limit?: number
}

export interface CompetitorAnalysisRequest {
  source_url: string
  asin?: string
  sku?: string
  competitor_limit?: number
}

export interface CompetitorProduct {
  asin: string
  sku?: string | null
  title: string
  url: string
  brand?: string | null
  image?: string | null
  price?: number | null
  currency?: string | null
  rating?: number | null
  review_count?: number | null
  bsr?: number | null
  bullet_points: string[]
  similarity_score?: number
}

export interface CompetitorAnalysisDimensions {
  pricing: {
    source_price: number | null
    average_competitor_price: number | null
    min_competitor_price: number | null
    max_competitor_price: number | null
    source_vs_average_pct: number | null
  }
  ratings: {
    source_rating: number | null
    average_competitor_rating: number | null
    highest_competitor_rating: number | null
    source_vs_average: number | null
  }
  reviews: {
    source_review_count: number | null
    average_competitor_reviews: number | null
    max_competitor_reviews: number | null
    source_vs_average_pct: number | null
  }
  ranking: {
    source_bsr: number | null
    best_competitor_bsr: number | null
    average_competitor_bsr: number | null
    source_vs_best: number | null
  }
  content: {
    source_title_length: number
    average_competitor_title_length: number
    source_bullet_count: number
    average_competitor_bullet_count: number
  }
}

export interface CompetitorAnalysisData {
  source_product: CompetitorProduct
  competitor_pool: Array<CompetitorProduct & { similarity_score: number }>
  summary: {
    competitor_count: number
    average_price: number | null
    min_price: number | null
    max_price: number | null
    average_rating: number | null
    total_reviews: number
    best_bsr: number | null
  }
  dimensions: CompetitorAnalysisDimensions
  executive_summary: string
  opportunities: string[]
  risks: string[]
  recommendations: string[]
  metadata: {
    source: 'pangolinfo'
    query_keywords: string[]
    generated_by: 'llm' | 'deterministic_fallback'
    llm_provider: string
    warnings: string[]
    competitor_limit: number
  }
}

export interface CompetitorAnalysisResponse {
  code: number
  message: string
  data: CompetitorAnalysisData
  timestamp?: string
}

const api = axios.create({
  baseURL: '/api/v1',
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json',
  },
})

// --- Request cache (GET only, 5s TTL) ---
interface CacheEntry {
  data: any
  expiry: number
}
const requestCache = new Map<string, CacheEntry>()
const CACHE_TTL = 5000 // 5 seconds

function getCacheKey(config: AxiosRequestConfig): string {
  const { url, params } = config
  return `${url}?${JSON.stringify(params || {})}`
}

// --- Cancel token registry ---
const cancelTokens = new Map<string, CancelTokenSource>()

export function cancelRequest(requestId: string) {
  const source = cancelTokens.get(requestId)
  if (source) {
    source.cancel(`Request ${requestId} cancelled by user`)
    cancelTokens.delete(requestId)
  }
}

export function cancelAllRequests() {
  cancelTokens.forEach((source, id) => {
    source.cancel(`Request ${id} cancelled by user`)
  })
  cancelTokens.clear()
}

export function createCancelToken(requestId: string): CancelTokenSource {
  cancelRequest(requestId)
  const source = axios.CancelToken.source()
  cancelTokens.set(requestId, source)
  return source
}

export function clearRequestCache() {
  requestCache.clear()
}

// 请求拦截器 - 加入 token
api.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem('token')
    if (token) {
      config.headers.Authorization = `Bearer ${token}`
    }
    return config
  },
  (error) => {
    return Promise.reject(error)
  }
)

// --- Token refresh ---
let isRefreshing = false
let refreshQueue: Array<{ resolve: (token: string) => void; reject: (error: any) => void }> = []

function processQueue(error: any, token: string | null) {
  refreshQueue.forEach((prom) => {
    if (error) {
      prom.reject(error)
    } else {
      prom.resolve(token!)
    }
  })
  refreshQueue = []
}

export async function refreshToken(): Promise<string> {
  const refresh = localStorage.getItem('refresh_token')
  if (!refresh) {
    throw new Error('No refresh token available')
  }
  const response = await axios.post('/api/v1/auth/refresh', { refresh_token: refresh })
  const data = response.data?.data ?? response.data
  if (!data?.access_token) {
    throw new Error('Refresh response did not include an access token')
  }
  localStorage.setItem('token', data.access_token)
  if (data.refresh_token) {
    localStorage.setItem('refresh_token', data.refresh_token)
  }
  return data.access_token
}

// 响应拦截器 - 缓存 + 去重 + 错误处理
api.interceptors.response.use(
  (response) => {
    if (response.config.method === 'get') {
      const cacheKey = getCacheKey(response.config)
      requestCache.set(cacheKey, {
        data: response.data,
        expiry: Date.now() + CACHE_TTL,
      })
    }
    return response.data
  },
  async (error: AxiosError) => {
    const config = error.config as any
    const errorContext: ErrorContext = {
      action: config?.url || 'unknown',
      page: window.location.pathname,
    }

    const parsed = parseBackendError(error)
    logError(error, errorContext)

    if (error.response && shouldRetry(error.response.status, config?.__retryCount || 0, 1)) {
      config.__retryCount = (config?.__retryCount || 0) + 1
      await delay(2000)
      return api.request(config)
    }

    if (error.response) {
      const { status } = error.response
      switch (status) {
        case 401: {
          const originalConfig = error.config as any
          const url = originalConfig?.url || ''

          // 登录/刷新接口的 401 直接抛出，不触发重定向
          if (url.includes('/auth/login') || url.includes('/auth/refresh')) {
            break
          }

          const refreshTokenValue = localStorage.getItem('refresh_token')

          if (refreshTokenValue && !originalConfig.__isRetryRequest && !url.includes('/auth/refresh')) {
            if (isRefreshing) {
              return new Promise((resolve, reject) => {
                refreshQueue.push({ resolve, reject })
              }).then((token) => {
                originalConfig.headers.Authorization = `Bearer ${token}`
                return api.request(originalConfig)
              })
            }

            isRefreshing = true
            originalConfig.__isRetryRequest = true

            try {
              const newToken = await refreshToken()
              processQueue(null, newToken)
              originalConfig.headers.Authorization = `Bearer ${newToken}`
              return api.request(originalConfig)
            } catch (refreshError) {
              processQueue(refreshError, null)
              localStorage.removeItem('token')
              localStorage.removeItem('refresh_token')
              getHolderNotification().warning({
                message: '登录已过期',
                description: '请重新登录',
                duration: 3,
              })
              window.location.href = '/login'
            } finally {
              isRefreshing = false
            }
          } else {
            localStorage.removeItem('token')
            localStorage.removeItem('refresh_token')
            getHolderNotification().warning({
              message: '登录已过期',
              description: parsed.message,
              duration: 3,
            })
            window.location.href = '/login'
          }
          break
        }
        case 403:
          getHolderNotification().error({
            message: '权限不足',
            description: parsed.message,
            duration: 4,
          })
          break
        case 404:
          getHolderNotification().error({
            message: '资源不存在',
            description: parsed.message,
            duration: 4,
          })
          break
        case 422:
          if (!parsed.fieldErrors) {
            getHolderNotification().error({
              message: '数据验证失败',
              description: parsed.message,
              duration: 4,
            })
          }
          break
        case 500:
          getHolderNotification().error({
            message: '服务器错误',
            description: parsed.message,
            duration: 5,
          })
          break
        case 502:
        case 503:
        case 504:
          getHolderNotification().error({
            message: '服务不可用',
            description: parsed.message,
            duration: 5,
          })
          break
        default:
          getHolderMessage().error(parsed.message)
      }
    } else {
      getHolderNotification().error({
        message: '网络错误',
        description: parsed.message,
        duration: 5,
      })
    }

    ;(error as any).parsedError = parsed
    return Promise.reject(error)
  }
)

// 店铺 API
export const storeApi = {
  getList: () => api.get('/stores'),
  create: (data: StorePayload) => api.post('/stores', data),
  update: (id: number, data: Partial<StorePayload>) => api.put(`/stores/${id}`, data),
  delete: (id: number) => api.delete(`/stores/${id}`),
  test: (id: number) => api.post(`/stores/${id}/test`),
}

// 商品 API
export const productApi = {
  getList: (params?: ProductListParams) => api.get('/products', { params }),
  create: (data: ProductPayload) => api.post('/products', data),
  update: (id: number, data: Partial<ProductPayload>) => api.put(`/products/${id}`, data),
  delete: (id: number) => api.delete(`/products/${id}`),
  export: (params?: { status?: string; category?: string }) =>
    api.get('/products/export', { params, responseType: 'blob' }),
  importPreview: (file: File) => {
    const formData = new FormData()
    formData.append('file', file)
    return api.post('/products/import/preview', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    })
  },
  import: (file: File) => {
    const formData = new FormData()
    formData.append('file', file)
    return api.post('/products/import', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    })
  },
}

// 关键词 API
export const keywordApi = {
  getList: (params?: KeywordListParams) => api.get('/keywords', { params }),
  create: (data: KeywordPayload) => api.post('/keywords', data),
  delete: (id: number) => api.delete(`/keywords/${id}`),
  export: (params?: { category?: string }) =>
    api.get('/keywords/export', { params, responseType: 'blob' }),
  importPreview: (file: File) => {
    const formData = new FormData()
    formData.append('file', file)
    return api.post('/keywords/import/preview', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    })
  },
  import: (file: File) => {
    const formData = new FormData()
    formData.append('file', file)
    return api.post('/keywords/import', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    })
  },
}

// 标题 API
export const titleApi = {
  generate: (data: TitleGenerateParams) => api.post('/titles/generate', data),
  getList: (productId: number) => api.get(`/titles/${productId}`),
  update: (id: number, data: TitleUpdatePayload) => api.put(`/titles/${id}`, data),
  select: (id: number) => api.post(`/titles/${id}/select`),
}

// 图片 API
export const imageApi = {
  getList: (skuId: number) => api.get(`/images/${skuId}`),
  delete: (id: number) => api.delete(`/images/${id}`),
  getTemplates: (params?: { type?: string }) => api.get('/images/templates/list', { params }),
}

// 上架 API
export const listingApi = {
  getList: (params?: ListingListParams) => api.get('/listings', { params }),
  getDetail: (id: number) => api.get(`/listings/${id}`),
  create: (data: { sku_id: number; title_id?: number }) => api.post('/listings', data),
  approve: (id: number, data?: ListingReviewPayload) => api.put(`/listings/${id}/approve`, data),
  reject: (id: number, data?: ListingReviewPayload) => api.put(`/listings/${id}/reject`, data),
  publish: (id: number) => api.post(`/listings/${id}/publish`),
  export: (params?: { status?: string }) =>
    api.get('/listings/export', { params, responseType: 'blob' }),
}

// 监控 API
export const monitorApi = {
  getDashboard: () => api.get('/monitors/dashboard'),
  getAlerts: (params?: AlertListParams) => api.get('/monitors/alerts', { params }),
  setSettings: (data: { sku_id: number; type: string; threshold: Record<string, number> }) =>
    api.post('/monitors/settings', data),
  getHistory: (skuId: number) => api.get(`/monitors/history/${skuId}`),
  acknowledgeAlert: (alertId: number) => api.post(`/monitors/alerts/${alertId}/acknowledge`),
  dismissAlert: (alertId: number) => api.post(`/monitors/alerts/${alertId}/dismiss`),
  escalateAlert: (alertId: number) => api.post(`/monitors/alerts/${alertId}/escalate`),
  export: (params?: { type?: string; status?: string }) =>
    api.get('/monitors/export', { params, responseType: 'blob' }),
}

// Dashboard 看板 API
export const dashboardApi = {
  getSummary: () => api.get('/dashboard/summary'),
  getInventoryTrend: (days: number = 7) => api.get('/dashboard/inventory-trend', { params: { days } }),
  getCategoryDistribution: () => api.get('/dashboard/category-distribution'),
  getListingStatus: () => api.get('/dashboard/listing-status'),
  getRecentActivity: (limit: number = 10) => api.get('/dashboard/recent-activity', { params: { limit } }),
  getKeywordVolume: (limit: number = 10) => api.get('/dashboard/keyword-volume', { params: { limit } }),
}

// CrewAI API
export const crewApi = {
  research: (data: { keyword: string; store_id?: number }) => api.post('/crew/research', data),
  optimizeTitles: (data: { product_id: number; title_ids?: number[] }) => api.post('/crew/optimize-titles', data),
  designImages: (data: { product_id: number; image_types?: string[] }) => api.post('/crew/design-images', data),
  fullProcess: (data: { keyword: string; store_id?: number }) => api.post('/crew/full-process', data),
}

// 浏览器自动化 API
export const browserApi = {
  login: (data: { store_id: number; email: string; password: string }) => api.post('/browser/login', data),
  createListing: (data: { store_id: number; asin: string; listing_data: Record<string, unknown> }) =>
    api.post('/browser/create-listing', data),
  publish: (data: { store_id: number; asin: string }) => api.post('/browser/publish', data),
  getStatus: (asin: string) => api.get(`/browser/status/${asin}`),
}

export interface ImageGenerationResponse<T> {
  code: number
  message: string
  data: T
  timestamp: number
}

export interface PromptImageRequest {
  prompt: string
  negative_prompt?: string
  width?: number
  height?: number
  num_images?: number
}

export interface PromptImageResult {
  images: string[]
  count: number
}

export interface ImageSuiteRequest {
  product_name: string
  product_type: string
  image_types: string[]
  counts?: Record<string, number>
  color?: string
  style?: string
  scene?: string
  marketplace?: string
  language?: string
  product_brief?: string
  negative_prompt?: string
  features?: string[]
  max_retries?: number
}

export interface ImageSuiteModuleResult {
  type: string
  status: 'success' | 'failed'
  image_path: string
  images: string[]
  prompt: string
  width?: number
  height?: number
  requested_count: number
  attempts: number
  error?: string
  validation: {
    passed: boolean
    issues: ImageSuiteQualityMessage[]
  }
}

export interface ImageSuiteQualityMessage {
  type: string
  code: string
  message: string
}

export type ImageSuiteNode = 'normalize' | 'compose' | 'generate' | 'validate' | 'finalize'

export interface ImageSuitePlan {
  type: string
  prompt: string
  width: number
  height: number
  count: number
}

export interface ImageSuiteTraceEvent {
  node: ImageSuiteNode
  status: 'success' | 'failed' | 'completed' | 'partial'
  message: string
  type?: string
  attempt?: number
  issues?: ImageSuiteQualityMessage[]
  will_retry?: boolean
}

export interface ImageSuiteResult {
  status: 'completed' | 'partial' | 'failed'
  images: Record<string, ImageSuiteModuleResult>
  count: number
  module_count: number
  plans: ImageSuitePlan[]
  steps: ImageSuiteNode[]
  trace: ImageSuiteTraceEvent[]
  engine: 'langgraph'
  quality: {
    passed: boolean
    issues: ImageSuiteQualityMessage[]
    warnings: ImageSuiteQualityMessage[]
  }
  error?: string | null
}

// AI 图片生成 API
export const imageGenApi = {
  generateFromPrompt: (data: PromptImageRequest) =>
    api.post<unknown, ImageGenerationResponse<PromptImageResult>, PromptImageRequest>(
      '/image-gen/generate',
      data,
      { timeout: 1200000 },
    ),

  generateSuite: (data: ImageSuiteRequest) =>
    api.post<unknown, ImageGenerationResponse<ImageSuiteResult>, ImageSuiteRequest>(
      '/image-gen/agent',
      data,
      { timeout: 1200000 },
    ),
}

// 采集 API
export const crawlApi = {
  crawl1688: (data: { urls: string[]; store_id: number }) =>
    api.post('/crawl/1688', data),

  crawlAmazon: (data: { asin_list: string[]; category?: string }) =>
    api.post('/crawl/amazon', data),

  testCrawler: () => api.post('/crawl/test'),
}

// RPA 自动化 API
export const rpaApi = {
  login: (data: { store_id: number; email: string; password: string }) =>
    api.post('/rpa/login', data),

  createListing: (data: {
    store_id: number
    title: string
    brand: string
    price: number
    bullet_points?: string[]
    description?: string
    images?: string[]
    category?: string
  }) => api.post('/rpa/create-listing', data),

  uploadImages: (asin: string, images: string[]) =>
    api.post('/rpa/upload-images', null, { params: { asin }, data: images }),

  getStatus: (asin: string) => api.get(`/rpa/status/${asin}`),
}

// 流水线 API
export const pipelineApi = {
  start: (data: { input_type: string; input_value: string; store_id: number }) =>
    api.post('/pipeline/start', data),

  get: (id: number) => api.get(`/pipeline/${id}`),

  approve: (id: number, data: { stage_name: string; approved: boolean; feedback?: string; selected_title_id?: number }) =>
    api.post(`/pipeline/${id}/approve`, data),

  retry: (id: number, data: { stage_name: string }) =>
    api.post(`/pipeline/${id}/retry`, data),

  cancel: (id: number) => api.post(`/pipeline/${id}/cancel`),

  list: () => api.get('/pipeline/list'),
}

// 1688 登录 API
export const auth1688Api = {
  login: () => api.post('/account/login-1688'),
  confirm: () => api.post('/account/confirm-login-1688'),
  status: () => api.get('/account/status-1688'),
}

// 系统设置 API
export const settingsApi = {
  get: (category: string) => api.get(`/settings/${category}`),
  save: (category: string, data: Record<string, unknown>) => api.put(`/settings/${category}`, { data }),
  reset: (category: string) => api.delete(`/settings/${category}`),
  testAi: (data: { provider: string; api_key: string; api_base?: string }) =>
    api.post('/settings/test-ai', data),
}

// 操作日志审计 API
export const auditApi = {
  getLogs: (params?: {
    user_id?: string
    action?: string
    resource_type?: string
    start_date?: string
    end_date?: string
    page?: number
    page_size?: number
  }) => api.get('/audit/logs', { params }),
  getActionTypes: () => api.get('/audit/actions'),
}

// 用户管理 API
export const userApi = {
  getList: (params?: { page?: number; page_size?: number }) =>
    api.get('/users', { params }),
  create: (data: { username: string; password: string; email?: string; role: string }) =>
    api.post('/users', data),
  update: (id: number, data: { email?: string; role?: string; is_active?: boolean }) =>
    api.put(`/users/${id}`, data),
  delete: (id: number) => api.delete(`/users/${id}`),
  getMe: () => api.get('/users/me'),
  changePassword: (data: { old_password: string; new_password: string }) =>
    api.put('/users/me/password', data),
}

// 系统健康 & 性能指标 API（直接调用后端 /health 和 /api/v1/metrics）
export const systemApi = {
  getHealth: () => axios.get('/health').then(r => r.data),
  getMetrics: () => api.get('/metrics'),
}

export const competitorAnalysisApi = {
  analyze: (data: CompetitorAnalysisRequest) =>
    api.post<CompetitorAnalysisResponse, CompetitorAnalysisResponse, CompetitorAnalysisRequest>(
      '/competitor-analysis/analyze',
      data,
      { timeout: 120000 },
    ),
}

export default api
