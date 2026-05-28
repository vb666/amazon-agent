import { useEffect, useRef, useCallback, useState } from 'react'

export type WSStatus = 'connecting' | 'connected' | 'disconnected' | 'error'

export interface WSMessage {
  type: string
  data: any
  timestamp?: string
}

interface UseWebSocketOptions {
  /** 消息类型回调映射 */
  onMessage?: Record<string, (data: any, raw: WSMessage) => void>
  /** 连接成功回调 */
  onOpen?: () => void
  /** 连接关闭回调 */
  onClose?: () => void
  /** 是否自动连接 (默认 true) */
  autoConnect?: boolean
  /** 最大重连次数 (默认 5) */
  maxRetries?: number
  /** 基础重连延迟 ms (默认 2000) */
  retryBaseDelay?: number
}

const MAX_RETRIES_DEFAULT = 5
const RETRY_BASE_DELAY_DEFAULT = 2000
const PING_INTERVAL = 30000 // 30s heartbeat

export function useWebSocket(options: UseWebSocketOptions = {}) {
  const {
    onMessage,
    onOpen,
    onClose,
    autoConnect = true,
    maxRetries = MAX_RETRIES_DEFAULT,
    retryBaseDelay = RETRY_BASE_DELAY_DEFAULT,
  } = options

  const [status, setStatus] = useState<WSStatus>('disconnected')
  const wsRef = useRef<WebSocket | null>(null)
  const retryCountRef = useRef(0)
  const retryTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null)
  const pingTimerRef = useRef<ReturnType<typeof setInterval> | null>(null)
  const reconnectingRef = useRef(false)
  const mountedRef = useRef(true)

  // Store latest callbacks in refs to avoid stale closures
  const onMessageRef = useRef(onMessage)
  onMessageRef.current = onMessage
  const onOpenRef = useRef(onOpen)
  onOpenRef.current = onOpen
  const onCloseRef = useRef(onClose)
  onCloseRef.current = onClose

  const clearTimers = useCallback(() => {
    if (retryTimerRef.current) {
      clearTimeout(retryTimerRef.current)
      retryTimerRef.current = null
    }
    if (pingTimerRef.current) {
      clearInterval(pingTimerRef.current)
      pingTimerRef.current = null
    }
  }, [])

  const getWsUrl = useCallback(() => {
    const token = localStorage.getItem('token')
    if (!token) return null
    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:'
    return `${protocol}//${window.location.host}/api/v1/ws?token=${encodeURIComponent(token)}`
  }, [])

  const startPing = useCallback(() => {
    clearTimers()
    pingTimerRef.current = setInterval(() => {
      if (wsRef.current?.readyState === WebSocket.OPEN) {
        wsRef.current.send(JSON.stringify({ type: 'ping' }))
      }
    }, PING_INTERVAL)
  }, [clearTimers])

  const connect = useCallback(() => {
    if (!mountedRef.current) return

    const url = getWsUrl()
    if (!url) {
      setStatus('error')
      return
    }

    // Prevent duplicate connections
    if (wsRef.current?.readyState === WebSocket.OPEN || wsRef.current?.readyState === WebSocket.CONNECTING) {
      return
    }

    setStatus('connecting')
    const ws = new WebSocket(url)
    wsRef.current = ws

    ws.onopen = () => {
      if (!mountedRef.current) return
      setStatus('connected')
      retryCountRef.current = 0
      reconnectingRef.current = false
      startPing()
      onOpenRef.current?.()
    }

    ws.onmessage = (event) => {
      if (!mountedRef.current) return
      try {
        const msg: WSMessage = JSON.parse(event.data)

        // Ignore pong responses
        if (msg.type === 'pong') return

        // Route to specific handler
        const handlers = onMessageRef.current
        if (handlers && msg.type in handlers) {
          handlers[msg.type](msg.data, msg)
        }
      } catch (e) {
        console.error('WebSocket message parse error:', e)
      }
    }

    ws.onclose = () => {
      if (!mountedRef.current) return
      setStatus('disconnected')
      clearTimers()
      onCloseRef.current?.()
      scheduleReconnect()
    }

    ws.onerror = () => {
      if (!mountedRef.current) return
      setStatus('error')
      ws.close()
    }
  }, [getWsUrl, startPing, clearTimers])

  const scheduleReconnect = useCallback(() => {
    if (!mountedRef.current || reconnectingRef.current) return
    if (retryCountRef.current >= maxRetries) {
      console.warn(`WebSocket: 已达到最大重连次数 (${maxRetries})`)
      return
    }

    reconnectingRef.current = true
    retryCountRef.current += 1
    const delay = retryBaseDelay * Math.pow(2, retryCountRef.current - 1)
    console.warn(`WebSocket: ${Math.round(delay / 1000)}秒后重连 (${retryCountRef.current}/${maxRetries})`)

    retryTimerRef.current = setTimeout(() => {
      reconnectingRef.current = false
      if (mountedRef.current) {
        connect()
      }
    }, delay)
  }, [maxRetries, retryBaseDelay, connect])

  const disconnect = useCallback(() => {
    clearTimers()
    retryCountRef.current = maxRetries // Prevent reconnect
    if (wsRef.current) {
      wsRef.current.close()
      wsRef.current = null
    }
    setStatus('disconnected')
  }, [clearTimers, maxRetries])

  const send = useCallback((msg: Record<string, any>) => {
    if (wsRef.current?.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify(msg))
    }
  }, [])

  // Connect on mount if autoConnect
  useEffect(() => {
    mountedRef.current = true
    if (autoConnect) {
      connect()
    }
    return () => {
      mountedRef.current = false
      disconnect()
    }
  }, [autoConnect]) // eslint-disable-line react-hooks/exhaustive-deps

  return {
    status,
    connect,
    disconnect,
    send,
    isConnected: status === 'connected',
  }
}
