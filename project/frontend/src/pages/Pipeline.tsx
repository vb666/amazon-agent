import { useState, useEffect, useRef, useCallback } from 'react'
import {
  Card, Button, Input, Select, Space, Tag, Typography,
  Row, Col, Statistic, List, Rate, Image, Alert, Descriptions,
  Modal, Timeline, Tooltip, Progress, Drawer, Badge, Empty
} from 'antd'
import {
  ThunderboltOutlined,
  CheckCircleOutlined, ClockCircleOutlined, CloseCircleOutlined,
  PauseCircleOutlined, LoadingOutlined,
  ReloadOutlined, FileTextOutlined, FieldTimeOutlined,
  HistoryOutlined, DisconnectOutlined
} from '@ant-design/icons'
import { pipelineApi, storeApi } from '../services/api'
import { useWebSocket } from '../hooks/useWebSocket'
import { getHolderMessage } from '../utils/antdHolder'

const { Title, Text } = Typography
const { Option } = Select
const { TextArea } = Input

interface PipelineStage {
  id: number
  stage_name: string
  status: string
  output_data: any
  error_message?: string
  started_at?: string
  completed_at?: string
  retry_count: number
}

interface PipelineData {
  id: number
  input_type: string
  input_value: string
  store_id: number
  status: string
  current_stage: string
  context: any
  stages: PipelineStage[]
  created_at: string
  completed_at?: string
}

interface StageLog {
  timestamp: string
  message: string
  type: 'progress' | 'info' | 'warning' | 'error'
}

const stageLabels: Record<string, string> = {
  research: '选品调研',
  title: '标题生成',
  image: '图片生成',
  validate: '合规校验',
  publish: '上架发布',
}

// Estimated duration per stage in seconds (for ETA calculation)
const STAGE_DURATIONS: Record<string, number> = {
  research: 120,
  title: 60,
  image: 180,
  validate: 30,
  publish: 45,
}

const MAX_SSE_RETRIES = 5
const SSE_RETRY_BASE_DELAY = 2000 // 2 seconds

const Pipeline = () => {
  const [inputType, setInputType] = useState<string>('keyword')
  const [inputValue, setInputValue] = useState('')
  const [storeId, setStoreId] = useState(1)
  const [stores, setStores] = useState<any[]>([])
  const [starting, setStarting] = useState(false)
  const [pipeline, setPipeline] = useState<PipelineData | null>(null)
  const [pipelineList, setPipelineList] = useState<any[]>([])
  const eventSourceRef = useRef<EventSource | null>(null)
  const retryCountRef = useRef(0)
  const retryTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null)
  const currentPipelineIdRef = useRef<number | null>(null)
  const [sseConnected, setSseConnected] = useState(false)
  const [wsConnected, setWsConnected] = useState(false)
  const useWsRef = useRef(false) // Track if we should use WS instead of SSE

  // WebSocket connection (with SSE fallback)
  const { status: _wsStatus, send: wsSend, isConnected: wsIsConnected } = useWebSocket({
    autoConnect: true,
    onMessage: {
      pipeline_update: (data) => {
        useWsRef.current = true
        handleSSEEvent(data) // Reuse existing event handler
      },
    },
    onOpen: () => {
      setWsConnected(true)
    },
    onClose: () => {
      setWsConnected(false)
    },
  })

  // Stage logs collected from SSE stage_progress events
  const [stageLogs, setStageLogs] = useState<Record<string, StageLog[]>>({})
  const [logsDrawerVisible, setLogsDrawerVisible] = useState(false)
  const [logsDrawerStage, setLogsDrawerStage] = useState<string | null>(null)

  // Approve/reject dialog state
  const [approveModalVisible, setApproveModalVisible] = useState(false)
  const [approveStageName, setApproveStageName] = useState<string>('')
  const [approveNotes, setApproveNotes] = useState('')
  const [approveLoading, setApproveLoading] = useState(false)

  useEffect(() => {
    fetchStores()
    fetchPipelineList()
    return () => {
      eventSourceRef.current?.close()
      if (retryTimerRef.current) clearTimeout(retryTimerRef.current)
    }
  }, [])

  const fetchStores = async () => {
    try {
      const res = await storeApi.getList() as any
      setStores(res.data || [])
    } catch (e) {
      console.error(e)
    }
  }

  const fetchPipelineList = async () => {
    try {
      const res = await pipelineApi.list() as any
      const data = res.data
      // Handle both paginated and non-paginated responses
      setPipelineList(data?.items || (Array.isArray(data) ? data : []))
    } catch (e) {
      console.error(e)
    }
  }

  const handleStart = async () => {
    if (!inputValue.trim()) {
      getHolderMessage().warning('请输入关键词或URL')
      return
    }
    setStarting(true)
    try {
      const res = await pipelineApi.start({
        input_type: inputType,
        input_value: inputValue,
        store_id: storeId,
      }) as any
      if (res.code === 200 && res.data) {
        setPipeline(res.data)
        setStageLogs({})
        getHolderMessage().success('流水线已启动')
        connectSSE(res.data.id)
        fetchPipelineList()
      }
    } catch (e) {
      getHolderMessage().error('启动失败')
    } finally {
      setStarting(false)
    }
  }

  const connectSSE = useCallback((pipelineId: number) => {
    // Try WebSocket first if connected
    if (wsIsConnected) {
      useWsRef.current = true
      wsSend({ type: 'subscribe', channel: 'pipeline_update', data: { pipeline_id: pipelineId } })
      setSseConnected(false)
      return
    }

    // Fallback to SSE
    useWsRef.current = false
    eventSourceRef.current?.close()
    if (retryTimerRef.current) clearTimeout(retryTimerRef.current)

    currentPipelineIdRef.current = pipelineId
    const es = new EventSource(`/api/v1/pipeline/${pipelineId}/events`)
    eventSourceRef.current = es

    es.onopen = () => {
      setSseConnected(true)
      retryCountRef.current = 0
    }

    es.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data)
        handleSSEEvent(data)
      } catch (e) {
        console.error('SSE parse error:', e)
      }
    }

    es.onerror = () => {
      es.close()
      setSseConnected(false)

      // Check if the pipeline is in a terminal state before reconnecting
      const shouldReconnect =
        pipeline &&
        pipeline.status !== 'completed' &&
        pipeline.status !== 'failed' &&
        pipeline.status !== 'cancelled' &&
        retryCountRef.current < MAX_SSE_RETRIES

      if (shouldReconnect) {
        retryCountRef.current += 1
        const delay = SSE_RETRY_BASE_DELAY * Math.pow(2, retryCountRef.current - 1)
        getHolderMessage().warning(
          `连接断开，${Math.round(delay / 1000)}秒后重连 (${retryCountRef.current}/${MAX_SSE_RETRIES})`,
        )
        retryTimerRef.current = setTimeout(() => {
          if (currentPipelineIdRef.current === pipelineId) {
            connectSSE(pipelineId)
          }
        }, delay)
      } else {
        // Final state fetch
        refreshPipeline(pipelineId)
      }
    }
  }, [pipeline, wsIsConnected, wsSend])

  const handleSSEEvent = (event: any) => {
    const { type, data } = event

    // Collect stage_progress as logs
    if (type === 'stage_progress' && data?.stage) {
      setStageLogs(prev => ({
        ...prev,
        [data.stage]: [
          ...(prev[data.stage] || []),
          { timestamp: event.timestamp || new Date().toISOString(), message: data.message, type: 'progress' },
        ],
      }))
      return // Don't refresh pipeline for progress events
    }

    if (type === 'stage_started') {
      getHolderMessage().info(`阶段 [${stageLabels[data.stage] || data.stage}] 开始执行`)
    } else if (type === 'stage_completed') {
      getHolderMessage().success(`阶段 [${stageLabels[data.stage] || data.stage}] 完成`)
    } else if (type === 'stage_failed') {
      getHolderMessage().error(`阶段 [${stageLabels[data.stage] || data.stage}] 失败: ${data.error}`)
      // Add error to logs
      setStageLogs(prev => ({
        ...prev,
        [data.stage]: [
          ...(prev[data.stage] || []),
          { timestamp: event.timestamp || new Date().toISOString(), message: `失败: ${data.error}`, type: 'error' },
        ],
      }))
    } else if (type === 'waiting_approval') {
      getHolderMessage().warning(`阶段 [${stageLabels[data.stage] || data.stage}] 等待审核`)
    } else if (type === 'pipeline_completed') {
      getHolderMessage().success('流水线全部完成！')
      fetchPipelineList()
    } else if (type === 'pipeline_failed') {
      getHolderMessage().error('流水线执行失败')
      fetchPipelineList()
    } else if (type === 'pipeline_cancelled') {
      getHolderMessage().info('流水线已取消')
      fetchPipelineList()
    }

    // Refresh pipeline state
    if (pipeline) {
      refreshPipeline(pipeline.id)
    }
  }

  const refreshPipeline = async (id: number) => {
    try {
      const res = await pipelineApi.get(id) as any
      if (res.code === 200) {
        setPipeline(res.data)
      }
    } catch (e) {
      console.error(e)
    }
  }

  // Open approve modal with notes field
  const showApproveModal = (stageName: string) => {
    setApproveStageName(stageName)
    setApproveNotes('')
    setApproveModalVisible(true)
  }

  const handleApproveSubmit = async (approved: boolean, selectedTitleId?: number) => {
    if (!pipeline) return
    setApproveLoading(true)
    try {
      await pipelineApi.approve(pipeline.id, {
        stage_name: approveStageName,
        approved,
        feedback: approveNotes || undefined,
        selected_title_id: selectedTitleId,
      })
      getHolderMessage().success(approved ? '已通过' : '已拒绝')
      setApproveModalVisible(false)
      refreshPipeline(pipeline.id)
      if (approved) {
        connectSSE(pipeline.id)
      }
    } catch (e) {
      getHolderMessage().error('操作失败')
    } finally {
      setApproveLoading(false)
    }
  }

  const handleRetry = async (stageName: string) => {
    if (!pipeline) return
    try {
      await pipelineApi.retry(pipeline.id, { stage_name: stageName })
      getHolderMessage().info('正在重试...')
      connectSSE(pipeline.id)
      refreshPipeline(pipeline.id)
    } catch (e) {
      getHolderMessage().error('重试失败')
    }
  }

  const handleCancel = async () => {
    if (!pipeline) return
    try {
      await pipelineApi.cancel(pipeline.id)
      getHolderMessage().info('已取消')
      eventSourceRef.current?.close()
      setSseConnected(false)
      if (wsIsConnected) {
        wsSend({ type: 'unsubscribe', channel: 'pipeline_update' })
      }
      refreshPipeline(pipeline.id)
      fetchPipelineList()
    } catch (e) {
      getHolderMessage().error('取消失败')
    }
  }

  const handleViewPipeline = (item: any) => {
    setStageLogs({})
    refreshPipeline(item.id)
    if (item.status === 'running' || item.status === 'paused') {
      connectSSE(item.id)
    }
  }

  // Calculate estimated time remaining
  const getEstimatedTimeRemaining = (): string | null => {
    if (!pipeline || pipeline.status !== 'running') return null

    const completedStages = pipeline.stages.filter(s => s.status === 'completed')
    const currentStage = pipeline.stages.find(s => s.status === 'running')
    const pendingStages = pipeline.stages.filter(s => s.status === 'pending' || s.status === 'waiting_approval')

    if (!currentStage) return null

    // Use actual elapsed time for completed stages when available
    let totalElapsed = 0
    for (const s of completedStages) {
      if (s.started_at && s.completed_at) {
        totalElapsed += (new Date(s.completed_at).getTime() - new Date(s.started_at).getTime()) / 1000
      } else {
        totalElapsed += STAGE_DURATIONS[s.stage_name] || 60
      }
    }

    // Remaining time for current + pending
    let remaining = 0
    if (currentStage.started_at) {
      const elapsed = (Date.now() - new Date(currentStage.started_at).getTime()) / 1000
      const estimated = STAGE_DURATIONS[currentStage.stage_name] || 60
      remaining += Math.max(0, estimated - elapsed)
    } else {
      remaining += STAGE_DURATIONS[currentStage.stage_name] || 60
    }
    for (const s of pendingStages) {
      remaining += STAGE_DURATIONS[s.stage_name] || 60
    }

    if (remaining < 60) return '< 1 分钟'
    if (remaining < 3600) return `~ ${Math.ceil(remaining / 60)} 分钟`
    const hours = Math.floor(remaining / 3600)
    const mins = Math.ceil((remaining % 3600) / 60)
    return `~ ${hours}小时${mins}分钟`
  }

  // Get pipeline overall progress percentage
  const getProgressPercent = (): number => {
    if (!pipeline) return 0
    const completed = pipeline.stages.filter(s => s.status === 'completed').length
    const total = pipeline.stages.length
    // Add partial credit for running stage
    const runningStage = pipeline.stages.find(s => s.status === 'running')
    let partial = 0
    if (runningStage?.started_at) {
      const elapsed = (Date.now() - new Date(runningStage.started_at).getTime()) / 1000
      const estimated = STAGE_DURATIONS[runningStage.stage_name] || 60
      partial = Math.min(0.8, elapsed / estimated) / total
    }
    return Math.round(((completed / total) + partial) * 100)
  }

  const showLogsDrawer = (stageName: string) => {
    setLogsDrawerStage(stageName)
    setLogsDrawerVisible(true)
  }

  const isTerminal = pipeline?.status === 'completed' || pipeline?.status === 'failed' || pipeline?.status === 'cancelled'

  // ---- 渲染各阶段详情 ----

  const renderResearchDetail = (stage: PipelineStage) => {
    const data = stage.output_data
    if (!data || !data.product_info) return <Text type="secondary">暂无数据</Text>

    return (
      <Card size="small" title="选品调研结果">
        <Descriptions column={2} size="small">
          <Descriptions.Item label="商品名称">{data.product_info?.title_cn || data.product_info?.title_en}</Descriptions.Item>
          <Descriptions.Item label="品类">{data.product_info?.category}</Descriptions.Item>
          <Descriptions.Item label="品牌">{data.product_info?.brand || '-'}</Descriptions.Item>
          <Descriptions.Item label="来源">{data._input_type === 'url' ? '1688采集' : '关键词'}</Descriptions.Item>
        </Descriptions>
        {data.selling_points?.length > 0 && (
          <div style={{ marginTop: 12 }}>
            <Text strong>卖点：</Text>
            <div style={{ marginTop: 4 }}>
              {data.selling_points.map((sp: string, i: number) => (
                <Tag key={i} color="blue">{sp}</Tag>
              ))}
            </div>
          </div>
        )}
      </Card>
    )
  }

  const renderTitleDetail = (stage: PipelineStage) => {
    const data = stage.output_data
    if (!data?.titles?.length) return <Text type="secondary">暂无标题</Text>

    return (
      <Card size="small" title="生成的标题">
        <List
          dataSource={data.titles}
          renderItem={(item: any, _index: number) => (
            <List.Item
              actions={
                stage.status === 'waiting_approval'
                  ? [
                    <Button type="primary" size="small" onClick={() => showApproveModal('title')}>
                      选用
                    </Button>,
                  ]
                  : undefined
              }
            >
              <List.Item.Meta
                title={<Text>{item.content}</Text>}
                description={
                  <Space>
                    <Rate disabled defaultValue={item.score / 2} allowHalf />
                    <Text type="secondary">{item.score}/10</Text>
                    {item.keywords?.map((kw: string, i: number) => <Tag key={i}>{kw}</Tag>)}
                  </Space>
                }
              />
            </List.Item>
          )}
        />
      </Card>
    )
  }

  const renderImageDetail = (stage: PipelineStage) => {
    const data = stage.output_data
    if (!data?.images) return <Text type="secondary">暂无图片</Text>

    return (
      <Card size="small" title="生成的图片">
        <Row gutter={[16, 16]}>
          {['main', 'scene', 'info'].map((type) => (
            <Col xs={24} sm={24} md={8} key={type}>
              <Card size="small" title={type === 'main' ? '主图' : type === 'scene' ? '场景图' : '信息图'}>
                {data.images[type] ? (
                  <Image
                    src={`/api/v1/static/images/file/${data.images[type].split(/[/\\]/).pop()}`}
                    style={{ width: '100%' }}
                    fallback="data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=="
                  />
                ) : (
                  <div style={{ textAlign: 'center', padding: 40, color: '#999' }}>生成失败</div>
                )}
              </Card>
            </Col>
          ))}
        </Row>
      </Card>
    )
  }

  const renderValidateDetail = (stage: PipelineStage) => {
    const data = stage.output_data
    if (!data) return <Text type="secondary">暂无数据</Text>

    return (
      <Card size="small" title="合规校验结果">
        <Row gutter={[16, 16]} style={{ marginBottom: 16 }}>
          <Col xs={24} sm={8}>
            <Statistic
              title="合规评分"
              value={data.score || 0}
              suffix="/ 100"
              valueStyle={{ color: (data.score || 0) >= 70 ? '#52c41a' : '#ff4d4f' }}
            />
          </Col>
          <Col xs={24} sm={8}>
            <Statistic title="问题数" value={data.issues?.length || 0} />
          </Col>
          <Col xs={24} sm={8}>
            <Tag color={data.is_valid ? 'success' : 'error'} style={{ fontSize: 16, padding: '4px 12px', marginTop: 16 }}>
              {data.is_valid ? '通过' : '未通过'}
            </Tag>
          </Col>
        </Row>
        {data.issues?.length > 0 && (
          <List
            size="small"
            dataSource={data.issues}
            renderItem={(issue: any) => (
              <List.Item>
                <Tag color={issue.severity === 'CRITICAL' ? 'red' : issue.severity === 'WARNING' ? 'orange' : 'blue'}>
                  {issue.severity}
                </Tag>
                <Text>{issue.message}</Text>
              </List.Item>
            )}
          />
        )}
        {stage.status === 'waiting_approval' && (
          <Space style={{ marginTop: 16 }}>
            <Button type="primary" onClick={() => showApproveModal('validate')}>确认通过</Button>
            <Button danger onClick={() => handleApproveSubmit(false)}>拒绝</Button>
          </Space>
        )}
      </Card>
    )
  }

  const renderPublishDetail = (stage: PipelineStage) => {
    const data = stage.output_data
    if (!data) return <Text type="secondary">暂无数据</Text>

    return (
      <Card size="small" title="上架结果">
        <Descriptions column={2} size="small">
          <Descriptions.Item label="商品ID">{data.product_id}</Descriptions.Item>
          <Descriptions.Item label="SKU">{data.sku_id}</Descriptions.Item>
          <Descriptions.Item label="标题ID">{data.title_id}</Descriptions.Item>
          <Descriptions.Item label="Listing ID">{data.listing_id}</Descriptions.Item>
          <Descriptions.Item label="状态">
            <Tag color="blue">{data.status}</Tag>
          </Descriptions.Item>
        </Descriptions>
      </Card>
    )
  }

  const renderStageDetail = () => {
    if (!pipeline) return null

    const activeStage = pipeline.stages.find(
      s => s.status === 'running' || s.status === 'waiting_approval' || s.status === 'failed'
    ) || pipeline.stages.filter(s => s.status === 'completed').pop()

    if (!activeStage) return null

    const renderers: Record<string, (s: PipelineStage) => JSX.Element> = {
      research: renderResearchDetail,
      title: renderTitleDetail,
      image: renderImageDetail,
      validate: renderValidateDetail,
      publish: renderPublishDetail,
    }

    const renderer = renderers[activeStage.stage_name]
    if (!renderer) return null

    return (
      <div style={{ marginTop: 24 }}>
        {activeStage.status === 'failed' && (
          <Alert
            type="error"
            message={`${stageLabels[activeStage.stage_name]}失败`}
            description={
              <div>
                <div>{activeStage.error_message}</div>
                {activeStage.retry_count > 0 && (
                  <Text type="secondary" style={{ fontSize: 12 }}>已重试 {activeStage.retry_count} 次</Text>
                )}
              </div>
            }
            showIcon
            action={
              <Space>
                <Button size="small" danger onClick={() => handleRetry(activeStage.stage_name)}>
                  <ReloadOutlined /> 重试
                </Button>
                <Button size="small" onClick={() => showLogsDrawer(activeStage.stage_name)}>
                  <FileTextOutlined /> 日志
                </Button>
              </Space>
            }
            style={{ marginBottom: 16 }}
          />
        )}
        {renderer(activeStage)}
      </div>
    )
  }

  // ---- Timeline color/icon helpers ----

  const getTimelineDot = (stage: PipelineStage) => {
    if (stage.status === 'running') return <LoadingOutlined style={{ color: '#1677ff' }} spin />
    if (stage.status === 'waiting_approval') return <PauseCircleOutlined style={{ color: '#faad14' }} />
    if (stage.status === 'failed') return <CloseCircleOutlined style={{ color: '#ff4d4f' }} />
    if (stage.status === 'completed') return <CheckCircleOutlined style={{ color: '#52c41a' }} />
    return <ClockCircleOutlined style={{ color: '#d9d9d9' }} />
  }

  const getTimelineColor = (stage: PipelineStage): string => {
    if (stage.status === 'completed') return 'green'
    if (stage.status === 'running') return 'blue'
    if (stage.status === 'waiting_approval') return 'orange'
    if (stage.status === 'failed') return 'red'
    return 'gray'
  }

  const formatDuration = (stage: PipelineStage): string | null => {
    if (!stage.started_at) return null
    const start = new Date(stage.started_at).getTime()
    const end = stage.completed_at ? new Date(stage.completed_at).getTime() : Date.now()
    const secs = Math.round((end - start) / 1000)
    if (secs < 60) return `${secs}秒`
    if (secs < 3600) return `${Math.floor(secs / 60)}分${secs % 60}秒`
    return `${Math.floor(secs / 3600)}时${Math.floor((secs % 3600) / 60)}分`
  }

  // ---- Pipeline history list (always visible) ----

  const renderPipelineHistory = () => {
    if (pipelineList.length === 0) return null

    return (
      <Card
        title={<Space><HistoryOutlined /> 流水线历史</Space>}
        size="small"
        style={{ marginTop: 24 }}
      >
        <List
          size="small"
          dataSource={pipelineList}
          pagination={pipelineList.length > 5 ? { pageSize: 5, size: 'small' } : undefined}
          renderItem={(item: any) => (
            <List.Item
              style={{
                cursor: 'pointer',
                background: pipeline?.id === item.id ? '#f0f5ff' : undefined,
                borderRadius: 6,
                padding: '8px 12px',
              }}
              onClick={() => handleViewPipeline(item)}
              actions={[
                <Tag
                  key="status"
                  color={
                    item.status === 'completed' ? 'success'
                      : item.status === 'running' ? 'processing'
                      : item.status === 'failed' ? 'error'
                      : item.status === 'paused' ? 'warning'
                      : 'default'
                  }
                >
                  {item.status}
                </Tag>,
              ]}
            >
              <List.Item.Meta
                title={
                  <Space>
                    <Text strong>#{item.id}</Text>
                    <Text type="secondary" style={{ fontSize: 12 }}>
                      {item.input_type === 'url' ? '1688 URL' : '关键词'}: {item.input_value}
                    </Text>
                  </Space>
                }
                description={
                  <Text type="secondary" style={{ fontSize: 12 }}>
                    {item.created_at ? new Date(item.created_at).toLocaleString('zh-CN') : ''}
                    {item.current_stage && ` | 当前: ${stageLabels[item.current_stage] || item.current_stage}`}
                  </Text>
                }
              />
            </List.Item>
          )}
        />
      </Card>
    )
  }

  // ---- Approve modal content based on stage ----

  const renderApproveModalContent = () => {
    if (!pipeline) return null
    const stage = pipeline.stages.find(s => s.stage_name === approveStageName)
    if (!stage) return null

    return (
      <div>
        {approveStageName === 'title' && stage.output_data?.titles?.length > 0 && (
          <div style={{ marginBottom: 16 }}>
            <Text strong>请选择标题：</Text>
            <List
              size="small"
              dataSource={stage.output_data.titles}
              style={{ marginTop: 8 }}
              renderItem={(item: any, index: number) => (
                <List.Item
                  style={{ cursor: 'pointer' }}
                  onClick={() => handleApproveSubmit(true, index)}
                >
                  <List.Item.Meta
                    title={<Text>{item.content}</Text>}
                    description={
                      <Space>
                        <Rate disabled defaultValue={item.score / 2} allowHalf />
                        <Text type="secondary">{item.score}/10</Text>
                      </Space>
                    }
                  />
                </List.Item>
              )}
            />
          </div>
        )}
        <div style={{ marginBottom: 8 }}>
          <Text strong>审核备注（可选）：</Text>
        </div>
        <TextArea
          rows={3}
          value={approveNotes}
          onChange={e => setApproveNotes(e.target.value)}
          placeholder="输入审核意见或修改建议..."
        />
      </div>
    )
  }

  const pipelineStatusText: Record<string, string> = {
    pending: '等待中',
    running: '运行中',
    paused: '已暂停',
    completed: '已完成',
    failed: '失败',
    cancelled: '已取消',
  }

  const pipelineStatusColor: Record<string, string> = {
    pending: 'default',
    running: 'processing',
    paused: 'warning',
    completed: 'success',
    failed: 'error',
    cancelled: 'default',
  }

  return (
    <div>
      <Title level={4} style={{ marginBottom: 24 }}>
        <Space>
          智能流水线
          {wsConnected && pipeline && !isTerminal && (
            <Badge status="processing" text={<Text type="secondary" style={{ fontSize: 12 }}>WebSocket 已连接</Text>} />
          )}
          {!wsConnected && sseConnected && pipeline && !isTerminal && (
            <Badge status="processing" text={<Text type="secondary" style={{ fontSize: 12 }}>SSE 已连接</Text>} />
          )}
          {!wsConnected && !sseConnected && pipeline && !isTerminal && pipeline.status === 'running' && (
            <Tooltip title="连接已断开，正在重连...">
              <DisconnectOutlined style={{ color: '#faad14', fontSize: 14 }} />
            </Tooltip>
          )}
        </Space>
      </Title>

      {/* 启动表单 */}
      <Card title="启动流水线" style={{ marginBottom: 24 }}>
        <div style={{ display: 'flex', flexWrap: 'wrap', gap: 12 }}>
          <Select value={inputType} onChange={setInputType} style={{ width: 150 }}>
            <Option value="keyword">关键词</Option>
            <Option value="url">1688 URL</Option>
          </Select>
          <Input
            placeholder={inputType === 'keyword' ? '输入产品关键词，如：ceramic vase' : '粘贴 1688 商品链接'}
            value={inputValue}
            onChange={e => setInputValue(e.target.value)}
            onPressEnter={handleStart}
            style={{ flex: 1, minWidth: 200 }}
          />
          <Select value={storeId} onChange={setStoreId} style={{ width: 150 }}>
            {stores.map(s => (
              <Option key={s.id} value={s.id}>{s.name}</Option>
            ))}
          </Select>
          <Button
            type="primary"
            icon={<ThunderboltOutlined />}
            onClick={handleStart}
            loading={starting}
            size="large"
          >
            启动流水线
          </Button>
        </div>
      </Card>

      {/* 流水线进度 */}
      {pipeline && (
        <Card
          title={
            <Space>
              流水线 #{pipeline.id}
              <Tag color={pipelineStatusColor[pipeline.status] || 'default'}>
                {pipelineStatusText[pipeline.status] || pipeline.status}
              </Tag>
            </Space>
          }
          extra={
            <Space>
              {(pipeline.status === 'running' || pipeline.status === 'paused') && (
                <Button danger size="small" onClick={handleCancel}>取消</Button>
              )}
              {isTerminal && (
                <Button size="small" onClick={() => { setPipeline(null) }}>
                  返回列表
                </Button>
              )}
            </Space>
          }
          style={{ marginBottom: 24 }}
        >
          {/* Progress bar & ETA */}
          {pipeline.status === 'running' && (
            <div style={{ marginBottom: 20 }}>
              <Progress
                percent={getProgressPercent()}
                status="active"
                strokeColor={{ from: '#108ee9', to: '#87d068' }}
                format={percent => `${percent}%`}
              />
              {getEstimatedTimeRemaining() && (
                <div style={{ textAlign: 'right', marginTop: 4 }}>
                  <Text type="secondary" style={{ fontSize: 12 }}>
                    <FieldTimeOutlined /> 预计剩余: {getEstimatedTimeRemaining()}
                  </Text>
                </div>
              )}
            </div>
          )}
          {pipeline.status === 'completed' && (
            <div style={{ marginBottom: 20 }}>
              <Progress percent={100} status="success" />
            </div>
          )}

          {/* Vertical timeline for stages */}
          <Timeline
            mode="left"
            items={pipeline.stages.map(stage => ({
              dot: getTimelineDot(stage),
              color: getTimelineColor(stage),
              label: (
                <div style={{ minWidth: 80 }}>
                  <Text strong style={{ fontSize: 13 }}>{stageLabels[stage.stage_name] || stage.stage_name}</Text>
                  {formatDuration(stage) && (
                    <div>
                      <Text type="secondary" style={{ fontSize: 11 }}>
                        <ClockCircleOutlined /> {formatDuration(stage)}
                      </Text>
                    </div>
                  )}
                  {stage.retry_count > 0 && (
                    <div>
                      <Text type="secondary" style={{ fontSize: 11 }}>
                        <ReloadOutlined /> 重试 {stage.retry_count}
                      </Text>
                    </div>
                  )}
                </div>
              ),
              children: (
                <div>
                  <div style={{ display: 'flex', flexWrap: 'wrap', gap: 8, alignItems: 'center', marginBottom: 4 }}>
                    {stage.status === 'running' && <Tag color="processing"><LoadingOutlined spin /> 执行中...</Tag>}
                    {stage.status === 'waiting_approval' && <Tag color="warning"><PauseCircleOutlined /> 等待审核</Tag>}
                    {stage.status === 'completed' && <Tag color="success"><CheckCircleOutlined /> 已完成</Tag>}
                    {stage.status === 'failed' && <Tag color="error"><CloseCircleOutlined /> 失败</Tag>}
                    {stage.status === 'pending' && <Tag><ClockCircleOutlined /> 待执行</Tag>}

                    {/* View logs button */}
                    {(stageLogs[stage.stage_name]?.length > 0 || stage.status === 'running' || stage.status === 'failed' || stage.status === 'completed') && (
                      <Button
                        type="link"
                        size="small"
                        icon={<FileTextOutlined />}
                        onClick={() => showLogsDrawer(stage.stage_name)}
                      >
                        日志
                      </Button>
                    )}
                  </div>

                  {/* Stage-level error display */}
                  {stage.status === 'failed' && stage.error_message && (
                    <Alert
                      type="error"
                      message={stage.error_message}
                      showIcon
                      style={{ marginTop: 8, marginBottom: 8 }}
                      action={
                        <Button size="small" danger onClick={() => handleRetry(stage.stage_name)}>
                          <ReloadOutlined /> 重试
                        </Button>
                      }
                    />
                  )}
                </div>
              ),
            }))}
          />

          {renderStageDetail()}
        </Card>
      )}

      {/* Pipeline history - always visible */}
      {renderPipelineHistory()}

      {/* When no pipeline selected and no history */}
      {!pipeline && pipelineList.length === 0 && (
        <Card>
          <Empty description="暂无流水线记录" style={{ padding: '48px 0' }}>
            <Button type="primary" icon={<ThunderboltOutlined />} onClick={() => {
              const inputEl = document.querySelector('input[placeholder*="关键词"]') as HTMLInputElement
              inputEl?.focus()
            }}>
              启动第一条流水线
            </Button>
          </Empty>
        </Card>
      )}

      {/* Approve/Reject Modal */}
      <Modal
        title={
          approveStageName === 'title' ? '审核标题' :
          approveStageName === 'validate' ? '审核合规校验' :
          `审核 ${stageLabels[approveStageName] || approveStageName}`
        }
        open={approveModalVisible}
        onCancel={() => setApproveModalVisible(false)}
        footer={
          <Space>
            <Button onClick={() => setApproveModalVisible(false)}>取消</Button>
            <Button
              danger
              loading={approveLoading}
              onClick={() => handleApproveSubmit(false)}
            >
              拒绝
            </Button>
            {approveStageName !== 'title' && (
              <Button
                type="primary"
                loading={approveLoading}
                onClick={() => handleApproveSubmit(true)}
              >
                通过
              </Button>
            )}
          </Space>
        }
        width={520}
      >
        {renderApproveModalContent()}
      </Modal>

      {/* Logs Drawer */}
      <Drawer
        title={`${stageLabels[logsDrawerStage || ''] || logsDrawerStage} - 执行日志`}
        open={logsDrawerVisible}
        onClose={() => setLogsDrawerVisible(false)}
        width={480}
        destroyOnHidden
      >
        {logsDrawerStage && (stageLogs[logsDrawerStage]?.length ?? 0) > 0 ? (
          <Timeline
            items={(stageLogs[logsDrawerStage!] || []).map((log) => ({
              color: log.type === 'error' ? 'red' : log.type === 'warning' ? 'orange' : 'blue',
              children: (
                <div>
                  <Text type="secondary" style={{ fontSize: 11 }}>
                    {new Date(log.timestamp).toLocaleTimeString('zh-CN')}
                  </Text>
                  <div style={{ marginTop: 2 }}>
                    <Text>{log.message}</Text>
                  </div>
                </div>
              ),
            }))}
          />
        ) : (
          <Empty
            image={<FileTextOutlined style={{ fontSize: 48, color: '#d9d9d9' }} />}
            description="暂无日志"
          />
        )}
      </Drawer>
    </div>
  )
}

export default Pipeline
