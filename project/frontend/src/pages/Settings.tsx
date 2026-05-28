import { useState, useEffect } from 'react'
import {
  Card, Form, Input, Button, Typography, Divider, Space,
  Tabs, Alert, Tag, Popconfirm, Spin, InputNumber, Table, Select,
} from 'antd'
import {
  SaveOutlined, KeyOutlined, ApiOutlined, BellOutlined,
  SettingOutlined, LoginOutlined, ReloadOutlined, ExperimentOutlined,
  AuditOutlined, FileSearchOutlined, HeartOutlined, DashboardOutlined,
  ImportOutlined,
} from '@ant-design/icons'
import { auth1688Api, settingsApi, auditApi, systemApi, keywordApi } from '../services/api'
import type { ColumnsType } from 'antd/es/table'
import ImportModal from '../components/ImportModal'
import { getHolderMessage } from '../utils/antdHolder'

const { Title, Text, Paragraph } = Typography

const CATEGORY_DEFAULTS: Record<string, Record<string, any>> = {
  ai: {
    mimoApiKey: '', mimoApiBase: 'https://platform.xiaomimimo.com/v1',
    openaiApiKey: '', claudeApiKey: '', volcengineApiKey: '',
  },
  proxy: {
    proxyServer: '', proxyType: 'HTTP',
    crawlerTimeout: 30, crawlerRetries: 3,
  },
  notify: {
    smtpHost: '', smtpPort: 587,
    smtpUser: '', smtpPassword: '', notifyEmail: '',
  },
  monitor: {
    inventoryThreshold: 50, priceChangeThreshold: 10, reviewAlertRating: 3,
  },
}

const Settings = () => {
  const [aiForm] = Form.useForm()
  const [proxyForm] = Form.useForm()
  const [notifyForm] = Form.useForm()
  const [monitorForm] = Form.useForm()

  const [loading, setLoading] = useState(false)
  const [pageLoading, setPageLoading] = useState(true)
  const [testLoading, setTestLoading] = useState(false)
  const [resetLoading, setResetLoading] = useState<string | null>(null)
  const [loginLoading, setLoginLoading] = useState(false)
  const [loginStatus, setLoginStatus] = useState<{ logged_in: boolean; cookie_count: number }>({
    logged_in: false, cookie_count: 0,
  })
  const [isKeywordImportOpen, setIsKeywordImportOpen] = useState(false)

  // ---------- Audit log state ----------
  const [auditLogs, setAuditLogs] = useState<any[]>([])
  const [auditTotal, setAuditTotal] = useState(0)
  const [auditLoading, setAuditLoading] = useState(false)
  const [auditPage, setAuditPage] = useState(1)
  const [auditFilters, setAuditFilters] = useState<{
    action?: string
    resource_type?: string
  }>({})
  const [actionTypes, setActionTypes] = useState<string[]>([])

  // ---------- System health state ----------
  const [healthData, setHealthData] = useState<any>(null)
  const [metricsData, setMetricsData] = useState<any>(null)
  const [healthLoading, setHealthLoading] = useState(false)

  const forms: Record<string, any> = {
    ai: aiForm, proxy: proxyForm, notify: notifyForm, monitor: monitorForm,
  }

  // ---------- Load all settings on mount ----------
  useEffect(() => {
    loadAllSettings()
    checkLoginStatus()
    loadActionTypes()
  }, [])

  // ---------- System health ----------
  const loadHealthData = async () => {
    setHealthLoading(true)
    try {
      const [health, metrics] = await Promise.allSettled([
        systemApi.getHealth(),
        systemApi.getMetrics(),
      ])
      if (health.status === 'fulfilled') setHealthData(health.value)
      if (metrics.status === 'fulfilled') setMetricsData(metrics.value)
    } catch (e) {
      console.error('Load health data failed:', e)
    } finally {
      setHealthLoading(false)
    }
  }

  // ---------- Audit log ----------
  const loadActionTypes = async () => {
    try {
      const res = await auditApi.getActionTypes() as any
      if (res.code === 200 && Array.isArray(res.data)) {
        setActionTypes(res.data)
      }
    } catch (e) {
      console.error('Load action types failed:', e)
    }
  }

  const loadAuditLogs = async (page = 1) => {
    setAuditLoading(true)
    try {
      const res = await auditApi.getLogs({
        page,
        page_size: 20,
        ...auditFilters,
      }) as any
      if (res.code === 200 && res.data) {
        setAuditLogs(res.data.items || [])
        setAuditTotal(res.data.total || 0)
        setAuditPage(page)
      }
    } catch (e) {
      console.error('Load audit logs failed:', e)
    } finally {
      setAuditLoading(false)
    }
  }

  const handleAuditFilterChange = (key: string, value: string | undefined) => {
    setAuditFilters(prev => ({ ...prev, [key]: value || undefined }))
  }

  const auditColumns: ColumnsType<any> = [
    {
      title: '时间',
      dataIndex: 'created_at',
      key: 'created_at',
      width: 180,
      render: (val: string) => val ? new Date(val).toLocaleString('zh-CN') : '-',
    },
    {
      title: '用户',
      dataIndex: 'user_id',
      key: 'user_id',
      width: 100,
    },
    {
      title: '操作',
      dataIndex: 'action',
      key: 'action',
      width: 100,
      render: (val: string) => {
        const colorMap: Record<string, string> = {
          CREATE: 'green', UPDATE: 'blue', DELETE: 'red', LOGIN: 'cyan', LOGOUT: 'orange',
        }
        return <Tag color={colorMap[val] || 'default'}>{val}</Tag>
      },
    },
    {
      title: '资源路径',
      dataIndex: 'resource_type',
      key: 'resource_type',
      ellipsis: true,
    },
    {
      title: 'IP 地址',
      dataIndex: 'ip_address',
      key: 'ip_address',
      width: 140,
    },
    {
      title: '详情',
      dataIndex: 'details',
      key: 'details',
      width: 200,
      render: (val: any) => {
        if (!val) return '-'
        if (val.body_keys) return <Text type="secondary">字段: {val.body_keys.join(', ')}</Text>
        if (val.body_size) return <Text type="secondary">Body: {val.body_size}B</Text>
        return <Text type="secondary">{JSON.stringify(val).slice(0, 80)}</Text>
      },
    },
  ]

  const loadAllSettings = async () => {
    setPageLoading(true)
    try {
      const results = await Promise.allSettled(
        Object.keys(CATEGORY_DEFAULTS).map(cat =>
          settingsApi.get(cat).then((res: any) => ({ category: cat, data: res.data || {} }))
        )
      )
      for (const r of results) {
        if (r.status === 'fulfilled') {
          const { category, data } = r.value
          if (data && Object.keys(data).length > 0) {
            forms[category]?.setFieldsValue(data)
          }
        }
      }
    } catch (e) {
      console.error('Load settings failed:', e)
    } finally {
      setPageLoading(false)
    }
  }

  // ---------- 1688 login ----------
  const checkLoginStatus = async () => {
    try {
      const res = await auth1688Api.status() as any
      if (res.code === 200) setLoginStatus(res.data)
    } catch (e) {
      console.error(e)
    }
  }

  const handleOpenChrome = async () => {
    setLoginLoading(true)
    try {
      const res = await auth1688Api.login() as any
      if (res.code === 200 && res.data.success) {
        getHolderMessage().info('Chrome 已打开，请登录 1688')
      } else {
        getHolderMessage().error(res.message || '打开浏览器失败')
      }
    } catch (e) {
      getHolderMessage().error('打开浏览器失败')
    } finally {
      setLoginLoading(false)
    }
  }

  const handleConfirmLogin = async () => {
    setLoginLoading(true)
    try {
      const res = await auth1688Api.confirm() as any
      if (res.code === 200 && res.data.success) {
        getHolderMessage().success(`登录成功！保存了 ${res.data.cookie_count} 个 Cookie`)
        checkLoginStatus()
      } else {
        getHolderMessage().error(res.message || '请先在 Chrome 中登录 1688')
      }
    } catch (e) {
      getHolderMessage().error('确认登录失败')
    } finally {
      setLoginLoading(false)
    }
  }

  // ---------- Save settings ----------
  const handleSave = async (category: string) => {
    setLoading(true)
    try {
      const values = await forms[category].validateFields()
      await settingsApi.save(category, values)
      getHolderMessage().success('设置已保存')
    } catch (e: any) {
      if (e?.errorFields) return // validation error, already shown
      getHolderMessage().error('保存失败')
    } finally {
      setLoading(false)
    }
  }

  // ---------- Reset settings ----------
  const handleReset = async (category: string) => {
    setResetLoading(category)
    try {
      await settingsApi.reset(category)
      forms[category].setFieldsValue(CATEGORY_DEFAULTS[category])
      getHolderMessage().success('设置已重置为默认值')
    } catch (e) {
      getHolderMessage().error('重置失败')
    } finally {
      setResetLoading(null)
    }
  }

  // ---------- Test AI connection ----------
  const handleTestAI = async () => {
    setTestLoading(true)
    try {
      const values = await aiForm.validateFields()
      // Find the first non-empty API key to test
      let provider = ''
      let apiKey = ''
      let apiBase: string | undefined

      if (values.mimoApiKey) {
        provider = 'mimo'
        apiKey = values.mimoApiKey
        apiBase = values.mimoApiBase || undefined
      } else if (values.openaiApiKey) {
        provider = 'openai'
        apiKey = values.openaiApiKey
      } else if (values.claudeApiKey) {
        provider = 'claude'
        apiKey = values.claudeApiKey
      } else {
        getHolderMessage().warning('请先填写至少一个 API Key')
        setTestLoading(false)
        return
      }

      const res = await settingsApi.testAi({ provider, api_key: apiKey, api_base: apiBase }) as any
      const result = res.data
      if (result?.success) {
        getHolderMessage().success(result.message || '连接成功')
      } else {
        getHolderMessage().error(result?.message || '连接失败')
      }
    } catch (e: any) {
      if (e?.errorFields) return
      getHolderMessage().error('测试失败')
    } finally {
      setTestLoading(false)
    }
  }

  // ---------- Action buttons shared by each tab ----------
  const ActionBar = ({ category }: { category: string }) => (
    <Space>
      <Button
        type="primary"
        htmlType="submit"
        icon={<SaveOutlined />}
        loading={loading}
        onClick={(e) => { e.preventDefault(); handleSave(category) }}
      >
        保存配置
      </Button>
      <Popconfirm
        title="确认重置"
        description="将恢复为默认值，确定继续？"
        onConfirm={() => handleReset(category)}
        okText="重置"
        cancelText="取消"
      >
        <Button icon={<ReloadOutlined />} loading={resetLoading === category}>
          重置默认
        </Button>
      </Popconfirm>
    </Space>
  )

  return (
    <div>
      <Title level={4} style={{ marginBottom: 24 }}>系统设置</Title>

      <Spin spinning={pageLoading}>
        <Tabs defaultActiveKey="ai" items={[
          {
            key: 'ai',
            label: <span><KeyOutlined /> AI 服务</span>,
            children: (
              <Card>
                <Alert
                  message="配置 AI 服务 API Key，用于标题生成、市场分析等功能"
                  type="info"
                  showIcon
                  style={{ marginBottom: 16 }}
                />
                <Form form={aiForm} layout="vertical">
                  <Form.Item name="mimoApiKey" label="MiMo API Key (推荐)">
                    <Input.Password placeholder="小米 MiMo API Key" />
                  </Form.Item>
                  <Form.Item name="mimoApiBase" label="MiMo API Base">
                    <Input placeholder="https://platform.xiaomimimo.com/v1" />
                  </Form.Item>
                  <Divider />
                  <Form.Item name="openaiApiKey" label="OpenAI API Key (备选)">
                    <Input.Password placeholder="sk-xxx" />
                  </Form.Item>
                  <Form.Item name="claudeApiKey" label="Claude API Key (备选)">
                    <Input.Password placeholder="sk-ant-xxx" />
                  </Form.Item>
                  <Divider />
                  <Form.Item name="volcengineApiKey" label="火山引擎 API Key (图片生成)">
                    <Input.Password placeholder="用于 doubao-seedream 图片生成" />
                  </Form.Item>
                  <Form.Item>
                    <Space>
                      <Button
                        type="primary"
                        icon={<SaveOutlined />}
                        loading={loading}
                        onClick={() => handleSave('ai')}
                      >
                        保存 AI 配置
                      </Button>
                      <Button
                        icon={<ExperimentOutlined />}
                        loading={testLoading}
                        onClick={handleTestAI}
                      >
                        测试连接
                      </Button>
                      <Popconfirm
                        title="确认重置"
                        description="将恢复为默认值，确定继续？"
                        onConfirm={() => handleReset('ai')}
                        okText="重置"
                        cancelText="取消"
                      >
                        <Button icon={<ReloadOutlined />} loading={resetLoading === 'ai'}>
                          重置默认
                        </Button>
                      </Popconfirm>
                    </Space>
                  </Form.Item>
                </Form>
              </Card>
            ),
          },
          {
            key: 'proxy',
            label: <span><ApiOutlined /> 代理 & 爬虫</span>,
            children: (
              <Card>
                <Alert
                  message="配置代理服务器，用于访问 Amazon、1688 等网站"
                  type="info"
                  showIcon
                  style={{ marginBottom: 16 }}
                />

                {/* 1688 登录状态 */}
                <Card size="small" title="1688 账号" style={{ marginBottom: 16 }}>
                  <Space direction="vertical" style={{ width: '100%' }}>
                    <Space>
                      <Text>登录状态：</Text>
                      {loginStatus.logged_in ? (
                        <Tag color="success">已登录 ({loginStatus.cookie_count} 个 Cookie)</Tag>
                      ) : (
                        <Tag color="warning">未登录</Tag>
                      )}
                    </Space>
                    <Space>
                      <Button
                        type="primary"
                        icon={<LoginOutlined />}
                        onClick={handleOpenChrome}
                        loading={loginLoading}
                      >
                        打开 Chrome 登录
                      </Button>
                      <Button onClick={handleConfirmLogin} loading={loginLoading}>
                        已登录，确认
                      </Button>
                    </Space>
                    <Paragraph type="secondary" style={{ marginTop: 8, marginBottom: 0 }}>
                      1. 点击"打开 Chrome 登录"
                      <br />2. 在弹出的 Chrome 中登录 1688
                      <br />3. 登录成功后回来点击"已登录，确认"
                    </Paragraph>
                  </Space>
                </Card>

                <Divider />

                <Form form={proxyForm} layout="vertical">
                  <Form.Item name="proxyServer" label="代理服务器">
                    <Input placeholder="http://127.0.0.1:7897" />
                  </Form.Item>
                  <Form.Item name="proxyType" label="代理类型">
                    <Input placeholder="HTTP / SOCKS5" />
                  </Form.Item>
                  <Divider />
                  <Form.Item name="crawlerTimeout" label="爬虫超时时间">
                    <InputNumber min={5} max={120} placeholder="30" addonAfter="秒" style={{ width: 200 }} />
                  </Form.Item>
                  <Form.Item name="crawlerRetries" label="爬虫重试次数">
                    <InputNumber min={0} max={10} placeholder="3" style={{ width: 200 }} />
                  </Form.Item>
                  <Form.Item>
                    <ActionBar category="proxy" />
                  </Form.Item>
                </Form>
              </Card>
            ),
          },
          {
            key: 'notify',
            label: <span><BellOutlined /> 通知</span>,
            children: (
              <Card>
                <Alert
                  message="配置邮件通知，用于接收库存告警、差评通知等"
                  type="info"
                  showIcon
                  style={{ marginBottom: 16 }}
                />
                <Form form={notifyForm} layout="vertical">
                  <Form.Item
                    name="smtpHost"
                    label="SMTP 服务器"
                    rules={[{ required: false }]}
                  >
                    <Input placeholder="smtp.gmail.com" />
                  </Form.Item>
                  <Form.Item name="smtpPort" label="SMTP 端口">
                    <InputNumber min={1} max={65535} placeholder="587" style={{ width: 200 }} />
                  </Form.Item>
                  <Form.Item name="smtpUser" label="邮箱账号">
                    <Input placeholder="your-email@gmail.com" />
                  </Form.Item>
                  <Form.Item name="smtpPassword" label="邮箱密码">
                    <Input.Password placeholder="应用密码" />
                  </Form.Item>
                  <Form.Item
                    name="notifyEmail"
                    label="通知邮箱"
                    rules={[{ type: 'email', message: '请输入有效的邮箱地址' }]}
                  >
                    <Input placeholder="接收告警的邮箱" />
                  </Form.Item>
                  <Form.Item>
                    <ActionBar category="notify" />
                  </Form.Item>
                </Form>
              </Card>
            ),
          },
          {
            key: 'monitor',
            label: <span><SettingOutlined /> 监控</span>,
            children: (
              <Card>
                <Alert
                  message="配置监控告警阈值，及时发现异常情况"
                  type="info"
                  showIcon
                  style={{ marginBottom: 16 }}
                />
                <Form form={monitorForm} layout="vertical">
                  <Form.Item
                    name="inventoryThreshold"
                    label="库存告警阈值"
                    rules={[{ required: true, message: '请输入库存告警阈值' }]}
                  >
                    <InputNumber min={1} placeholder="50" addonAfter="件" style={{ width: 200 }} />
                  </Form.Item>
                  <Form.Item
                    name="priceChangeThreshold"
                    label="价格变动告警"
                    rules={[{ required: true, message: '请输入价格变动阈值' }]}
                  >
                    <InputNumber min={1} max={100} placeholder="10" addonAfter="%" style={{ width: 200 }} />
                  </Form.Item>
                  <Form.Item
                    name="reviewAlertRating"
                    label="差评告警评分"
                    rules={[{ required: true, message: '请输入差评告警评分' }]}
                  >
                    <InputNumber min={1} max={5} placeholder="3" addonAfter="星" style={{ width: 200 }} />
                  </Form.Item>
                  <Form.Item>
                    <ActionBar category="monitor" />
                  </Form.Item>
                </Form>
              </Card>
            ),
          },
          {
            key: 'audit',
            label: <span><AuditOutlined /> 操作日志</span>,
            children: (
              <Card>
                <Alert
                  message="查看用户操作记录，用于安全审计和问题排查"
                  type="info"
                  showIcon
                  style={{ marginBottom: 16 }}
                />
                <Space style={{ marginBottom: 16 }} wrap>
                  <Select
                    placeholder="操作类型"
                    allowClear
                    style={{ width: 150 }}
                    onChange={(val) => handleAuditFilterChange('action', val)}
                    options={actionTypes.map(a => ({ label: a, value: a }))}
                  />
                  <Input
                    placeholder="资源路径关键字"
                    allowClear
                    style={{ width: 200 }}
                    onChange={(e) => handleAuditFilterChange('resource_type', e.target.value || undefined)}
                  />
                  <Button
                    type="primary"
                    icon={<FileSearchOutlined />}
                    onClick={() => loadAuditLogs(1)}
                    loading={auditLoading}
                  >
                    查询
                  </Button>
                </Space>
                <Table
                  columns={auditColumns}
                  dataSource={auditLogs}
                  rowKey="id"
                  loading={auditLoading}
                  size="small"
                  pagination={{
                    current: auditPage,
                    total: auditTotal,
                    pageSize: 20,
                    showSizeChanger: true,
                    showQuickJumper: true,
                    showTotal: (total) => `共 ${total} 条`,
                    pageSizeOptions: ['10', '20', '50'],
                    onChange: (page) => loadAuditLogs(page),
                  }}
                />
              </Card>
            ),
          },
          {
            key: 'health',
            label: <span><HeartOutlined /> 系统健康</span>,
            children: (
              <Card>
                <Space style={{ marginBottom: 16 }}>
                  <Button
                    type="primary"
                    icon={<DashboardOutlined />}
                    onClick={loadHealthData}
                    loading={healthLoading}
                  >
                    刷新状态
                  </Button>
                </Space>

                {/* 健康状态概览 */}
                {healthData && (
                  <Card size="small" title="服务状态" style={{ marginBottom: 16 }}>
                    <Space direction="vertical" style={{ width: '100%' }}>
                      <Space>
                        <Text>整体状态：</Text>
                        <Tag color={
                          healthData.status === 'healthy' ? 'success' :
                          healthData.status === 'degraded' ? 'warning' : 'error'
                        }>
                          {healthData.status === 'healthy' ? '健康' :
                           healthData.status === 'degraded' ? '降级' : '异常'}
                        </Tag>
                        <Text type="secondary">v{healthData.version}</Text>
                      </Space>

                      {healthData.components && Object.entries(healthData.components).map(([name, comp]: [string, any]) => (
                        <Space key={name}>
                          <Text>{name === 'database' ? '数据库' : name === 'redis' ? 'Redis' : '磁盘'}：</Text>
                          <Tag color={comp.status === 'healthy' ? 'success' : comp.status === 'warning' ? 'warning' : 'error'}>
                            {comp.status === 'healthy' ? '正常' : comp.status === 'unavailable' ? '未配置' : comp.status === 'warning' ? '警告' : '异常'}
                          </Tag>
                          {comp.type && <Text type="secondary">({comp.type})</Text>}
                          {comp.free_gb !== undefined && <Text type="secondary">剩余 {comp.free_gb} GB ({100 - comp.used_percent}%)</Text>}
                          {comp.error && <Text type="danger">{comp.error}</Text>}
                        </Space>
                      ))}
                    </Space>
                  </Card>
                )}

                {/* 性能指标 */}
                {metricsData && (
                  <Card size="small" title="性能指标" style={{ marginBottom: 16 }}>
                    <Space direction="vertical" style={{ width: '100%' }}>
                      <Space wrap>
                        <Tag color="blue">总请求数: {metricsData.total_requests}</Tag>
                        <Tag color={metricsData.error_rate > 5 ? 'red' : 'green'}>
                          错误率: {metricsData.error_rate}%
                        </Tag>
                        <Tag color="cyan">平均响应: {(metricsData.avg_response_time * 1000).toFixed(0)}ms</Tag>
                        <Tag color="purple">P95: {(metricsData.p95_response_time * 1000).toFixed(0)}ms</Tag>
                        <Tag color="orange">P99: {(metricsData.p99_response_time * 1000).toFixed(0)}ms</Tag>
                        <Tag>运行时间: {Math.floor(metricsData.uptime_seconds / 60)}分钟</Tag>
                      </Space>
                    </Space>
                  </Card>
                )}

                {/* 慢请求记录 */}
                {metricsData?.slow_requests?.length > 0 && (
                  <Card size="small" title="最近慢请求 (>1s)">
                    <Table
                      dataSource={metricsData.slow_requests.slice(0, 10)}
                      rowKey={(_, i) => String(i)}
                      size="small"
                      pagination={false}
                      columns={[
                        { title: '方法', dataIndex: 'method', width: 70 },
                        { title: '路径', dataIndex: 'path', ellipsis: true },
                        { title: '耗时', dataIndex: 'process_time', width: 100, render: (v: number) => `${(v * 1000).toFixed(0)}ms` },
                        { title: '状态码', dataIndex: 'status_code', width: 80 },
                        { title: 'IP', dataIndex: 'client_ip', width: 130 },
                        { title: '时间', dataIndex: 'timestamp', width: 160, render: (v: number) => new Date(v * 1000).toLocaleString('zh-CN') },
                      ]}
                    />
                  </Card>
                )}

                {!healthData && !healthLoading && (
                  <Alert message="点击「刷新状态」按钮加载系统健康信息" type="info" showIcon />
                )}
              </Card>
            ),
          },
          {
            key: 'keywords',
            label: <span><KeyOutlined /> 关键词库</span>,
            children: (
              <Card>
                <Alert
                  message="管理关键词库，支持从 CSV/Excel 批量导入关键词数据"
                  type="info"
                  showIcon
                  style={{ marginBottom: 16 }}
                />
                <Space direction="vertical" style={{ width: '100%' }} size="middle">
                  <Card size="small" title="批量导入关键词">
                    <Space direction="vertical" style={{ width: '100%' }}>
                      <Paragraph>
                        支持从 CSV 或 Excel 文件批量导入关键词。文件应包含以下列：
                      </Paragraph>
                      <ul style={{ paddingLeft: 20, margin: 0 }}>
                        <li><Text strong>关键词</Text>（必填）- 关键词文本</li>
                        <li><Text>月搜索量</Text>（选填）- 月均搜索量数字</li>
                        <li><Text>竞争度</Text>（选填）- low/medium/high</li>
                        <li><Text>CPC出价</Text>（选填）- 点击出价</li>
                        <li><Text>品类</Text>（选填）- 关键词所属品类</li>
                        <li><Text>来源</Text>（选填）- 数据来源</li>
                      </ul>
                      <Divider style={{ margin: '12px 0' }} />
                      <Space>
                        <Button
                          type="primary"
                          icon={<ImportOutlined />}
                          onClick={() => setIsKeywordImportOpen(true)}
                        >
                          导入关键词
                        </Button>
                      </Space>
                    </Space>
                  </Card>
                </Space>
              </Card>
            ),
          },
        ]} />
      </Spin>

      {/* Keyword import modal */}
      <ImportModal
        open={isKeywordImportOpen}
        onClose={() => setIsKeywordImportOpen(false)}
        title="导入关键词"
        importType="keywords"
        onPreview={keywordApi.importPreview}
        onImport={keywordApi.import}
      />
    </div>
  )
}

export default Settings
