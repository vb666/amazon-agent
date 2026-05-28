import { Component, type ReactNode } from 'react'
import { Button, Result, Typography, Space } from 'antd'

const { Paragraph, Text } = Typography

interface Props {
  children: ReactNode
}

interface State {
  hasError: boolean
  error: Error | null
  errorId: string
}

class ErrorBoundary extends Component<Props, State> {
  constructor(props: Props) {
    super(props)
    this.state = { hasError: false, error: null, errorId: '' }
  }

  static getDerivedStateFromError(error: Error): State {
    const errorId = `ERR-${Date.now().toString(36).toUpperCase()}`
    return { hasError: true, error, errorId }
  }

  componentDidCatch(error: Error, errorInfo: React.ErrorInfo) {
    // 开发模式下记录详细错误
    if (import.meta.env.DEV) {
      console.error('[ErrorBoundary]', error, errorInfo)
    }
  }

  handleReload = () => {
    window.location.reload()
  }

  handleReset = () => {
    this.setState({ hasError: false, error: null, errorId: '' })
  }

  handleReport = async () => {
    try {
      await fetch('/api/v1/error-report', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          error_id: this.state.errorId,
          message: this.state.error?.message,
          stack: this.state.error?.stack,
          url: window.location.href,
          user_agent: navigator.userAgent,
          timestamp: new Date().toISOString(),
        }),
      })
    } catch {
      // 静默失败，不影响用户体验
    }
  }

  render() {
    if (this.state.hasError) {
      return (
        <Result
          status="error"
          title="页面出现错误"
          subTitle={
            <Space direction="vertical" size="small">
              <Text type="secondary">
                页面遇到了问题，请尝试刷新或返回上一页
              </Text>
              <Paragraph type="secondary" copyable={{ text: this.state.errorId }}>
                错误编号: <Text code>{this.state.errorId}</Text>
              </Paragraph>
              {import.meta.env.DEV && this.state.error && (
                <Paragraph type="danger" style={{ fontSize: 12, maxWidth: 600 }}>
                  {this.state.error.message}
                </Paragraph>
              )}
            </Space>
          }
          extra={[
            <Button key="reload" type="primary" onClick={this.handleReload}>
              刷新页面
            </Button>,
            <Button key="reset" onClick={this.handleReset}>
              重试
            </Button>,
            <Button key="report" onClick={this.handleReport}>
              报告问题
            </Button>,
          ]}
        />
      )
    }

    return this.props.children
  }
}

export default ErrorBoundary
