const { defineConfig } = require('eslint/config');
const expo = require('eslint-config-expo/flat');
const prettier = require('eslint-config-prettier/flat');

module.exports = defineConfig([
  expo,
  prettier,
  { files: ['jest.setup.js'], languageOptions: { globals: { jest: 'readonly' } } },
  {
    // Texts belong in src/locales. `Blurt` is a name, and the backend card is only for us
    files: ['src/app/**', 'src/components/**', 'src/features/**'],
    ignores: ['src/components/BackendCard.tsx'],
    rules: {
      'react/jsx-no-literals': ['error', { allowedStrings: ['Blurt'] }],
      'no-restricted-syntax': [
        'error',
        ...[
          'JSXAttribute[name.name=/^(title|label|detail|aria-label|placeholder)$/]',
          'Property[key.name=/^(title|label|detail)$/]',
        ].map((place) => ({
          selector: `${place} > Literal[value!="Blurt"]`,
          message: 'Put this text in src/locales, and show it with t()',
        })),
      ],
    },
  },
  { ignores: ['dist/*', 'node_modules/*', '.expo/*', 'android/*', 'ios/*'] },
]);
