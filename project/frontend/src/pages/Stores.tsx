import { useState, useEffect } from 'react'
import {
  Card, Table, Button, Space, Tag, Typography, Modal, Form, Input,
  Select, Spin, Popconfirm, Badge, Tooltip, Empty,
} from 'antd'
import {
  PlusOutlined, EditOutlined, DeleteOutlined, ApiOutlined,
  CheckCircleOutlined, CloseCircleOutlined, LoadingOutlined,
  ShopOutlined,
} from '@ant-design/icons'
import { storeApi } from '../services/api'
import { getHolderMessage } from '../utils/antdHolder'

const { Title } = Typography
const { Option } = Select

interface StoreRecord {
  id: number
  name: string
  marketplace: string
  seller_id: string
  status: string
  created_at: string
  updated_at: string
  _testing?: boolean
  _connected?: boolean | null
}

const Stores = () => {
  const [isModalOpen, setIsModalOpen] = useState(false)
  const [editingStore, setEditingStore] = useState<StoreRecord | null>(null)
  const [loading, setLoading] = useState(false)
  const [stores, setStores] = useState<StoreRecord[]>([])
  const [form] = Form.useForm()

  useEffect(() => {
    fetchStores()
  }, [])

  const fetchStores = async () => {
    try {
      setLoading(true)
      const res = await storeApi.getList() as any
      setStores((res.data || []).map((s: StoreRecord) => ({ ...s, _connected: null })))
    } catch (error) {
      console.error('Failed to fetch stores:', error)
    } finally {
      setLoading(false)
    }
  }

  // ---------- Add / Edit ----------
  const handleAdd = () => {
    setEditingStore(null)
    form.resetFields()
    setIsModalOpen(true)
  }

  const handleEdit = (record: StoreRecord) => {
    setEditingStore(record)
    form.setFieldsValue({
      name: record.name,
      marketplace: record.marketplace,
      sellerId: record.seller_id,
    })
    setIsModalOpen(true)
  }

  const handleOk = async () => {
    try {
      const values = await form.validateFields()
      const payload = {
        name: values.name,
        marketplace: values.marketplace,
        seller_id: values.sellerId,
        api_key: values.apiKey || undefined,
        api_secret: values.apiSecret || undefined,
        refresh_token: values.refreshToken || undefined,
      }

      if (editingStore) {
        await storeApi.update(editingStore.id, payload)
        getHolderMessage().success('店铺更新成功')
      } else {
        await storeApi.create(payload)
        getHolderMessage().success('店铺添加成功')
      }
      setIsModalOpen(false)
      fetchStores()
    } catch (error) {
      console.error('Validation failed:', error)
    }
  }

  // ---------- Delete ----------
  const handleDelete = async (id: number) => {
    try {
      await storeApi.delete(id)
      getHolderMessage().success('店铺已删除')
      fetchStores()
    } catch (error) {
      console.error('Delete failed:', error)
    }
  }

  // ---------- Test Connection ----------
  const handleTest = async (record: StoreRecord) => {
    setStores(prev =>
      prev.map(s => s.id === record.id ? { ...s, _testing: true } : s)
    )
    try {
      const res = await storeApi.test(record.id) as any
      const success = res.data?.success ?? true
      setStores(prev =>
        prev.map(s => s.id === record.id ? { ...s, _testing: false, _connected: success } : s)
      )
      const holder = getHolderMessage()
      if (success) {
        holder.success('连接测试成功')
      } else {
        holder.error(res.data?.message || '连接测试失败')
      }
    } catch (error) {
      setStores(prev =>
        prev.map(s => s.id === record.id ? { ...s, _testing: false, _connected: false } : s)
      )
      getHolderMessage().error('连接测试失败')
    }
  }

  // ---------- Status indicator ----------
  const renderConnectionStatus = (record: StoreRecord) => {
    if (record._testing) {
      return <Tag icon={<LoadingOutlined />} color="processing">测试中...</Tag>
    }
    if (record._connected === true) {
      return <Tag icon={<CheckCircleOutlined />} color="success">已连接</Tag>
    }
    if (record._connected === false) {
      return <Tag icon={<CloseCircleOutlined />} color="error">连接失败</Tag>
    }
    return <Tag color="default">未测试</Tag>
  }

  // ---------- Columns ----------
  const columns = [
    { title: 'ID', dataIndex: 'id', key: 'id', width: 60 },
    {
      title: '店铺名称',
      dataIndex: 'name',
      key: 'name',
      render: (name: string) => (
        <Space><ShopOutlined />{name}</Space>
      ),
    },
    {
      title: '站点',
      dataIndex: 'marketplace',
      key: 'marketplace',
      width: 80,
      render: (mp: string) => <Tag color="blue">{mp}</Tag>,
    },
    { title: 'Seller ID', dataIndex: 'seller_id', key: 'seller_id' },
    {
      title: '状态',
      dataIndex: 'status',
      key: 'status',
      width: 80,
      render: (status: string) => (
        <Badge
          status={status === 'active' ? 'success' : 'default'}
          text={status === 'active' ? '正常' : '停用'}
        />
      ),
    },
    {
      title: '连接状态',
      key: 'connected',
      width: 110,
      render: (_: any, record: StoreRecord) => renderConnectionStatus(record),
    },
    { title: '创建时间', dataIndex: 'created_at', key: 'created_at', width: 180 },
    {
      title: '操作',
      key: 'action',
      width: 240,
      render: (_: any, record: StoreRecord) => (
        <Space>
          <Tooltip title="编辑">
            <Button type="link" size="small" icon={<EditOutlined />} onClick={() => handleEdit(record)}>
              编辑
            </Button>
          </Tooltip>
          <Tooltip title="测试连接">
            <Button
              type="link"
              size="small"
              icon={<ApiOutlined />}
              loading={record._testing}
              onClick={() => handleTest(record)}
            >
              测试
            </Button>
          </Tooltip>
          <Popconfirm
            title="确认删除"
            description={`确定要删除店铺「${record.name}」吗？此操作不可撤销。`}
            onConfirm={() => handleDelete(record.id)}
            okText="删除"
            cancelText="取消"
            okButtonProps={{ danger: true }}
          >
            <Button type="link" size="small" icon={<DeleteOutlined />} danger>
              删除
            </Button>
          </Popconfirm>
        </Space>
      ),
    },
  ]

  return (
    <div>
      <Title level={4} style={{ marginBottom: 24 }}>店铺管理</Title>

      <Card>
        <Space style={{ marginBottom: 16 }}>
          <Button type="primary" icon={<PlusOutlined />} onClick={handleAdd}>
            添加店铺
          </Button>
        </Space>

        <Spin spinning={loading}>
          <Table
            columns={columns}
            dataSource={stores}
            rowKey="id"
            scroll={{ x: 900 }}
            pagination={{
              showSizeChanger: true,
              showQuickJumper: true,
              showTotal: (total) => `共 ${total} 条`,
              pageSizeOptions: ['10', '20', '50'],
            }}
            locale={{
              emptyText: (
                <Empty description="暂无店铺数据" style={{ padding: '32px 0' }}>
                  <Button type="primary" icon={<PlusOutlined />} onClick={handleAdd}>
                    添加店铺
                  </Button>
                </Empty>
              ),
            }}
          />
        </Spin>
      </Card>

      {/* 添加/编辑店铺弹窗 */}
      <Modal
        title={editingStore ? '编辑店铺' : '添加 Amazon 店铺'}
        open={isModalOpen}
        onOk={handleOk}
        onCancel={() => setIsModalOpen(false)}
        width={500}
        destroyOnHidden
      >
        <Form form={form} layout="vertical">
          <Form.Item
            name="name"
            label="店铺名称"
            rules={[{ required: true, message: '请输入店铺名称' }]}
          >
            <Input placeholder="请输入店铺名称" />
          </Form.Item>
          <Form.Item
            name="marketplace"
            label="站点"
            rules={[{ required: true, message: '请选择站点' }]}
          >
            <Select placeholder="请选择站点">
              <Option value="US">美国站 (US)</Option>
              <Option value="UK">英国站 (UK)</Option>
              <Option value="DE">德国站 (DE)</Option>
              <Option value="JP">日本站 (JP)</Option>
            </Select>
          </Form.Item>
          <Form.Item
            name="sellerId"
            label="Seller ID"
            rules={[{ required: true, message: '请输入 Seller ID' }]}
          >
            <Input placeholder="请输入 Amazon Seller ID" disabled={!!editingStore} />
          </Form.Item>
          <Form.Item name="apiKey" label="API Key">
            <Input.Password placeholder={editingStore ? '留空则不更新' : 'Amazon SP-API Key'} />
          </Form.Item>
          <Form.Item name="apiSecret" label="API Secret">
            <Input.Password placeholder={editingStore ? '留空则不更新' : 'Amazon SP-API Secret'} />
          </Form.Item>
          <Form.Item name="refreshToken" label="Refresh Token">
            <Input.Password placeholder={editingStore ? '留空则不更新' : 'Amazon SP-API Refresh Token'} />
          </Form.Item>
        </Form>
      </Modal>
    </div>
  )
}

export default Stores
