import { useState, useEffect, useMemo } from 'react'
import {
  Card, Table, Button, Space, Tag, Typography, Spin,
  Input, Tabs, Drawer, Descriptions, Timeline, Empty, Tooltip, Badge,
  Row, Col, Statistic, Popconfirm,
} from 'antd'
import {
  CheckOutlined, CloseOutlined, CloudUploadOutlined, EyeOutlined,
  SearchOutlined, ExportOutlined, FileTextOutlined, ReloadOutlined,
  ClockCircleOutlined, CheckCircleOutlined, ExclamationCircleOutlined,
  SyncOutlined, RocketOutlined, EditOutlined, StopOutlined,
  HistoryOutlined,
} from '@ant-design/icons'
import { listingApi } from '../services/api'
import { useKeyboard } from '../hooks/useKeyboard'
import { formatDateTime, exportCsv } from '../utils/format'
import { getHolderMessage } from '../utils/antdHolder'

const { Title, Text } = Typography
const { Search } = Input

// -- Types --
interface Listing {
  id: number
  sku_id: number
  title_id: number | null
  status: string
  review_note: string | null
  reviewer_id: number | null
  reviewed_at: string | null
  amazon_asin: string | null
  amazon_url: string | null
  published_at: string | null
  error_message: string | null
  retry_count: number
  created_at: string
  updated_at: string
}

// -- Constants --
const STATUS_MAP: Record<string, { color: string; text: string; icon: React.ReactNode }> = {
  draft: { color: 'default', text: '草稿', icon: <EditOutlined /> },
  pending_review: { color: 'warning', text: '待审核', icon: <ClockCircleOutlined /> },
  approved: { color: 'success', text: '已通过', icon: <CheckCircleOutlined /> },
  publishing: { color: 'processing', text: '上架中', icon: <SyncOutlined spin /> },
  published: { color: 'blue', text: '已上架', icon: <RocketOutlined /> },
  rejected: { color: 'error', text: '已拒绝', icon: <StopOutlined /> },
  failed: { color: 'error', text: '失败', icon: <ExclamationCircleOutlined /> },
}

const STATUS_ORDER = ['draft', 'pending_review', 'approved', 'publishing', 'published']

const STATUS_TABS = [
  { key: 'all', label: '全部' },
  { key: 'draft', label: '草稿' },
  { key: 'pending_review', label: '待审核' },
  { key: 'approved', label: '已通过' },
  { key: 'publishing', label: '上架中' },
  { key: 'published', label: '已上架' },
  { key: 'failed', label: '失败' },
]

// -- Helpers --

/** Build operation log timeline from a listing record */
const buildOperationLog = (record: Listing) => {
  const log: { time: string; action: string; detail: string; color: string }[] = []
  log.push({
    time: record.created_at,
    action: '创建上架任务',
    detail: `SKU ID: ${record.sku_id}`,
    color: 'gray',
  })
  if (record.reviewed_at) {
    const isApproved = record.status === 'approved' || record.status === 'publishing' || record.status === 'published'
    log.push({
      time: record.reviewed_at,
      action: isApproved ? '审核通过' : '审核拒绝',
      detail: record.review_note || (isApproved ? '审核人通过了该上架任务' : '审核人拒绝了该上架任务'),
      color: isApproved ? 'green' : 'red',
    })
  }
  if (record.status === 'publishing') {
    log.push({
      time: record.updated_at,
      action: '开始上架',
      detail: '正在通过浏览器自动化执行 Amazon 上架...',
      color: 'blue',
    })
  }
  if (record.status === 'published' && record.published_at) {
    log.push({
      time: record.published_at,
      action: '上架成功',
      detail: record.amazon_asin ? `ASIN: ${record.amazon_asin}` : '商品已成功上架到 Amazon',
      color: 'green',
    })
  }
  if (record.status === 'failed') {
    log.push({
      time: record.updated_at,
      action: '上架失败',
      detail: record.error_message || '上架过程中发生错误',
      color: 'red',
    })
  }
  if (record.status === 'rejected') {
    log.push({
      time: record.updated_at,
      action: '已拒绝',
      detail: record.review_note || '审核人拒绝了该上架任务',
      color: 'red',
    })
  }
  return log.sort((a, b) => new Date(a.time).getTime() - new Date(b.time).getTime())
}

// -- Component --
const Listings = () => {
  const [listings, setListings] = useState<Listing[]>([])
  const [loading, setLoading] = useState(false)
  const [activeTab, setActiveTab] = useState('all')
  const [searchText, setSearchText] = useState('')
  const [selectedRowKeys, setSelectedRowKeys] = useState<React.Key[]>([])
  const [drawerOpen, setDrawerOpen] = useState(false)
  const [selectedListing, setSelectedListing] = useState<Listing | null>(null)
  const [detailLoading, setDetailLoading] = useState(false)
  const [pageSize, setPageSize] = useState(20)
  const [currentPage, setCurrentPage] = useState(1)
  const [total, setTotal] = useState(0)

  useEffect(() => {
    fetchListings()
  }, [currentPage, pageSize, activeTab])

  const fetchListings = async () => {
    try {
      setLoading(true)
      const params: Record<string, any> = {
        page: currentPage,
        page_size: pageSize,
      }
      if (activeTab !== 'all') params.status = activeTab
      const res = await listingApi.getList(params) as any
      const data = res.data
      // Handle both paginated and non-paginated responses
      if (data && data.items) {
        setListings(data.items)
        setTotal(data.total || 0)
      } else {
        setListings(Array.isArray(data) ? data : [])
        setTotal(Array.isArray(data) ? data.length : 0)
      }
    } catch (error) {
      console.error('Failed to fetch listings:', error)
      getHolderMessage().error('获取上架列表失败')
    } finally {
      setLoading(false)
    }
  }

  // -- Filtered data (status filtered server-side, search filtered client-side) --
  const filteredListings = useMemo(() => {
    let data = [...listings]
    if (searchText.trim()) {
      const q = searchText.trim().toLowerCase()
      data = data.filter(
        (l) =>
          (l.amazon_asin && l.amazon_asin.toLowerCase().includes(q)) ||
          String(l.sku_id).includes(q) ||
          String(l.id).includes(q)
      )
    }
    return data
  }, [listings, searchText])

  // -- Status counts for tabs (approximate from current page data) --
  const statusCounts = useMemo(() => {
    const counts: Record<string, number> = { all: total }
    for (const s of Object.keys(STATUS_MAP)) {
      counts[s] = activeTab === s ? total : listings.filter((l) => l.status === s).length
    }
    return counts
  }, [listings, total, activeTab])

  // -- Handlers --
  const handleApprove = async (id: number) => {
    try {
      await listingApi.approve(id, { note: '' })
      getHolderMessage().success('审核已通过')
      fetchListings()
    } catch (error) {
      getHolderMessage().error('操作失败')
    }
  }

  const handleReject = async (id: number) => {
    try {
      await listingApi.reject(id, { note: '' })
      getHolderMessage().info('已拒绝')
      fetchListings()
    } catch (error) {
      getHolderMessage().error('操作失败')
    }
  }

  const handlePublish = async (id: number) => {
    try {
      await listingApi.publish(id)
      getHolderMessage().success('上架任务已提交')
      fetchListings()
    } catch (error) {
      getHolderMessage().error('操作失败')
    }
  }

  const handleBatchApprove = async () => {
    const pendingIds = selectedRowKeys.filter((key) => {
      const listing = listings.find((l) => l.id === key)
      return listing?.status === 'pending_review'
    })
    if (pendingIds.length === 0) {
      getHolderMessage().warning('所选记录中没有待审核状态的上架任务')
      return
    }
    try {
      await Promise.all(pendingIds.map((id) => listingApi.approve(id as number, { note: '批量审核通过' })))
      getHolderMessage().success(`已批量通过 ${pendingIds.length} 条上架任务`)
      setSelectedRowKeys([])
      fetchListings()
    } catch (error) {
      getHolderMessage().error('批量操作失败')
    }
  }

  const handleBatchReject = async () => {
    const pendingIds = selectedRowKeys.filter((key) => {
      const listing = listings.find((l) => l.id === key)
      return listing?.status === 'pending_review'
    })
    if (pendingIds.length === 0) {
      getHolderMessage().warning('所选记录中没有待审核状态的上架任务')
      return
    }
    try {
      await Promise.all(pendingIds.map((id) => listingApi.reject(id as number, { note: '批量审核拒绝' })))
      getHolderMessage().info(`已批量拒绝 ${pendingIds.length} 条上架任务`)
      setSelectedRowKeys([])
      fetchListings()
    } catch (error) {
      getHolderMessage().error('批量操作失败')
    }
  }

  // Page-level keyboard shortcuts
  const pageShortcuts = useMemo(() => [
    { key: 'a', ctrl: true, handler: () => {
      const selectableKeys = filteredListings
        .filter((l) => l.status === 'pending_review')
        .map((l) => l.id)
      setSelectedRowKeys(selectableKeys)
    }, description: 'Select all pending items', category: 'Listings' },
    { key: 'a', ctrl: true, shift: true, handler: () => { handleBatchApprove() }, description: 'Approve selected', category: 'Listings' },
  ], [filteredListings, handleBatchApprove])
  useKeyboard(pageShortcuts, true)

  const openDetail = async (record: Listing) => {
    setDrawerOpen(true)
    setDetailLoading(true)
    try {
      const res = await listingApi.getDetail(record.id) as any
      setSelectedListing(res.data || record)
    } catch {
      setSelectedListing(record)
    } finally {
      setDetailLoading(false)
    }
  }

  const closeDetail = () => {
    setDrawerOpen(false)
    setSelectedListing(null)
  }

  const handleExport = () => {
    const headers = ['ID', 'SKU ID', '标题 ID', '状态', 'ASIN', 'Amazon 链接', '审核备注', '错误信息', '重试次数', '创建时间', '更新时间']
    const rows = filteredListings.map((l) => [
      l.id,
      l.sku_id,
      l.title_id ?? '',
      STATUS_MAP[l.status]?.text ?? l.status,
      l.amazon_asin ?? '',
      l.amazon_url ?? '',
      l.review_note ?? '',
      l.error_message ?? '',
      l.retry_count,
      formatDateTime(l.created_at),
      formatDateTime(l.updated_at),
    ])
    exportCsv(headers, rows, '上架列表')
    getHolderMessage().success('导出成功')
  }

  // -- Status stepper for detail drawer --
  const renderStatusStepper = (listing: Listing) => {
    const currentIdx = STATUS_ORDER.indexOf(listing.status === 'rejected' ? 'draft' : listing.status)
    return (
      <div style={{ display: 'flex', alignItems: 'center', gap: 0, padding: '16px 0' }}>
        {STATUS_ORDER.map((s, idx) => {
          const info = STATUS_MAP[s]
          const isActive = idx === currentIdx
          const isDone = idx < currentIdx
          const isFailed = listing.status === 'failed' && s === 'published'
          return (
            <div key={s} style={{ display: 'flex', alignItems: 'center', flex: 1 }}>
              <div style={{ textAlign: 'center', flex: 1 }}>
                <Badge
                  count={isDone ? <CheckCircleOutlined style={{ color: '#52c41a' }} /> : undefined}
                  offset={[-4, 0]}
                >
                  <div
                    style={{
                      width: 36, height: 36, borderRadius: '50%',
                      display: 'flex', alignItems: 'center', justifyContent: 'center',
                      background: isDone ? '#f6ffed' : isActive ? '#e6f4ff' : '#fafafa',
                      border: `2px solid ${isDone ? '#52c41a' : isFailed ? '#ff4d4f' : isActive ? '#1677ff' : '#d9d9d9'}`,
                      margin: '0 auto', fontSize: 16,
                      color: isDone ? '#52c41a' : isFailed ? '#ff4d4f' : isActive ? '#1677ff' : '#d9d9d9',
                    }}
                  >
                    {info.icon}
                  </div>
                </Badge>
                <div style={{ marginTop: 6, fontSize: 12, color: isActive ? '#1677ff' : isDone ? '#52c41a' : '#999' }}>
                  {info.text}
                </div>
              </div>
              {idx < STATUS_ORDER.length - 1 && (
                <div style={{ flex: 1, height: 2, background: isDone ? '#52c41a' : '#f0f0f0', margin: '0 -8px', marginBottom: 24 }} />
              )}
            </div>
          )
        })}
      </div>
    )
  }

  // -- Columns --
  const columns = [
    {
      title: 'ID',
      dataIndex: 'id',
      key: 'id',
      width: 70,
      sorter: (a: Listing, b: Listing) => a.id - b.id,
    },
    {
      title: 'SKU ID',
      dataIndex: 'sku_id',
      key: 'sku_id',
      width: 100,
      render: (val: number) => <Text code>{val}</Text>,
    },
    {
      title: '标题 ID',
      dataIndex: 'title_id',
      key: 'title_id',
      width: 100,
      render: (val: number | null) => val ? <Text code>{val}</Text> : <Text type="secondary">-</Text>,
    },
    {
      title: '状态',
      dataIndex: 'status',
      key: 'status',
      width: 120,
      render: (status: string) => {
        const s = STATUS_MAP[status] || { color: 'default', text: status, icon: null }
        return <Tag color={s.color} icon={s.icon}>{s.text}</Tag>
      },
    },
    {
      title: 'ASIN',
      dataIndex: 'amazon_asin',
      key: 'amazon_asin',
      width: 140,
      render: (val: string | null, record: Listing) =>
        val ? (
          record.amazon_url ? (
            <a href={record.amazon_url} target="_blank" rel="noreferrer">{val}</a>
          ) : (
            <Text code>{val}</Text>
          )
        ) : (
          <Text type="secondary">-</Text>
        ),
    },
    {
      title: '重试次数',
      dataIndex: 'retry_count',
      key: 'retry_count',
      width: 90,
      align: 'center' as const,
      render: (val: number) =>
        val > 0 ? (
          <Tooltip title={`已重试 ${val} 次`}>
            <Tag color="orange">{val}</Tag>
          </Tooltip>
        ) : (
          <Text type="secondary">0</Text>
        ),
    },
    {
      title: '创建时间',
      dataIndex: 'created_at',
      key: 'created_at',
      width: 180,
      sorter: (a: Listing, b: Listing) => new Date(a.created_at).getTime() - new Date(b.created_at).getTime(),
      render: formatDateTime,
    },
    {
      title: '操作',
      key: 'action',
      width: 280,
      fixed: 'right' as const,
      render: (_: any, record: Listing) => (
        <Space size={4}>
          <Button type="link" size="small" icon={<EyeOutlined />} onClick={() => openDetail(record)}>
            详情
          </Button>
          {record.status === 'pending_review' && (
            <>
              <Popconfirm
                title="确认审核通过？"
                description="通过后将可以执行上架操作"
                onConfirm={() => handleApprove(record.id)}
                okText="通过"
                cancelText="取消"
              >
                <Button type="link" size="small" icon={<CheckOutlined />} style={{ color: '#52c41a' }}>
                  通过
                </Button>
              </Popconfirm>
              <Popconfirm
                title="确认拒绝？"
                description="拒绝后需要修改后重新提交"
                onConfirm={() => handleReject(record.id)}
                okText="拒绝"
                cancelText="取消"
                okButtonProps={{ danger: true }}
              >
                <Button type="link" size="small" icon={<CloseOutlined />} danger>
                  拒绝
                </Button>
              </Popconfirm>
            </>
          )}
          {(record.status === 'approved' || record.status === 'failed') && (
            <Popconfirm
              title="确认上架？"
              description="将通过浏览器自动化执行 Amazon Listing 上架"
              onConfirm={() => handlePublish(record.id)}
              okText="上架"
              cancelText="取消"
            >
              <Button type="link" size="small" icon={<CloudUploadOutlined />}>
                上架
              </Button>
            </Popconfirm>
          )}
        </Space>
      ),
    },
  ]

  // -- Stats row --
  const statsData = useMemo(() => {
    const pending = statusCounts['pending_review'] || 0
    const publishing = statusCounts['publishing'] || 0
    const published = statusCounts['published'] || 0
    const failed = statusCounts['failed'] || 0
    return { total, pending, publishing, published, failed }
  }, [total, statusCounts])

  // -- Empty state --
  const locale = {
    emptyText: (
      <Empty
        image={<CloudUploadOutlined style={{ fontSize: 48, color: '#d9d9d9' }} />}
        description={searchText || activeTab !== 'all' ? '没有匹配的上架记录' : '暂无上架任务'}
      >
        {!searchText && activeTab === 'all' && (
          <Button type="primary" icon={<FileTextOutlined />}>创建上架任务</Button>
        )}
      </Empty>
    ),
  }

  return (
    <div>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 24 }}>
        <Title level={4} style={{ margin: 0 }}>上架管理</Title>
        <Button icon={<ReloadOutlined />} onClick={fetchListings} loading={loading}>
          刷新
        </Button>
      </div>

      {/* Stats */}
      <Row gutter={[16, 16]} style={{ marginBottom: 16 }}>
        <Col xs={12} sm={8} md={4}>
          <Card size="small">
            <Statistic title="全部" value={statsData.total} />
          </Card>
        </Col>
        <Col xs={12} sm={8} md={5}>
          <Card size="small">
            <Statistic title="待审核" value={statsData.pending} valueStyle={{ color: '#faad14' }} prefix={<ClockCircleOutlined />} />
          </Card>
        </Col>
        <Col xs={12} sm={8} md={5}>
          <Card size="small">
            <Statistic title="上架中" value={statsData.publishing} valueStyle={{ color: '#1677ff' }} prefix={<SyncOutlined />} />
          </Card>
        </Col>
        <Col xs={12} sm={8} md={5}>
          <Card size="small">
            <Statistic title="已上架" value={statsData.published} valueStyle={{ color: '#52c41a' }} prefix={<RocketOutlined />} />
          </Card>
        </Col>
        <Col xs={12} sm={8} md={5}>
          <Card size="small">
            <Statistic title="失败" value={statsData.failed} valueStyle={{ color: '#ff4d4f' }} prefix={<ExclamationCircleOutlined />} />
          </Card>
        </Col>
      </Row>

      <Card>
        {/* Tabs */}
        <Tabs
          activeKey={activeTab}
          onChange={(key) => { setActiveTab(key); setCurrentPage(1); setSelectedRowKeys([]) }}
          items={STATUS_TABS.map((t) => ({
            key: t.key,
            label: (
              <span>
                {t.label}
                <Badge count={statusCounts[t.key] || 0} style={{ marginLeft: 6, backgroundColor: activeTab === t.key ? '#1677ff' : '#d9d9d9' }} overflowCount={999} />
              </span>
            ),
          }))}
          style={{ marginBottom: 0 }}
        />

        {/* Toolbar */}
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', margin: '16px 0' }}>
          <Space>
            <Button type="primary" icon={<FileTextOutlined />}>创建上架任务</Button>
            {selectedRowKeys.length > 0 && (
              <>
                <Popconfirm
                  title={`确认批量通过 ${selectedRowKeys.length} 条记录？`}
                  onConfirm={handleBatchApprove}
                  okText="通过"
                  cancelText="取消"
                >
                  <Tooltip title="Ctrl+Shift+A">
                    <Button icon={<CheckOutlined />} style={{ color: '#52c41a' }}>
                      批量通过 ({selectedRowKeys.length})
                    </Button>
                  </Tooltip>
                </Popconfirm>
                <Popconfirm
                  title={`确认批量拒绝 ${selectedRowKeys.length} 条记录？`}
                  onConfirm={handleBatchReject}
                  okText="拒绝"
                  cancelText="取消"
                  okButtonProps={{ danger: true }}
                >
                  <Button icon={<CloseOutlined />} danger>
                    批量拒绝 ({selectedRowKeys.length})
                  </Button>
                </Popconfirm>
              </>
            )}
          </Space>
          <Space>
            <Search
              placeholder="搜索 ASIN / SKU ID / ID"
              allowClear
              onSearch={(val) => { setSearchText(val); setCurrentPage(1) }}
              onChange={(e) => { if (!e.target.value) { setSearchText(''); setCurrentPage(1) } }}
              style={{ width: 280 }}
              prefix={<SearchOutlined />}
            />
            <Button icon={<ExportOutlined />} onClick={handleExport}>
              导出
            </Button>
          </Space>
        </div>

        {/* Table */}
        <Spin spinning={loading}>
          <Table
            columns={columns}
            dataSource={filteredListings}
            rowKey="id"

            rowSelection={{
              selectedRowKeys,
              onChange: setSelectedRowKeys,
              getCheckboxProps: (record: Listing) => ({
                disabled: record.status !== 'pending_review',
              }),
            }}
            pagination={{
              current: currentPage,
              pageSize,
              total: total,
              showSizeChanger: true,
              showQuickJumper: true,
              showTotal: (total) => `共 ${total} 条`,
              pageSizeOptions: ['10', '20', '50'],
              onChange: (page, size) => { setCurrentPage(page); setPageSize(size) },
            }}
            scroll={{ x: 1200 }}
            locale={locale}
            size="middle"
          />
        </Spin>
      </Card>

      {/* Detail Drawer */}
      <Drawer
        title="上架任务详情"
        width={640}
        open={drawerOpen}
        onClose={closeDetail}
        extra={
          selectedListing && (
            <Space>
              {selectedListing.amazon_url && (
                <Button type="primary" href={selectedListing.amazon_url} target="_blank">
                  查看 Amazon 页面
                </Button>
              )}
            </Space>
          )
        }
      >
        {detailLoading ? (
          <div style={{ textAlign: 'center', padding: 60 }}><Spin size="large" /></div>
        ) : selectedListing ? (
          <Spin spinning={detailLoading}>
            {/* Status Stepper */}
            <Card size="small" title="上架生命周期" style={{ marginBottom: 16 }}>
              {renderStatusStepper(selectedListing)}
            </Card>

            {/* Basic Info */}
            <Card size="small" title="基本信息" style={{ marginBottom: 16 }}>
              <Descriptions column={2} size="small" bordered>
                <Descriptions.Item label="任务 ID">{selectedListing.id}</Descriptions.Item>
                <Descriptions.Item label="SKU ID"><Text code>{selectedListing.sku_id}</Text></Descriptions.Item>
                <Descriptions.Item label="标题 ID">
                  {selectedListing.title_id ? <Text code>{selectedListing.title_id}</Text> : <Text type="secondary">-</Text>}
                </Descriptions.Item>
                <Descriptions.Item label="状态">
                  <Tag color={STATUS_MAP[selectedListing.status]?.color}>
                    {STATUS_MAP[selectedListing.status]?.text || selectedListing.status}
                  </Tag>
                </Descriptions.Item>
                <Descriptions.Item label="ASIN">
                  {selectedListing.amazon_asin ? <Text code>{selectedListing.amazon_asin}</Text> : <Text type="secondary">-</Text>}
                </Descriptions.Item>
                <Descriptions.Item label="Amazon 链接">
                  {selectedListing.amazon_url ? (
                    <a href={selectedListing.amazon_url} target="_blank" rel="noreferrer" style={{ wordBreak: 'break-all' }}>
                      {selectedListing.amazon_url}
                    </a>
                  ) : (
                    <Text type="secondary">-</Text>
                  )}
                </Descriptions.Item>
                <Descriptions.Item label="重试次数">{selectedListing.retry_count}</Descriptions.Item>
                <Descriptions.Item label="审核人 ID">
                  {selectedListing.reviewer_id ?? <Text type="secondary">-</Text>}
                </Descriptions.Item>
                <Descriptions.Item label="审核备注" span={2}>
                  {selectedListing.review_note || <Text type="secondary">-</Text>}
                </Descriptions.Item>
                {selectedListing.error_message && (
                  <Descriptions.Item label="错误信息" span={2}>
                    <Text type="danger">{selectedListing.error_message}</Text>
                  </Descriptions.Item>
                )}
                <Descriptions.Item label="创建时间">{formatDateTime(selectedListing.created_at)}</Descriptions.Item>
                <Descriptions.Item label="更新时间">{formatDateTime(selectedListing.updated_at)}</Descriptions.Item>
                {selectedListing.reviewed_at && (
                  <Descriptions.Item label="审核时间">{formatDateTime(selectedListing.reviewed_at)}</Descriptions.Item>
                )}
                {selectedListing.published_at && (
                  <Descriptions.Item label="上架时间">{formatDateTime(selectedListing.published_at)}</Descriptions.Item>
                )}
              </Descriptions>
            </Card>

            {/* Operation Log */}
            <Card size="small" title="操作日志">
              {buildOperationLog(selectedListing).length > 0 ? (
                <Timeline
                  items={buildOperationLog(selectedListing).map((item) => ({
                    color: item.color,
                    children: (
                      <div>
                        <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                          <Text strong>{item.action}</Text>
                          <Text type="secondary" style={{ fontSize: 12 }}>{formatDateTime(item.time)}</Text>
                        </div>
                        <Text type="secondary" style={{ fontSize: 13 }}>{item.detail}</Text>
                      </div>
                    ),
                  }))}
                />
              ) : (
                <Empty
                  description="暂无操作记录"
                  image={<HistoryOutlined style={{ fontSize: 48, color: '#d9d9d9' }} />}
                />
              )}
            </Card>

            {/* Action Buttons in Drawer */}
            {selectedListing.status === 'pending_review' && (
              <div style={{ marginTop: 16, textAlign: 'right' }}>
                <Space>
                  <Popconfirm
                    title="确认拒绝？"
                    onConfirm={() => { handleReject(selectedListing.id); closeDetail() }}
                    okText="拒绝"
                    cancelText="取消"
                    okButtonProps={{ danger: true }}
                  >
                    <Button danger icon={<CloseOutlined />}>拒绝</Button>
                  </Popconfirm>
                  <Popconfirm
                    title="确认审核通过？"
                    onConfirm={() => { handleApprove(selectedListing.id); closeDetail() }}
                    okText="通过"
                    cancelText="取消"
                  >
                    <Button type="primary" icon={<CheckOutlined />}>审核通过</Button>
                  </Popconfirm>
                </Space>
              </div>
            )}
            {(selectedListing.status === 'approved' || selectedListing.status === 'failed') && (
              <div style={{ marginTop: 16, textAlign: 'right' }}>
                <Popconfirm
                  title="确认上架？"
                  onConfirm={() => { handlePublish(selectedListing.id); closeDetail() }}
                  okText="上架"
                  cancelText="取消"
                >
                  <Button type="primary" icon={<CloudUploadOutlined />}>执行上架</Button>
                </Popconfirm>
              </div>
            )}
          </Spin>
        ) : null}
      </Drawer>
    </div>
  )
}

export default Listings
