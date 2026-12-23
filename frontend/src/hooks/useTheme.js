import { useTheme as useThemeContext } from '../context/ThemeContext'

export function useTheme() {
  const { theme, toggleTheme } = useThemeContext()
  return { theme, toggleTheme }
}