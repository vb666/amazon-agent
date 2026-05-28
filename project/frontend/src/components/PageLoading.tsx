import { Spin } from 'antd'

const PageLoading = () => {
  return (
    <div
      style={{
        display: 'flex',
        justifyContent: 'center',
        alignItems: 'center',
        minHeight: 300,
      }}
    >
      <Spin size="large" tip="加载中...">
        <div style={{ padding: 50 }} />
      </Spin>
    </div>
  )
}

export default PageLoading
