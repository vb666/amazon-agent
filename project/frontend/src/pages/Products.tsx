import { useState, useEffect, useMemo } from 'react'
import {
  Card, Table, Button, Input, Select, Space, Tag, Typography, Modal, Form,
  Drawer, Descriptions, Empty, Popconfirm, Tooltip, Divider,
} from 'antd'
import {
  SearchOutlined, PlusOutlined, ExportOutlined, GlobalOutlined,
  DeleteOutlined, EyeOutlined, ReloadOutlined, EditOutlined, ImportOutlined,
} from '@ant-design/icons'
import { productApi, crawlApi, storeApi } from '../services/api'
import { useKeyboard } from '../hooks/useKeyboard'
import { exportCsv } from '../utils/format'
import ImportModal from '../components/ImportModal'
import { getHolderMessage } from '../utils/antdHolder'

const { Title, Text, Paragraph } = Typography
const { Option } = Select
const { TextArea } = Input

const CATEGORY_OPTIONS = [
  '家居厨房', '收纳整理', '厨房用品', '户外运动', '电子产品',
  '美妆个护', '服饰配件', '汽车用品', '宠物用品', '玩具礼品',
  '办公用品', '五金工具', '母婴用品', '家纺家饰', '其他',
]

const STATUS_MAP: Record<string, { color: string; text: string }> = {
  draft: { color: 'default', text: '草稿' },
  processing: { color: 'processing', text: '处理中' },
  ready: { color: 'success', text: '就绪' },
  published: { color: 'blue', text: '已上架' },
}

const SOURCE_MAP: Record<string, string> = {
  '1688': '1688',
  alibaba: '阿里国际站',
  manual: '手动录入',
}

/** Product record from the API */
interface ProductRecord {
  id: number
  spu?: string
  title_cn?: string
  title_en?: string
  category?: string
  sub_category?: string
  brand?: string
  description?: string
  selling_points?: string[]
  source_url?: string
  source_platform?: string
  status?: string
  store_id?: number
  created_at?: string
  updated_at?: string
}

/** Store record from the API */
interface StoreRecord {
  id: number
  name?: string
}

const Products = () => {
  // --- Server-side pagination & filter state ---
  const [searchText, setSearchText] = useState('')
  const [debouncedKeyword, setDebouncedKeyword] = useState('')
  const [statusFilter, setStatusFilter] = useState<string | undefined>(undefined)
  const [categoryFilter, setCategoryFilter] = useState<string | undefined>(undefined)
  const [page, setPage] = useState(1)
  const [pageSize, setPageSize] = useState(20)
  const [total, setTotal] = useState(0)

  // --- Data state ---
  const [products, setProducts] = useState<ProductRecord[]>([])
  const [loading, setLoading] = useState(false)
  const [selectedRowKeys, setSelectedRowKeys] = useState<React.Key[]>([])

  // --- Modal state ---
  const [isModalOpen, setIsModalOpen] = useState(false)
  const [isEditing, setIsEditing] = useState(false)
  const [editingProduct, setEditingProduct] = useState<ProductRecord | null>(null)
  const [isCrawlModalOpen, setIsCrawlModalOpen] = useState(false)
  const [isImportModalOpen, setIsImportModalOpen] = useState(false)
  const [crawlLoading, setCrawlLoading] = useState(false)

  // --- Drawer state ---
  const [drawerOpen, setDrawerOpen] = useState(false)
  const [detailProduct, setDetailProduct] = useState<ProductRecord | null>(null)

  // --- Store list for crawl modal ---
  const [stores, setStores] = useState<StoreRecord[]>([])

  const [form] = Form.useForm()
  const [crawlForm] = Form.useForm()

  // Page-level keyboard shortcuts
  const pageShortcuts = useMemo(() => [
    { key: 'n', ctrl: true, handler: () => handleAdd(), description: 'Create new product', category: 'Products' },
  ], [])
  useKeyboard(pageShortcuts, true)

  // Debounce search input
  useEffect(() => {
    const timer = setTimeout(() => {
      setDebouncedKeyword(searchText)
      setPage(1)
    }, 400)
    return () => clearTimeout(timer)
  }, [searchText])

  // Fetch products when filters or pagination change
  useEffect(() => {
    fetchProducts()
  }, [page, pageSize, debouncedKeyword, statusFilter, categoryFilter])

  // Fetch stores once
  useEffect(() => {
    fetchStores()
  }, [])

  const fetchStores = async () => {
    try {
      const res = await storeApi.getList() as { data?: StoreRecord[] }
      setStores(res.data || [])
    } catch {
      // silent
    }
  }

  const fetchProducts = async () => {
    try {
      setLoading(true)
      const params: Record<string, string | number> = { page, page_size: pageSize }
      if (debouncedKeyword) params.keyword = debouncedKeyword
      if (statusFilter) params.status = statusFilter
      if (categoryFilter) params.category = categoryFilter

      const res = await productApi.getList(params) as { data?: { items?: ProductRecord[]; total?: number } }
      setProducts(res.data?.items || [])
      setTotal(res.data?.total || 0)
    } catch (error) {
      console.error('Failed to fetch products:', error)
      getHolderMessage().error('加载商品列表失败')
    } finally {
      setLoading(false)
    }
  }

  // --- Product detail ---
  const handleViewDetail = (record: ProductRecord) => {
    setDrawerOpen(true)
    setDetailProduct(record)
  }

  // --- Delete single product ---
  const handleDelete = async (id: number) => {
    try {
      await productApi.delete(id)
      getHolderMessage().success('删除成功')
      fetchProducts()
    } catch {
      getHolderMessage().error('删除失败')
    }
  }

  // --- Batch delete ---
  const handleBatchDelete = async () => {
    if (selectedRowKeys.length === 0) return
    try {
      await Promise.all(selectedRowKeys.map((id) => productApi.delete(id as number)))
      getHolderMessage().success(`成功删除 ${selectedRowKeys.length} 件商品`)
      setSelectedRowKeys([])
      fetchProducts()
    } catch {
      getHolderMessage().error('批量删除失败，请重试')
      fetchProducts()
    }
  }

  // --- Export CSV ---
  const handleExport = () => {
    const dataToExport = selectedRowKeys.length > 0
      ? products.filter((p) => selectedRowKeys.includes(p.id))
      : products

    if (dataToExport.length === 0) {
      getHolderMessage().warning('没有可导出的数据')
      return
    }

    const headers = ['SPU', '中文标题', '英文标题', '品类', '子品类', '品牌', '状态', '来源平台', '创建时间']
    const rows = dataToExport.map((p) => [
      p.spu || '',
      p.title_cn || '',
      p.title_en || '',
      p.category || '',
      p.sub_category || '',
      p.brand || '',
      STATUS_MAP[p.status ?? '']?.text || p.status || '',
      SOURCE_MAP[p.source_platform ?? ''] || p.source_platform || '',
      p.created_at || '',
    ])

    exportCsv(headers, rows, 'products')
    getHolderMessage().success(`已导出 ${rows.length} 条记录`)
  }

  // --- Crawl 1688 ---
  const handleCrawl1688 = async () => {
    try {
      const values = await crawlForm.validateFields()
      setCrawlLoading(true)

      const urls: string[] = values.urls
        .split('\n')
        .map((u: string) => u.trim())
        .filter(Boolean)

      // Validate URLs
      const urlPattern = /^https?:\/\/.+1688\.com\/.+/
      const invalidUrls = urls.filter((u) => !urlPattern.test(u))
      if (invalidUrls.length > 0) {
        getHolderMessage().warning(`发现 ${invalidUrls.length} 个无效链接，将跳过处理`)
      }

      const validUrls = urls.filter((u) => urlPattern.test(u))
      if (validUrls.length === 0) {
        getHolderMessage().error('没有有效的 1688 商品链接')
        setCrawlLoading(false)
        return
      }

      const res = await crawlApi.crawl1688({
        urls: validUrls,
        store_id: values.store_id,
      }) as { code?: number; message?: string }

      if (res.code === 200) {
        getHolderMessage().success(`采集任务已提交，共 ${validUrls.length} 个链接`)
        setIsCrawlModalOpen(false)
        crawlForm.resetFields()
        fetchProducts()
      } else {
        getHolderMessage().error(res.message || '采集失败')
      }
    } catch (error: unknown) {
      const err = error as { errorFields?: unknown[] }
      if (err?.errorFields) return // form validation error
      console.error('Crawl failed:', error)
      getHolderMessage().error('采集失败，请重试')
    } finally {
      setCrawlLoading(false)
    }
  }

  // --- Add product ---
  const handleAdd = () => {
    setIsEditing(false)
    setEditingProduct(null)
    form.resetFields()
    setIsModalOpen(true)
  }

  // --- Edit product ---
  const handleEdit = (record: ProductRecord) => {
    setIsEditing(true)
    setEditingProduct(record)
    form.setFieldsValue({
      titleCn: record.title_cn,
      titleEn: record.title_en,
      category: record.category,
      subCategory: record.sub_category,
      brand: record.brand,
      description: record.description,
      sellingPoints: record.selling_points?.join('\n') || '',
      sourceUrl: record.source_url,
      sourcePlatform: record.source_platform || 'manual',
      storeId: record.store_id || 1,
    })
    setIsModalOpen(true)
  }

  const handleModalOk = async () => {
    try {
      const values = await form.validateFields()
      const payload = {
        title_cn: values.titleCn,
        title_en: values.titleEn,
        category: values.category,
        sub_category: values.subCategory,
        brand: values.brand,
        description: values.description,
        selling_points: values.sellingPoints
          ? values.sellingPoints.split('\n').filter((s: string) => s.trim())
          : undefined,
        source_url: values.sourceUrl,
        source_platform: values.sourcePlatform,
        store_id: values.storeId || 1,
      }

      if (isEditing && editingProduct) {
        await productApi.update(editingProduct.id, payload)
        getHolderMessage().success('商品更新成功')
      } else {
        await productApi.create(payload)
        getHolderMessage().success('商品添加成功')
      }

      setIsModalOpen(false)
      setIsEditing(false)
      setEditingProduct(null)
      form.resetFields()
      fetchProducts()
    } catch (error: unknown) {
      const err = error as { errorFields?: unknown[] }
      if (err?.errorFields) return // form validation error
      console.error('Save product failed:', error)
      getHolderMessage().error(isEditing ? '更新商品失败' : '添加商品失败')
    }
  }

  // --- Table columns (memoized to prevent unnecessary re-renders) ---
  const columns = useMemo(() => [
    { title: 'SPU', dataIndex: 'spu', key: 'spu', width: 100 },
    {
      title: '中文标题',
      dataIndex: 'title_cn',
      key: 'title_cn',
      ellipsis: true,
      render: (text: string) => text || <Text type="secondary">-</Text>,
    },
    {
      title: '英文标题',
      dataIndex: 'title_en',
      key: 'title_en',
      ellipsis: true,
      render: (text: string) => text || <Text type="secondary">-</Text>,
    },
    { title: '品类', dataIndex: 'category', key: 'category', width: 100 },
    { title: '品牌', dataIndex: 'brand', key: 'brand', width: 100 },
    {
      title: '状态',
      dataIndex: 'status',
      key: 'status',
      width: 100,
      render: (status: string) => {
        const s = STATUS_MAP[status] || { color: 'default', text: status }
        return <Tag color={s.color}>{s.text}</Tag>
      },
    },
    {
      title: '来源',
      dataIndex: 'source_platform',
      key: 'source_platform',
      width: 100,
      render: (v: string) => SOURCE_MAP[v] || v || <Text type="secondary">-</Text>,
    },
    {
      title: '创建时间',
      dataIndex: 'created_at',
      key: 'created_at',
      width: 170,
      render: (v: string) => v ? new Date(v).toLocaleString('zh-CN') : '-',
    },
    {
      title: '操作',
      key: 'action',
      width: 160,
      fixed: 'right' as const,
      render: (_: any, record: any) => (
        <Space size={0}>
          <Tooltip title="查看详情">
            <Button type="link" size="small" icon={<EyeOutlined />} onClick={() => handleViewDetail(record)} />
          </Tooltip>
          <Button type="link" size="small" icon={<EditOutlined />} onClick={() => handleEdit(record)}>编辑</Button>
          <Popconfirm
            title="确认删除"
            description="删除后不可恢复，确认删除此商品？"
            onConfirm={() => handleDelete(record.id)}
            okText="确认"
            cancelText="取消"
          >
            <Button type="link" size="small" danger>删除</Button>
          </Popconfirm>
        </Space>
      ),
    },
  ], [])

  const rowSelection = {
    selectedRowKeys,
    onChange: (keys: React.Key[]) => setSelectedRowKeys(keys),
  }

  return (
    <div>
      <Title level={4} style={{ marginBottom: 24 }}>选品中心</Title>

      <Card>
        {/* Toolbar: search, filters, actions */}
        <div style={{ display: 'flex', justifyContent: 'space-between', flexWrap: 'wrap', gap: 12, marginBottom: 16 }}>
          <Space wrap>
            <Input
              placeholder="搜索商品标题、SPU"
              prefix={<SearchOutlined />}
              value={searchText}
              onChange={(e) => setSearchText(e.target.value)}
              style={{ width: 260 }}
              allowClear
            />
            <Select
              placeholder="状态筛选"
              value={statusFilter}
              onChange={(v) => { setStatusFilter(v); setPage(1) }}
              style={{ width: 130 }}
              allowClear
            >
              <Option value="draft">草稿</Option>
              <Option value="processing">处理中</Option>
              <Option value="ready">就绪</Option>
              <Option value="published">已上架</Option>
            </Select>
            <Select
              placeholder="品类筛选"
              value={categoryFilter}
              onChange={(v) => { setCategoryFilter(v); setPage(1) }}
              style={{ width: 140 }}
              allowClear
              showSearch
              optionFilterProp="children"
            >
              {CATEGORY_OPTIONS.map((c) => (
                <Option key={c} value={c}>{c}</Option>
              ))}
            </Select>
          </Space>

          <Space wrap>
            {selectedRowKeys.length > 0 && (
              <Popconfirm
                title={`确认删除选中的 ${selectedRowKeys.length} 件商品？`}
                description="删除后不可恢复"
                onConfirm={handleBatchDelete}
                okText="确认"
                cancelText="取消"
              >
                <Button icon={<DeleteOutlined />} danger>
                  批量删除 ({selectedRowKeys.length})
                </Button>
              </Popconfirm>
            )}
            <Button icon={<ImportOutlined />} onClick={() => setIsImportModalOpen(true)}>导入</Button>
            <Button icon={<ExportOutlined />} onClick={handleExport}>导出</Button>
            <Button icon={<GlobalOutlined />} onClick={() => setIsCrawlModalOpen(true)}>
              1688 采集
            </Button>
            <Button icon={<ReloadOutlined />} onClick={fetchProducts} />
            <Tooltip title="Ctrl+N">
              <Button type="primary" icon={<PlusOutlined />} onClick={handleAdd}>
                添加商品
              </Button>
            </Tooltip>
          </Space>
        </div>

        {/* Table */}
        <Table
          columns={columns}
          dataSource={products}
          rowKey="id"
          loading={loading}
          rowSelection={rowSelection}
          scroll={{ x: 1100 }}
          pagination={{
            current: page,
            pageSize: pageSize,
            total: total,
            showSizeChanger: true,
            showQuickJumper: true,
            showTotal: (t) => `共 ${t} 条`,
            pageSizeOptions: ['10', '20', '50'],
            onChange: (p, ps) => {
              setPage(p)
              setPageSize(ps)
            },
          }}
          locale={{
            emptyText: (
              <Empty
                description="暂无商品数据"
                style={{ padding: '48px 0' }}
              >
                <Button type="primary" icon={<PlusOutlined />} onClick={handleAdd}>
                  添加商品
                </Button>
              </Empty>
            ),
          }}
        />
      </Card>

      {/* Add product modal */}
      <Modal
        title={isEditing ? '编辑商品' : '添加商品'}
        open={isModalOpen}
        onOk={handleModalOk}
        onCancel={() => { setIsModalOpen(false); setIsEditing(false); setEditingProduct(null) }}
        width={680}
        destroyOnHidden
      >
        <Form form={form} layout="vertical" initialValues={{ storeId: 1, sourcePlatform: 'manual' }}>
          <Form.Item
            name="titleCn"
            label="中文标题"
            rules={[{ required: true, message: '请输入中文标题' }]}
          >
            <Input placeholder="请输入中文标题" maxLength={500} showCount />
          </Form.Item>
          <Form.Item name="titleEn" label="英文标题">
            <Input placeholder="英文标题（选填，可后续生成）" maxLength={500} />
          </Form.Item>
          <div style={{ display: 'flex', gap: 16 }}>
            <Form.Item
              name="category"
              label="品类"
              rules={[{ required: true, message: '请选择品类' }]}
              style={{ flex: 1 }}
            >
              <Select placeholder="请选择品类" showSearch optionFilterProp="children">
                {CATEGORY_OPTIONS.map((c) => (
                  <Option key={c} value={c}>{c}</Option>
                ))}
              </Select>
            </Form.Item>
            <Form.Item name="subCategory" label="子品类" style={{ flex: 1 }}>
              <Input placeholder="子品类（选填）" />
            </Form.Item>
          </div>
          <div style={{ display: 'flex', gap: 16 }}>
            <Form.Item name="brand" label="品牌" style={{ flex: 1 }}>
              <Input placeholder="请输入品牌" />
            </Form.Item>
            <Form.Item name="sourcePlatform" label="来源平台" style={{ flex: 1 }}>
              <Select>
                <Option value="manual">手动录入</Option>
                <Option value="1688">1688</Option>
                <Option value="alibaba">阿里国际站</Option>
              </Select>
            </Form.Item>
          </div>
          <Form.Item name="sourceUrl" label="来源链接">
            <Input placeholder="1688/阿里国际站链接（选填）" />
          </Form.Item>
          <Form.Item name="description" label="商品描述">
            <TextArea placeholder="商品描述（选填）" rows={3} maxLength={2000} showCount />
          </Form.Item>
          <Form.Item name="sellingPoints" label="核心卖点" extra="每行一个卖点">
            <TextArea placeholder="卖点1&#10;卖点2&#10;卖点3" rows={3} />
          </Form.Item>
          <Form.Item name="storeId" label="所属店铺" hidden>
            <Input />
          </Form.Item>
        </Form>
      </Modal>

      {/* 1688 Crawl modal */}
      <Modal
        title="1688 商品采集"
        open={isCrawlModalOpen}
        onOk={handleCrawl1688}
        onCancel={() => setIsCrawlModalOpen(false)}
        confirmLoading={crawlLoading}
        okText={crawlLoading ? '采集中...' : '开始采集'}
        width={640}
        destroyOnHidden
      >
        <Form form={crawlForm} layout="vertical" initialValues={{ store_id: 1 }}>
          <Form.Item
            name="urls"
            label="1688 商品链接"
            rules={[
              { required: true, message: '请输入商品链接' },
              {
                validator: (_, value) => {
                  if (!value) return Promise.resolve()
                  const urls = value.split('\n').filter((l: string) => l.trim())
                  if (urls.length === 0) return Promise.reject(new Error('请至少输入一个链接'))
                  if (urls.length > 50) return Promise.reject(new Error('单次最多采集 50 个链接'))
                  return Promise.resolve()
                },
              },
            ]}
            extra="每行一个链接，支持 detail.1688.com 格式，单次最多 50 个"
          >
            <TextArea
              placeholder={
                '请输入 1688 商品链接，每行一个\n' +
                'https://detail.1688.com/offer/xxx.html\n' +
                'https://detail.1688.com/offer/yyy.html'
              }
              rows={8}
              maxLength={10000}
              showCount
            />
          </Form.Item>
          <Form.Item
            name="store_id"
            label="目标店铺"
            rules={[{ required: true, message: '请选择目标店铺' }]}
          >
            <Select placeholder="请选择店铺">
              {stores.length > 0
                ? stores.map((s: any) => (
                  <Option key={s.id} value={s.id}>{s.name || `店铺 #${s.id}`}</Option>
                ))
                : <Option value={1}>默认店铺</Option>
              }
            </Select>
          </Form.Item>
        </Form>
      </Modal>

      {/* Product detail drawer */}
      <Drawer
        title="商品详情"
        open={drawerOpen}
        onClose={() => setDrawerOpen(false)}
        width={520}
        destroyOnHidden
      >
        {detailProduct ? (
          <div>
            <Descriptions column={1} bordered size="small">
              <Descriptions.Item label="ID">{detailProduct.id}</Descriptions.Item>
              <Descriptions.Item label="SPU">{detailProduct.spu || '-'}</Descriptions.Item>
              <Descriptions.Item label="中文标题">{detailProduct.title_cn || '-'}</Descriptions.Item>
              <Descriptions.Item label="英文标题">{detailProduct.title_en || '-'}</Descriptions.Item>
              <Descriptions.Item label="品类">{detailProduct.category || '-'}</Descriptions.Item>
              <Descriptions.Item label="子品类">{detailProduct.sub_category || '-'}</Descriptions.Item>
              <Descriptions.Item label="品牌">{detailProduct.brand || '-'}</Descriptions.Item>
              <Descriptions.Item label="状态">
                <Tag color={STATUS_MAP[detailProduct.status ?? '']?.color}>
                  {STATUS_MAP[detailProduct.status ?? '']?.text || detailProduct.status}
                </Tag>
              </Descriptions.Item>
              <Descriptions.Item label="来源平台">
                {SOURCE_MAP[detailProduct.source_platform ?? ''] || detailProduct.source_platform || '-'}
              </Descriptions.Item>
              <Descriptions.Item label="来源链接">
                {detailProduct.source_url ? (
                  <a href={detailProduct.source_url} target="_blank" rel="noreferrer">
                    {detailProduct.source_url}
                  </a>
                ) : '-'}
              </Descriptions.Item>
              <Descriptions.Item label="创建时间">
                {detailProduct.created_at ? new Date(detailProduct.created_at).toLocaleString('zh-CN') : '-'}
              </Descriptions.Item>
              <Descriptions.Item label="更新时间">
                {detailProduct.updated_at ? new Date(detailProduct.updated_at).toLocaleString('zh-CN') : '-'}
              </Descriptions.Item>
            </Descriptions>

            {detailProduct.description && (
              <>
                <Divider orientation="left" plain>商品描述</Divider>
                <Paragraph>{detailProduct.description}</Paragraph>
              </>
            )}

            {detailProduct.selling_points && detailProduct.selling_points.length > 0 && (
              <>
                <Divider orientation="left" plain>核心卖点</Divider>
                <ul style={{ paddingLeft: 20 }}>
                  {detailProduct.selling_points.map((sp: string, i: number) => (
                    <li key={i}>{sp}</li>
                  ))}
                </ul>
              </>
            )}
          </div>
        ) : null}
      </Drawer>

      {/* Import modal */}
      <ImportModal
        open={isImportModalOpen}
        onClose={() => {
          setIsImportModalOpen(false)
          fetchProducts() // Refresh list after import
        }}
        title="导入商品"
        importType="products"
        onPreview={productApi.importPreview}
        onImport={productApi.import}
      />
    </div>
  )
}

export default Products
