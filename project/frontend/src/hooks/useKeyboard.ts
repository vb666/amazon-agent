import { useEffect, useCallback, useRef } from 'react'

interface ShortcutConfig {
  key: string
  ctrl?: boolean
  shift?: boolean
  alt?: boolean
  meta?: boolean
  handler: (e: KeyboardEvent) => void
  description?: string
  category?: string
  preventDefault?: boolean
}

// Browser shortcuts we must never intercept
// Note: ctrl+n, ctrl+a, ctrl+d, ctrl+l, ctrl+p, ctrl+m are used by
// the application for navigation/actions and are intentionally omitted.
const BROWSER_SHORTCUTS = new Set([
  'ctrl+c', 'ctrl+v', 'ctrl+x', 'ctrl+z', 'ctrl+y',
  'ctrl+s', 'ctrl+t', 'ctrl+w', 'ctrl+shift+t',
  'ctrl+shift+n', 'ctrl+h', 'ctrl+j',
  'meta+c', 'meta+v', 'meta+x', 'meta+z', 'meta+y',
  'meta+s', 'meta+t', 'meta+w', 'meta+shift+t',
  'meta+shift+n', 'meta+h', 'meta+j',
])

function buildKeyString(e: KeyboardEvent): string {
  const parts: string[] = []
  if (e.ctrlKey || e.metaKey) parts.push('ctrl')
  if (e.shiftKey) parts.push('shift')
  if (e.altKey) parts.push('alt')
  parts.push(e.key.toLowerCase())
  return parts.join('+')
}

function matchesShortcut(e: KeyboardEvent, config: ShortcutConfig): boolean {
  const key = config.key.toLowerCase()
  if (e.key.toLowerCase() !== key) return false

  const wantCtrl = config.ctrl ?? false
  const wantShift = config.shift ?? false
  const wantAlt = config.alt ?? false

  // ctrl or meta (Cmd on Mac) counts as the same modifier
  const hasCtrlOrMeta = e.ctrlKey || e.metaKey

  if (wantCtrl !== hasCtrlOrMeta) return false
  if (wantShift !== e.shiftKey) return false
  if (wantAlt !== e.altKey) return false
  // meta is satisfied by the ctrl check above; ignore separate meta field
  return true
}

/**
 * Register global keyboard shortcuts.
 *
 * @param shortcuts - array of shortcut configs
 * @param enabled  - toggle all listeners on/off (default true)
 */
export function useKeyboard(shortcuts: ShortcutConfig[], enabled = true) {
  const shortcutsRef = useRef(shortcuts)
  shortcutsRef.current = shortcuts

  const handleKeyDown = useCallback((e: KeyboardEvent) => {
    // Skip if user is typing in an input/textarea/select/contenteditable
    const tag = (e.target as HTMLElement)?.tagName
    const isEditable =
      tag === 'INPUT' || tag === 'TEXTAREA' || tag === 'SELECT' ||
      (e.target as HTMLElement)?.isContentEditable

    const keyStr = buildKeyString(e)

    // Never intercept browser shortcuts
    if (BROWSER_SHORTCUTS.has(keyStr)) return

    for (const shortcut of shortcutsRef.current) {
      if (!matchesShortcut(e, shortcut)) continue

      // If shortcut requires no modifier keys and user is in an input, skip
      const noModifier = !(shortcut.ctrl ?? false) && !(shortcut.shift ?? false) && !(shortcut.alt ?? false)
      if (noModifier && isEditable) continue

      // Ctrl/Cmd + single letter shortcuts: skip when in text input
      // (allows typing in search boxes etc.)
      if ((shortcut.ctrl ?? false) && !shortcut.shift && !shortcut.alt && isEditable) {
        // Allow Escape even in inputs
        if (shortcut.key !== 'Escape') continue
      }

      if (shortcut.preventDefault !== false) {
        e.preventDefault()
      }
      shortcut.handler(e)
      return
    }
  }, [])

  useEffect(() => {
    if (!enabled) return
    document.addEventListener('keydown', handleKeyDown)
    return () => document.removeEventListener('keydown', handleKeyDown)
  }, [enabled, handleKeyDown])
}

/**
 * Returns a human-readable label for a shortcut.
 */
export function formatShortcut(config: ShortcutConfig): string {
  const isMac = typeof navigator !== 'undefined' && /Mac|iPod|iPhone|iPad/.test(navigator.platform)
  const parts: string[] = []
  if (config.ctrl ?? false) parts.push(isMac ? '⌘' : 'Ctrl')
  if (config.shift ?? false) parts.push(isMac ? '⇧' : 'Shift')
  if (config.alt ?? false) parts.push(isMac ? '⌥' : 'Alt')

  // Pretty-print common key names
  const keyMap: Record<string, string> = {
    'Escape': 'Esc',
    'Enter': 'Enter',
    'ArrowUp': '↑',
    'ArrowDown': '↓',
    'ArrowLeft': '←',
    'ArrowRight': '→',
    '/': '/',
    'k': 'K',
    'b': 'B',
    'd': 'D',
    'p': 'P',
    'l': 'L',
    'm': 'M',
    'n': 'N',
    'a': 'A',
  }
  parts.push(keyMap[config.key] || config.key.toUpperCase())
  return parts.join(isMac ? '' : '+')
}

export type { ShortcutConfig }
