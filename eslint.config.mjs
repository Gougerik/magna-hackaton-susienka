import js from '@eslint/js'
import nxPlugin from '@nx/eslint-plugin'
import { fixupPluginRules } from '@eslint/compat'
import { defineConfig } from 'eslint/config'
import eslintConfigPrettier from 'eslint-config-prettier'
import importPlugin from 'eslint-plugin-import'
import jsxA11yPlugin from 'eslint-plugin-jsx-a11y'
import prettier from 'eslint-plugin-prettier'
import reactPlugin from 'eslint-plugin-react'
import reactHooksPlugin from 'eslint-plugin-react-hooks'
import unusedImports from 'eslint-plugin-unused-imports'
import typescriptEslint from 'typescript-eslint'

// Copied from navia (D7a) minus the @next/next rules and the tiptap exception.
// Lint runs from the workspace root (`eslint apps/frontend`), so globs are
// relative to the repo root.
const tsFiles = [
  'apps/frontend/**/*.ts',
  'apps/frontend/**/*.tsx',
  'libs/queries/custom-instance.ts',
]

// Module boundaries are checked across all TS source (apps + libs); the style
// ruleset applies to the app only, so generated `libs/queries/src` is exempt.
const boundaryFiles = [
  'apps/frontend/**/*.{ts,tsx}',
  'libs/*/src/**/*.{ts,tsx}',
  'libs/queries/custom-instance.ts',
]

export default defineConfig([
  {
    ignores: [
      '**/node_modules/**',
      '**/dist/**',
      '**/public/**',
      '**/coverage/**',
      '**/out-tsc/**',
      '**/test-output/**',
      '**/tmp/**',
      '**/*.d.ts',
    ],
  },
  {
    files: boundaryFiles,
    languageOptions: {
      parser: typescriptEslint.parser,
    },
    plugins: {
      '@nx': nxPlugin,
      // Registered (not enabled) so inline eslint-disable directives in
      // generated lib code don't fail on unknown rules.
      '@typescript-eslint': typescriptEslint.plugin,
      'react-hooks': reactHooksPlugin,
    },
    linterOptions: {
      reportUnusedDisableDirectives: false,
    },
    rules: {
      '@nx/enforce-module-boundaries': [
        'error',
        {
          enforceBuildableLibDependency: true,
          // `@/*` is the frontend's own alias to apps/frontend/src/*.
          allowCircularSelfDependency: true,
          allow: [],
          depConstraints: [
            // Apps may consume shared libs; libs never reach into an app.
            {
              sourceTag: 'type:app',
              onlyDependOnLibsWithTags: ['type:ui', 'type:data'],
            },
            // Shared libs are leaf-level and app-agnostic.
            {
              sourceTag: 'scope:shared',
              onlyDependOnLibsWithTags: ['scope:shared'],
            },
            // libs/ui stays UI-only – no coupling to libs/queries (type:data).
            {
              sourceTag: 'type:ui',
              onlyDependOnLibsWithTags: ['type:ui'],
            },
            {
              sourceTag: 'scope:frontend',
              onlyDependOnLibsWithTags: ['scope:frontend', 'scope:shared'],
            },
          ],
        },
      ],
    },
  },
  {
    ...js.configs.recommended,
    files: tsFiles,
  },
  ...typescriptEslint.configs.recommended.map((config) => ({
    ...config,
    files: tsFiles,
  })),
  {
    ...eslintConfigPrettier,
    files: tsFiles,
  },
  {
    files: tsFiles,
    plugins: {
      react: reactPlugin,
      'react-hooks': reactHooksPlugin,
      'jsx-a11y': jsxA11yPlugin,
      import: fixupPluginRules(importPlugin),
      prettier: prettier,
      'unused-imports': unusedImports,
    },

    settings: {
      react: {
        version: 'detect',
      },
    },

    rules: {
      // React hooks rules
      'react-hooks/rules-of-hooks': 'error',
      'react-hooks/exhaustive-deps': 'off',

      // React rules
      'react/prop-types': 'off',
      'react/display-name': 'off',
      'react/react-in-jsx-scope': 'off',
      'arrow-body-style': ['error', 'as-needed'],
      'default-case-last': 'error',
      'default-param-last': ['error'],
      'dot-notation': 'error',
      'max-depth': ['error', 4],
      'new-cap': 'error',
      'prettier/prettier': ['error'],
      'no-var': 'error',
      'prefer-arrow-callback': 'error',
      'prefer-const': 'error',
      'react/jsx-no-literals': 'error',
      eqeqeq: ['error', 'always'],
      'no-useless-return': ['error'],
      'no-multi-assign': 'error',
      'no-multi-str': 'error',
      'no-nested-ternary': 'error',
      'no-octal': 'error',
      'no-redeclare': 'error',
      'no-shadow': 'error',
      '@typescript-eslint/no-shadow': ['error'],

      'no-multiple-empty-lines': [
        'error',
        {
          max: 1,
          maxBOF: 0,
          maxEOF: 0,
        },
      ],

      'no-else-return': [
        'error',
        {
          allowElseIf: false,
        },
      ],

      'no-constant-condition': [
        'error',
        {
          checkLoops: true,
        },
      ],

      'no-unused-expressions': 'error',
      'unused-imports/no-unused-imports': 'error',

      'padding-line-between-statements': [
        'error',
        {
          blankLine: 'always',
          prev: '*',
          next: 'return',
        },
        {
          blankLine: 'always',
          prev: '*',
          next: 'export',
        },
        {
          blankLine: 'always',
          prev: 'block',
          next: 'block',
        },
      ],

      'no-trailing-spaces': 'error',
      'eol-last': ['error', 'always'],

      'sort-imports': [
        'error',
        {
          ignoreCase: true,
          ignoreDeclarationSort: true,
        },
      ],

      'import/extensions': ['error', 'never', { json: 'always' }],

      'import/newline-after-import': [
        'error',
        {
          count: 1,
          exactCount: true,
        },
      ],
      'import/order': [
        'error',
        {
          groups: [
            'builtin',
            'external',
            'internal',
            ['sibling', 'parent'],
            'index',
          ],

          pathGroups: [
            {
              pattern: 'react',
              group: 'builtin',
              position: 'before',
            },
          ],

          pathGroupsExcludedImportTypes: ['react'],
          'newlines-between': 'always',

          alphabetize: {
            order: 'asc',
            caseInsensitive: true,
          },
        },
      ],
    },
  },
])
