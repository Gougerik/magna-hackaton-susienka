// Rules from .claude/skills/commit/SKILL.md – keep the scope list in sync.
export default {
  extends: ['@commitlint/config-conventional'],
  rules: {
    'header-max-length': [2, 'always', 72],
    // Organizers require a detailed description on every commit.
    'body-empty': [2, 'never'],
    'scope-enum': [
      2,
      'always',
      [
        'engine',
        'sim',
        'importer',
        'api',
        'ai',
        'data',
        'frontend',
        'dashboard',
        'layout',
        'timeline',
        'amr',
        'changeover',
        'copilot',
        'ui',
        'queries',
        'deps',
        'nx',
        'ci',
        'docs',
        'release',
      ],
    ],
  },
}
