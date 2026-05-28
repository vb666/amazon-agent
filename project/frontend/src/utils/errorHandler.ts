/**
 * 统一错误处理工具
 */

import { AxiosError } from 'axios'

// 错误码映射 - 中文用户友好消息
const ERROR_MESSAGES: Record<number, string> = {
  400: '请求参数有误，请检查后重试',
  401: '登录已过期，请重新登录',
  403: '没有权限执行此操作',
  404: '请求的资源不存在',
  408: '请求超时，请稍后重试',
  409: '数据已存在，不能重复添加',
  413: '请求内容过大',
  422: '数据验证失败',
  429: '请求过于频繁，请稍后再试',
  500: '服务器内部错误，请稍后重试',
  502: '服务暂时不可用，请稍后重试',
  503: '服务维护中，请稍后重试',
  504: '服务响应超时，请稍后重试',
}

// 错误恢复建议
const ERROR_SUGGESTIONS: Record<number, string> = {
  401: '点击此处重新登录',
  403: '联系管理员获取权限',
  500: '如问题持续，请联系技术支持',
  502: '请稍后重试，或联系技术支持',
  503: '系统维护中，请稍后再试',
  504: '服务器响应较慢，请稍后重试',
}

// 网络错误消息
const NETWORK_ERROR_MESSAGES: Record<string, string> = {
  ECONNABORTED: '请求超时，请稍后重试',
  ERR_NETWORK: '网络连接失败，请检查网络',
  ERR_CANCELED: '请求已取消',
}

// 网络错误恢复建议
const NETWORK_ERROR_SUGGESTIONS: Record<string, string> = {
  ECONNABORTED: '服务器响应较慢，请稍后重试',
  ERR_NETWORK: '检查网络连接后重试',
  ERR_CANCELED: '',
}

export interface BackendError {
  code: number
  message: string
  errors?: Array<{ field: string; message: string }>
  error_id?: string
}

export interface ParsedError {
  message: string
  code: number
  fieldErrors?: Record<string, string>
  errorId?: string
  suggestion?: string
}

export interface ErrorContext {
  page?: string
  action?: string
  userId?: string
  [key: string]: any
}

/**
 * 解析后端返回的错误响应
 */
export function parseBackendError(error: AxiosError | Error): ParsedError {
  // 网络错误（无响应）
  if (!('response' in error) || !error.response) {
    const errorCode = 'code' in error ? (error as { code?: string }).code || '' : ''
    const message = NETWORK_ERROR_MESSAGES[errorCode] || '网络连接失败，请检查网络'
    const suggestion = NETWORK_ERROR_SUGGESTIONS[errorCode] || '检查网络连接后重试'
    return { message, code: 0, suggestion }
  }

  const { status, data } = error.response
  const backendError = data as BackendError

  // 解析字段级错误
  let fieldErrors: Record<string, string> | undefined
  if (backendError?.errors && Array.isArray(backendError.errors)) {
    fieldErrors = {}
    for (const err of backendError.errors) {
      if (err.field) {
        fieldErrors[err.field] = err.message
      }
    }
  }

  return {
    message: backendError?.message || ERROR_MESSAGES[status] || '操作失败，请稍后重试',
    code: backendError?.code || status,
    fieldErrors,
    errorId: backendError?.error_id,
    suggestion: ERROR_SUGGESTIONS[status],
  }
}

/**
 * 获取用户友好的错误消息
 */
export function getFriendlyMessage(code: number): string {
  return ERROR_MESSAGES[code] || '操作失败，请稍后重试'
}

/**
 * 获取错误恢复建议
 */
export function getSuggestion(code: number): string {
  return ERROR_SUGGESTIONS[code] || ''
}

/**
 * 记录错误详情
 * - 开发模式：输出到控制台
 * - 生产模式：上报关键错误到后端
 */
export function logError(error: AxiosError | Error, context?: string | ErrorContext): void {
  const contextStr = typeof context === 'string' ? context : context?.action || 'Unknown'
  const contextData = typeof context === 'object' ? context : {}

  if (import.meta.env.DEV) {
    const prefix = `[${contextStr}]`
    console.error(prefix, error)
    const axiosError = error as AxiosError
    if (axiosError?.response?.data) {
      console.error(`${prefix} Response:`, axiosError.response.data)
    }
    if (Object.keys(contextData).length > 0) {
      console.error(`${prefix} Context:`, contextData)
    }
  } else {
    // 生产环境：上报关键错误（5xx 和网络错误）
    const axiosError = error as AxiosError
    const status = axiosError?.response?.status
    if (!status || status >= 500) {
      reportError(error, contextData)
    }
  }
}

/**
 * 上报错误到后端（生产环境）
 */
async function reportError(error: AxiosError | Error, context: ErrorContext = {}): Promise<void> {
  try {
    const axiosError = error as AxiosError
    const errorInfo = {
      message: error?.message || 'Unknown error',
      code: axiosError?.code || axiosError?.response?.status || 0,
      stack: error?.stack?.substring(0, 500),
      url: window.location.href,
      userAgent: navigator.userAgent,
      timestamp: new Date().toISOString(),
      page: context.page || window.location.pathname,
      action: context.action || '',
      userId: context.userId || localStorage.getItem('userId') || '',
    }

    // 使用 sendBeacon 或 fetch 上报，不阻塞页面
    if (navigator.sendBeacon) {
      navigator.sendBeacon('/api/v1/errors/report', JSON.stringify(errorInfo))
    } else {
      fetch('/api/v1/errors/report', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(errorInfo),
        keepalive: true,
      }).catch(() => {
        // 上报失败静默处理，避免循环错误
      })
    }
  } catch {
    // 上报失败静默处理
  }
}

/**
 * 判断是否应该重试请求
 */
export function shouldRetry(status: number, retryCount: number, maxRetries: number = 1): boolean {
  return status >= 500 && retryCount < maxRetries
}

/**
 * 延迟执行
 */
export function delay(ms: number): Promise<void> {
  return new Promise(resolve => setTimeout(resolve, ms))
}

/**
 * 表单验证错误处理工具
 */
export const formErrorHandler = {
  /**
   * 将后端字段错误转换为 Ant Design Form 错误格式
   * @param fieldErrors - 后端返回的字段错误 { fieldName: errorMessage }
   * @returns Ant Design setFields 格式
   */
  toFieldErrors(fieldErrors: Record<string, string>) {
    return Object.entries(fieldErrors).map(([name, errors]) => ({
      name,
      errors: [errors],
    }))
  },

  /**
   * 获取错误字段数量
   */
  getErrorCount(fieldErrors?: Record<string, string>): number {
    return fieldErrors ? Object.keys(fieldErrors).length : 0
  },

  /**
   * 生成表单错误摘要消息
   */
  getErrorSummary(fieldErrors?: Record<string, string>): string {
    if (!fieldErrors) return ''
    const count = Object.keys(fieldErrors).length
    if (count === 0) return ''
    return `表单有 ${count} 个字段验证失败，请检查后重试`
  },

  /**
   * 高亮错误字段（设置字段状态）
   * @param form - Ant Design Form 实例
   * @param fieldErrors - 字段错误
   */
  highlightErrors(form: { setFields: (fields: Array<{ name: string; errors: string[]; status: string }>) => void }, fieldErrors: Record<string, string>) {
    if (!form || !fieldErrors) return
    const fields = Object.entries(fieldErrors).map(([name, message]) => ({
      name,
      errors: [message],
      status: 'error' as const,
    }))
    form.setFields(fields)
  },

  /**
   * 清除字段错误状态
   * @param form - Ant Design Form 实例
   * @param fieldNames - 要清除的字段名列表
   */
  clearErrors(form: { setFields: (fields: Array<{ name: string; errors: string[]; status: undefined }>) => void; resetFields: () => void }, fieldNames?: string[]) {
    if (!form) return
    if (fieldNames) {
      form.setFields(fieldNames.map(name => ({ name, errors: [], status: undefined })))
    } else {
      form.resetFields()
    }
  },
}
