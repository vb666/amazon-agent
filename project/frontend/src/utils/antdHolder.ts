/**
 * antd 静态方法 holder — 让非 React 代码（如 api.ts 拦截器）也能使用
 * App.useApp() 提供的 message / notification 实例，避免主题上下文警告。
 *
 * 用法：
 * 1. 在 App 组件内调用 useSetupAntdHolder()
 * 2. 在非 React 代码中 import { getHolderMessage, getHolderNotification } 使用
 */
import { message, notification } from 'antd'
import type { MessageInstance } from 'antd/es/message/interface'
import type { NotificationInstance } from 'antd/es/notification/interface'

let messageInstance: MessageInstance | null = null
let notificationInstance: NotificationInstance | null = null

export function setAntdHolder(msg: MessageInstance, notify: NotificationInstance) {
  messageInstance = msg
  notificationInstance = notify
}

/** 获取 message 实例 — 优先使用 App.useApp() 提供的实例 */
export function getHolderMessage(): MessageInstance {
  return messageInstance ?? message
}

/** 获取 notification 实例 — 优先使用 App.useApp() 提供的实例 */
export function getHolderNotification(): NotificationInstance {
  return notificationInstance ?? notification
}
