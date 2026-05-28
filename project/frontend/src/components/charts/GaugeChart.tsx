import { useRef, useMemo, memo } from 'react'
import ReactECharts from 'echarts-for-react'

interface GaugeChartProps {
  /** Current value (0-100) */
  value: number
  title?: string
  subtitle?: string
  height?: number
  /** Custom color stops. Default: red < 40, yellow 40-70, green > 70 */
  colorStops?: Array<[number, string]>
  /** Unit text displayed after value */
  unit?: string
  /** Min value */
  min?: number
  /** Max value */
  max?: number
  style?: React.CSSProperties
  /** Whether to animate on mount */
  animate?: boolean
}

const DEFAULT_COLOR_STOPS: Array<[number, string]> = [
  [0.4, '#ff4d4f'],
  [0.7, '#faad14'],
  [1, '#52c41a'],
]

const GaugeChart = ({
  value,
  title,
  subtitle,
  height = 300,
  colorStops = DEFAULT_COLOR_STOPS,
  unit = '%',
  min = 0,
  max = 100,
  style,
  animate = true,
}: GaugeChartProps) => {
  const chartRef = useRef<ReactECharts | null>(null)

  const option = useMemo(
    () => ({
      title: title
        ? {
            text: title,
            left: 'center',
            top: 10,
            textStyle: { fontSize: 14 },
          }
        : undefined,
      series: [
        {
          type: 'gauge',
          center: ['50%', '60%'],
          startAngle: 210,
          endAngle: -30,
          min,
          max,
          splitNumber: 10,
          itemStyle: {
            color: {
              type: 'linear',
              x: 0,
              y: 0,
              x2: 1,
              y2: 0,
              colorStops: colorStops.map(([offset, color]) => ({ offset, color })),
            },
          },
          progress: {
            show: true,
            width: 20,
            roundCap: true,
          },
          pointer: {
            show: true,
            length: '55%',
            width: 6,
            itemStyle: {
              color: '#666',
            },
          },
          axisLine: {
            lineStyle: {
              width: 20,
              color: colorStops,
            },
            roundCap: true,
          },
          axisTick: {
            distance: -24,
            length: 6,
            lineStyle: {
              color: '#ddd',
              width: 1,
            },
          },
          splitLine: {
            distance: -28,
            length: 12,
            lineStyle: {
              color: '#ddd',
              width: 2,
            },
          },
          axisLabel: {
            distance: -18,
            color: '#999',
            fontSize: 11,
          },
          anchor: {
            show: true,
            showAbove: true,
            size: 14,
            itemStyle: {
              borderWidth: 2,
              borderColor: '#999',
              color: '#fff',
            },
          },
          title: {
            show: !!subtitle,
            offsetCenter: [0, '70%'],
            fontSize: 13,
            color: '#8c8c8c',
          },
          detail: {
            valueAnimation: animate,
            fontSize: 28,
            fontWeight: 'bold',
            offsetCenter: [0, '40%'],
            formatter: `{value}${unit}`,
            color: 'inherit',
          },
          data: [
            {
              value,
              name: subtitle || '',
            },
          ],
          animationDuration: animate ? 1500 : 0,
        },
      ],
    }),
    [value, title, subtitle, colorStops, unit, min, max, animate],
  )

  return (
    <ReactECharts
      ref={chartRef}
      option={option}
      style={{ height, ...style }}
      opts={{ renderer: 'canvas' }}
    />
  )
}

export default memo(GaugeChart)
