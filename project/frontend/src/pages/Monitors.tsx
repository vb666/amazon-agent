import { useState, useEffect, useCallback, useRef, useMemo } from 'react'
import {
  Card, Col, Row, Statistic, Table, Tag, Typography, Spin, Button, Space,
  Modal, Form, InputNumber, Select, Input, Tabs, Badge, Tooltip,
  Switch, Slider, Empty, Descriptions, Timeline, Drawer, Checkbox,
} from 'antd'
import {
  WarningOutlined, CheckCircleOutlined,
  SettingOutlined, BellOutlined, ExportOutlined,
  EyeOutlined, RiseOutlined,
  ShopOutlined, DollarOutlined, StarOutlined, InboxOutlined,
  ThunderboltOutlined, MailOutlined,
  LinkOutlined, InfoCircleOutlined,
  SyncOutlined, ExclamationCircleOutlined,
  StopOutlined, CheckOutlined, ArrowUpOutlined,
  DashboardOutlined,
} from '@ant-design/icons'
import ReactECharts from 'echarts-for-react'
import { monitorApi, dashboardApi } from '../services/api'
import { ChartCard } from '../components/charts'
import { useWebSocket } from '../hooks/useWebSocket'
import dayjs from 'dayjs'
import { getHolderMessage } from '../utils/antdHolder'

const { Title, Text } = Typography
const { Option } = Select

// Severity color mapping
const severityColors = {
  critical: '#ff4d4f',
  warning: '#faad14',
  info: '#1890ff',
  success: '#52c41a',
}

// Alert type icons
const alertTypeIcons: Record<string, React.ReactNode> = {
  inventory: <InboxOutlined />,
  price: <DollarOutlined />,
  review: <StarOutlined />,
  bsr: <RiseOutlined />,
}

// Alert type labels
const alertTypeLabels: Record<string, string> = {
  inventory: '库存',
  price: '价格',
  review: '评价',
  bsr: 'BSR',
}

interface MonitorSummary {
  total_skus: number
  low_stock: number
  price_alerts: number
  negative_reviews: number
}

interface Alert {
  id: number
  sku_id: number
  type: string
  value: any
  is_alerted: boolean
  alerted_at: string | null
  created_at: string
  status?: 'active' | 'acknowledged' | 'dismissed' | 'escalated'
}

interface InventoryTrend {
  date: string
  total_stock: number
  fba_stock: number
}

const Monitors = () => {
  const [loading, setLoading] = useState(false)
  const [refreshing, setRefreshing] = useState(false)
  const [summaryData, setSummaryData] = useState<MonitorSummary>({
    total_skus: 0,
    low_stock: 0,
    price_alerts: 0,
    negative_reviews: 0,
  })
  const [alerts, setAlerts] = useState<Alert[]>([])
  const [inventoryTrend, setInventoryTrend] = useState<InventoryTrend[]>([])
  const [recentActivity, setRecentActivity] = useState<any[]>([])
  const [categoryDistribution, setCategoryDistribution] = useState<any[]>([])
  const [listingStatus, setListingStatus] = useState<any[]>([])

  // UI state
  const [autoRefresh, setAutoRefresh] = useState(false)
  const [refreshInterval, setRefreshInterval] = useState(30)
  const [activeTab, setActiveTab] = useState('dashboard')
  const [thresholdModalVisible, setThresholdModalVisible] = useState(false)
  const [notificationModalVisible, setNotificationModalVisible] = useState(false)
  const [skuDetailVisible, setSkuDetailVisible] = useState(false)
  const [selectedSku, setSelectedSku] = useState<number | null>(null)
  const [skuHistory, setSkuHistory] = useState<any[]>([])
  const [skuLoading, setSkuLoading] = useState(false)
  const [alertFilter, setAlertFilter] = useState<string>('all')
  const [exportLoading, setExportLoading] = useState(false)
  const [processingAlertIds, setProcessingAlertIds] = useState<Set<number>>(new Set())

  // Threshold form
  const [thresholdForm] = Form.useForm()
  const [notificationForm] = Form.useForm()

  // Auto-refresh timer
  const timerRef = useRef<NodeJS.Timeout | null>(null)

  // New alerts from WebSocket
  const [newAlertsCount, setNewAlertsCount] = useState(0)

  // WebSocket for real-time alerts
  const { isConnected: wsConnected } = useWebSocket({
    autoConnect: true,
    onMessage: {
      alert: (data) => {
        // Add the new alert to the list
        const newAlert: Alert = {
          id: data.id || Date.now(),
          sku_id: data.sku_id || 0,
          type: data.type || 'inventory',
          value: data.value || {},
          is_alerted: data.is_alerted ?? true,
          alerted_at: data.alerted_at || new Date().toISOString(),
          created_at: data.created_at || new Date().toISOString(),
          status: 'active',
        }
        setAlerts(prev => [newAlert, ...prev])
        setNewAlertsCount(prev => prev + 1)

        // Update summary counts
        if (data.type === 'inventory') {
          setSummaryData(prev => ({ ...prev, low_stock: prev.low_stock + 1 }))
        } else if (data.type === 'price') {
          setSummaryData(prev => ({ ...prev, price_alerts: prev.price_alerts + 1 }))
        } else if (data.type === 'review') {
          setSummaryData(prev => ({ ...prev, negative_reviews: prev.negative_reviews + 1 }))
        }

        getHolderMessage().warning(`新告警: ${alertTypeLabels[data.type] || data.type} - SKU #${data.sku_id}`)
      },
      notification: (data) => {
        getHolderMessage().info(data.message || '收到新通知')
      },
    },
  })

  // Fetch all monitor data
  const fetchMonitorData = useCallback(async (showLoading = true) => {
    try {
      if (showLoading) setLoading(true)
      else setRefreshing(true)

      const [dashboardRes, alertsRes, trendRes] = await Promise.all([
        monitorApi.getDashboard().catch(() => ({
          data: {
            summary: { total_skus: 0, low_stock: 0, price_alerts: 0, negative_reviews: 0 },
            recent_activity: [],
            inventory_trend: [],
            category_distribution: [],
            listing_status_distribution: [],
          },
        })),
        monitorApi.getAlerts().catch(() => ({ data: [] })),
        dashboardApi.getInventoryTrend(7).catch(() => ({ data: [] })),
      ])

      const dashboard = (dashboardRes as any).data
      setSummaryData({
        total_skus: dashboard?.summary?.total_skus || 0,
        low_stock: dashboard?.summary?.low_stock || 0,
        price_alerts: dashboard?.summary?.price_alerts || 0,
        negative_reviews: dashboard?.summary?.negative_reviews || 0,
      })
      setRecentActivity(dashboard?.recent_activity || [])
      setInventoryTrend(dashboard?.inventory_trend || [])
      setCategoryDistribution(dashboard?.category_distribution || [])
      setListingStatus(dashboard?.listing_status_distribution || [])

      // Enhance alerts with status field
      const alertsRaw = (alertsRes as any).data
      const alertsList = alertsRaw?.items || (Array.isArray(alertsRaw) ? alertsRaw : [])
      const alertsData = alertsList.map((a: Alert) => ({
        ...a,
        status: a.status || 'active',
      }))
      setAlerts(alertsData)

      // Use trend data from dedicated endpoint if dashboard trend is empty
      if (inventoryTrend.length === 0 && (trendRes as any).data?.length > 0) {
        setInventoryTrend((trendRes as any).data)
      }
    } catch (error) {
      console.error('Failed to fetch monitor data:', error)
    } finally {
      setLoading(false)
      setRefreshing(false)
    }
  }, [])

  // Initial load
  useEffect(() => {
    fetchMonitorData()
  }, [fetchMonitorData])

  // Auto-refresh logic
  useEffect(() => {
    if (autoRefresh) {
      timerRef.current = setInterval(() => {
        fetchMonitorData(false)
      }, refreshInterval * 1000)
    } else {
      if (timerRef.current) {
        clearInterval(timerRef.current)
        timerRef.current = null
      }
    }
    return () => {
      if (timerRef.current) {
        clearInterval(timerRef.current)
      }
    }
  }, [autoRefresh, refreshInterval, fetchMonitorData])

  // Load SKU history when selected
  useEffect(() => {
    if (selectedSku) {
      loadSkuHistory(selectedSku)
    }
  }, [selectedSku])

  const loadSkuHistory = async (skuId: number) => {
    try {
      setSkuLoading(true)
      const res = await monitorApi.getHistory(skuId)
      setSkuHistory((res as any).data || [])
    } catch (error) {
      console.error('Failed to load SKU history:', error)
      setSkuHistory([])
    } finally {
      setSkuLoading(false)
    }
  }

  // Alert actions — call backend API, then update local state
  const handleAcknowledgeAlert = async (alertId: number) => {
    setProcessingAlertIds(prev => new Set(prev).add(alertId))
    try {
      await monitorApi.acknowledgeAlert(alertId)
      setAlerts(prev => prev.map(a =>
        a.id === alertId ? { ...a, status: 'acknowledged' } : a
      ))
      getHolderMessage().success('告警已确认')
    } catch (error) {
      getHolderMessage().error('确认告警失败，请重试')
    } finally {
      setProcessingAlertIds(prev => {
        const next = new Set(prev)
        next.delete(alertId)
        return next
      })
    }
  }

  const handleDismissAlert = async (alertId: number) => {
    setProcessingAlertIds(prev => new Set(prev).add(alertId))
    try {
      await monitorApi.dismissAlert(alertId)
      setAlerts(prev => prev.map(a =>
        a.id === alertId ? { ...a, status: 'dismissed' } : a
      ))
      getHolderMessage().success('告警已忽略')
    } catch (error) {
      getHolderMessage().error('忽略告警失败，请重试')
    } finally {
      setProcessingAlertIds(prev => {
        const next = new Set(prev)
        next.delete(alertId)
        return next
      })
    }
  }

  const handleEscalateAlert = async (alertId: number) => {
    setProcessingAlertIds(prev => new Set(prev).add(alertId))
    try {
      await monitorApi.escalateAlert(alertId)
      setAlerts(prev => prev.map(a =>
        a.id === alertId ? { ...a, status: 'escalated' } : a
      ))
      getHolderMessage().warning('告警已升级')
    } catch (error) {
      getHolderMessage().error('升级告警失败，请重试')
    } finally {
      setProcessingAlertIds(prev => {
        const next = new Set(prev)
        next.delete(alertId)
        return next
      })
    }
  }

  // Save threshold settings
  const handleSaveThreshold = async (values: any) => {
    try {
      await monitorApi.setSettings(values)
      getHolderMessage().success('阈值设置已保存')
      setThresholdModalVisible(false)
      thresholdForm.resetFields()
    } catch (error) {
      getHolderMessage().error('保存失败')
    }
  }

  // Save notification settings
  const handleSaveNotification = (values: any) => {
    // Store locally (backend endpoint would be needed for persistence)
    localStorage.setItem('monitor_notification_config', JSON.stringify(values))
    getHolderMessage().success('通知设置已保存')
    setNotificationModalVisible(false)
  }

  // Export monitoring report
  const handleExportReport = async () => {
    try {
      setExportLoading(true)

      // Build CSV content
      const headers = ['告警ID', 'SKU', '类型', '级别', '状态', '详情', '时间']
      const rows = filteredAlerts.map(a => [
        a.id,
        a.sku_id,
        alertTypeLabels[a.type] || a.type,
        a.is_alerted ? '严重' : '正常',
        a.status === 'acknowledged' ? '已确认' :
          a.status === 'dismissed' ? '已忽略' :
            a.status === 'escalated' ? '已升级' : '待处理',
        JSON.stringify(a.value || {}),
        dayjs(a.created_at).format('YYYY-MM-DD HH:mm:ss'),
      ])

      const csvContent = [
        headers.join(','),
        ...rows.map(r => r.map(cell => `"${cell}"`).join(',')),
      ].join('\n')

      // Add BOM for Excel compatibility
      const BOM = '﻿'
      const blob = new Blob([BOM + csvContent], { type: 'text/csv;charset=utf-8;' })
      const url = URL.createObjectURL(blob)
      const link = document.createElement('a')
      link.href = url
      link.download = `监控报告_${dayjs().format('YYYY-MM-DD_HHmmss')}.csv`
      link.click()
      URL.revokeObjectURL(url)

      getHolderMessage().success('报告导出成功')
    } catch (error) {
      getHolderMessage().error('导出失败')
    } finally {
      setExportLoading(false)
    }
  }

  // Open SKU detail drawer
  const handleViewSkuDetail = (skuId: number) => {
    setSelectedSku(skuId)
    setSkuDetailVisible(true)
  }

  // Filtered alerts
  const filteredAlerts = alertFilter === 'all'
    ? alerts
    : alerts.filter(a => a.type === alertFilter)

  // Active alerts count
  const activeAlertsCount = alerts.filter(a => a.status === 'active').length

  // Inventory trend chart option
  const inventoryTrendOption = useMemo(() => ({
    title: { text: '库存趋势', left: 'center', textStyle: { fontSize: 14 } },
    tooltip: {
      trigger: 'axis',
      formatter: (params: any) => {
        const date = params[0]?.name || ''
        let html = `<div style="font-weight:bold;margin-bottom:4px">${date}</div>`
        params.forEach((p: any) => {
          html += `<div>${p.marker} ${p.seriesName}: ${p.value}</div>`
        })
        return html
      },
    },
    legend: { bottom: 0, data: ['总库存', 'FBA库存'] },
    grid: { top: 40, bottom: 40, left: 50, right: 20 },
    xAxis: {
      type: 'category',
      data: inventoryTrend.map(t => t.date),
      axisLabel: { formatter: (v: string) => v.slice(5) },
    },
    yAxis: { type: 'value', name: '数量' },
    series: [
      {
        name: '总库存',
        type: 'line',
        smooth: true,
        data: inventoryTrend.map(t => t.total_stock),
        itemStyle: { color: '#1890ff' },
        areaStyle: { color: 'rgba(24,144,255,0.1)' },
      },
      {
        name: 'FBA库存',
        type: 'line',
        smooth: true,
        data: inventoryTrend.map(t => t.fba_stock),
        itemStyle: { color: '#52c41a' },
        areaStyle: { color: 'rgba(82,196,26,0.1)' },
      },
    ],
  }), [inventoryTrend])

  // Price comparison chart option
  const priceComparisonOption = {
    title: { text: '价格对比分析', left: 'center', textStyle: { fontSize: 14 } },
    tooltip: {
      trigger: 'axis',
      formatter: (params: any) => {
        let html = `<div style="font-weight:bold;margin-bottom:4px">${params[0]?.name || ''}</div>`
        params.forEach((p: any) => {
          html += `<div>${p.marker} ${p.seriesName}: $${p.value}</div>`
        })
        return html
      },
    },
    legend: { bottom: 0, data: ['本店价格', '竞品均价', '类目均价'] },
    grid: { top: 40, bottom: 40, left: 50, right: 20 },
    xAxis: {
      type: 'category',
      data: ['SKU-001', 'SKU-002', 'SKU-003', 'SKU-004', 'SKU-005'],
    },
    yAxis: { type: 'value', name: '价格 ($)' },
    series: [
      {
        name: '本店价格',
        type: 'bar',
        data: [29.99, 39.99, 19.99, 49.99, 24.99],
        itemStyle: { color: '#1890ff' },
      },
      {
        name: '竞品均价',
        type: 'bar',
        data: [32.99, 35.99, 22.99, 45.99, 27.99],
        itemStyle: { color: '#ff7a45' },
      },
      {
        name: '类目均价',
        type: 'line',
        data: [31.50, 37.50, 21.50, 47.50, 26.50],
        itemStyle: { color: '#52c41a' },
        lineStyle: { type: 'dashed' },
      },
    ],
  }

  // Review sentiment chart option
  const reviewSentimentOption = {
    title: { text: '评价情感分析', left: 'center', textStyle: { fontSize: 14 } },
    tooltip: { trigger: 'item', formatter: '{b}: {c} ({d}%)' },
    legend: { bottom: 0, data: ['好评', '中评', '差评'] },
    series: [
      {
        type: 'pie',
        radius: ['40%', '65%'],
        center: ['50%', '45%'],
        avoidLabelOverlap: false,
        itemStyle: { borderRadius: 6, borderColor: '#fff', borderWidth: 2 },
        label: { show: true, formatter: '{b}\n{d}%' },
        data: [
          { value: 65, name: '好评', itemStyle: { color: '#52c41a' } },
          { value: 25, name: '中评', itemStyle: { color: '#faad14' } },
          { value: 10, name: '差评', itemStyle: { color: '#ff4d4f' } },
        ],
      },
    ],
  }

  // Category distribution chart
  const categoryDistributionOption = useMemo(() => ({
    title: { text: '类目分布', left: 'center', textStyle: { fontSize: 14 } },
    tooltip: { trigger: 'item', formatter: '{b}: {c} ({d}%)' },
    legend: { bottom: 0, type: 'scroll' },
    series: [
      {
        type: 'pie',
        radius: '55%',
        center: ['50%', '45%'],
        data: categoryDistribution.map(c => ({
          name: c.category,
          value: c.count,
        })),
        emphasis: {
          itemStyle: {
            shadowBlur: 10,
            shadowOffsetX: 0,
            shadowColor: 'rgba(0, 0, 0, 0.5)',
          },
        },
      },
    ],
  }), [categoryDistribution])

  // Listing status chart
  const listingStatusOption = useMemo(() => ({
    title: { text: '上架状态分布', left: 'center', textStyle: { fontSize: 14 } },
    tooltip: { trigger: 'axis' },
    grid: { top: 40, bottom: 20, left: 80, right: 20 },
    xAxis: { type: 'value' },
    yAxis: {
      type: 'category',
      data: listingStatus.map(l => {
        const labels: Record<string, string> = {
          draft: '草稿', pending_review: '待审核', approved: '已批准',
          publishing: '上架中', published: '已上架', failed: '失败',
        }
        return labels[l.status] || l.status
      }),
    },
    series: [
      {
        type: 'bar',
        data: listingStatus.map(l => ({
          value: l.count,
          itemStyle: {
            color: l.status === 'published' ? '#52c41a' :
              l.status === 'failed' ? '#ff4d4f' :
                l.status === 'pending_review' ? '#faad14' : '#1890ff',
          },
        })),
      },
    ],
  }), [listingStatus])

  // Real-time monitoring data (for auto-scrolling line chart)
  const [realtimeData, setRealtimeData] = useState<{ time: string; stock: number; price: number }[]>([])

  // Generate heatmap data from alerts (day of week x hour)
  const heatmapData = useMemo(() => {
    const days = ['周日', '周一', '周二', '周三', '周四', '周五', '周六']
    const data: [number, number, number][] = []
    // Aggregate alerts by day/hour
    const grid: number[][] = Array.from({ length: 7 }, () => Array(24).fill(0))
    alerts.forEach(a => {
      const d = new Date(a.created_at)
      const day = d.getDay()
      const hour = d.getHours()
      grid[day][hour]++
    })
    for (let d = 0; d < 7; d++) {
      for (let h = 0; h < 24; h++) {
        if (grid[d][h] > 0) {
          data.push([h, d, grid[d][h]])
        }
      }
    }
    return { data, days }
  }, [alerts])

  // Scatter plot data (price vs rating correlation from alerts)
  const scatterData = useMemo(() => {
    const points: { price: number; rating: number; sku: number }[] = []
    alerts.forEach(a => {
      const v = a.value || {}
      if (v.price && v.rating) {
        points.push({ price: v.price, rating: v.rating, sku: a.sku_id })
      }
    })
    // If no real data, generate demo points
    if (points.length === 0) {
      for (let i = 0; i < 20; i++) {
        points.push({
          price: 15 + Math.random() * 40,
          rating: 2.5 + Math.random() * 2.5,
          sku: 100 + i,
        })
      }
    }
    return points
  }, [alerts])

  // Append real-time data point (simulated when auto-refresh is on)
  useEffect(() => {
    if (!autoRefresh) return
    const now = new Date()
    const timeStr = dayjs(now).format('HH:mm:ss')
    setRealtimeData(prev => {
      const next = [
        ...prev,
        {
          time: timeStr,
          stock: (summaryData.total_skus || 100) + Math.round((Math.random() - 0.5) * 20),
          price: 25 + Math.round((Math.random() - 0.5) * 5),
        },
      ]
      // Keep last 60 points
      return next.slice(-60)
    })
  }, [autoRefresh, refreshing, summaryData.total_skus])

  // Heatmap chart option
  const heatmapOption = useMemo(() => ({
    title: { text: '告警热力图 (星期 x 小时)', left: 'center', textStyle: { fontSize: 14 } },
    tooltip: {
      formatter: (params: any) => {
        const days = heatmapData.days
        return `${days[params.value[1]]} ${params.value[0]}:00<br/>告警数: ${params.value[2]}`
      },
    },
    grid: { top: 40, bottom: 60, left: 80, right: 40 },
    xAxis: {
      type: 'category',
      data: Array.from({ length: 24 }, (_, i) => `${i}:00`),
      splitArea: { show: true },
      axisLabel: { interval: 2, fontSize: 10 },
    },
    yAxis: {
      type: 'category',
      data: heatmapData.days,
      splitArea: { show: true },
    },
    visualMap: {
      min: 0,
      max: Math.max(...heatmapData.data.map(d => d[2]), 5),
      calculable: true,
      orient: 'horizontal',
      left: 'center',
      bottom: 0,
      inRange: {
        color: ['#ebedf0', '#c6e48b', '#7bc96f', '#239a3b', '#196127'],
      },
    },
    series: [
      {
        type: 'heatmap',
        data: heatmapData.data.length > 0 ? heatmapData.data : [[0, 0, 0]],
        label: { show: false },
        emphasis: {
          itemStyle: { shadowBlur: 10, shadowColor: 'rgba(0, 0, 0, 0.5)' },
        },
      },
    ],
  }), [heatmapData])

  // Scatter plot chart option (price vs rating)
  const scatterOption = useMemo(() => ({
    title: { text: '价格 vs 评分 相关性', left: 'center', textStyle: { fontSize: 14 } },
    tooltip: {
      formatter: (params: any) => {
        const d = params.data
        return `SKU #${d[2]}<br/>价格: $${d[0].toFixed(2)}<br/>评分: ${d[1].toFixed(1)}`
      },
    },
    grid: { top: 40, bottom: 40, left: 60, right: 30 },
    xAxis: {
      type: 'value',
      name: '价格 ($)',
      nameLocation: 'middle',
      nameGap: 25,
    },
    yAxis: {
      type: 'value',
      name: '评分',
      min: 1,
      max: 5,
    },
    series: [
      {
        type: 'scatter',
        symbolSize: (val: number[]) => Math.max(8, val[1] * 4),
        data: scatterData.map(p => [p.price, p.rating, p.sku]),
        itemStyle: {
          color: {
            type: 'linear',
            x: 0, y: 0, x2: 0, y2: 1,
            colorStops: [
              { offset: 0, color: '#1890ff' },
              { offset: 1, color: '#13c2c2' },
            ],
          },
          shadowBlur: 4,
          shadowColor: 'rgba(0,0,0,0.2)',
        },
      },
    ],
  }), [scatterData])

  // Real-time line chart option
  const realtimeOption = useMemo(() => ({
    title: { text: '实时监控曲线', left: 'center', textStyle: { fontSize: 14 } },
    tooltip: { trigger: 'axis' },
    legend: { bottom: 0, data: ['库存', '价格'] },
    grid: { top: 40, bottom: 40, left: 50, right: 50 },
    xAxis: {
      type: 'category',
      data: realtimeData.map(d => d.time),
      axisLabel: { formatter: (v: string) => v.slice(0, 5) },
    },
    yAxis: [
      { type: 'value', name: '库存', position: 'left' },
      { type: 'value', name: '价格 ($)', position: 'right' },
    ],
    dataZoom: [
      { type: 'inside', start: realtimeData.length > 20 ? 70 : 0, end: 100 },
    ],
    series: [
      {
        name: '库存',
        type: 'line',
        smooth: true,
        data: realtimeData.map(d => d.stock),
        itemStyle: { color: '#1890ff' },
        areaStyle: { color: 'rgba(24,144,255,0.08)' },
      },
      {
        name: '价格',
        type: 'line',
        smooth: true,
        yAxisIndex: 1,
        data: realtimeData.map(d => d.price),
        itemStyle: { color: '#52c41a' },
      },
    ],
  }), [realtimeData])

  // SKU history chart option
  const skuHistoryChartOption = useMemo(() => ({
    title: { text: 'SKU 监控历史', left: 'center', textStyle: { fontSize: 14 } },
    tooltip: { trigger: 'axis' },
    legend: { bottom: 0, data: ['库存', '价格', 'BSR排名'] },
    grid: { top: 40, bottom: 40, left: 50, right: 50 },
    xAxis: {
      type: 'category',
      data: skuHistory.slice(0, 20).map((h: any) => dayjs(h.created_at).format('MM-DD HH:mm')),
    },
    yAxis: [
      { type: 'value', name: '库存/价格', position: 'left' },
      { type: 'value', name: 'BSR排名', position: 'right', inverse: true },
    ],
    series: [
      {
        name: '库存',
        type: 'line',
        data: skuHistory.slice(0, 20).map((h: any) => h.value?.stock || 0),
        itemStyle: { color: '#1890ff' },
      },
      {
        name: '价格',
        type: 'line',
        data: skuHistory.slice(0, 20).map((h: any) => h.value?.price || 0),
        itemStyle: { color: '#52c41a' },
      },
      {
        name: 'BSR排名',
        type: 'line',
        yAxisIndex: 1,
        data: skuHistory.slice(0, 20).map((h: any) => h.value?.bsr || 0),
        itemStyle: { color: '#ff7a45' },
      },
    ],
  }), [skuHistory])

  // Alert table columns
  const alertColumns = [
    {
      title: '类型',
      dataIndex: 'type',
      key: 'type',
      width: 80,
      render: (type: string) => (
        <Space>
          {alertTypeIcons[type]}
          <span>{alertTypeLabels[type] || type}</span>
        </Space>
      ),
    },
    {
      title: 'SKU',
      dataIndex: 'sku_id',
      key: 'sku_id',
      width: 100,
      render: (skuId: number) => (
        <Button type="link" size="small" onClick={() => handleViewSkuDetail(skuId)}>
          #{skuId}
        </Button>
      ),
    },
    {
      title: '告警信息',
      key: 'message',
      render: (_: any, record: Alert) => {
        const value = record.value || {}
        let msg = ''
        if (record.type === 'inventory') {
          msg = `当前库存: ${value.stock || 0}, FBA库存: ${value.fba_stock || 0}`
        } else if (record.type === 'price') {
          msg = `价格变动: ${value.change_percent || 0}%`
        } else if (record.type === 'review') {
          msg = `评分: ${value.rating || 0}/5`
        } else if (record.type === 'bsr') {
          msg = `BSR排名变动: ${value.change_percent || 0}%`
        }
        return <Text>{msg || JSON.stringify(value)}</Text>
      },
    },
    {
      title: '级别',
      dataIndex: 'is_alerted',
      key: 'is_alerted',
      width: 80,
      render: (isAlerted: boolean) => (
        <Tag color={isAlerted ? 'red' : 'green'} icon={isAlerted ? <ExclamationCircleOutlined /> : <CheckCircleOutlined />}>
          {isAlerted ? '告警' : '正常'}
        </Tag>
      ),
    },
    {
      title: '状态',
      dataIndex: 'status',
      key: 'status',
      width: 100,
      render: (status: string) => {
        const config: Record<string, { color: string; text: string }> = {
          active: { color: 'processing', text: '待处理' },
          acknowledged: { color: 'success', text: '已确认' },
          dismissed: { color: 'default', text: '已忽略' },
          escalated: { color: 'error', text: '已升级' },
        }
        const { color, text } = config[status] || config.active
        return <Badge status={color as any} text={text} />
      },
    },
    {
      title: '时间',
      dataIndex: 'created_at',
      key: 'created_at',
      width: 160,
      render: (t: string) => dayjs(t).format('YYYY-MM-DD HH:mm'),
    },
    {
      title: '操作',
      key: 'actions',
      width: 200,
      render: (_: any, record: Alert) => {
        const isProcessing = processingAlertIds.has(record.id)
        return (
          <Space size="small">
            {record.status === 'active' && (
              <>
                <Tooltip title="确认">
                  <Button type="link" size="small" loading={isProcessing} icon={<CheckOutlined />} onClick={() => handleAcknowledgeAlert(record.id)}>
                    确认
                  </Button>
                </Tooltip>
                <Tooltip title="忽略">
                  <Button type="link" size="small" loading={isProcessing} icon={<StopOutlined />} onClick={() => handleDismissAlert(record.id)}>
                    忽略
                  </Button>
                </Tooltip>
                <Tooltip title="升级">
                  <Button type="link" size="small" loading={isProcessing} danger icon={<ArrowUpOutlined />} onClick={() => handleEscalateAlert(record.id)}>
                    升级
                  </Button>
                </Tooltip>
              </>
            )}
            <Tooltip title="查看详情">
              <Button type="link" size="small" icon={<EyeOutlined />} onClick={() => handleViewSkuDetail(record.sku_id)}>
                详情
              </Button>
            </Tooltip>
          </Space>
        )
      },
    },
  ]

  // Severity card component
  const SeverityCard = ({
    title, value, icon, severity, subtitle,
  }: {
    title: string; value: number; icon: React.ReactNode; severity: 'critical' | 'warning' | 'info' | 'success'; subtitle?: string
  }) => (
    <Card
      hoverable
      style={{ borderLeft: `4px solid ${severityColors[severity]}` }}
      styles={{ body: { padding: '16px 20px' } }}
    >
      <Statistic
        title={
          <Space>
            {icon}
            <span>{title}</span>
          </Space>
        }
        value={value}
        valueStyle={{ color: severityColors[severity], fontSize: 28 }}
      />
      {subtitle && <Text type="secondary" style={{ fontSize: 12 }}>{subtitle}</Text>}
    </Card>
  )

  return (
    <div style={{ padding: '0 4px' }}>
      {/* Header */}
      <Row justify="space-between" align="middle" style={{ marginBottom: 24 }}>
        <Col>
          <Title level={4} style={{ margin: 0 }}>
            <Space>
              运营监控
              {wsConnected && (
                <Badge status="processing" text={<Text type="secondary" style={{ fontSize: 12 }}>实时连接</Text>} />
              )}
              {!wsConnected && autoRefresh && (
                <Badge status="processing" text={<Text type="secondary" style={{ fontSize: 12 }}>自动刷新中</Text>} />
              )}
              {newAlertsCount > 0 && (
                <Badge count={newAlertsCount} size="small" />
              )}
            </Space>
          </Title>
        </Col>
        <Col>
          <Space>
            <Tooltip title="刷新数据">
              <Button
                icon={<SyncOutlined spin={refreshing} />}
                onClick={() => fetchMonitorData(false)}
                loading={refreshing}
              />
            </Tooltip>
            <Switch
              checkedChildren="自动刷新"
              unCheckedChildren="手动"
              checked={autoRefresh}
              onChange={setAutoRefresh}
            />
            {autoRefresh && (
              <Select
                value={refreshInterval}
                onChange={setRefreshInterval}
                style={{ width: 100 }}
                size="small"
              >
                <Option value={15}>15秒</Option>
                <Option value={30}>30秒</Option>
                <Option value={60}>1分钟</Option>
                <Option value={300}>5分钟</Option>
              </Select>
            )}
            <Button icon={<SettingOutlined />} onClick={() => setThresholdModalVisible(true)}>
              阈值设置
            </Button>
            <Button icon={<BellOutlined />} onClick={() => setNotificationModalVisible(true)}>
              通知设置
            </Button>
            <Button icon={<ExportOutlined />} onClick={handleExportReport} loading={exportLoading}>
              导出报告
            </Button>
          </Space>
        </Col>
      </Row>

      <Spin spinning={loading}>
        {/* Summary Cards */}
        <Row gutter={[16, 16]} style={{ marginBottom: 24 }}>
          <Col xs={12} sm={12} md={6}>
            <SeverityCard
              title="监控SKU数"
              value={summaryData.total_skus}
              icon={<ShopOutlined />}
              severity="info"
              subtitle="全部在监控中"
            />
          </Col>
          <Col xs={12} sm={12} md={6}>
            <SeverityCard
              title="低库存告警"
              value={summaryData.low_stock}
              icon={<WarningOutlined />}
              severity={summaryData.low_stock > 0 ? 'critical' : 'success'}
              subtitle={summaryData.low_stock > 0 ? '需要及时补货' : '库存充足'}
            />
          </Col>
          <Col xs={12} sm={12} md={6}>
            <SeverityCard
              title="价格告警"
              value={summaryData.price_alerts}
              icon={<DollarOutlined />}
              severity={summaryData.price_alerts > 0 ? 'warning' : 'success'}
              subtitle={summaryData.price_alerts > 0 ? '价格异常波动' : '价格稳定'}
            />
          </Col>
          <Col xs={12} sm={12} md={6}>
            <SeverityCard
              title="差评告警"
              value={summaryData.negative_reviews}
              icon={<StarOutlined />}
              severity={summaryData.negative_reviews > 0 ? 'critical' : 'success'}
              subtitle={summaryData.negative_reviews > 0 ? '需要处理差评' : '评价良好'}
            />
          </Col>
        </Row>

        {/* Main Content Tabs */}
        <Tabs activeKey={activeTab} onChange={(key) => {
          setActiveTab(key)
          if (key === 'alerts') setNewAlertsCount(0)
        }} items={[
          {
            key: 'dashboard',
            label: <Space><DashboardOutlined />实时看板</Space>,
            children: (
              <>
                <Row gutter={[16, 16]} style={{ marginBottom: 16 }}>
                  <Col xs={24} lg={12}>
                    <ChartCard
                      title="库存趋势"
                      subtitle="近7天数据"
                      loading={loading}
                      height={300}
                      option={inventoryTrendOption}
                      onRefresh={() => fetchMonitorData(false)}
                    />
                  </Col>
                  <Col xs={24} lg={12}>
                    <ChartCard
                      title="价格对比分析"
                      subtitle="本店 vs 竞品"
                      loading={loading}
                      height={300}
                      option={priceComparisonOption}
                    />
                  </Col>
                </Row>
                <Row gutter={[16, 16]} style={{ marginBottom: 16 }}>
                  <Col xs={24} md={8}>
                    <ChartCard
                      title="评价情感分析"
                      loading={loading}
                      height={280}
                      option={reviewSentimentOption}
                    />
                  </Col>
                  <Col xs={24} md={8}>
                    <ChartCard
                      title="类目分布"
                      loading={loading}
                      height={280}
                      option={categoryDistributionOption}
                    />
                  </Col>
                  <Col xs={24} md={8}>
                    <ChartCard
                      title="上架状态分布"
                      loading={loading}
                      height={280}
                      option={listingStatusOption}
                    />
                  </Col>
                </Row>
                <Row gutter={[16, 16]} style={{ marginBottom: 16 }}>
                  <Col xs={24} lg={12}>
                    <ChartCard
                      title="告警热力图"
                      subtitle="按星期和小时分布的告警密度"
                      loading={loading}
                      height={300}
                      option={heatmapOption}
                    />
                  </Col>
                  <Col xs={24} lg={12}>
                    <ChartCard
                      title="价格 vs 评分"
                      subtitle="气泡大小反映评分高低"
                      loading={loading}
                      height={300}
                      option={scatterOption}
                    />
                  </Col>
                </Row>
                <Row gutter={[16, 16]} style={{ marginBottom: 16 }}>
                  <Col span={24}>
                    <ChartCard
                      title="实时监控曲线"
                      subtitle={autoRefresh ? '自动刷新中，数据持续追加' : '开启自动刷新后数据实时更新'}
                      loading={false}
                      height={280}
                      option={realtimeOption}
                      onRefresh={() => {
                        setRealtimeData([])
                        getHolderMessage().info('已清空实时数据')
                      }}
                    />
                  </Col>
                </Row>
                <Row gutter={[16, 16]}>
                  <Col span={24}>
                    <Card title="最近活动" extra={<Text type="secondary">跨模块动态</Text>}>
                      {recentActivity.length > 0 ? (
                        <Timeline
                          items={recentActivity.slice(0, 8).map((a: any) => ({
                            color: a.type === 'monitor' ? 'red' :
                              a.type === 'listing' ? 'green' :
                                a.type === 'pipeline' ? 'blue' : 'gray',
                            children: (
                              <div>
                                <Text>{a.description}</Text>
                                <br />
                                <Text type="secondary" style={{ fontSize: 12 }}>
                                  {dayjs(a.created_at).format('YYYY-MM-DD HH:mm')}
                                </Text>
                              </div>
                            ),
                          }))}
                        />
                      ) : (
                        <Empty
                          image={<DashboardOutlined style={{ fontSize: 48, color: '#d9d9d9' }} />}
                          description="暂无最近活动"
                        />
                      )}
                    </Card>
                  </Col>
                </Row>
              </>
            ),
          },
          {
            key: 'alerts',
            label: (
              <Space>
                <ThunderboltOutlined />
                告警管理
                {(activeAlertsCount > 0 || newAlertsCount > 0) && (
                  <Badge count={activeAlertsCount + newAlertsCount} size="small" />
                )}
              </Space>
            ),
            children: (
              <Card>
                <Row justify="space-between" style={{ marginBottom: 16 }}>
                  <Col>
                    <Space>
                      <Text strong>告警筛选:</Text>
                      <Select
                        value={alertFilter}
                        onChange={setAlertFilter}
                        style={{ width: 120 }}
                      >
                        <Option value="all">全部类型</Option>
                        <Option value="inventory">库存告警</Option>
                        <Option value="price">价格告警</Option>
                        <Option value="review">评价告警</Option>
                        <Option value="bsr">BSR告警</Option>
                      </Select>
                      <Text type="secondary">
                        共 {filteredAlerts.length} 条告警
                      </Text>
                    </Space>
                  </Col>
                  <Col>
                    <Space>
                      <Button
                        size="small"
                        loading={processingAlertIds.size > 0}
                        onClick={async () => {
                          const activeAlerts = filteredAlerts.filter(a => a.status === 'active')
                          if (activeAlerts.length === 0) {
                            getHolderMessage().info('没有待处理的告警')
                            return
                          }
                          setProcessingAlertIds(prev => {
                            const next = new Set(prev)
                            activeAlerts.forEach(a => next.add(a.id))
                            return next
                          })
                          const results = await Promise.allSettled(
                            activeAlerts.map(a => monitorApi.acknowledgeAlert(a.id))
                          )
                          setAlerts(prev => prev.map(a => {
                            const idx = activeAlerts.findIndex(aa => aa.id === a.id)
                            if (idx === -1 || a.status !== 'active') return a
                            return results[idx].status === 'fulfilled'
                              ? { ...a, status: 'acknowledged' as const }
                              : a
                          }))
                          setProcessingAlertIds(prev => {
                            const next = new Set(prev)
                            activeAlerts.forEach(a => next.delete(a.id))
                            return next
                          })
                          const failed = results.filter(r => r.status === 'rejected').length
                          if (failed === 0) {
                            getHolderMessage().success(`已确认 ${activeAlerts.length} 条告警`)
                          } else {
                            const ok = activeAlerts.length - failed
                            getHolderMessage().warning(`已确认 ${ok} 条，${failed} 条失败`)
                          }
                        }}
                      >
                        全部确认
                      </Button>
                      <Button
                        size="small"
                        loading={processingAlertIds.size > 0}
                        onClick={async () => {
                          const activeAlerts = filteredAlerts.filter(a => a.status === 'active')
                          if (activeAlerts.length === 0) {
                            getHolderMessage().info('没有待处理的告警')
                            return
                          }
                          setProcessingAlertIds(prev => {
                            const next = new Set(prev)
                            activeAlerts.forEach(a => next.add(a.id))
                            return next
                          })
                          const results = await Promise.allSettled(
                            activeAlerts.map(a => monitorApi.dismissAlert(a.id))
                          )
                          setAlerts(prev => prev.map(a => {
                            const idx = activeAlerts.findIndex(aa => aa.id === a.id)
                            if (idx === -1 || a.status !== 'active') return a
                            return results[idx].status === 'fulfilled'
                              ? { ...a, status: 'dismissed' as const }
                              : a
                          }))
                          setProcessingAlertIds(prev => {
                            const next = new Set(prev)
                            activeAlerts.forEach(a => next.delete(a.id))
                            return next
                          })
                          const failed = results.filter(r => r.status === 'rejected').length
                          if (failed === 0) {
                            getHolderMessage().success(`已忽略 ${activeAlerts.length} 条告警`)
                          } else {
                            const ok = activeAlerts.length - failed
                            getHolderMessage().warning(`已忽略 ${ok} 条，${failed} 条失败`)
                          }
                        }}
                      >
                        全部忽略
                      </Button>
                    </Space>
                  </Col>
                </Row>
                <Table
                  columns={alertColumns}
                  dataSource={filteredAlerts}
                  rowKey="id"
                  pagination={{
                    pageSize: 10,
                    showSizeChanger: true,
                    showQuickJumper: true,
                    showTotal: (total) => `共 ${total} 条`,
                    pageSizeOptions: ['10', '20', '50'],
                  }}
                  size="small"
                  scroll={{ x: 900 }}
                />
              </Card>
            ),
          },
          {
            key: 'thresholds',
            label: <Space><SettingOutlined />阈值配置</Space>,
            children: (
              <Card title="告警阈值设置">
                <Form
                  form={thresholdForm}
                  layout="vertical"
                  onFinish={handleSaveThreshold}
                  initialValues={{
                    inventory_threshold: 50,
                    price_change_threshold: 10,
                    review_alert_rating: 3,
                  }}
                >
                  <Row gutter={24}>
                    <Col span={8}>
                      <Form.Item name="sku_id" label="SKU (留空则应用到所有SKU)">
                        <InputNumber placeholder="输入SKU ID" style={{ width: '100%' }} />
                      </Form.Item>
                    </Col>
                    <Col span={8}>
                      <Form.Item
                        name="inventory_threshold"
                        label={
                          <Space>
                            库存告警阈值
                            <Tooltip title="当库存低于此值时触发告警">
                              <InfoCircleOutlined />
                            </Tooltip>
                          </Space>
                        }
                      >
                        <Slider min={10} max={200} marks={{ 10: '10', 50: '50', 100: '100', 200: '200' }} />
                      </Form.Item>
                    </Col>
                    <Col span={8}>
                      <Form.Item
                        name="price_change_threshold"
                        label={
                          <Space>
                            价格变动阈值 (%)
                            <Tooltip title="当价格变动超过此百分比时触发告警">
                              <InfoCircleOutlined />
                            </Tooltip>
                          </Space>
                        }
                      >
                        <Slider min={1} max={50} marks={{ 1: '1%', 10: '10%', 25: '25%', 50: '50%' }} />
                      </Form.Item>
                    </Col>
                  </Row>
                  <Row gutter={24}>
                    <Col span={8}>
                      <Form.Item
                        name="review_alert_rating"
                        label={
                          <Space>
                            评价告警星级
                            <Tooltip title="当评分低于此值时触发告警">
                              <InfoCircleOutlined />
                            </Tooltip>
                          </Space>
                        }
                      >
                        <Select>
                          <Option value={1}>1星</Option>
                          <Option value={2}>2星</Option>
                          <Option value={3}>3星</Option>
                          <Option value={4}>4星</Option>
                        </Select>
                      </Form.Item>
                    </Col>
                  </Row>
                  <Form.Item>
                    <Button type="primary" htmlType="submit" icon={<CheckOutlined />}>
                      保存设置
                    </Button>
                  </Form.Item>
                </Form>
              </Card>
            ),
          },
          {
            key: 'notifications',
            label: <Space><MailOutlined />通知设置</Space>,
            children: (
              <Card title="通知配置">
                <Form
                  form={notificationForm}
                  layout="vertical"
                  onFinish={handleSaveNotification}
                  initialValues={{
                    email_enabled: true,
                    email_addresses: ['admin@example.com'],
                    webhook_enabled: false,
                    webhook_url: '',
                    notify_on: ['inventory', 'price', 'review'],
                  }}
                >
                  <Row gutter={24}>
                    <Col span={12}>
                      <Card title="邮件通知" size="small">
                        <Form.Item name="email_enabled" valuePropName="checked">
                          <Switch checkedChildren="开启" unCheckedChildren="关闭" />
                        </Form.Item>
                        <Form.Item name="email_addresses" label="通知邮箱">
                          <Select mode="tags" placeholder="输入邮箱地址后回车" />
                        </Form.Item>
                      </Card>
                    </Col>
                    <Col span={12}>
                      <Card title="Webhook 通知" size="small">
                        <Form.Item name="webhook_enabled" valuePropName="checked">
                          <Switch checkedChildren="开启" unCheckedChildren="关闭" />
                        </Form.Item>
                        <Form.Item name="webhook_url" label="Webhook URL">
                          <Input placeholder="https://your-webhook-url.com" prefix={<LinkOutlined />} />
                        </Form.Item>
                      </Card>
                    </Col>
                  </Row>
                  <Form.Item name="notify_on" label="通知触发类型">
                    <Checkbox.Group options={[
                      { label: '库存告警', value: 'inventory' },
                      { label: '价格告警', value: 'price' },
                      { label: '评价告警', value: 'review' },
                      { label: 'BSR告警', value: 'bsr' },
                    ]} />
                  </Form.Item>
                  <Form.Item>
                    <Button type="primary" htmlType="submit" icon={<CheckOutlined />}>
                      保存通知设置
                    </Button>
                  </Form.Item>
                </Form>
              </Card>
            ),
          },
        ]} />
      </Spin>

      {/* Threshold Modal */}
      <Modal
        title="快速阈值设置"
        open={thresholdModalVisible}
        onCancel={() => setThresholdModalVisible(false)}
        footer={null}
        width={600}
      >
        <Form
          layout="vertical"
          onFinish={(values) => {
            handleSaveThreshold(values)
            setThresholdModalVisible(false)
          }}
          initialValues={{
            inventory_threshold: 50,
            price_change_threshold: 10,
            review_alert_rating: 3,
          }}
        >
          <Form.Item name="sku_id" label="SKU ID (留空则应用到所有)">
            <InputNumber placeholder="输入SKU ID" style={{ width: '100%' }} />
          </Form.Item>
          <Form.Item name="inventory_threshold" label="库存阈值">
            <Slider min={10} max={200} />
          </Form.Item>
          <Form.Item name="price_change_threshold" label="价格变动阈值 (%)">
            <Slider min={1} max={50} />
          </Form.Item>
          <Form.Item name="review_alert_rating" label="评价告警星级">
            <Select>
              <Option value={1}>1星</Option>
              <Option value={2}>2星</Option>
              <Option value={3}>3星</Option>
              <Option value={4}>4星</Option>
            </Select>
          </Form.Item>
          <Form.Item>
            <Space>
              <Button type="primary" htmlType="submit">保存</Button>
              <Button onClick={() => setThresholdModalVisible(false)}>取消</Button>
            </Space>
          </Form.Item>
        </Form>
      </Modal>

      {/* Notification Modal */}
      <Modal
        title="通知设置"
        open={notificationModalVisible}
        onCancel={() => setNotificationModalVisible(false)}
        footer={null}
        width={600}
      >
        <Form
          layout="vertical"
          onFinish={(values) => {
            handleSaveNotification(values)
            setNotificationModalVisible(false)
          }}
          initialValues={{
            email_enabled: true,
            email_addresses: ['admin@example.com'],
            webhook_enabled: false,
            webhook_url: '',
            notify_on: ['inventory', 'price', 'review'],
          }}
        >
          <Form.Item name="email_enabled" valuePropName="checked" label="邮件通知">
            <Switch />
          </Form.Item>
          <Form.Item name="email_addresses" label="通知邮箱">
            <Select mode="tags" placeholder="输入邮箱后回车" />
          </Form.Item>
          <Form.Item name="webhook_enabled" valuePropName="checked" label="Webhook 通知">
            <Switch />
          </Form.Item>
          <Form.Item name="webhook_url" label="Webhook URL">
            <Input placeholder="https://..." />
          </Form.Item>
          <Form.Item name="notify_on" label="通知触发类型">
            <Checkbox.Group options={[
              { label: '库存告警', value: 'inventory' },
              { label: '价格告警', value: 'price' },
              { label: '评价告警', value: 'review' },
              { label: 'BSR告警', value: 'bsr' },
            ]} />
          </Form.Item>
          <Form.Item>
            <Space>
              <Button type="primary" htmlType="submit">保存</Button>
              <Button onClick={() => setNotificationModalVisible(false)}>取消</Button>
            </Space>
          </Form.Item>
        </Form>
      </Modal>

      {/* SKU Detail Drawer */}
      <Drawer
        title={`SKU #${selectedSku} 监控详情`}
        placement="right"
        width={800}
        open={skuDetailVisible}
        onClose={() => {
          setSkuDetailVisible(false)
          setSelectedSku(null)
          setSkuHistory([])
        }}
      >
        {skuLoading ? (
          <div style={{ textAlign: 'center', padding: 50 }}>
            <Spin size="large" />
          </div>
        ) : skuHistory.length > 0 ? (
          <>
            <Descriptions bordered column={2} style={{ marginBottom: 24 }}>
              <Descriptions.Item label="SKU ID">#{selectedSku}</Descriptions.Item>
              <Descriptions.Item label="监控记录数">{skuHistory.length}</Descriptions.Item>
              <Descriptions.Item label="最新监控时间">
                {dayjs(skuHistory[0]?.created_at).format('YYYY-MM-DD HH:mm')}
              </Descriptions.Item>
              <Descriptions.Item label="告警状态">
                <Badge
                  status={skuHistory[0]?.is_alerted ? 'error' : 'success'}
                  text={skuHistory[0]?.is_alerted ? '有告警' : '正常'}
                />
              </Descriptions.Item>
            </Descriptions>
            <Card title="监控历史趋势" style={{ marginBottom: 24 }}>
              <ReactECharts option={skuHistoryChartOption} style={{ height: 300 }} />
            </Card>
            <Card title="详细记录">
              <Table
                dataSource={skuHistory}
                rowKey="id"
                size="small"
                pagination={{ pageSize: 10 }}
                columns={[
                  { title: '类型', dataIndex: 'type', key: 'type', width: 80, render: (t: string) => alertTypeLabels[t] || t },
                  {
                    title: '监控值', key: 'value', render: (_: any, r: any) => {
                      const v = r.value || {}
                      return <Text code>{JSON.stringify(v)}</Text>
                    },
                  },
                  {
                    title: '状态', key: 'status', width: 80, render: (_: any, r: any) => (
                      <Tag color={r.is_alerted ? 'red' : 'green'}>{r.is_alerted ? '告警' : '正常'}</Tag>
                    ),
                  },
                  { title: '时间', dataIndex: 'created_at', key: 'created_at', width: 160, render: (t: string) => dayjs(t).format('YYYY-MM-DD HH:mm') },
                ]}
              />
            </Card>
          </>
        ) : (
          <Empty
            image={<InboxOutlined style={{ fontSize: 48, color: '#d9d9d9' }} />}
            description="暂无监控记录"
          >
            <Button type="primary" onClick={() => fetchMonitorData(false)}>刷新数据</Button>
          </Empty>
        )}
      </Drawer>
    </div>
  )
}

export default Monitors
