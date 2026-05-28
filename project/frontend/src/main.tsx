import React from 'react'
import ReactDOM from 'react-dom/client'
import { BrowserRouter } from 'react-router-dom'
import { App as AntdApp, ConfigProvider, theme } from 'antd'
import zhCN from 'antd/locale/zh_CN'
import enUS from 'antd/locale/en_US'
import { ThemeProvider, useTheme } from './contexts/ThemeContext'
import { I18nProvider, useTranslation } from './i18n'
import { setAntdHolder } from './utils/antdHolder'
import App from './App'
import './index.css'

const antdLocaleMap = { zh: zhCN, en: enUS }

const AntdHolderSetup = () => {
  const { message, notification } = AntdApp.useApp()
  setAntdHolder(message, notification)
  return null
}

const AppWithTheme = () => {
  const { theme: currentTheme } = useTheme()
  const { language } = useTranslation()

  return (
    <ConfigProvider
      locale={antdLocaleMap[language]}
      theme={{
        algorithm: currentTheme === 'dark' ? theme.darkAlgorithm : theme.defaultAlgorithm,
        token: {
          colorPrimary: '#3B82F6',
        },
      }}
    >
      <AntdApp>
        <AntdHolderSetup />
        <BrowserRouter>
          <App />
        </BrowserRouter>
      </AntdApp>
    </ConfigProvider>
  )
}

ReactDOM.createRoot(document.getElementById('root')!).render(
  <React.StrictMode>
    <ThemeProvider>
      <I18nProvider>
        <AppWithTheme />
      </I18nProvider>
    </ThemeProvider>
  </React.StrictMode>,
)
