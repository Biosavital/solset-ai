import js from '@eslint/js'
import globals from 'globals'
import reactHooks from 'eslint-plugin-react-hooks'
import reactRefresh from 'eslint-plugin-react-refresh'
import { defineConfig, globalIgnores } from 'eslint/config'

export default defineConfig([
  globalIgnores(['dist']),
  {
    files: ['**/*.{js,jsx}'],
    extends: [
      js.configs.recommended,
      reactHooks.configs.flat.recommended,
      reactRefresh.configs.vite,
    ],
    languageOptions: {
      globals: globals.browser,
      parserOptions: { ecmaFeatures: { jsx: true } },
    },
    rules: {
      // Data fetching in useEffect (setLoading + async call) is the standard
      // pattern across this codebase; the new compiler-oriented rule flags it.
      'react-hooks/set-state-in-effect': 'off',
    },
  },
  {
    // Hooks, contexts and the widget kit intentionally co-locate helpers with
    // components (fast refresh is not used for these modules).
    files: [
      'src/hooks/**/*.{js,jsx}',
      'src/context/**/*.{js,jsx}',
      'src/components/widgets/**/*.{js,jsx}',
    ],
    rules: {
      'react-refresh/only-export-components': 'off',
    },
  },
])
