import { useState, useEffect, useRef, useMemo } from 'react'
import { Modal, Input, Tag, Typography, Space, Empty } from 'antd'
import {
  DashboardOutlined, ShoppingOutlined, FundProjectionScreenOutlined, CloudUploadOutlined,
  MonitorOutlined, ThunderboltOutlined, ShopOutlined,
  PlusOutlined, SearchOutlined, EditOutlined,
  PictureOutlined, SettingOutlined, TeamOutlined,
} from '@ant-design/icons'

const { Text } = Typography

interface CommandItem {
  id: string
  label: string
  description?: string
  icon: React.ReactNode
  category: string
  shortcut?: string
  action: () => void
}

interface CommandPaletteProps {
  open: boolean
  onClose: () => void
  onNavigate: (path: string) => void
  onOpenShortcuts: () => void
}

const CommandPalette = ({ open, onClose, onNavigate, onOpenShortcuts }: CommandPaletteProps) => {
  const [query, setQuery] = useState('')
  const [selectedIndex, setSelectedIndex] = useState(0)
  const inputRef = useRef<any>(null)
  const listRef = useRef<HTMLDivElement>(null)

  const commands: CommandItem[] = useMemo(() => [
    // Navigation
    { id: 'nav-dashboard', label: 'Dashboard', description: 'Go to dashboard', icon: <DashboardOutlined />, category: 'Navigation', shortcut: 'Ctrl+D', action: () => { onNavigate('/dashboard'); onClose() } },
    { id: 'nav-products', label: 'Products', description: 'Go to product center', icon: <ShoppingOutlined />, category: 'Navigation', shortcut: 'Ctrl+P', action: () => { onNavigate('/products'); onClose() } },
    { id: 'nav-competitor-analysis', label: 'Competitor Analysis', description: 'Analyze Amazon competitors', icon: <FundProjectionScreenOutlined />, category: 'Navigation', action: () => { onNavigate('/competitor-analysis'); onClose() } },
    { id: 'nav-listings', label: 'Listings', description: 'Go to listing management', icon: <CloudUploadOutlined />, category: 'Navigation', shortcut: 'Ctrl+L', action: () => { onNavigate('/listings'); onClose() } },
    { id: 'nav-monitors', label: 'Monitors', description: 'Go to monitors', icon: <MonitorOutlined />, category: 'Navigation', shortcut: 'Ctrl+M', action: () => { onNavigate('/monitors'); onClose() } },
    { id: 'nav-pipeline', label: 'Pipeline', description: 'Go to pipeline', icon: <ThunderboltOutlined />, category: 'Navigation', action: () => { onNavigate('/pipeline'); onClose() } },
    { id: 'nav-stores', label: 'Stores', description: 'Go to store management', icon: <ShopOutlined />, category: 'Navigation', action: () => { onNavigate('/stores'); onClose() } },
    { id: 'nav-titles', label: 'Titles', description: 'Go to title management', icon: <EditOutlined />, category: 'Navigation', action: () => { onNavigate('/titles'); onClose() } },
    { id: 'nav-images', label: 'Images', description: 'Go to image management', icon: <PictureOutlined />, category: 'Navigation', action: () => { onNavigate('/images'); onClose() } },
    { id: 'nav-users', label: 'Users', description: 'Go to user management', icon: <TeamOutlined />, category: 'Navigation', action: () => { onNavigate('/users'); onClose() } },
    { id: 'nav-settings', label: 'Settings', description: 'Go to settings', icon: <SettingOutlined />, category: 'Navigation', action: () => { onNavigate('/settings'); onClose() } },
    // Quick actions
    { id: 'action-add-product', label: 'Add Product', description: 'Create a new product', icon: <PlusOutlined />, category: 'Quick Actions', shortcut: 'Ctrl+N', action: () => { onNavigate('/products'); onClose() } },
    { id: 'action-shortcuts', label: 'Keyboard Shortcuts', description: 'Show all keyboard shortcuts', icon: <SearchOutlined />, category: 'Quick Actions', shortcut: 'Ctrl+/', action: () => { onOpenShortcuts(); onClose() } },
  ], [onNavigate, onClose, onOpenShortcuts])

  const filtered = useMemo(() => {
    if (!query.trim()) return commands
    const q = query.toLowerCase()
    return commands.filter(
      (c) =>
        c.label.toLowerCase().includes(q) ||
        (c.description && c.description.toLowerCase().includes(q)) ||
        c.category.toLowerCase().includes(q)
    )
  }, [query, commands])

  // Reset on open
  useEffect(() => {
    if (open) {
      setQuery('')
      setSelectedIndex(0)
      setTimeout(() => inputRef.current?.focus(), 100)
    }
  }, [open])

  // Clamp selected index when filtered list changes
  useEffect(() => {
    if (selectedIndex >= filtered.length) {
      setSelectedIndex(Math.max(0, filtered.length - 1))
    }
  }, [filtered.length, selectedIndex])

  // Scroll selected item into view
  useEffect(() => {
    const list = listRef.current
    if (!list) return
    const items = list.querySelectorAll('[data-cmd-item]')
    const el = items[selectedIndex] as HTMLElement | undefined
    if (el) {
      el.scrollIntoView({ block: 'nearest' })
    }
  }, [selectedIndex])

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'ArrowDown') {
      e.preventDefault()
      setSelectedIndex((i) => Math.min(i + 1, filtered.length - 1))
    } else if (e.key === 'ArrowUp') {
      e.preventDefault()
      setSelectedIndex((i) => Math.max(i - 1, 0))
    } else if (e.key === 'Enter') {
      e.preventDefault()
      if (filtered[selectedIndex]) {
        filtered[selectedIndex].action()
      }
    } else if (e.key === 'Escape') {
      onClose()
    }
  }

  // Group filtered results by category
  const grouped = useMemo(() => {
    const groups: { category: string; items: (CommandItem & { globalIndex: number })[] }[] = []
    const map = new Map<string, (CommandItem & { globalIndex: number })[]>()
    filtered.forEach((item, idx) => {
      const withIndex = { ...item, globalIndex: idx }
      if (!map.has(item.category)) {
        map.set(item.category, [withIndex])
      } else {
        map.get(item.category)!.push(withIndex)
      }
    })
    for (const [category, items] of map) {
      groups.push({ category, items })
    }
    return groups
  }, [filtered])

  return (
    <Modal
      open={open}
      onCancel={onClose}
      footer={null}
      closable={false}
      width={560}
      destroyOnHidden
      styles={{ body: { padding: 0 } }}
    >
      <div onKeyDown={handleKeyDown}>
        <div style={{ padding: '12px 16px 0' }}>
          <Input
            ref={inputRef}
            prefix={<SearchOutlined style={{ color: '#999' }} />}
            placeholder="Search commands, pages, actions..."
            value={query}
            onChange={(e) => { setQuery(e.target.value); setSelectedIndex(0) }}
            size="large"
            allowClear
            style={{ borderRadius: 8 }}
          />
        </div>

        <div
          ref={listRef}
          style={{
            maxHeight: 380,
            overflowY: 'auto',
            padding: '8px 0',
          }}
        >
          {filtered.length === 0 ? (
            <Empty
              description="No matching commands"
              image={Empty.PRESENTED_IMAGE_SIMPLE}
              style={{ padding: '32px 0' }}
            />
          ) : (
            grouped.map(({ category, items }) => (
              <div key={category}>
                <div style={{ padding: '8px 16px 4px' }}>
                  <Text type="secondary" style={{ fontSize: 11, textTransform: 'uppercase', letterSpacing: 0.5 }}>
                    {category}
                  </Text>
                </div>
                {items.map((item) => (
                  <div
                    key={item.id}
                    data-cmd-item
                    onClick={item.action}
                    onMouseEnter={() => setSelectedIndex(item.globalIndex)}
                    style={{
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'space-between',
                      padding: '8px 16px',
                      cursor: 'pointer',
                      background: item.globalIndex === selectedIndex ? '#f0f5ff' : 'transparent',
                      transition: 'background 0.1s',
                    }}
                  >
                    <Space>
                      <span style={{ fontSize: 16, color: '#666', width: 20, textAlign: 'center' }}>{item.icon}</span>
                      <div>
                        <Text strong style={{ fontSize: 13 }}>{item.label}</Text>
                        {item.description && (
                          <Text type="secondary" style={{ fontSize: 12, marginLeft: 8 }}>
                            {item.description}
                          </Text>
                        )}
                      </div>
                    </Space>
                    {item.shortcut && (
                      <Tag style={{ fontFamily: 'monospace', fontSize: 11, borderRadius: 4, margin: 0 }}>
                        {item.shortcut}
                      </Tag>
                    )}
                  </div>
                ))}
              </div>
            ))
          )}
        </div>

        <div
          style={{
            borderTop: '1px solid #f0f0f0',
            padding: '8px 16px',
            display: 'flex',
            justifyContent: 'space-between',
            fontSize: 11,
            color: '#999',
          }}
        >
          <span>
            <Tag style={{ fontSize: 10, borderRadius: 3, padding: '0 4px', margin: '0 4px 0 0' }}>↑↓</Tag>
            navigate
            <Tag style={{ fontSize: 10, borderRadius: 3, padding: '0 4px', margin: '0 4px' }}>Enter</Tag>
            select
            <Tag style={{ fontSize: 10, borderRadius: 3, padding: '0 4px', margin: '0 4px' }}>Esc</Tag>
            close
          </span>
          <span>Command Palette</span>
        </div>
      </div>
    </Modal>
  )
}

export default CommandPalette
