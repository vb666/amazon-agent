import { useState, useEffect, useCallback, useMemo } from 'react'
import { Outlet, useNavigate, useLocation } from 'react-router-dom'
import { Layout, Menu, theme, Avatar, Dropdown, Space, Badge, Breadcrumb, Button, Popover, List, Typography, Empty, Tooltip } from 'antd'
import {
  DashboardOutlined,
  ShoppingOutlined,
  FundProjectionScreenOutlined,
  EditOutlined,
  PictureOutlined,
  CloudUploadOutlined,
  MonitorOutlined,
  ShopOutlined,
  SettingOutlined,
  UserOutlined,
  LogoutOutlined,
  ThunderboltOutlined,
  BellOutlined,
  SunOutlined,
  MoonOutlined,
  GlobalOutlined,
  DeleteOutlined,
  TeamOutlined,
  SearchOutlined,
  QuestionCircleOutlined,
  MenuFoldOutlined,
  MenuUnfoldOutlined,
} from '@ant-design/icons'
import type { MenuProps } from 'antd'
import { useTheme } from '../contexts/ThemeContext'
import { useTranslation } from '../hooks/useTranslation'
import { useWebSocket } from '../hooks/useWebSocket'
import { useKeyboard, type ShortcutConfig } from '../hooks/useKeyboard'
import CommandPalette from '../components/CommandPalette'
import KeyboardShortcuts from '../components/KeyboardShortcuts'
import { getHolderMessage } from '../utils/antdHolder'

const { Text } = Typography

const { Header, Sider, Content } = Layout

type MenuItem = Required<MenuProps>['items'][number]

const MainLayout = () => {
  const [isMobile, setIsMobile] = useState(() => window.matchMedia('(max-width: 767px)').matches)
  const [collapsed, setCollapsed] = useState(() => window.matchMedia('(max-width: 767px)').matches)
  const navigate = useNavigate()
  const location = useLocation()
  const { theme: currentTheme, toggleTheme } = useTheme()
  const { t, language, setLanguage } = useTranslation()
  const {
    token: { colorBgContainer, borderRadiusLG },
  } = theme.useToken()

  useEffect(() => {
    const token = localStorage.getItem('token')
    if (!token) {
      navigate('/login')
    }
  }, [navigate])

  // --- Command palette & keyboard shortcuts state ---
  const [commandPaletteOpen, setCommandPaletteOpen] = useState(false)
  const [shortcutsHelpOpen, setShortcutsHelpOpen] = useState(false)

  const handleNavigate = useCallback((path: string) => {
    navigate(path)
  }, [navigate])

  const toggleSidebar = useCallback(() => {
    setCollapsed((prev) => !prev)
  }, [])

  // Define all global shortcuts
  const shortcuts: ShortcutConfig[] = useMemo(() => [
    { key: 'k', ctrl: true, handler: () => setCommandPaletteOpen(true), description: 'Open command palette', category: 'Navigation' },
    { key: '/', ctrl: true, handler: () => setShortcutsHelpOpen((v) => !v), description: 'Show keyboard shortcuts', category: 'General' },
    { key: 'b', ctrl: true, handler: toggleSidebar, description: 'Toggle sidebar', category: 'General' },
    { key: 'd', ctrl: true, handler: () => navigate('/dashboard'), description: 'Go to Dashboard', category: 'Navigation' },
    { key: 'p', ctrl: true, handler: () => navigate('/products'), description: 'Go to Products', category: 'Navigation' },
    { key: 'l', ctrl: true, handler: () => navigate('/listings'), description: 'Go to Listings', category: 'Navigation' },
    { key: 'm', ctrl: true, handler: () => navigate('/monitors'), description: 'Go to Monitors', category: 'Navigation' },
    { key: 'Escape', handler: () => { setCommandPaletteOpen(false); setShortcutsHelpOpen(false) }, description: 'Close modal / drawer', category: 'General', preventDefault: false },
  ], [navigate, toggleSidebar])

  useKeyboard(shortcuts, true)

  const menuItems: MenuItem[] = [
    { key: '/dashboard', icon: <DashboardOutlined />, label: t.menu.dashboard },
    { key: '/pipeline', icon: <ThunderboltOutlined />, label: t.menu.pipeline },
    { key: '/products', icon: <ShoppingOutlined />, label: t.menu.products },
    { key: '/competitor-analysis', icon: <FundProjectionScreenOutlined />, label: t.menu.competitorAnalysis },
    { key: '/titles', icon: <EditOutlined />, label: t.menu.titles },
    { key: '/images', icon: <PictureOutlined />, label: t.menu.images },
    { key: '/listings', icon: <CloudUploadOutlined />, label: t.menu.listings },
    { key: '/monitors', icon: <MonitorOutlined />, label: t.menu.monitors },
    { type: 'divider' },
    { key: '/stores', icon: <ShopOutlined />, label: t.menu.stores },
    { key: '/users', icon: <TeamOutlined />, label: t.menu.users },
    { key: '/settings', icon: <SettingOutlined />, label: t.menu.settings },
  ]

  const userMenuItems: MenuItem[] = [
    { key: 'profile', icon: <UserOutlined />, label: t.user.profile },
    { type: 'divider' },
    { key: 'logout', icon: <LogoutOutlined />, label: t.user.logout, danger: true },
  ]

  const breadcrumbNameMap: Record<string, string> = {
    '/dashboard': t.menu.dashboard,
    '/pipeline': t.menu.pipeline,
    '/products': t.menu.products,
    '/competitor-analysis': t.menu.competitorAnalysis,
    '/titles': t.menu.titles,
    '/images': t.menu.images,
    '/listings': t.menu.listings,
    '/monitors': t.menu.monitors,
    '/stores': t.menu.stores,
    '/users': t.menu.users,
    '/settings': t.menu.settings,
  }

  // Global notifications state
  interface NotificationItem {
    id: string
    type: string
    title: string
    message: string
    timestamp: string
    read: boolean
  }
  const [notifications, setNotifications] = useState<NotificationItem[]>([])
  const [notifPopoverOpen, setNotifPopoverOpen] = useState(false)
  const unreadCount = notifications.filter(n => !n.read).length

  // Global WebSocket connection for notifications
  const { isConnected: _wsConnected } = useWebSocket({
    autoConnect: true,
    onMessage: {
      notification: (data) => {
        const notif: NotificationItem = {
          id: `notif-${Date.now()}-${Math.random().toString(36).slice(2, 6)}`,
          type: data.type || 'info',
          title: data.title || '通知',
          message: data.message || '',
          timestamp: data.timestamp || new Date().toISOString(),
          read: false,
        }
        setNotifications(prev => [notif, ...prev].slice(0, 50)) // Keep last 50
      },
      alert: (data) => {
        const notif: NotificationItem = {
          id: `alert-${Date.now()}-${Math.random().toString(36).slice(2, 6)}`,
          type: 'alert',
          title: data.title || '告警',
          message: data.message || `SKU #${data.sku_id} 告警`,
          timestamp: data.timestamp || new Date().toISOString(),
          read: false,
        }
        setNotifications(prev => [notif, ...prev].slice(0, 50))
      },
    },
  })

  const markAllRead = () => {
    setNotifications(prev => prev.map(n => ({ ...n, read: true })))
  }

  const clearNotifications = () => {
    setNotifications([])
    setNotifPopoverOpen(false)
  }

  const onMenuClick = (info: { key: string }) => {
    navigate(info.key)
    if (isMobile) {
      setCollapsed(true)
    }
  }

  const handleLogout = () => {
    localStorage.removeItem('token')
    getHolderMessage().success(t.user.logoutSuccess)
    navigate('/login')
  }

  const pathSnippets = location.pathname.split('/').filter((i) => i)
  const breadcrumbItems = [
    { title: t.common.home, href: '/' },
    ...pathSnippets.map((_, index) => {
      const url = `/${pathSnippets.slice(0, index + 1).join('/')}`
      return {
        title: breadcrumbNameMap[url],
        href: url,
      }
    }),
  ].filter((item) => item.title)

  return (
    <Layout style={{ minHeight: '100vh' }}>
      <Sider
        collapsible
        collapsed={collapsed}
        onCollapse={setCollapsed}
        breakpoint="md"
        collapsedWidth={isMobile ? 0 : 80}
        trigger={isMobile ? null : undefined}
        onBreakpoint={(broken) => {
          setIsMobile(broken)
          if (broken) {
            setCollapsed(true)
          }
        }}
        theme="dark"
        style={{
          overflow: 'auto',
          height: '100vh',
          position: 'fixed',
          left: 0,
          top: 0,
          bottom: 0,
          zIndex: 200,
          background: currentTheme === 'dark' ? '#1a1a2e' : undefined,
        }}
      >
        <div
          style={{
            height: 64,
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            borderBottom: '1px solid rgba(255,255,255,0.1)',
          }}
        >
          <h1
            style={{
              color: '#fff',
              margin: 0,
              fontSize: collapsed ? 16 : 20,
              fontWeight: 600,
            }}
          >
            {collapsed ? 'AA' : 'Amazon Agent'}
          </h1>
        </div>
        <Menu
          theme="dark"
          selectedKeys={[location.pathname]}
          defaultOpenKeys={['/products', '/titles', '/images']}
          mode="inline"
          items={menuItems}
          onClick={onMenuClick}
          style={{ borderRight: 0 }}
        />
      </Sider>
      {isMobile && !collapsed && (
        <div
          aria-hidden="true"
          onClick={() => setCollapsed(true)}
          style={{
            position: 'fixed',
            inset: 0,
            zIndex: 199,
            background: 'rgba(0, 0, 0, 0.35)',
          }}
        />
      )}
      <Layout style={{ marginLeft: isMobile ? 0 : collapsed ? 80 : 200, transition: 'all 0.2s' }}>
        <Header
          style={{
            padding: isMobile ? '0 12px' : '0 24px',
            background: colorBgContainer,
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'space-between',
            boxShadow: '0 1px 4px rgba(0,0,0,0.08)',
            position: 'sticky',
            top: 0,
            zIndex: 100,
          }}
        >
          <Space size="small" style={{ minWidth: 0 }}>
            {isMobile && (
              <Button
                type="text"
                aria-label={collapsed ? 'Open navigation' : 'Close navigation'}
                icon={collapsed ? <MenuUnfoldOutlined /> : <MenuFoldOutlined />}
                onClick={toggleSidebar}
              />
            )}
            <Breadcrumb items={breadcrumbItems} style={{ whiteSpace: 'nowrap' }} />
          </Space>
          <Space size={isMobile ? 'small' : 'middle'}>
            <Space size="middle" style={{ display: isMobile ? 'none' : 'flex' }}>
              <Tooltip title="Search (Ctrl+K)">
                <Button
                  type="text"
                  icon={<SearchOutlined />}
                  onClick={() => setCommandPaletteOpen(true)}
                  style={{ fontSize: 16 }}
                />
              </Tooltip>
              <Tooltip title="Keyboard Shortcuts (Ctrl+/)">
                <Button
                  type="text"
                  icon={<QuestionCircleOutlined />}
                  onClick={() => setShortcutsHelpOpen(true)}
                  style={{ fontSize: 16 }}
                />
              </Tooltip>
              <Button
                type="text"
                icon={<GlobalOutlined />}
                onClick={() => setLanguage(language === 'zh' ? 'en' : 'zh')}
                style={{ fontSize: 16 }}
              >
                {language === 'zh' ? 'EN' : '中'}
              </Button>
              <Button
                type="text"
                icon={currentTheme === 'dark' ? <SunOutlined /> : <MoonOutlined />}
                onClick={toggleTheme}
                style={{ fontSize: 18 }}
              />
            </Space>
            <Popover
              content={
                <div style={{ width: 320, maxHeight: 400, overflow: 'auto' }}>
                  {notifications.length === 0 ? (
                    <Empty description="暂无通知" image={<BellOutlined style={{ fontSize: 48, color: '#d9d9d9' }} />} />
                  ) : (
                    <>
                      <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 8 }}>
                        <Text strong>通知 ({unreadCount} 未读)</Text>
                        <Space size="small">
                          <Button type="link" size="small" onClick={markAllRead}>全部已读</Button>
                          <Button type="link" size="small" danger icon={<DeleteOutlined />} onClick={clearNotifications}>清空</Button>
                        </Space>
                      </div>
                      <List
                        size="small"
                        dataSource={notifications.slice(0, 20)}
                        renderItem={(item: NotificationItem) => (
                          <List.Item
                            style={{
                              padding: '8px 4px',
                              background: item.read ? 'transparent' : 'rgba(24,144,255,0.04)',
                              cursor: 'pointer',
                            }}
                            onClick={() => {
                              setNotifications(prev =>
                                prev.map(n => n.id === item.id ? { ...n, read: true } : n)
                              )
                            }}
                          >
                            <List.Item.Meta
                              title={
                                <Space>
                                  {!item.read && <Badge status="processing" />}
                                  <Text style={{ fontSize: 13, fontWeight: item.read ? 'normal' : 'bold' }}>
                                    {item.title}
                                  </Text>
                                </Space>
                              }
                              description={
                                <div>
                                  <Text type="secondary" style={{ fontSize: 12 }}>{item.message}</Text>
                                  <br />
                                  <Text type="secondary" style={{ fontSize: 11 }}>
                                    {new Date(item.timestamp).toLocaleString('zh-CN')}
                                  </Text>
                                </div>
                              }
                            />
                          </List.Item>
                        )}
                      />
                    </>
                  )}
                </div>
              }
              trigger="click"
              open={notifPopoverOpen}
              onOpenChange={setNotifPopoverOpen}
              placement="bottomRight"
            >
              <Badge count={unreadCount} size="small" offset={[-4, 4]}>
                <BellOutlined style={{ fontSize: 18, cursor: 'pointer' }} />
              </Badge>
            </Popover>
            <Dropdown
              menu={{
                items: userMenuItems,
                onClick: ({ key }) => {
                  if (key === 'logout') {
                    handleLogout()
                  }
                }
              }}
              placement="bottomRight"
            >
              <Space style={{ cursor: 'pointer' }}>
                <Avatar icon={<UserOutlined />} />
                {!isMobile && <span>Admin</span>}
              </Space>
            </Dropdown>
          </Space>
        </Header>
        <Content
          style={{
            margin: isMobile ? '12px 8px' : '24px 16px',
            padding: isMobile ? 12 : 24,
            background: currentTheme === 'dark' ? '#16213e' : colorBgContainer,
            borderRadius: borderRadiusLG,
            minHeight: 280,
          }}
          key={location.pathname}
        >
          <Outlet />
        </Content>
        <div
          style={{
            textAlign: 'center',
            padding: '16px 0',
            color: currentTheme === 'dark' ? 'rgba(255,255,255,0.45)' : 'rgba(0,0,0,0.45)',
            fontSize: 12,
          }}
        >
          Amazon Agent v1.0.0
        </div>
      </Layout>

      {/* Command Palette */}
      <CommandPalette
        open={commandPaletteOpen}
        onClose={() => setCommandPaletteOpen(false)}
        onNavigate={handleNavigate}
        onOpenShortcuts={() => { setCommandPaletteOpen(false); setShortcutsHelpOpen(true) }}
      />

      {/* Keyboard Shortcuts Help */}
      <KeyboardShortcuts
        open={shortcutsHelpOpen}
        onClose={() => setShortcutsHelpOpen(false)}
        shortcuts={shortcuts}
      />
    </Layout>
  )
}

export default MainLayout
