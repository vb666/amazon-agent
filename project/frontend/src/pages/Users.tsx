import { useState, useEffect, useCallback } from 'react'
import {
  Card, Table, Button, Space, Tag, Typography, Modal, Form, Input,
  Select, Spin, Popconfirm, Switch, Tooltip, Empty,
} from 'antd'
import {
  PlusOutlined, EditOutlined, DeleteOutlined,
  UserOutlined, SearchOutlined, ReloadOutlined,
} from '@ant-design/icons'
import { userApi } from '../services/api'
import { getHolderMessage } from '../utils/antdHolder'

const { Title } = Typography
const { Option } = Select

interface UserRecord {
  id: number
  username: string
  email: string | null
  role: 'admin' | 'operator' | 'viewer'
  is_active: boolean
  created_at: string
  updated_at: string
}

const roleColors: Record<string, string> = {
  admin: 'red',
  operator: 'blue',
  viewer: 'green',
}

const roleLabels: Record<string, string> = {
  admin: '管理员',
  operator: '运营',
  viewer: '查看者',
}

const Users = () => {
  const [isModalOpen, setIsModalOpen] = useState(false)
  const [editingUser, setEditingUser] = useState<UserRecord | null>(null)
  const [loading, setLoading] = useState(false)
  const [users, setUsers] = useState<UserRecord[]>([])
  const [total, setTotal] = useState(0)
  const [page, setPage] = useState(1)
  const [pageSize, setPageSize] = useState(20)
  const [searchText, setSearchText] = useState('')
  const [roleFilter, setRoleFilter] = useState<string | undefined>(undefined)
  const [form] = Form.useForm()

  const fetchUsers = useCallback(async () => {
    try {
      setLoading(true)
      const res = await userApi.getList({ page, page_size: pageSize }) as any
      const data = res.data || {}
      let items = data.items || []
      // Client-side filters (backend doesn't support these yet)
      if (searchText) {
        items = items.filter((u: UserRecord) =>
          u.username.toLowerCase().includes(searchText.toLowerCase())
        )
      }
      if (roleFilter) {
        items = items.filter((u: UserRecord) => u.role === roleFilter)
      }
      setUsers(items)
      setTotal(data.total || 0)
    } catch (error) {
      console.error('Failed to fetch users:', error)
    } finally {
      setLoading(false)
    }
  }, [page, pageSize, searchText, roleFilter])

  useEffect(() => {
    fetchUsers()
  }, [fetchUsers])

  // ---------- Add / Edit ----------
  const handleAdd = () => {
    setEditingUser(null)
    form.resetFields()
    setIsModalOpen(true)
  }

  const handleEdit = (record: UserRecord) => {
    setEditingUser(record)
    form.setFieldsValue({
      username: record.username,
      email: record.email,
      role: record.role,
    })
    setIsModalOpen(true)
  }

  const handleOk = async () => {
    try {
      const values = await form.validateFields()

      if (editingUser) {
        await userApi.update(editingUser.id, {
          email: values.email,
          role: values.role,
        })
        getHolderMessage().success('用户更新成功')
      } else {
        await userApi.create({
          username: values.username,
          password: values.password,
          email: values.email,
          role: values.role,
        })
        getHolderMessage().success('用户创建成功')
      }
      setIsModalOpen(false)
      fetchUsers()
    } catch (error) {
      console.error('Validation failed:', error)
    }
  }

  // ---------- Delete ----------
  const handleDelete = async (id: number) => {
    try {
      await userApi.delete(id)
      getHolderMessage().success('用户已删除')
      fetchUsers()
    } catch (error) {
      console.error('Delete failed:', error)
    }
  }

  // ---------- Status Toggle ----------
  const handleToggleStatus = async (record: UserRecord) => {
    try {
      await userApi.update(record.id, { is_active: !record.is_active })
      getHolderMessage().success(record.is_active ? '用户已停用' : '用户已启用')
      fetchUsers()
    } catch (error) {
      console.error('Toggle status failed:', error)
    }
  }

  // ---------- Columns ----------
  const columns = [
    { title: 'ID', dataIndex: 'id', key: 'id', width: 60 },
    {
      title: '用户名',
      dataIndex: 'username',
      key: 'username',
      render: (username: string) => (
        <Space><UserOutlined />{username}</Space>
      ),
    },
    {
      title: '邮箱',
      dataIndex: 'email',
      key: 'email',
      render: (email: string | null) => email || '-',
    },
    {
      title: '角色',
      dataIndex: 'role',
      key: 'role',
      width: 100,
      render: (role: string) => (
        <Tag color={roleColors[role]}>{roleLabels[role] || role}</Tag>
      ),
    },
    {
      title: '状态',
      dataIndex: 'is_active',
      key: 'is_active',
      width: 100,
      render: (isActive: boolean, record: UserRecord) => (
        <Tooltip title={isActive ? '点击停用' : '点击启用'}>
          <Switch
            checked={isActive}
            size="small"
            onChange={() => handleToggleStatus(record)}
          />
        </Tooltip>
      ),
    },
    {
      title: '创建时间',
      dataIndex: 'created_at',
      key: 'created_at',
      width: 180,
      render: (text: string) => text ? new Date(text).toLocaleString('zh-CN') : '-',
    },
    {
      title: '操作',
      key: 'action',
      width: 160,
      render: (_: any, record: UserRecord) => (
        <Space>
          <Tooltip title="编辑">
            <Button
              type="link"
              size="small"
              icon={<EditOutlined />}
              onClick={() => handleEdit(record)}
            >
              编辑
            </Button>
          </Tooltip>
          <Popconfirm
            title="确认删除"
            description={`确定要删除用户「${record.username}」吗？此操作不可撤销。`}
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
      <Title level={4} style={{ marginBottom: 24 }}>用户管理</Title>

      <Card>
        <Space style={{ marginBottom: 16 }} wrap>
          <Button type="primary" icon={<PlusOutlined />} onClick={handleAdd}>
            添加用户
          </Button>
          <Input
            placeholder="搜索用户名"
            prefix={<SearchOutlined />}
            value={searchText}
            onChange={e => setSearchText(e.target.value)}
            style={{ width: 200 }}
            allowClear
          />
          <Select
            placeholder="筛选角色"
            value={roleFilter}
            onChange={setRoleFilter}
            allowClear
            style={{ width: 140 }}
          >
            <Option value="admin">管理员</Option>
            <Option value="operator">运营</Option>
            <Option value="viewer">查看者</Option>
          </Select>
          <Button icon={<ReloadOutlined />} onClick={fetchUsers}>
            刷新
          </Button>
        </Space>

        <Spin spinning={loading}>
          <Table
            columns={columns}
            dataSource={users}
            rowKey="id"
            scroll={{ x: 900 }}
            pagination={{
              current: page,
              pageSize,
              total,
              showSizeChanger: true,
              showQuickJumper: true,
              showTotal: t => `共 ${t} 条`,
              pageSizeOptions: ['10', '20', '50'],
              onChange: (p, ps) => {
                setPage(p)
                setPageSize(ps)
              },
            }}
            locale={{
              emptyText: (
                <Empty description="暂无用户数据" style={{ padding: '32px 0' }}>
                  <Button type="primary" icon={<PlusOutlined />} onClick={handleAdd}>
                    添加用户
                  </Button>
                </Empty>
              ),
            }}
          />
        </Spin>
      </Card>

      {/* 添加/编辑用户弹窗 */}
      <Modal
        title={editingUser ? '编辑用户' : '添加用户'}
        open={isModalOpen}
        onOk={handleOk}
        onCancel={() => setIsModalOpen(false)}
        width={480}
        destroyOnHidden
      >
        <Form form={form} layout="vertical">
          <Form.Item
            name="username"
            label="用户名"
            rules={[
              { required: true, message: '请输入用户名' },
              { min: 3, message: '用户名至少3个字符' },
              { max: 50, message: '用户名最多50个字符' },
            ]}
          >
            <Input
              placeholder="请输入用户名"
              disabled={!!editingUser}
            />
          </Form.Item>
          {!editingUser && (
            <Form.Item
              name="password"
              label="密码"
              rules={[
                { required: true, message: '请输入密码' },
                { min: 6, message: '密码至少6个字符' },
              ]}
            >
              <Input.Password placeholder="请输入密码" />
            </Form.Item>
          )}
          <Form.Item
            name="email"
            label="邮箱"
            rules={[
              { type: 'email', message: '请输入有效的邮箱地址' },
            ]}
          >
            <Input placeholder="请输入邮箱（可选）" />
          </Form.Item>
          <Form.Item
            name="role"
            label="角色"
            rules={[{ required: true, message: '请选择角色' }]}
          >
            <Select placeholder="请选择角色">
              <Option value="admin">管理员</Option>
              <Option value="operator">运营</Option>
              <Option value="viewer">查看者</Option>
            </Select>
          </Form.Item>
        </Form>
      </Modal>
    </div>
  )
}

export default Users
