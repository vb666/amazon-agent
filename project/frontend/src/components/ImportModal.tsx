import { useState, useCallback } from 'react'
import {
  Modal, Upload, Button, Table, Steps, Result, Space, Typography, Alert,
  Tag,
} from 'antd'
import {
  InboxOutlined, FileExcelOutlined,
  LoadingOutlined, DownloadOutlined,
} from '@ant-design/icons'
import type { UploadFile, RcFile } from 'antd/es/upload'
import { getHolderMessage } from '../utils/antdHolder'

const { Dragger } = Upload
const { Title, Text } = Typography

interface ImportError {
  row: number
  field: string
  message: string
}

interface ImportResult {
  total: number
  success: number
  failed: number
  errors: ImportError[]
  skipped?: number
}

interface ImportPreview {
  headers: string[]
  preview_rows: Record<string, any>[]
  total_rows: number
  suggested_mapping?: Record<string, string>
}

interface ImportModalProps {
  open: boolean
  onClose: () => void
  title: string
  importType: 'products' | 'keywords'
  onPreview: (file: File) => Promise<any>
  onImport: (file: File) => Promise<any>
  templateUrl?: string
}

const ImportModal: React.FC<ImportModalProps> = ({
  open,
  onClose,
  title,
  importType,
  onPreview,
  onImport,
  templateUrl,
}) => {
  // Default template URLs based on import type
  const defaultTemplateUrl = templateUrl || `/templates/${importType}_template.csv`
  const [currentStep, setCurrentStep] = useState(0)
  const [fileList, setFileList] = useState<UploadFile[]>([])
  const [previewData, setPreviewData] = useState<ImportPreview | null>(null)
  const [importResult, setImportResult] = useState<ImportResult | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const resetState = useCallback(() => {
    setCurrentStep(0)
    setFileList([])
    setPreviewData(null)
    setImportResult(null)
    setLoading(false)
    setError(null)
  }, [])

  const handleClose = useCallback(() => {
    resetState()
    onClose()
  }, [resetState, onClose])

  const handleFileSelect = useCallback(async (file: RcFile) => {
    // 验证文件类型
    const validTypes = ['.csv', '.xlsx', '.xls']
    const ext = file.name.toLowerCase().substring(file.name.lastIndexOf('.'))
    if (!validTypes.includes(ext)) {
      getHolderMessage().error('请上传 CSV 或 Excel (.xlsx) 文件')
      return false
    }

    // 验证文件大小 (10MB)
    if (file.size > 10 * 1024 * 1024) {
      getHolderMessage().error('文件大小不能超过 10MB')
      return false
    }

    setFileList([file as UploadFile])
    setLoading(true)
    setError(null)

    try {
      const res = await onPreview(file) as any
      if (res.code === 200 && res.data) {
        setPreviewData(res.data)
        setCurrentStep(1)
      } else {
        setError(res.message || '文件解析失败')
      }
    } catch (err: any) {
      const parsedError = err?.parsedError
      setError(parsedError?.message || '文件解析失败，请检查文件格式')
    } finally {
      setLoading(false)
    }

    return false // 阻止自动上传
  }, [onPreview])

  const handleImport = useCallback(async () => {
    if (fileList.length === 0) return

    const file = fileList[0] as unknown as File
    setLoading(true)
    setError(null)

    try {
      const res = await onImport(file) as any
      if (res.code === 200 && res.data) {
        setImportResult(res.data)
        setCurrentStep(2)
      } else {
        setError(res.message || '导入失败')
      }
    } catch (err: any) {
      const parsedError = err?.parsedError
      setError(parsedError?.message || '导入失败，请稍后重试')
    } finally {
      setLoading(false)
    }
  }, [fileList, onImport])

  // 预览表格列
  const previewColumns = previewData?.headers.map(h => ({
    title: h,
    dataIndex: h,
    key: h,
    ellipsis: true,
    width: 150,
    render: (text: any) => text || <Text type="secondary">-</Text>,
  })) || []

  // 错误表格列
  const errorColumns = [
    {
      title: '行号',
      dataIndex: 'row',
      key: 'row',
      width: 80,
      render: (row: number) => <Tag>{row}</Tag>,
    },
    {
      title: '字段',
      dataIndex: 'field',
      key: 'field',
      width: 120,
      render: (field: string) => field || '-',
    },
    {
      title: '错误信息',
      dataIndex: 'message',
      key: 'message',
      ellipsis: true,
    },
  ]

  const renderStepContent = () => {
    switch (currentStep) {
      case 0:
        return (
          <div style={{ padding: '24px 0' }}>
            <Dragger
              fileList={fileList}
              beforeUpload={handleFileSelect}
              onRemove={() => {
                setFileList([])
                setPreviewData(null)
                setError(null)
              }}
              accept=".csv,.xlsx,.xls"
              maxCount={1}
              disabled={loading}
            >
              <p className="ant-upload-drag-icon">
                {loading ? <LoadingOutlined style={{ fontSize: 48 }} /> : <InboxOutlined />}
              </p>
              <p className="ant-upload-text">
                {loading ? '正在解析文件...' : '点击或拖拽文件到此处上传'}
              </p>
              <p className="ant-upload-hint">
                支持 CSV 和 Excel (.xlsx) 格式，文件大小不超过 10MB
              </p>
            </Dragger>

            {defaultTemplateUrl && (
              <div style={{ textAlign: 'center', marginTop: 16 }}>
                <Button
                  type="link"
                  icon={<DownloadOutlined />}
                  onClick={() => window.open(defaultTemplateUrl, '_blank')}
                >
                  下载导入模板
                </Button>
              </div>
            )}

            {error && (
              <Alert
                message="解析错误"
                description={error}
                type="error"
                showIcon
                style={{ marginTop: 16 }}
              />
            )}
          </div>
        )

      case 1:
        return (
          <div style={{ padding: '16px 0' }}>
            <div style={{ marginBottom: 16 }}>
              <Space>
                <FileExcelOutlined />
                <Text strong>{fileList[0]?.name}</Text>
                <Tag color="blue">{previewData?.total_rows} 行数据</Tag>
                <Tag>{previewData?.headers.length} 列</Tag>
              </Space>
            </div>

            {previewData?.suggested_mapping && Object.keys(previewData.suggested_mapping).length > 0 && (
              <Alert
                message="列名映射"
                description={
                  <div>
                    <Text type="secondary">系统已自动识别以下列名映射：</Text>
                    <div style={{ marginTop: 8 }}>
                      {Object.entries(previewData.suggested_mapping).map(([source, target]) => (
                        <Tag key={source} style={{ margin: '2px 4px' }}>
                          {source} → {target}
                        </Tag>
                      ))}
                    </div>
                  </div>
                }
                type="info"
                showIcon
                style={{ marginBottom: 16 }}
              />
            )}

            <Title level={5}>数据预览（前 5 行）</Title>
            <Table
              columns={previewColumns}
              dataSource={previewData?.preview_rows?.map((row, i) => ({ ...row, key: i }))}
              size="small"
              scroll={{ x: 'max-content' }}
              pagination={false}
              bordered
            />

            {error && (
              <Alert
                message="导入错误"
                description={error}
                type="error"
                showIcon
                style={{ marginTop: 16 }}
              />
            )}
          </div>
        )

      case 2:
        if (!importResult) return null

        const isSuccess = importResult.failed === 0
        const hasErrors = importResult.errors && importResult.errors.length > 0

        return (
          <div style={{ padding: '16px 0' }}>
            <Result
              status={isSuccess ? 'success' : importResult.success > 0 ? 'warning' : 'error'}
              title={
                isSuccess
                  ? `成功导入 ${importResult.success} 条数据`
                  : `导入完成: 成功 ${importResult.success} 条，失败 ${importResult.failed} 条`
              }
              subTitle={
                importResult.total > 0
                  ? `共处理 ${importResult.total} 行数据`
                  : undefined
              }
            />

            <div style={{ display: 'flex', justifyContent: 'center', gap: 32, marginBottom: 16 }}>
              <div style={{ textAlign: 'center' }}>
                <div style={{ fontSize: 28, fontWeight: 'bold', color: '#52c41a' }}>
                  {importResult.success}
                </div>
                <Text type="secondary">成功</Text>
              </div>
              <div style={{ textAlign: 'center' }}>
                <div style={{ fontSize: 28, fontWeight: 'bold', color: '#ff4d4f' }}>
                  {importResult.failed}
                </div>
                <Text type="secondary">失败</Text>
              </div>
              <div style={{ textAlign: 'center' }}>
                <div style={{ fontSize: 28, fontWeight: 'bold' }}>
                  {importResult.total}
                </div>
                <Text type="secondary">总计</Text>
              </div>
            </div>

            {hasErrors && (
              <>
                <Title level={5}>错误详情</Title>
                <Table
                  columns={errorColumns}
                  dataSource={importResult.errors.map((e, i) => ({ ...e, key: i }))}
                  size="small"
                  pagination={importResult.errors.length > 10 ? { pageSize: 10 } : false}
                  bordered
                />
              </>
            )}
          </div>
        )

      default:
        return null
    }
  }

  const renderFooter = () => {
    switch (currentStep) {
      case 0:
        return (
          <Button onClick={handleClose}>关闭</Button>
        )
      case 1:
        return (
          <Space>
            <Button onClick={() => setCurrentStep(0)}>上一步</Button>
            <Button onClick={handleClose}>取消</Button>
            <Button
              type="primary"
              onClick={handleImport}
              loading={loading}
              disabled={!previewData}
            >
              开始导入
            </Button>
          </Space>
        )
      case 2:
        return (
          <Space>
            <Button onClick={() => {
              resetState()
            }}>继续导入</Button>
            <Button type="primary" onClick={handleClose}>完成</Button>
          </Space>
        )
      default:
        return null
    }
  }

  return (
    <Modal
      title={title}
      open={open}
      onCancel={handleClose}
      footer={renderFooter()}
      width={800}
      destroyOnHidden
    >
      <Steps
        current={currentStep}
        size="small"
        style={{ marginBottom: 24 }}
        items={[
          { title: '选择文件' },
          { title: '预览数据' },
          { title: '导入结果' },
        ]}
      />

      {renderStepContent()}
    </Modal>
  )
}

export default ImportModal
