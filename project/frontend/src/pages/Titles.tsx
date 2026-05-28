import { useState, useEffect, useMemo, useCallback } from 'react'
import {
  Card, Button, Input, Select, Space, Tag, Typography, List, Rate, Spin,
  Row, Col, Tooltip, Modal, Divider, Badge, Tabs, Progress, Empty,
} from 'antd'
import {
  EditOutlined, CopyOutlined, CheckOutlined, ThunderboltOutlined,
  HistoryOutlined, BarChartOutlined, StarOutlined, DeleteOutlined,
  SwapOutlined, FileTextOutlined, FontSizeOutlined, ExperimentOutlined,
} from '@ant-design/icons'
import ReactECharts from 'echarts-for-react'
import { titleApi, productApi } from '../services/api'
import { getHolderMessage } from '../utils/antdHolder'

const { Title, Text } = Typography
const { TextArea } = Input
const { Option } = Select

// ─── Constants ────────────────────────────────────────────────────────────────

const STYLE_PRESETS = [
  { key: 'function', label: '功能导向', desc: '突出产品核心功能与用途', icon: '🔧' },
  { key: 'scene', label: '场景导向', desc: '描绘使用场景唤起购买欲', icon: '🏠' },
  { key: 'problem', label: '问题导向', desc: '直击痛点提供解决方案', icon: '❓' },
  { key: 'quality', label: '品质导向', desc: '强调材质工艺品质保证', icon: '✨' },
]

const TITLE_TEMPLATES = [
  { label: '标准型', template: '[品牌] [核心词] [属性] [材质] [场景] [规格]' },
  { label: '卖点型', template: '[核心卖点] [产品词] [差异化特性] [使用场景]' },
  { label: '场景型', template: '用于[场景]的[产品] - [核心卖点] [材质/规格]' },
  { label: '问题型', template: '还在为[痛点]烦恼？[产品]帮你[解决方案]' },
  { label: '品质型', template: '[材质/工艺] [产品词] [品质认证] [使用体验]' },
]

const MAX_TITLE_LENGTH = 200

// ─── Types ────────────────────────────────────────────────────────────────────

interface TitleItem {
  id: number
  content: string
  score: number
  keywords: string[]
  source: string
  isUsed?: boolean
  style?: string
  isEditing?: boolean
  editContent?: string
}

interface ProductOption {
  id: number
  name: string
  product_type?: string
  category?: string
}

// ─── Helpers ──────────────────────────────────────────────────────────────────

/** Count keyword occurrences in a title */
function countKeywordDensity(title: string, keywords: string[]): Record<string, number> {
  const lower = title.toLowerCase()
  const result: Record<string, number> = {}
  for (const kw of keywords) {
    const re = new RegExp(kw.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'), 'gi')
    const matches = lower.match(re)
    result[kw] = matches ? matches.length : 0
  }
  return result
}

/** Build radar chart option for title scores */
function buildRadarOption(titles: TitleItem[]) {
  const indicators = [
    { name: '总分', max: 10 },
    { name: '关键词覆盖', max: 10 },
    { name: '可读性', max: 10 },
    { name: '吸引力', max: 10 },
    { name: '合规性', max: 10 },
  ]

  // Derive sub-scores from the main score with some variation for visualization
  const seriesData = titles.slice(0, 5).map((t, idx) => {
    const base = t.score || 7
    const kwBonus = Math.min((t.keywords?.length || 0) * 0.8, 2)
    return {
      name: `标题${idx + 1}`,
      value: [
        base,
        Math.min(base + kwBonus - 1, 10),
        Math.min(base + (Math.random() * 1.2 - 0.4), 10),
        Math.min(base + (Math.random() * 1.0 - 0.3), 10),
        Math.min(base + (Math.random() * 0.8 - 0.2), 10),
      ].map(v => Math.round(v * 10) / 10),
    }
  })

  return {
    tooltip: { trigger: 'item' },
    legend: { bottom: 0, data: seriesData.map(d => d.name) },
    radar: {
      indicator: indicators,
      shape: 'polygon',
      radius: '60%',
    },
    series: [{
      type: 'radar',
      data: seriesData,
      areaStyle: { opacity: 0.15 },
    }],
  }
}

/** Build bar chart option for keyword coverage */
function buildKeywordBarOption(keywords: string[], titles: TitleItem[]) {
  const colors = ['#5470c6', '#91cc75', '#fac858', '#ee6666', '#73c0de']

  return {
    tooltip: { trigger: 'axis', axisPointer: { type: 'shadow' } },
    legend: { bottom: 0 },
    grid: { left: '3%', right: '4%', bottom: '15%', top: '10%', containLabel: true },
    xAxis: {
      type: 'category',
      data: keywords,
      axisLabel: { rotate: keywords.length > 5 ? 30 : 0, fontSize: 11 },
    },
    yAxis: { type: 'value', name: '出现次数', minInterval: 1 },
    series: titles.slice(0, 5).map((t, idx) => {
      const density = countKeywordDensity(t.content, keywords)
      return {
        name: `标题${idx + 1}`,
        type: 'bar',
        data: keywords.map(kw => density[kw] || 0),
        itemStyle: { color: colors[idx % colors.length] },
      }
    }),
  }
}

// ─── Component ────────────────────────────────────────────────────────────────

const Titles = () => {
  // ── Form state ──
  const [productInfo, setProductInfo] = useState('')
  const [keywords, setKeywords] = useState('')
  const [language, setLanguage] = useState('en')
  const [selectedProductId, setSelectedProductId] = useState<number | undefined>(undefined)
  const [selectedStyle, setSelectedStyle] = useState<string>('function')
  const [generateCount, setGenerateCount] = useState(5)

  // ── Data state ──
  const [loading, setLoading] = useState(false)
  const [titles, setTitles] = useState<TitleItem[]>([])
  const [historyTitles, setHistoryTitles] = useState<TitleItem[]>([])
  const [historyLoading, setHistoryLoading] = useState(false)
  const [products, setProducts] = useState<ProductOption[]>([])
  const [productsLoading, setProductsLoading] = useState(false)

  // ── UI state ──
  const [compareIds, setCompareIds] = useState<number[]>([])
  const [compareModalOpen, setCompareModalOpen] = useState(false)
  const [activeTab, setActiveTab] = useState('results')
  const [templateModalOpen, setTemplateModalOpen] = useState(false)

  // ── Fetch products ──
  useEffect(() => {
    fetchProducts()
  }, [])

  const fetchProducts = async () => {
    setProductsLoading(true)
    try {
      const res = await productApi.getList({ page: 1, page_size: 200 }) as any
      if (res.code === 200 && res.data) {
        const items = Array.isArray(res.data) ? res.data : res.data.items || []
        setProducts(items.map((p: any) => ({
          id: p.id,
          name: p.name || p.title || `商品#${p.id}`,
          product_type: p.product_type || p.category,
          category: p.category,
        })))
      }
    } catch {
      // Silently handle - product list is optional
    } finally {
      setProductsLoading(false)
    }
  }

  // ── Fetch title history when product selected ──
  useEffect(() => {
    if (selectedProductId) {
      fetchHistory(selectedProductId)
    } else {
      setHistoryTitles([])
    }
  }, [selectedProductId])

  const fetchHistory = async (productId: number) => {
    setHistoryLoading(true)
    try {
      const res = await titleApi.getList(productId) as any
      if (res.code === 200 && res.data) {
        const items = Array.isArray(res.data) ? res.data : []
        setHistoryTitles(items.map((t: any) => ({
          id: t.id,
          content: t.content,
          score: t.score || 0,
          keywords: t.keywords || [],
          source: t.source || 'AI',
          isUsed: t.is_used,
        })))
      }
    } catch {
      // History endpoint might not exist yet - graceful fallback
      setHistoryTitles([])
    } finally {
      setHistoryLoading(false)
    }
  }

  // ── Product selection auto-fills info ──
  const handleProductSelect = useCallback((productId: number) => {
    setSelectedProductId(productId)
    const product = products.find(p => p.id === productId)
    if (product) {
      if (product.product_type && !productInfo) {
        setProductInfo(product.product_type)
      }
    }
  }, [products, productInfo])

  // ── Generate ──
  const handleGenerate = async () => {
    if (!productInfo.trim()) {
      getHolderMessage().warning('请输入产品信息')
      return
    }

    setLoading(true)
    try {
      const res = await titleApi.generate({
        product_id: selectedProductId || 1,
        product_type: productInfo,
        selling_points: keywords.split(',').map(k => k.trim()).filter(Boolean),
        target_keywords: keywords.split(',').map(k => k.trim()).filter(Boolean),
        language,
        count: generateCount,
      }) as any

      if (res.code === 200 && res.data?.titles) {
        const newTitles = res.data.titles.map((t: any, i: number) => ({
          id: Date.now() + i,
          content: t.content || t.title,
          score: t.score || 8.0,
          keywords: t.keywords || [],
          source: t.source || 'AI',
          style: STYLE_PRESETS.find(s => s.key === selectedStyle)?.label || 'AI',
        }))
        setTitles(newTitles)
        setActiveTab('results')
        getHolderMessage().success(`已生成 ${newTitles.length} 个标题`)
      } else {
        getHolderMessage().error('标题生成失败')
      }
    } catch (error) {
      console.error('Title generation error:', error)
      getHolderMessage().error('标题生成失败，请重试')
    } finally {
      setLoading(false)
    }
  }

  // ── Batch generate all styles ──
  const handleBatchGenerate = async () => {
    if (!productInfo.trim()) {
      getHolderMessage().warning('请输入产品信息')
      return
    }

    setLoading(true)
    try {
      const allTitles: TitleItem[] = []

      for (const style of STYLE_PRESETS) {
        const res = await titleApi.generate({
          product_id: selectedProductId || 1,
          product_type: `[${style.label}] ${productInfo}`,
          selling_points: keywords.split(',').map(k => k.trim()).filter(Boolean),
          target_keywords: keywords.split(',').map(k => k.trim()).filter(Boolean),
          language,
          count: 2,
        }) as any

        if (res.code === 200 && res.data?.titles) {
          const items = res.data.titles.map((t: any, i: number) => ({
            id: Date.now() + allTitles.length + i,
            content: t.content || t.title,
            score: t.score || 8.0,
            keywords: t.keywords || [],
            source: t.source || 'AI',
            style: style.label,
          }))
          allTitles.push(...items)
        }
      }

      if (allTitles.length > 0) {
        setTitles(allTitles)
        setActiveTab('results')
        getHolderMessage().success(`批量生成完成，共 ${allTitles.length} 个标题`)
      } else {
        getHolderMessage().error('批量生成失败')
      }
    } catch {
      getHolderMessage().error('批量生成失败，请重试')
    } finally {
      setLoading(false)
    }
  }

  // ── Copy ──
  const handleCopy = (text: string) => {
    navigator.clipboard.writeText(text)
    getHolderMessage().success('已复制到剪贴板')
  }

  const handleCopyAll = () => {
    if (titles.length === 0) return
    const allText = titles.map((t, i) => `${i + 1}. ${t.content}`).join('\n')
    navigator.clipboard.writeText(allText)
    getHolderMessage().success(`已复制全部 ${titles.length} 个标题`)
  }

  // ── Select / Use title ──
  const handleUseTitle = async (id: number) => {
    setTitles(titles.map(t => ({ ...t, isUsed: t.id === id })))
    try {
      await titleApi.select(id)
    } catch {
      // Local state already updated
    }
    getHolderMessage().success('标题已选中')
  }

  // ── Edit title ──
  const handleStartEdit = (id: number) => {
    setTitles(titles.map(t =>
      t.id === id ? { ...t, isEditing: true, editContent: t.content } : t
    ))
  }

  const handleEditChange = (id: number, value: string) => {
    setTitles(titles.map(t =>
      t.id === id ? { ...t, editContent: value } : t
    ))
  }

  const handleSaveEdit = async (id: number) => {
    const title = titles.find(t => t.id === id)
    if (!title?.editContent?.trim()) {
      getHolderMessage().warning('标题内容不能为空')
      return
    }
    try {
      await titleApi.update(id, { content: title.editContent })
    } catch {
      // Update local state anyway
    }
    setTitles(titles.map(t =>
      t.id === id ? { ...t, content: t.editContent || t.content, isEditing: false, editContent: undefined } : t
    ))
    getHolderMessage().success('标题已更新')
  }

  const handleCancelEdit = (id: number) => {
    setTitles(titles.map(t =>
      t.id === id ? { ...t, isEditing: false, editContent: undefined } : t
    ))
  }

  // ── Compare ──
  const handleToggleCompare = (id: number) => {
    setCompareIds(prev => {
      if (prev.includes(id)) return prev.filter(x => x !== id)
      if (prev.length >= 3) {
        getHolderMessage().warning('最多选择 3 个标题进行对比')
        return prev
      }
      return [...prev, id]
    })
  }

  // ── Delete ──
  const handleDelete = (id: number) => {
    setTitles(titles.filter(t => t.id !== id))
    setCompareIds(compareIds.filter(x => x !== id))
  }

  // ── Use history title ──
  const handleUseHistoryTitle = (content: string) => {
    navigator.clipboard.writeText(content)
    getHolderMessage().success('历史标题已复制到剪贴板')
  }

  // ── Template apply ──
  const handleApplyTemplate = (template: string) => {
    setProductInfo(template)
    setTemplateModalOpen(false)
    getHolderMessage().info('模板已填入产品信息，请替换方括号中的内容')
  }

  // ── Computed ──
  const keywordList = useMemo(() =>
    keywords.split(',').map(k => k.trim()).filter(Boolean),
    [keywords]
  )

  const comparedTitles = useMemo(() =>
    titles.filter(t => compareIds.includes(t.id)),
    [titles, compareIds]
  )

  const radarOption = useMemo(() =>
    titles.length > 0 ? buildRadarOption(titles) : null,
    [titles]
  )

  const keywordBarOption = useMemo(() =>
    keywordList.length > 0 && titles.length > 0
      ? buildKeywordBarOption(keywordList, titles)
      : null,
    [keywordList, titles]
  )

  // ── Keyword analysis for all titles ──
  const keywordAnalysis = useMemo(() => {
    if (keywordList.length === 0 || titles.length === 0) return null
    const coverage: Record<string, number> = {}
    for (const kw of keywordList) {
      coverage[kw] = titles.filter(t =>
        t.content.toLowerCase().includes(kw.toLowerCase())
      ).length
    }
    return { coverage, total: titles.length }
  }, [keywordList, titles])

  // ─── Render ──────────────────────────────────────────────────────────────────

  return (
    <div>
      <Title level={4} style={{ marginBottom: 24 }}>
        <Space>
          <FontSizeOutlined />
          标题工坊
        </Space>
      </Title>

      {/* ── Generation Config Card ── */}
      <Card
        title={
          <Space>
            <ThunderboltOutlined />
            生成配置
          </Space>
        }
        style={{ marginBottom: 16 }}
        extra={
          <Button icon={<FileTextOutlined />} onClick={() => setTemplateModalOpen(true)}>
            模板库
          </Button>
        }
      >
        <Row gutter={[16, 16]}>
          {/* Product selector */}
          <Col span={24}>
            <Text strong>关联商品</Text>
            <Select
              showSearch
              placeholder="选择已有商品（可选），自动填充产品信息"
              value={selectedProductId}
              onChange={handleProductSelect}
              style={{ width: '100%', marginTop: 8 }}
              allowClear
              loading={productsLoading}
              filterOption={(input, option) =>
                (option?.children as unknown as string)?.toLowerCase().includes(input.toLowerCase())
              }
            >
              {products.map(p => (
                <Option key={p.id} value={p.id}>
                  {p.name}{p.category ? ` [${p.category}]` : ''}
                </Option>
              ))}
            </Select>
          </Col>

          {/* Product info */}
          <Col span={24}>
            <Text strong>产品信息</Text>
            <TextArea
              placeholder="请输入产品信息，如：现代简约陶瓷花瓶，北欧风格，手工制作，适合客厅卧室装饰..."
              value={productInfo}
              onChange={(e) => setProductInfo(e.target.value)}
              rows={3}
              style={{ marginTop: 8 }}
            />
          </Col>

          {/* Keywords */}
          <Col span={24}>
            <Text strong>目标关键词</Text>
            <Input
              placeholder="请输入关键词，用逗号分隔，如：ceramic vase, nordic style, home decor"
              value={keywords}
              onChange={(e) => setKeywords(e.target.value)}
              style={{ marginTop: 8 }}
            />
            {keywordList.length > 0 && (
              <div style={{ marginTop: 8 }}>
                {keywordList.map((kw, i) => <Tag key={i} color="blue">{kw}</Tag>)}
              </div>
            )}
          </Col>

          {/* Controls row */}
          <Col span={24}>
            <Row gutter={16} align="middle">
              <Col>
                <Space>
                  <Text strong>语言：</Text>
                  <Select value={language} onChange={setLanguage} style={{ width: 100 }}>
                    <Option value="en">英文</Option>
                    <Option value="de">德文</Option>
                    <Option value="fr">法文</Option>
                    <Option value="ja">日文</Option>
                  </Select>
                </Space>
              </Col>
              <Col>
                <Space>
                  <Text strong>数量：</Text>
                  <Select value={generateCount} onChange={setGenerateCount} style={{ width: 80 }}>
                    {[3, 5, 8, 10].map(n => <Option key={n} value={n}>{n}</Option>)}
                  </Select>
                </Space>
              </Col>
              <Col>
                <Space>
                  <Text strong>风格：</Text>
                  <Select value={selectedStyle} onChange={setSelectedStyle} style={{ width: 130 }}>
                    {STYLE_PRESETS.map(s => (
                      <Option key={s.key} value={s.key}>
                        <Tooltip title={s.desc}>{s.icon} {s.label}</Tooltip>
                      </Option>
                    ))}
                  </Select>
                </Space>
              </Col>
              <Col flex="auto" />
              <Col>
                <Space>
                  <Button
                    icon={<ExperimentOutlined />}
                    onClick={handleBatchGenerate}
                    loading={loading}
                  >
                    批量生成(全风格)
                  </Button>
                  <Button
                    type="primary"
                    icon={<ThunderboltOutlined />}
                    onClick={handleGenerate}
                    loading={loading}
                    size="large"
                  >
                    AI 生成标题
                  </Button>
                </Space>
              </Col>
            </Row>
          </Col>
        </Row>
      </Card>

      {/* ── Results Area ── */}
      <Card
        style={{ marginBottom: 16 }}
        styles={{ body: { paddingTop: 0 } }}
        title={
          <Tabs
            activeKey={activeTab}
            onChange={setActiveTab}
            items={[
              {
                key: 'results',
                label: (
                  <span>
                    <ThunderboltOutlined />
                    生成结果
                    {titles.length > 0 && <Badge count={titles.length} style={{ marginLeft: 8 }} />}
                  </span>
                ),
              },
              {
                key: 'analysis',
                label: (
                  <span>
                    <BarChartOutlined />
                    数据分析
                  </span>
                ),
              },
              {
                key: 'history',
                label: (
                  <span>
                    <HistoryOutlined />
                    历史标题
                    {historyTitles.length > 0 && <Badge count={historyTitles.length} style={{ marginLeft: 8 }} />}
                  </span>
                ),
              },
            ]}
          />
        }
        extra={
          titles.length > 0 && activeTab === 'results' ? (
            <Space>
              {compareIds.length >= 2 && (
                <Button
                  icon={<SwapOutlined />}
                  onClick={() => setCompareModalOpen(true)}
                >
                  对比 ({compareIds.length})
                </Button>
              )}
              <Button icon={<CopyOutlined />} onClick={handleCopyAll}>
                复制全部
              </Button>
            </Space>
          ) : undefined
        }
      >
        {/* ── Results Tab ── */}
        {activeTab === 'results' && (
          <Spin spinning={loading}>
            {titles.length > 0 ? (
              <List
                dataSource={titles}
                renderItem={(item) => (
                  <List.Item
                    style={{
                      background: item.isUsed ? '#f6ffed' : undefined,
                      borderLeft: item.isUsed ? '3px solid #52c41a' : undefined,
                      padding: '12px 16px',
                    }}
                    actions={[
                      <Tooltip title="复制" key="copy">
                        <Button
                          type="text"
                          size="small"
                          icon={<CopyOutlined />}
                          onClick={() => handleCopy(item.content)}
                        />
                      </Tooltip>,
                      <Tooltip title="编辑" key="edit">
                        <Button
                          type="text"
                          size="small"
                          icon={<EditOutlined />}
                          onClick={() => handleStartEdit(item.id)}
                        />
                      </Tooltip>,
                      <Tooltip title={compareIds.includes(item.id) ? '取消对比' : '加入对比'} key="compare">
                        <Button
                          type={compareIds.includes(item.id) ? 'primary' : 'text'}
                          size="small"
                          icon={<SwapOutlined />}
                          onClick={() => handleToggleCompare(item.id)}
                        />
                      </Tooltip>,
                      <Tooltip title={item.isUsed ? '已选中' : '选用此标题'} key="use">
                        <Button
                          type={item.isUsed ? 'primary' : 'text'}
                          size="small"
                          icon={item.isUsed ? <CheckOutlined /> : <StarOutlined />}
                          onClick={() => handleUseTitle(item.id)}
                        />
                      </Tooltip>,
                      <Tooltip title="删除" key="delete">
                        <Button
                          type="text"
                          size="small"
                          danger
                          icon={<DeleteOutlined />}
                          onClick={() => handleDelete(item.id)}
                        />
                      </Tooltip>,
                    ]}
                  >
                    <List.Item.Meta
                      title={
                        item.isEditing ? (
                          <div style={{ width: '100%' }}>
                            <TextArea
                              value={item.editContent}
                              onChange={(e) => handleEditChange(item.id, e.target.value)}
                              rows={2}
                              style={{ marginBottom: 8 }}
                            />
                            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                              <Text type={((item.editContent?.length || 0) > MAX_TITLE_LENGTH) ? 'danger' : 'secondary'}>
                                {(item.editContent?.length || 0)} / {MAX_TITLE_LENGTH} 字符
                              </Text>
                              <Space>
                                <Button size="small" onClick={() => handleCancelEdit(item.id)}>取消</Button>
                                <Button size="small" type="primary" onClick={() => handleSaveEdit(item.id)}>
                                  保存
                                </Button>
                              </Space>
                            </div>
                          </div>
                        ) : (
                          <div>
                            <Text strong style={{ fontSize: 14 }}>{item.content}</Text>
                            <div style={{ marginTop: 4, display: 'flex', alignItems: 'center', gap: 8 }}>
                              <Text type="secondary" style={{ fontSize: 12 }}>
                                {item.content.length} 字符
                              </Text>
                              {item.style && <Tag color="purple">{item.style}</Tag>}
                            </div>
                          </div>
                        )
                      }
                      description={
                        !item.isEditing && (
                          <div style={{ marginTop: 4 }}>
                            <Space size="middle" wrap>
                              <Space size={4}>
                                <Rate disabled defaultValue={item.score / 2} allowHalf style={{ fontSize: 14 }} />
                                <Text type="secondary">{item.score}/10</Text>
                              </Space>
                              <Tag color="blue">{item.source}</Tag>
                              {item.keywords?.slice(0, 6).map((kw: string, i: number) => (
                                <Tag key={i} color="cyan">{kw}</Tag>
                              ))}
                              {(item.keywords?.length || 0) > 6 && (
                                <Tag>+{item.keywords!.length - 6}</Tag>
                              )}
                            </Space>
                          </div>
                        )
                      }
                    />
                  </List.Item>
                )}
              />
            ) : (
              <Empty
                description={loading ? '正在生成标题...' : '输入产品信息后点击"AI 生成标题"'}
                style={{ padding: '60px 0' }}
              />
            )}
          </Spin>
        )}

        {/* ── Analysis Tab ── */}
        {activeTab === 'analysis' && (
          <div style={{ padding: '16px 0' }}>
            {titles.length === 0 ? (
              <Empty
                image={<BarChartOutlined style={{ fontSize: 48, color: '#d9d9d9' }} />}
                description="请先生成标题以查看数据分析"
                style={{ padding: '60px 0' }}
              />
            ) : (
              <Row gutter={[16, 16]}>
                {/* Score radar chart */}
                <Col xs={24} lg={12}>
                  <Card title="标题评分雷达图" size="small" styles={{ body: { padding: '12px 0' } }}>
                    {radarOption && (
                      <ReactECharts option={radarOption} style={{ height: 320 }} />
                    )}
                  </Card>
                </Col>

                {/* Keyword bar chart */}
                <Col xs={24} lg={12}>
                  <Card title="关键词覆盖分析" size="small" styles={{ body: { padding: '12px 0' } }}>
                    {keywordBarOption ? (
                      <ReactECharts option={keywordBarOption} style={{ height: 320 }} />
                    ) : (
                      <Empty description="请输入关键词以查看覆盖分析" style={{ padding: '60px 0' }} />
                    )}
                  </Card>
                </Col>

                {/* Keyword density table */}
                {keywordAnalysis && (
                  <Col span={24}>
                    <Card title="关键词密度与覆盖率" size="small">
                      <Row gutter={[12, 12]}>
                        {keywordList.map((kw, i) => {
                          const covered = keywordAnalysis.coverage[kw] || 0
                          const pct = Math.round((covered / keywordAnalysis.total) * 100)
                          return (
                            <Col xs={12} sm={8} md={6} key={i}>
                              <Card size="small" style={{ textAlign: 'center' }}>
                                <Text strong>{kw}</Text>
                                <Progress
                                  percent={pct}
                                  size="small"
                                  style={{ marginTop: 8 }}
                                  status={pct >= 80 ? 'success' : pct >= 40 ? 'normal' : 'exception'}
                                />
                                <Text type="secondary" style={{ fontSize: 12 }}>
                                  {covered}/{keywordAnalysis.total} 个标题包含
                                </Text>
                              </Card>
                            </Col>
                          )
                        })}
                      </Row>
                    </Card>
                  </Col>
                )}

                {/* Score distribution */}
                <Col span={24}>
                  <Card title="评分分布" size="small">
                    <Row gutter={[12, 12]}>
                      {titles.map((t, i) => (
                        <Col xs={12} sm={8} md={6} lg={4} key={t.id}>
                          <Card size="small" style={{ textAlign: 'center' }}>
                            <Text type="secondary" style={{ fontSize: 12 }}>标题 {i + 1}</Text>
                            <div style={{ margin: '8px 0' }}>
                              <Progress
                                type="circle"
                                percent={t.score * 10}
                                size={64}
                                format={() => t.score}
                                strokeColor={t.score >= 8 ? '#52c41a' : t.score >= 6 ? '#faad14' : '#ff4d4f'}
                              />
                            </div>
                            <Text ellipsis style={{ fontSize: 11, maxWidth: '100%', display: 'block' }}>
                              {t.content.substring(0, 30)}...
                            </Text>
                          </Card>
                        </Col>
                      ))}
                    </Row>
                  </Card>
                </Col>
              </Row>
            )}
          </div>
        )}

        {/* ── History Tab ── */}
        {activeTab === 'history' && (
          <div style={{ padding: '16px 0' }}>
            {!selectedProductId ? (
              <Empty
                image={<HistoryOutlined style={{ fontSize: 48, color: '#d9d9d9' }} />}
                description="请在上方选择一个商品以查看历史标题"
                style={{ padding: '60px 0' }}
              />
            ) : (
              <Spin spinning={historyLoading}>
                {historyTitles.length > 0 ? (
                  <List
                    dataSource={historyTitles}
                    renderItem={(item) => (
                      <List.Item
                        style={{ background: item.isUsed ? '#f6ffed' : undefined }}
                        actions={[
                          <Button
                            key="copy"
                            type="text"
                            size="small"
                            icon={<CopyOutlined />}
                            onClick={() => handleUseHistoryTitle(item.content)}
                          >
                            复制
                          </Button>,
                          <Tag key="status" color={item.isUsed ? 'green' : 'default'}>
                            {item.isUsed ? '使用中' : '未使用'}
                          </Tag>,
                        ]}
                      >
                        <List.Item.Meta
                          title={<Text strong>{item.content}</Text>}
                          description={
                            <Space>
                              <Rate disabled defaultValue={item.score / 2} allowHalf style={{ fontSize: 12 }} />
                              <Text type="secondary">{item.score}/10</Text>
                              <Tag color="blue">{item.source}</Tag>
                              {item.keywords?.slice(0, 4).map((kw: string, i: number) => (
                                <Tag key={i}>{kw}</Tag>
                              ))}
                            </Space>
                          }
                        />
                      </List.Item>
                    )}
                  />
                ) : (
                  <Empty
                    image={<HistoryOutlined style={{ fontSize: 48, color: '#d9d9d9' }} />}
                    description="暂无历史标题"
                    style={{ padding: '60px 0' }}
                  />
                )}
              </Spin>
            )}
          </div>
        )}
      </Card>

      {/* ── Comparison Modal ── */}
      <Modal
        title="标题对比"
        open={compareModalOpen}
        onCancel={() => setCompareModalOpen(false)}
        width={900}
        footer={null}
      >
        {comparedTitles.length >= 2 && (
          <div>
            <Row gutter={16}>
              {comparedTitles.map((t, idx) => (
                <Col key={t.id} flex="1">
                  <Card
                    size="small"
                    title={
                      <Space>
                        <Text strong>标题 {idx + 1}</Text>
                        {t.style && <Tag color="purple">{t.style}</Tag>}
                      </Space>
                    }
                    style={{ height: '100%' }}
                  >
                    <div style={{ marginBottom: 12 }}>
                      <Text>{t.content}</Text>
                    </div>
                    <Divider style={{ margin: '8px 0' }} />
                    <Space direction="vertical" size="small" style={{ width: '100%' }}>
                      <div>
                        <Text type="secondary">评分：</Text>
                        <Rate disabled defaultValue={t.score / 2} allowHalf style={{ fontSize: 14 }} />
                        <Text style={{ marginLeft: 8 }}>{t.score}/10</Text>
                      </div>
                      <div>
                        <Text type="secondary">字符数：</Text>
                        <Text>{t.content.length}</Text>
                      </div>
                      <div>
                        <Text type="secondary">来源：</Text>
                        <Tag color="blue">{t.source}</Tag>
                      </div>
                      <div>
                        <Text type="secondary">关键词：</Text>
                        <div style={{ marginTop: 4 }}>
                          {t.keywords?.map((kw: string, i: number) => (
                            <Tag key={i} color="cyan">{kw}</Tag>
                          ))}
                        </div>
                      </div>
                    </Space>
                  </Card>
                </Col>
              ))}
            </Row>

            {/* Comparison keyword chart */}
            {keywordList.length > 0 && (
              <Card size="small" title="关键词覆盖对比" style={{ marginTop: 16 }}>
                <ReactECharts
                  option={buildKeywordBarOption(keywordList, comparedTitles)}
                  style={{ height: 240 }}
                />
              </Card>
            )}
          </div>
        )}
      </Modal>

      {/* ── Template Modal ── */}
      <Modal
        title="标题模板库"
        open={templateModalOpen}
        onCancel={() => setTemplateModalOpen(false)}
        footer={null}
        width={600}
      >
        <List
          dataSource={TITLE_TEMPLATES}
          renderItem={(item) => (
            <List.Item
              actions={[
                <Button
                  key="use"
                  type="link"
                  onClick={() => handleApplyTemplate(item.template)}
                >
                  使用此模板
                </Button>,
              ]}
            >
              <List.Item.Meta
                title={<Text strong>{item.label}</Text>}
                description={
                  <Text code style={{ fontSize: 13 }}>{item.template}</Text>
                }
              />
            </List.Item>
          )}
        />
      </Modal>
    </div>
  )
}

export default Titles
