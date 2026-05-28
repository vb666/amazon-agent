import { Modal, Typography, Table, Tag } from 'antd'
import { formatShortcut, type ShortcutConfig } from '../hooks/useKeyboard'

const { Text } = Typography

interface KeyboardShortcutsProps {
  open: boolean
  onClose: () => void
  shortcuts: ShortcutConfig[]
}

const KeyboardShortcuts = ({ open, onClose, shortcuts }: KeyboardShortcutsProps) => {
  // Group shortcuts by category
  const grouped = shortcuts.reduce<Record<string, ShortcutConfig[]>>((acc, s) => {
    const cat = s.category || 'General'
    if (!acc[cat]) acc[cat] = []
    acc[cat].push(s)
    return acc
  }, {})

  const columns = [
    {
      title: 'Action',
      dataIndex: 'description',
      key: 'description',
      render: (text: string) => <Text>{text}</Text>,
    },
    {
      title: 'Shortcut',
      key: 'shortcut',
      width: 160,
      align: 'right' as const,
      render: (_: unknown, record: ShortcutConfig) => (
        <Tag
          style={{
            fontFamily: 'monospace',
            fontSize: 12,
            padding: '2px 8px',
            borderRadius: 4,
          }}
        >
          {formatShortcut(record)}
        </Tag>
      ),
    },
  ]

  return (
    <Modal
      title="Keyboard Shortcuts"
      open={open}
      onCancel={onClose}
      footer={null}
      width={520}
      destroyOnHidden
    >
      {Object.entries(grouped).map(([category, items]) => (
        <div key={category} style={{ marginBottom: 20 }}>
          <Text strong style={{ fontSize: 13, textTransform: 'uppercase', letterSpacing: 0.5, color: '#888' }}>
            {category}
          </Text>
          <Table
            columns={columns}
            dataSource={items}
            rowKey="key"
            size="small"
            pagination={false}
            showHeader={false}
            style={{ marginTop: 6 }}
          />
        </div>
      ))}
    </Modal>
  )
}

export default KeyboardShortcuts
