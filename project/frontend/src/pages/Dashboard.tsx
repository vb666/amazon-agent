import { useState, useEffect, useMemo, useCallback } from 'react'
import { Card, Col, Row, Statistic, Table, Tag, Typography, Spin, Alert, Space, Radio, Modal, List, Skeleton, Empty, Button } from 'antd'
import {
  ShoppingOutlined,
  CloudUploadOutlined,
  EditOutlined,
  WarningOutlined,
  DashboardOutlined,
  PlusOutlined,
} from '@ant-design/icons'
import { storeApi, productApi, monitorApi, listingApi, dashboardApi } from '../services/api'
import { ChartCard, FunnelChart, GaugeChart } from '../components/charts'
import { getHolderMessage } from '../utils/antdHolder'

const { Title } = Typography

/** 后端返回的商品项 */
interface ProductItem {
  id: number
  title_cn?: string
  title_en?: string
  category?: string
  status: string
  created_at: string
}

/** 后端返回的监控摘要 */
interface MonitorSummary {
  total_skus: number
  low_stock: number
  price_alerts: number
  negative_reviews: number
}

/** 后端返回的上架项 */
interface ListingItem {
  id: number
  status: string
  created_at: string
}

/** 库存趋势项 */
interface InventoryTrendItem {
  date: string
  total_stock: number
  fba_stock: number
}

/** 类目分布项 */
interface CategoryDistributionItem {
  category: string
  count: number
}

/** 上架状态分布项 */
interface ListingStatusItem {
  status: string
  count: number
}

/** 关键词搜索量项 */
interface KeywordVolumeItem {
  word: string
  search_volume: number
}

const DEMO_TREND_DATA = {
  xData: ['周一', '周二', '周三', '周四', '周五', '周六', '周日'],
  yData: [12, 19, 15, 25, 22, 30, 28],
}

const DEMO_CATEGORY_DATA = [
  { value: 58, name: '厨房用品' },
  { value: 42, name: '家居装饰' },
  { value: 35, name: '收纳整理' },
  { value: 21, name: '其他' },
]

const DEMO_LISTING_STATUS_DATA = [
  { value: 12, name: '已上架' },
  { value: 8, name: '待审核' },
  { value: 5, name: '草稿' },
  { value: 2, name: '失败' },
]

const DEMO_KEYWORD_DATA = {
  words: ['收纳盒', '厨房置物架', '硅胶铲', '玻璃杯', '不锈钢盆'],
  volumes: [5200, 4800, 3600, 3100, 2800],
}

const LISTING_STATUS_LABELS: Record<string, string> = {
  draft: '草稿',
  pending_review: '待审核',
  approved: '已批准',
  publishing: '上架中',
  published: '已上架',
  failed: '上架失败',
}

const LISTING_STATUS_COLORS: Record<string, string> = {
  draft: '#8c8c8c',
  pending_review: '#faad14',
  approved: '#52c41a',
  publishing: '#1890ff',
  published: '#13c2c2',
  failed: '#ff4d4f',
}

const Dashboard = () => {
  const [loading, setLoading] = useState(true)
  const [chartsLoading, setChartsLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [summaryData, setSummaryData] = useState({
    totalProducts: 0,
    totalStores: 0,
    pendingListings: 0,
    alerts: 0,
  })
  const [recentProducts, setRecentProducts] = useState<ProductItem[]>([])
  const [inventoryTrend, setInventoryTrend] = useState<InventoryTrendItem[]>([])
  const [categoryDistribution, setCategoryDistribution] = useState<CategoryDistributionItem[]>([])
  const [listingStatusData, setListingStatusData] = useState<ListingStatusItem[]>([])
  const [keywordVolume, setKeywordVolume] = useState<KeywordVolumeItem[]>([])
  const [trendDays, setTrendDays] = useState<number>(7)
  const [drillDownVisible, setDrillDownVisible] = useState(false)
  const [drillDownTitle, setDrillDownTitle] = useState('')
  const [drillDownItems, setDrillDownItems] = useState<ProductItem[]>([])

  useEffect(() => {
    fetchDashboardData()
  }, [])

  const fetchDashboardData = async () => {
    try {
      setLoading(true)
      setError(null)

      const [storesRes, productsRes, monitorRes, listingsRes] = await Promise.all([
        storeApi.getList().catch(() => ({ data: [] })),
        productApi.getList({ page_size: 50 }).catch(() => ({ data: { items: [], total: 0 } })),
        monitorApi.getDashboard().catch(() => ({ data: { summary: { total_skus: 0, low_stock: 0, price_alerts: 0, negative_reviews: 0 } } })),
        listingApi.getList({ status: 'pending_review' }).catch(() => ({ data: [] })),
      ])

      const stores = (storesRes as any)?.data
      const products = (productsRes as any)?.data
      const monitor = (monitorRes as any)?.data
      const listings = (listingsRes as any)?.data

      const storesArray = Array.isArray(stores) ? stores : []
      const productsItems: ProductItem[] = Array.isArray(products?.items) ? products.items : []
      const monitorData: MonitorSummary = monitor?.summary || { total_skus: 0, low_stock: 0, price_alerts: 0, negative_reviews: 0 }
      // Handle both paginated and flat array response formats
      const listingsArray: ListingItem[] = listings?.items || (Array.isArray(listings) ? listings : [])

      setSummaryData({
        totalProducts: products?.total || 0,
        totalStores: storesArray.length,
        pendingListings: listingsArray.length,
        alerts: monitorData.low_stock + monitorData.price_alerts + monitorData.negative_reviews,
      })

      setRecentProducts(productsItems.slice(0, 5))
    } catch (err) {
      console.error('Failed to fetch dashboard data:', err)
      setError('部分数据加载失败，已使用默认值显示')
    } finally {
      setLoading(false)
    }

    // Fetch chart data in parallel
    fetchChartData(7)
  }

  // Refetch trend data when date range changes
  useEffect(() => {
    if (!loading) {
      fetchChartData(trendDays)
    }
  }, [trendDays])

  const fetchChartData = async (days: number = 7) => {
    try {
      setChartsLoading(true)

      const [trendRes, categoryRes, statusRes, keywordRes] = await Promise.all([
        dashboardApi.getInventoryTrend(days).catch(() => ({ data: [] })),
        dashboardApi.getCategoryDistribution().catch(() => ({ data: [] })),
        dashboardApi.getListingStatus().catch(() => ({ data: [] })),
        dashboardApi.getKeywordVolume(10).catch(() => ({ data: [] })),
      ])

      const trendItems: InventoryTrendItem[] = Array.isArray((trendRes as any)?.data) ? (trendRes as any).data : []
      const catItems: CategoryDistributionItem[] = Array.isArray((categoryRes as any)?.data) ? (categoryRes as any).data : []
      const statusItems: ListingStatusItem[] = Array.isArray((statusRes as any)?.data) ? (statusRes as any).data : []
      const kwItems: KeywordVolumeItem[] = Array.isArray((keywordRes as any)?.data) ? (keywordRes as any).data : []

      setInventoryTrend(trendItems)
      setCategoryDistribution(catItems)
      setListingStatusData(statusItems)
      setKeywordVolume(kwItems)
    } catch (err) {
      console.error('Failed to fetch chart data:', err)
    } finally {
      setChartsLoading(false)
    }
  }

  /** 库存趋势数据，无真实数据时回退到 demo */
  const trendData = useMemo(() => {
    if (inventoryTrend.length === 0) return DEMO_TREND_DATA

    return {
      xData: inventoryTrend.map((item) => {
        const d = new Date(item.date)
        const weekDays = ['周日', '周一', '周二', '周三', '周四', '周五', '周六']
        return weekDays[d.getDay()]
      }),
      yData: inventoryTrend.map((item) => item.total_stock),
    }
  }, [inventoryTrend])

  /** 品类分布数据，无真实数据时回退到 demo */
  const categoryData = useMemo(() => {
    if (categoryDistribution.length === 0) return DEMO_CATEGORY_DATA

    return categoryDistribution.map((item) => ({
      name: item.category,
      value: item.count,
    }))
  }, [categoryDistribution])

  /** 上架状态分布数据，无真实数据时回退到 demo */
  const listingStatusChartData = useMemo(() => {
    if (listingStatusData.length === 0) return DEMO_LISTING_STATUS_DATA

    return listingStatusData.map((item) => ({
      name: LISTING_STATUS_LABELS[item.status] || item.status,
      value: item.count,
    }))
  }, [listingStatusData])

  /** 关键词搜索量数据，无真实数据时回退到 demo */
  const keywordChartData = useMemo(() => {
    if (keywordVolume.length === 0) return DEMO_KEYWORD_DATA

    return {
      words: keywordVolume.map((item) => item.word),
      volumes: keywordVolume.map((item) => item.search_volume),
    }
  }, [keywordVolume])

  /** 漏斗图数据 - 产品流程 */
  const funnelData = useMemo(() => {
    const totalProducts = summaryData.totalProducts || 48
    const totalSKUs = Math.round(totalProducts * 1.8)
    const listings = summaryData.pendingListings + Math.round(totalProducts * 0.7)
    const published = Math.round(totalProducts * 0.55)
    return [
      { name: '商品', value: totalProducts },
      { name: 'SKU', value: totalSKUs },
      { name: '上架', value: listings },
      { name: '已发布', value: published },
    ]
  }, [summaryData])

  /** 仪表盘健康分数 */
  const healthScore = useMemo(() => {
    let score = 100
    if (summaryData.alerts > 0) score -= Math.min(summaryData.alerts * 5, 30)
    if (summaryData.pendingListings > 5) score -= 10
    if (summaryData.totalProducts === 0) score -= 20
    return Math.max(0, Math.min(100, score))
  }, [summaryData])

  /** 品类饼图点击下钻 */
  const handleCategoryDrillDown = useCallback(
    (params: any) => {
      if (params.componentType !== 'series') return
      const categoryName = params.name
      const filtered = recentProducts.filter(p => p.category === categoryName)
      setDrillDownTitle(`品类: ${categoryName}`)
      setDrillDownItems(filtered)
      setDrillDownVisible(true)
    },
    [recentProducts],
  )

  /** 上架状态饼图点击下钻 */
  const handleStatusDrillDown = useCallback(
    (params: any) => {
      if (params.componentType !== 'series') return
      const statusName = params.name
      const matchedKey = Object.entries(LISTING_STATUS_LABELS).find(
        ([, label]) => label === statusName,
      )?.[0]
      if (matchedKey) {
        setDrillDownTitle(`状态: ${statusName}`)
        // In a real app, we'd fetch products by status; here we filter recent products
        setDrillDownItems(recentProducts.filter(p => p.status === matchedKey))
        setDrillDownVisible(true)
      }
    },
    [recentProducts],
  )

  // 库存趋势图配置
  const trendOption = useMemo(() => ({
    title: {
      text: `库存趋势 (近${trendDays}天)`,
      left: 'center',
    },
    tooltip: { trigger: 'axis' },
    xAxis: {
      type: 'category',
      data: trendData.xData,
    },
    yAxis: { type: 'value' },
    dataZoom: [
      {
        type: 'inside',
        start: 0,
        end: 100,
      },
    ],
    series: [
      {
        name: '库存量',
        type: 'line',
        smooth: true,
        data: trendData.yData,
        areaStyle: {
          color: {
            type: 'linear',
            x: 0, y: 0, x2: 0, y2: 1,
            colorStops: [
              { offset: 0, color: 'rgba(24, 144, 255, 0.3)' },
              { offset: 1, color: 'rgba(24, 144, 255, 0.05)' },
            ],
          },
        },
        itemStyle: { color: '#1890ff' },
      },
    ],
  }), [trendDays, trendData])

  // 品类分布图配置
  const categoryOption = useMemo(() => ({
    title: { text: '品类分布', left: 'center' },
    tooltip: { trigger: 'item' },
    legend: { bottom: 0 },
    series: [
      {
        type: 'pie',
        radius: ['40%', '70%'],
        data: categoryData,
        emphasis: {
          itemStyle: {
            shadowBlur: 10,
            shadowOffsetX: 0,
            shadowColor: 'rgba(0, 0, 0, 0.5)',
          },
        },
      },
    ],
  }), [categoryData])

  // 上架状态分布图配置
  const listingStatusOption = useMemo(() => ({
    title: { text: '上架状态分布', left: 'center' },
    tooltip: { trigger: 'item' },
    legend: { bottom: 0 },
    series: [
      {
        type: 'pie',
        radius: ['40%', '70%'],
        data: listingStatusChartData,
        itemStyle: {
          color: (params: any) => {
            const statusKeys = Object.keys(LISTING_STATUS_LABELS)
            const matchedKey = statusKeys.find(
              (k) => LISTING_STATUS_LABELS[k] === params.name
            )
            return matchedKey ? LISTING_STATUS_COLORS[matchedKey] : undefined
          },
        },
        emphasis: {
          itemStyle: {
            shadowBlur: 10,
            shadowOffsetX: 0,
            shadowColor: 'rgba(0, 0, 0, 0.5)',
          },
        },
      },
    ],
  }), [listingStatusChartData])

  // 关键词搜索量图配置
  const keywordOption = useMemo(() => ({
    title: { text: '关键词搜索量 Top 10', left: 'center' },
    tooltip: {
      trigger: 'axis',
      axisPointer: { type: 'shadow' },
    },
    grid: {
      left: '3%',
      right: '4%',
      bottom: '3%',
      top: '15%',
      containLabel: true,
    },
    xAxis: {
      type: 'category',
      data: keywordChartData.words,
      axisLabel: {
        rotate: 30,
        fontSize: 11,
      },
    },
    yAxis: {
      type: 'value',
      name: '搜索量',
    },
    series: [
      {
        name: '月搜索量',
        type: 'bar',
        data: keywordChartData.volumes,
        itemStyle: {
          color: {
            type: 'linear',
            x: 0, y: 0, x2: 0, y2: 1,
            colorStops: [
              { offset: 0, color: '#52c41a' },
              { offset: 1, color: '#95de64' },
            ],
          },
          borderRadius: [4, 4, 0, 0],
        },
      },
    ],
  }), [keywordChartData])

  // 最近商品表格列
  const productColumns = useMemo(() => [
    { title: 'ID', dataIndex: 'id', key: 'id', width: 60 },
    {
      title: '商品名称',
      dataIndex: 'title_cn',
      key: 'title_cn',
      ellipsis: true,
      render: (text: string, record: ProductItem) => text || record.title_en || '-',
    },
    {
      title: '类目',
      dataIndex: 'category',
      key: 'category',
      width: 120,
      render: (text: string) => text || '-',
    },
    {
      title: '状态',
      dataIndex: 'status',
      key: 'status',
      width: 100,
      render: (status: string) => {
        const statusMap: Record<string, { color: string; text: string }> = {
          active: { color: 'success', text: '已上架' },
          draft: { color: 'default', text: '草稿' },
          pending: { color: 'warning', text: '待处理' },
          processing: { color: 'processing', text: '处理中' },
          completed: { color: 'success', text: '已完成' },
          failed: { color: 'error', text: '失败' },
          archived: { color: 'default', text: '已归档' },
        }
        const s = statusMap[status] || { color: 'default', text: status }
        return <Tag color={s.color}>{s.text}</Tag>
      },
    },
    {
      title: '创建时间',
      dataIndex: 'created_at',
      key: 'created_at',
      width: 170,
      render: (text: string) => (text ? new Date(text).toLocaleString('zh-CN') : '-'),
    },
  ], [])

  return (
    <div>
      <Title level={4} style={{ marginBottom: 24 }}>数据看板</Title>

      {error && (
        <Alert
          message={error}
          type="warning"
          showIcon
          closable
          style={{ marginBottom: 16 }}
          onClose={() => setError(null)}
        />
      )}

      {/* 统计卡片 */}
      <Row gutter={[16, 16]} style={{ marginBottom: 24 }}>
        {[
          { title: '商品总数', value: summaryData.totalProducts, icon: <ShoppingOutlined />, color: '#1890ff' },
          { title: '店铺数量', value: summaryData.totalStores, icon: <CloudUploadOutlined />, color: '#52c41a' },
          { title: '待审核', value: summaryData.pendingListings, icon: <EditOutlined />, color: '#faad14' },
          { title: '监控预警', value: summaryData.alerts, icon: <WarningOutlined />, color: '#ff4d4f' },
        ].map((stat, idx) => (
          <Col xs={12} sm={12} md={6} key={idx}>
            <Card hoverable>
              {loading ? (
                <Skeleton active paragraph={{ rows: 1 }} />
              ) : (
                <Statistic
                  title={stat.title}
                  value={stat.value}
                  prefix={stat.icon}
                  valueStyle={{ color: stat.color }}
                />
              )}
            </Card>
          </Col>
        ))}
      </Row>

      {/* 图表区域 - 上排：库存趋势 + 品类分布 */}
      <Row gutter={[16, 16]} style={{ marginBottom: 24 }}>
        <Col xs={24} lg={14}>
          <ChartCard
            title="库存趋势"
            subtitle={`近${trendDays}天数据，可滚轮缩放`}
            loading={chartsLoading}
            height={300}
            option={trendOption}
            onRefresh={() => fetchChartData(trendDays)}
            extra={
              <Radio.Group
                size="small"
                value={trendDays}
                onChange={(e) => setTrendDays(e.target.value)}
                style={{ marginLeft: 8 }}
              >
                <Radio.Button value={7}>7天</Radio.Button>
                <Radio.Button value={30}>30天</Radio.Button>
                <Radio.Button value={90}>90天</Radio.Button>
              </Radio.Group>
            }
          />
        </Col>
        <Col xs={24} lg={10}>
          <ChartCard
            title="品类分布"
            subtitle="点击扇区查看该品类商品"
            loading={chartsLoading}
            height={300}
            option={categoryOption}
            onEvents={{ click: handleCategoryDrillDown }}
          />
        </Col>
      </Row>

      {/* 图表区域 - 中排：漏斗图 + 健康仪表盘 */}
      <Row gutter={[16, 16]} style={{ marginBottom: 24 }}>
        <Col xs={24} lg={12}>
          <ChartCard
            title="产品流程漏斗"
            subtitle="商品 → SKU → 上架 → 已发布"
            loading={chartsLoading}
            height={300}
            option={{}}
            showExport={false}
          >
            <Spin spinning={chartsLoading}>
              <FunnelChart
                data={funnelData}
                height={300}
                onSegmentClick={(item) => {
                  getHolderMessage().info(`${item.name}: ${item.value}`)
                }}
              />
            </Spin>
          </ChartCard>
        </Col>
        <Col xs={24} lg={12}>
          <Card
            title={
              <Space>
                <DashboardOutlined />
                <span>系统健康度</span>
              </Space>
            }
            loading={chartsLoading}
          >
            <GaugeChart
              value={healthScore}
              subtitle={healthScore >= 80 ? '状态良好' : healthScore >= 60 ? '需关注' : '需处理'}
              height={260}
            />
          </Card>
        </Col>
      </Row>

      {/* 图表区域 - 下排：关键词搜索量 + 上架状态分布 */}
      <Row gutter={[16, 16]} style={{ marginBottom: 24 }}>
        <Col xs={24} lg={14}>
          <ChartCard
            title="关键词搜索量 Top 10"
            loading={chartsLoading}
            height={300}
            option={keywordOption}
          />
        </Col>
        <Col xs={24} lg={10}>
          <ChartCard
            title="上架状态分布"
            subtitle="点击查看该状态商品"
            loading={chartsLoading}
            height={300}
            option={listingStatusOption}
            onEvents={{ click: handleStatusDrillDown }}
          />
        </Col>
      </Row>

      {/* 最近商品 */}
      <Card title="最近商品">
        <Table
          columns={productColumns}
          dataSource={recentProducts}
          rowKey="id"
          pagination={false}
          size="small"
          loading={loading}
          locale={{
            emptyText: (
              <Empty description="暂无商品数据" style={{ padding: '32px 0' }}>
                <Button type="primary" icon={<PlusOutlined />} onClick={() => window.location.hash = '#/products'}>
                  去添加商品
                </Button>
              </Empty>
            ),
          }}
        />
      </Card>

      {/* Drill-down Modal */}
      <Modal
        title={drillDownTitle}
        open={drillDownVisible}
        onCancel={() => setDrillDownVisible(false)}
        footer={null}
        width={700}
      >
        {drillDownItems.length > 0 ? (
          <Table
            columns={productColumns}
            dataSource={drillDownItems}
            rowKey="id"
            pagination={false}
            size="small"
          />
        ) : (
          <List
            dataSource={[]}
            locale={{ emptyText: '暂无匹配商品' }}
            renderItem={() => null}
          />
        )}
      </Modal>
    </div>
  )
}

export default Dashboard
