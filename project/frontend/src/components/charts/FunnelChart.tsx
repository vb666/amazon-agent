import { useRef, useCallback, useMemo, memo } from 'react'
import ReactECharts from 'echarts-for-react'

export interface FunnelDataItem {
  name: string
  value: number
}

interface FunnelChartProps {
  data: FunnelDataItem[]
  title?: string
  height?: number
  colors?: string[]
  /** Whether to show percentage labels (default true) */
  showPercent?: boolean
  /** Sort order: 'descending' | 'ascending' | 'none' */
  sort?: 'descending' | 'ascending' | 'none'
  style?: React.CSSProperties
  /** Callback when a segment is clicked */
  onSegmentClick?: (item: FunnelDataItem, index: number) => void
}

const DEFAULT_COLORS = [
  '#1890ff',
  '#2fc25b',
  '#facc14',
  '#f04864',
  '#8543e0',
  '#13c2c2',
]

const FunnelChart = ({
  data,
  title,
  height = 350,
  colors = DEFAULT_COLORS,
  showPercent = true,
  sort = 'descending',
  style,
  onSegmentClick,
}: FunnelChartProps) => {
  const chartRef = useRef<ReactECharts | null>(null)

  const maxValue = Math.max(...data.map(d => d.value), 1)

  const option = useMemo(() => ({
    title: title
      ? { text: title, left: 'center', textStyle: { fontSize: 14 } }
      : undefined,
    tooltip: {
      trigger: 'item',
      formatter: (params: any) => {
        const percent = ((params.value / maxValue) * 100).toFixed(1)
        return `<b>${params.name}</b><br/>数量: ${params.value}<br/>占比: ${percent}%`
      },
    },
    color: colors,
    series: [
      {
        type: 'funnel',
        left: '10%',
        top: title ? 40 : 20,
        bottom: 20,
        width: '80%',
        min: 0,
        max: maxValue,
        minSize: '10%',
        maxSize: '100%',
        sort,
        gap: 4,
        label: {
          show: true,
          position: 'inside',
          formatter: (params: any) => {
            const percent = ((params.value / maxValue) * 100).toFixed(1)
            return showPercent
              ? `${params.name}\n${params.value} (${percent}%)`
              : `${params.name}\n${params.value}`
          },
          fontSize: 13,
          color: '#fff',
          fontWeight: 'bold',
        },
        labelLine: { show: false },
        emphasis: {
          label: { fontSize: 15 },
          itemStyle: { shadowBlur: 10, shadowColor: 'rgba(0,0,0,0.3)' },
        },
        data: data.map((item, index) => ({
          ...item,
          itemStyle: {
            color: colors[index % colors.length],
            borderRadius: [4, 4, 0, 0],
          },
        })),
      },
    ],
  }), [data, title, colors, showPercent, sort, maxValue])

  const handleChartClick = useCallback(
    (params: any) => {
      if (onSegmentClick && params.componentType === 'series') {
        const item = data[params.dataIndex]
        if (item) {
          onSegmentClick(item, params.dataIndex)
        }
      }
    },
    [data, onSegmentClick],
  )

  const onEvents = onSegmentClick ? { click: handleChartClick } : undefined

  return (
    <ReactECharts
      ref={chartRef}
      option={option}
      style={{ height, ...style }}
      onEvents={onEvents}
      opts={{ renderer: 'canvas' }}
    />
  )
}

export default memo(FunnelChart)
