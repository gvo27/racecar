@../AGENTS.md
@../docs/invariants.md
claude-only:  # the shared instructions are in AGENTS.md; this list adds only what Claude Code needs
  - skills: the subproject skills load on the first read of a file in their folder; elsewhere read their SKILL.md
  - rules: .claude/rules/*.md load by their paths: frontmatter
  - after code edits => check lsp diagnostics (pyright, clangd; make compiledb for firmware)
  - extra workflow items: .claude/rules/claude-tooling.md
