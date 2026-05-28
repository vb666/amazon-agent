import { useState, useRef, useCallback, memo } from 'react'
import { Card, Space, Button, Tooltip, Spin, Dropdown } from 'antd'
import {
  ExpandOutlined,
  CompressOutlined,
  DownloadOutlined,
  ReloadOutlined,
} from '@ant-design/icons'
import ReactECharts from 'echarts-for-react'

interface ChartCardProps {
  title: string
  subtitle?: string
  loading?: boolean
  height?: number
  option: any
  onRefresh?: () => void
  extra?: React.ReactNode
  style?: React.CSSProperties
  className?: string
  /** Whether to show fullscreen toggle (default true) */
  showFullscreen?: boolean
  /** Whether to show export button (default true) */
  showExport?: boolean
  /** ECharts event handlers, e.g. { click: (params) => {} } */
  onEvents?: Record<string, (params: any) => void>
  /** Custom children to render instead of the default ECharts instance */
  children?: React.ReactNode
}

const ChartCard = ({
  title,
  subtitle,
  loading = false,
  height = 300,
  option,
  onRefresh,
  extra,
  style,
  className,
  showFullscreen = true,
  showExport = true,
  onEvents,
  children,
}: ChartCardProps) => {
  const [fullscreen, setFullscreen] = useState(false)
  const chartRef = useRef<ReactECharts | null>(null)

  const handleExportPNG = useCallback(() => {
    const instance = chartRef.current?.getEchartsInstance()
    if (!instance) return
    const url = instance.getDataURL({
      type: 'png',
      pixelRatio: 2,
      backgroundColor: '#fff',
    })
    const link = document.createElement('a')
    link.href = url
    link.download = `${title}_${new Date().toISOString().slice(0, 10)}.png`
    link.click()
  }, [title])

  const handleExportSVG = useCallback(() => {
    const instance = chartRef.current?.getEchartsInstance()
    if (!instance) return
    const url = instance.getDataURL({
      type: 'svg',
      pixelRatio: 2,
    })
    const link = document.createElement('a')
    link.href = url
    link.download = `${title}_${new Date().toISOString().slice(0, 10)}.svg`
    link.click()
  }, [title])

  const toggleFullscreen = useCallback(() => {
    setFullscreen(prev => !prev)
  }, [])

  const actionButtons = (
    <Space size={4}>
      {onRefresh && (
        <Tooltip title="刷新">
          <Button
            type="text"
            size="small"
            icon={<ReloadOutlined />}
            onClick={onRefresh}
          />
        </Tooltip>
      )}
      {showExport && (
        <Dropdown
          menu={{
            items: [
              {
                key: 'png',
                label: '导出 PNG',
                icon: <DownloadOutlined />,
                onClick: handleExportPNG,
              },
              {
                key: 'svg',
                label: '导出 SVG',
                icon: <DownloadOutlined />,
                onClick: handleExportSVG,
              },
            ],
          }}
        >
          <Tooltip title="导出">
            <Button type="text" size="small" icon={<DownloadOutlined />} />
          </Tooltip>
        </Dropdown>
      )}
      {showFullscreen && (
        <Tooltip title={fullscreen ? '退出全屏' : '全屏'}>
          <Button
            type="text"
            size="small"
            icon={fullscreen ? <CompressOutlined /> : <ExpandOutlined />}
            onClick={toggleFullscreen}
          />
        </Tooltip>
      )}
      {extra}
    </Space>
  )

  const cardContent = children ? (
    <Spin spinning={loading}>{children}</Spin>
  ) : (
    <Spin spinning={loading}>
      <ReactECharts
        ref={chartRef}
        option={option}
        style={{ height: fullscreen ? 'calc(100vh - 160px)' : height }}
        opts={{ renderer: 'canvas' }}
        onEvents={onEvents}
        notMerge
      />
    </Spin>
  )

  if (fullscreen) {
    return (
      <div
        style={{
          position: 'fixed',
          top: 0,
          left: 0,
          right: 0,
          bottom: 0,
          zIndex: 1000,
          background: '#fff',
          padding: 16,
          display: 'flex',
          flexDirection: 'column',
        }}
      >
        <Card
          title={title}
          extra={actionButtons}
          style={{ flex: 1, display: 'flex', flexDirection: 'column' }}
          styles={{ body: { flex: 1, padding: '12px 0' } }}
          className={className}
        >
          {cardContent}
        </Card>
      </div>
    )
  }

  return (
    <Card
      title={title}
      extra={actionButtons}
      style={style}
      className={className}
      styles={{ body: { padding: '12px 24px 24px' } }}
    >
      {subtitle && (
        <div style={{ color: '#8c8c8c', fontSize: 12, marginBottom: 8, marginTop: -4 }}>
          {subtitle}
        </div>
      )}
      {cardContent}
    </Card>
  )
}

export default memo(ChartCard)
