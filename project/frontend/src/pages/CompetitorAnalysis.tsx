import { useEffect, useMemo, useState } from 'react'
import {
  Alert,
  Avatar,
  Button,
  Card,
  Col,
  Descriptions,
  Divider,
  Empty,
  Form,
  Image,
  Input,
  List,
  Progress,
  Row,
  Space,
  Statistic,
  Steps,
  Table,
  Tag,
  Typography,
  theme,
} from 'antd'
import {
  BarChartOutlined,
  CheckCircleOutlined,
  FileSearchOutlined,
  FundProjectionScreenOutlined,
  LinkOutlined,
  ReloadOutlined,
  SearchOutlined,
  WarningOutlined,
} from '@ant-design/icons'
import {
  competitorAnalysisApi,
  type CompetitorAnalysisData,
  type CompetitorAnalysisRequest,
  type CompetitorProduct,
} from '../services/api'
import { getHolderMessage } from '../utils/antdHolder'

const { Title, Text, Paragraph } = Typography

const WORKFLOW_STAGES = [
  { title: '获取商品', description: '从第三方 API 获取商品详情' },
  { title: '匹配竞品池', description: '按商品属性匹配相似竞品' },
  { title: '多维度分析', description: '比较价格、评分、评价、排名与内容' },
  { title: '生成报告', description: '汇总 Agent 结论与行动建议' },
]

const numberOrDash = (value: number | null | undefined, suffix = '') =>
  value === null || value === undefined ? '-' : `${value}${suffix}`

const moneyOrDash = (value: number | null | undefined, currency?: string | null) =>
  value === null || value === undefined ? '-' : `${currency ? `${currency} ` : ''}${value.toFixed(2)}`

const percentOrDash = (value: number | null | undefined) =>
  value === null || value === undefined ? '-' : `${value.toFixed(1)}%`

const extractAsin = (value: string) => {
  if (!value.trim()) return ''
  try {
    const url = new URL(value.trim())
    const pathMatch = url.pathname.match(/(?:\/dp\/|\/gp\/product\/|\/product\/)([A-Z0-9]{10})(?:[/?]|$)/i)
    const queryAsin = url.searchParams.get('asin')
    return (pathMatch?.[1] || queryAsin || '').toUpperCase()
  } catch {
    return ''
  }
}

const productImage = (product: CompetitorProduct) => {
  if (product.image) {
    return <Image width={48} height={48} src={product.image} alt={product.title || product.asin} preview />
  }
  return <Avatar shape="square" size={48} icon={<FileSearchOutlined />} />
}

const errorMessage = (error: unknown) => {
  const candidate = error as {
    message?: string
    parsedError?: { message?: string }
    response?: { data?: { message?: string } }
  }
  return candidate?.parsedError?.message || candidate?.response?.data?.message || candidate?.message || '分析失败，请检查链接后重试'
}

const CompetitorAnalysis = () => {
  const [form] = Form.useForm<CompetitorAnalysisRequest>()
  const [analyzing, setAnalyzing] = useState(false)
  const [stage, setStage] = useState(0)
  const [report, setReport] = useState<CompetitorAnalysisData | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [autoAsin, setAutoAsin] = useState('')
  const { token } = theme.useToken()

  useEffect(() => {
    if (!analyzing) return
    const timer = window.setInterval(() => {
      setStage((current) => Math.min(current + 1, WORKFLOW_STAGES.length - 1))
    }, 2500)
    return () => window.clearInterval(timer)
  }, [analyzing])

  const handleUrlChange = (event: React.ChangeEvent<HTMLInputElement>) => {
    const asin = extractAsin(event.target.value)
    const currentAsin = form.getFieldValue('asin')
    if (asin && (!currentAsin || currentAsin === autoAsin)) {
      form.setFieldValue('asin', asin)
      setAutoAsin(asin)
    } else if (!asin && currentAsin === autoAsin) {
      form.setFieldValue('asin', undefined)
      setAutoAsin('')
    }
  }

  const handleAnalyze = async () => {
    try {
      const values = await form.validateFields()
      setError(null)
      setReport(null)
      setStage(0)
      setAnalyzing(true)
      const response = await competitorAnalysisApi.analyze({
        source_url: values.source_url.trim(),
        asin: values.asin?.trim() || undefined,
        sku: values.sku?.trim() || undefined,
      })
      const raw = response as any
      const envelope = raw?.data?.source_product ? raw : raw?.data || raw
      if (envelope?.code !== undefined && envelope.code !== 200 && envelope.code !== 0) {
        throw new Error(envelope.message || '竞品分析失败')
      }
      const data = envelope?.data || envelope
      if (!data?.source_product || !Array.isArray(data.competitor_pool)) {
        throw new Error('服务返回的数据不完整，请稍后重试')
      }
      setReport(data as CompetitorAnalysisData)
      setStage(WORKFLOW_STAGES.length)
      getHolderMessage().success('竞品分析报告已生成')
    } catch (caught) {
      const message = errorMessage(caught)
      setError(message)
      getHolderMessage().error(message)
    } finally {
      setAnalyzing(false)
    }
  }

  const dimensionRows = useMemo(() => {
    if (!report) return []
    const { pricing, ratings, reviews, ranking, content } = report.dimensions
    return [
      { key: 'pricing-source', dimension: '价格', metric: '目标商品价格', source: moneyOrDash(pricing.source_price, report.source_product.currency), benchmark: moneyOrDash(pricing.average_competitor_price, report.source_product.currency), delta: percentOrDash(pricing.source_vs_average_pct) },
      { key: 'pricing-range', dimension: '价格', metric: '竞品价格区间', source: '-', benchmark: `${moneyOrDash(pricing.min_competitor_price, report.source_product.currency)} - ${moneyOrDash(pricing.max_competitor_price, report.source_product.currency)}`, delta: '-' },
      { key: 'ratings-source', dimension: '评分', metric: '星级', source: numberOrDash(ratings.source_rating, ' / 5'), benchmark: numberOrDash(ratings.average_competitor_rating, ' / 5'), delta: numberOrDash(ratings.source_vs_average) },
      { key: 'reviews-source', dimension: '评价', metric: '评价数', source: numberOrDash(reviews.source_review_count), benchmark: numberOrDash(reviews.average_competitor_reviews), delta: percentOrDash(reviews.source_vs_average_pct) },
      { key: 'reviews-max', dimension: '评价', metric: '竞品最高评价数', source: '-', benchmark: numberOrDash(reviews.max_competitor_reviews), delta: '-' },
      { key: 'ranking-source', dimension: '排名', metric: 'BSR', source: numberOrDash(ranking.source_bsr), benchmark: numberOrDash(ranking.average_competitor_bsr), delta: numberOrDash(ranking.source_vs_best) },
      { key: 'ranking-best', dimension: '排名', metric: '最佳竞品 BSR', source: '-', benchmark: numberOrDash(ranking.best_competitor_bsr), delta: '-' },
      { key: 'content-title', dimension: '内容', metric: '标题长度', source: numberOrDash(content.source_title_length), benchmark: numberOrDash(content.average_competitor_title_length), delta: '-' },
      { key: 'content-bullets', dimension: '内容', metric: 'Bullet 数量', source: numberOrDash(content.source_bullet_count), benchmark: numberOrDash(content.average_competitor_bullet_count), delta: '-' },
    ]
  }, [report])

  const competitorColumns = [
    {
      title: '竞品',
      key: 'product',
      fixed: 'left' as const,
      width: 260,
      render: (_: unknown, record: CompetitorProduct) => (
        <Space align="start">
          {productImage(record)}
          <div style={{ minWidth: 150 }}>
            <Text strong ellipsis={{ tooltip: record.title }}>{record.title || '-'}</Text>
            <div><Text type="secondary">ASIN: {record.asin || '-'}</Text></div>
            {record.brand && <Tag>{record.brand}</Tag>}
          </div>
        </Space>
      ),
    },
    { title: '价格', key: 'price', width: 120, render: (_: unknown, record: CompetitorProduct) => moneyOrDash(record.price, record.currency) },
    { title: '评分', dataIndex: 'rating', key: 'rating', width: 90, render: (value: number | null) => numberOrDash(value, ' / 5') },
    { title: '评价数', dataIndex: 'review_count', key: 'review_count', width: 100, render: (value: number | null) => numberOrDash(value) },
    { title: 'BSR', dataIndex: 'bsr', key: 'bsr', width: 100, render: (value: number | null) => numberOrDash(value) },
    { title: '相似度', dataIndex: 'similarity_score', key: 'similarity_score', width: 100, render: (value: number | null) => value === null || value === undefined ? '-' : `${value <= 1 ? Math.round(value * 100) : Math.round(value)}%` },
    { title: '商品链接', key: 'url', width: 110, render: (_: unknown, record: CompetitorProduct) => record.url ? <Button type="link" href={record.url} target="_blank" rel="noreferrer" icon={<LinkOutlined />}>打开</Button> : '-' },
  ]

  const renderList = (items: string[], emptyText: string) => items?.length ? <List size="small" dataSource={items} renderItem={(item, index) => <List.Item><Space align="start"><Tag color="blue">{index + 1}</Tag><Text>{item}</Text></Space></List.Item>} /> : <Text type="secondary">{emptyText}</Text>

  return (
    <div>
      <Title level={4} style={{ marginBottom: 8 }}>
        <Space><FundProjectionScreenOutlined />竞品分析</Space>
      </Title>
      <Paragraph type="secondary" style={{ marginBottom: 24 }}>
        输入 Amazon 商品链接，系统将获取商品信息、匹配竞品池并生成多维度分析。SKU 是业务侧可选标识，并非 Amazon 商品必有字段；ASIN 将从链接自动识别并由后端最终确认。
      </Paragraph>

      <Card title={<Space><SearchOutlined />分析输入</Space>} style={{ marginBottom: 24 }}>
        <Form
          form={form}
          layout="vertical"
          onFinish={handleAnalyze}
          onValuesChange={(changed) => { if (changed.source_url !== undefined) handleUrlChange({ target: { value: changed.source_url } } as React.ChangeEvent<HTMLInputElement>) }}
        >
          <Row gutter={[16, 0]}>
            <Col xs={24} lg={14}>
              <Form.Item
                name="source_url"
                label="Amazon 商品 URL"
                rules={[
                  { required: true, message: '请输入 Amazon 商品 URL' },
                  { type: 'url', message: '请输入完整 URL，例如 https://www.amazon.com/dp/...' },
                  { validator: (_, value) => !value || /amazon\./i.test(value) ? Promise.resolve() : Promise.reject(new Error('链接必须是 Amazon 商品链接')) },
                ]}
              >
                <Input id="competitor-source-url" size="large" prefix={<LinkOutlined />} placeholder="https://www.amazon.com/dp/B0..." onChange={handleUrlChange} />
              </Form.Item>
            </Col>
            <Col xs={24} sm={12} lg={5}>
              <Form.Item name="asin" label="ASIN（可选）" extra={autoAsin ? `已从 URL 识别：${autoAsin}，提交时由后端再次确认` : '可手工补充，后端会校验与 URL 是否一致'}>
                <Input id="competitor-asin" size="large" placeholder="例如 B0XXXXXXXX" maxLength={10} onChange={(event) => { setAutoAsin(''); form.setFieldValue('asin', event.target.value.toUpperCase()) }} />
              </Form.Item>
            </Col>
            <Col xs={24} sm={12} lg={5}>
              <Form.Item name="sku" label="SKU（可选）" extra="SKU 为内部业务标识，Amazon 不一定提供">
                <Input id="competitor-sku" size="large" placeholder="内部 SKU" />
              </Form.Item>
            </Col>
          </Row>
          <Row gutter={[16, 0]}>
            <Col xs={24}>
              <Form.Item>
                <Button type="primary" htmlType="submit" size="large" icon={<BarChartOutlined />} loading={analyzing} disabled={analyzing}>
                  开始竞品分析
                </Button>
              </Form.Item>
            </Col>
          </Row>
        </Form>
      </Card>

      {analyzing && (
        <Card title="分析进度" style={{ marginBottom: 24 }}>
          <Steps current={stage} items={WORKFLOW_STAGES} responsive />
          <Progress percent={Math.min(Math.round((stage / WORKFLOW_STAGES.length) * 100), 96)} status="active" style={{ marginTop: 24 }} />
          <Text type="secondary">第三方数据获取和 Agent 分析通常需要一些时间，请保持当前页面打开。</Text>
        </Card>
      )}

      {error && !analyzing && (
        <Alert
          type="error"
          showIcon
          icon={<WarningOutlined />}
          message="竞品分析失败"
          description={error}
          action={<Button icon={<ReloadOutlined />} onClick={handleAnalyze}>重试</Button>}
          style={{ marginBottom: 24 }}
        />
      )}

      {report ? (
        <Space direction="vertical" size={24} style={{ width: '100%' }}>
          {report.metadata?.warnings?.length > 0 && (
            <Alert type="warning" showIcon message="数据提示" description={<List size="small" dataSource={report.metadata.warnings} renderItem={(warning) => <List.Item>{warning}</List.Item>} />} />
          )}

          <Card title={<Space><CheckCircleOutlined />目标商品</Space>}>
            <Row gutter={[24, 16]}>
              <Col xs={24} md={4}>{productImage(report.source_product)}</Col>
              <Col xs={24} md={14}>
                <Title level={5} style={{ marginTop: 0 }}>{report.source_product.title || '-'}</Title>
                <Descriptions size="small" column={{ xs: 1, sm: 2 }}>
                  <Descriptions.Item label="ASIN">{report.source_product.asin || '-'}</Descriptions.Item>
                  <Descriptions.Item label="SKU">{report.source_product.sku || form.getFieldValue('sku') || '-'}</Descriptions.Item>
                  <Descriptions.Item label="品牌">{report.source_product.brand || '-'}</Descriptions.Item>
                  <Descriptions.Item label="价格">{moneyOrDash(report.source_product.price, report.source_product.currency)}</Descriptions.Item>
                  <Descriptions.Item label="评分">{numberOrDash(report.source_product.rating, ' / 5')}</Descriptions.Item>
                  <Descriptions.Item label="评价数">{numberOrDash(report.source_product.review_count)}</Descriptions.Item>
                  <Descriptions.Item label="BSR">{numberOrDash(report.source_product.bsr)}</Descriptions.Item>
                </Descriptions>
              </Col>
              <Col xs={24} md={6}>
                {report.source_product.url && <Button type="link" href={report.source_product.url} target="_blank" rel="noreferrer" icon={<LinkOutlined />}>查看 Amazon 商品</Button>}
              </Col>
            </Row>
          </Card>

          <Card title={<Space><BarChartOutlined />统计摘要</Space>}>
            <Row gutter={[16, 16]}>
              <Col xs={12} sm={8} lg={4}><Statistic title="竞品数" value={report.summary.competitor_count} /></Col>
              <Col xs={12} sm={8} lg={4}><Statistic title="平均价格" value={report.summary.average_price === null ? '-' : report.summary.average_price} precision={2} /></Col>
              <Col xs={12} sm={8} lg={4}><Statistic title="价格区间" value={`${moneyOrDash(report.summary.min_price, report.source_product.currency)} - ${moneyOrDash(report.summary.max_price, report.source_product.currency)}`} /></Col>
              <Col xs={12} sm={8} lg={4}><Statistic title="平均评分" value={report.summary.average_rating === null ? '-' : report.summary.average_rating} precision={1} suffix={report.summary.average_rating === null ? '' : ' / 5'} /></Col>
              <Col xs={12} sm={8} lg={4}><Statistic title="竞品总评价" value={report.summary.total_reviews ?? '-'} /></Col>
              <Col xs={12} sm={8} lg={4}><Statistic title="最佳 BSR" value={report.summary.best_bsr ?? '-'} /></Col>
            </Row>
          </Card>

          <Card title={<Space><BarChartOutlined />多维度分析</Space>}>
            <Table size="small" bordered pagination={false} scroll={{ x: 720 }} dataSource={dimensionRows} columns={[
              { title: '维度', dataIndex: 'dimension', key: 'dimension', width: 90 },
              { title: '指标', dataIndex: 'metric', key: 'metric', width: 180 },
              { title: '目标商品', dataIndex: 'source', key: 'source', width: 170 },
              { title: '竞品基准', dataIndex: 'benchmark', key: 'benchmark', width: 190 },
              { title: '差异', dataIndex: 'delta', key: 'delta', width: 120 },
            ]} />
          </Card>

          <Card title={<Space><FundProjectionScreenOutlined />竞品池</Space>}>
            {report.competitor_pool.length > 0 ? <Table rowKey="asin" size="middle" bordered scroll={{ x: 1000 }} pagination={{ pageSize: 10, showSizeChanger: false }} dataSource={report.competitor_pool} columns={competitorColumns} /> : <Empty description="未匹配到竞品" />}
          </Card>

          <Row gutter={[24, 24]}>
            <Col xs={24} lg={12}>
              <Card title="Agent 总结"><Paragraph style={{ whiteSpace: 'pre-wrap' }}>{report.executive_summary || '暂无总结'}</Paragraph></Card>
            </Col>
            <Col xs={24} lg={12}>
              <Card title="数据来源">
                <Descriptions size="small" column={1}>
                  <Descriptions.Item label="来源">{report.metadata.source || '-'}</Descriptions.Item>
                  <Descriptions.Item label="生成方式">{report.metadata.generated_by === 'llm' ? 'LLM' : '规则回退'}</Descriptions.Item>
                  <Descriptions.Item label="模型/提供商">{report.metadata.llm_provider || '-'}</Descriptions.Item>
                  <Descriptions.Item label="查询关键词">{report.metadata.query_keywords?.join('、') || '-'}</Descriptions.Item>
                </Descriptions>
              </Card>
            </Col>
            <Col xs={24} md={8}><Card title="机会"><Divider style={{ margin: '0 0 12px' }} />{renderList(report.opportunities, '暂无机会提示')}</Card></Col>
            <Col xs={24} md={8}><Card title="风险"><Divider style={{ margin: '0 0 12px' }} />{renderList(report.risks, '暂无风险提示')}</Card></Col>
            <Col xs={24} md={8}><Card title="优先级建议"><Divider style={{ margin: '0 0 12px' }} />{renderList(report.recommendations, '暂无行动建议')}</Card></Col>
          </Row>
        </Space>
      ) : !analyzing && !error ? (
        <Card><Empty image={Empty.PRESENTED_IMAGE_SIMPLE} description="提交 Amazon 商品链接后查看竞品报告" /></Card>
      ) : null}

      <div style={{ color: token.colorTextSecondary, fontSize: 12, marginTop: 16 }}>
        <Text type="secondary">数据由第三方 Amazon 抓取服务提供，价格、评分、排名等字段可能因站点和时间而缺失。</Text>
      </div>
    </div>
  )
}

export default CompetitorAnalysis
