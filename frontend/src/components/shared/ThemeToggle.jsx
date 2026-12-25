import { Sun, Moon } from 'lucide-react'
import { useTheme } from '../../hooks/useTheme.js'

export default function ThemeToggle() {
  const { theme, toggleTheme } = useTheme()

  return (
    <button
      onClick={toggleTheme}
      aria-label="Toggle dark and light mode"
      title={`Switch to ${theme === 'dark' ? 'light' : 'dark'} theme`}
      className="btn btn-ghost theme-toggle"
      type="button"
    >
      {theme === 'dark' ? <Sun size={16} /> : <Moon size={16} />}
      <span className="sr-only">{theme === 'dark' ? 'Light' : 'Dark'} theme</span>
    </button>
  )
}
