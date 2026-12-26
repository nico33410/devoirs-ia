// ESLint config — template standard Vite react-ts (eslint 8 + @typescript-eslint 8)
module.exports = {
  root: true,
  env: { browser: true, es2020: true },
  extends: [
    'eslint:recommended',
    'plugin:@typescript-eslint/recommended',
    'plugin:react-hooks/recommended',
  ],
  ignorePatterns: ['dist', '.eslintrc.cjs'],
  parser: '@typescript-eslint/parser',
  plugins: ['react-refresh'],
  rules: {
    'react-refresh/only-export-components': ['warn', { allowConstantExport: true }],
  },
  overrides: [
    {
      // Fichiers de contexte : exporter Provider + hook est le pattern React
      // officiel — la règle react-refresh ne s'y applique pas.
      files: ['src/contexts/*.tsx'],
      rules: { 'react-refresh/only-export-components': 'off' },
    },
  ],
}