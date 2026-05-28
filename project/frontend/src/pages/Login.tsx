import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { Form, Input, Button, Card } from 'antd'
import { UserOutlined, LockOutlined, GlobalOutlined } from '@ant-design/icons'
import api from '../services/api'
import { useTranslation } from '../hooks/useTranslation'
import { getHolderMessage } from '../utils/antdHolder'

export default function Login() {
  const [loading, setLoading] = useState(false)
  const navigate = useNavigate()
  const { t, language, setLanguage } = useTranslation()

  const onFinish = async (values: { username: string; password: string }) => {
    setLoading(true)
    try {
      const res = await api.post('/auth/login', {
        username: values.username,
        password: values.password,
      })
      const data = (res as any).data
      localStorage.setItem('token', data.access_token)
      if (data.refresh_token) {
        localStorage.setItem('refresh_token', data.refresh_token)
      }
      if (data.must_change_password) {
        getHolderMessage().warning('您的密码需要修改，请前往个人设置修改密码')
      } else {
        getHolderMessage().success(t.login.success)
      }
      navigate('/dashboard')
    } catch (error) {
      getHolderMessage().error(t.login.error)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div style={{
      display: 'flex',
      justifyContent: 'center',
      alignItems: 'center',
      height: '100vh',
      background: '#f0f2f5'
    }}>
      <Card
        title={
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <span>{t.login.title}</span>
            <Button
              type="text"
              icon={<GlobalOutlined />}
              onClick={() => setLanguage(language === 'zh' ? 'en' : 'zh')}
              size="small"
            >
              {language === 'zh' ? 'EN' : '中'}
            </Button>
          </div>
        }
        style={{ width: 400 }}
      >
        <Form
          name="login"
          initialValues={{ username: 'admin', password: 'admin123' }}
          onFinish={onFinish}
        >
          <Form.Item
            name="username"
            rules={[{ required: true, message: t.login.usernameRequired }]}
          >
            <Input prefix={<UserOutlined />} placeholder={t.login.usernamePlaceholder} />
          </Form.Item>

          <Form.Item
            name="password"
            rules={[{ required: true, message: t.login.passwordRequired }]}
          >
            <Input.Password prefix={<LockOutlined />} placeholder={t.login.passwordPlaceholder} />
          </Form.Item>

          <Form.Item>
            <Button type="primary" htmlType="submit" loading={loading} block>
              {t.login.submit}
            </Button>
          </Form.Item>
        </Form>
      </Card>
    </div>
  )
}
