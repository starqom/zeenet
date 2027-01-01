# انتساب Stitch Skills — ZeeNet / Stitch Skills attribution

این پوشه شامل شش مهارت انتخاب‌شده از پروژهٔ متن‌باز Google Stitch Skills است
که به‌صورت محلی و از روی یک نسخهٔ ثابت برای زی‌نت تنظیم شده است.

This directory contains six selected skills from the open-source Google
Stitch Skills project, installed locally from a fixed snapshot and adapted for
ZeeNet.

## منبع و نسخه / Source and version

- Source repository: <https://github.com/google-labs-code/stitch-skills>
- Fixed ref (SHA): `5f0a59a4b58fd4e1eac60b95447bfb8005412902`
- License: Apache-2.0 — see [LICENSE](LICENSE)
- Upstream has no `NOTICE` file; none is required and none was modified.
- Manifest with per-file SHA-256 hashes: [MANIFEST.json](MANIFEST.json)

## مهارت‌های نصب‌شده / Installed skills

| Skill | Upstream path |
|---|---|
| `generate-design` | `plugins/stitch-design/skills/generate-design` |
| `manage-design-system` | `plugins/stitch-design/skills/manage-design-system` |
| `enhance-prompt` | `plugins/stitch-utilities/skills/enhance-prompt` |
| `design-md` | `plugins/stitch-utilities/skills/design-md` |
| `react-components` | `plugins/stitch-build/skills/react-components` |
| `shadcn-ui` | `plugins/stitch-build/skills/shadcn-ui` |

## مستثنیات / Excluded

- Skills not selected: all remaining upstream skills, including the Web3
  dashboard skill, the React Native and Remotion skills, the iterative prompt
  loop skill and the image uploader skill.
- Excluded scripts, tests and package files: shell fetch/upload helpers, the
  AST validator together with its package manifest and lockfile, upstream test
  files, the upstream setup verification script, the upstream
  `resources/style-guide.json` and upstream `README.md` files.
- No upstream script or dependency is installed or executed; no npm/pip package
  was added to this repository.

## تغییرات سازگاری / Compatibility changes

- Frontmatter `name` values normalized to lowercase kebab-case folder names.
- A short **ZeeNet compatibility** note added to every `SKILL.md`: Stitch is
  complementary only; the fixed `shadcn-admin` source, approved tokens and
  server authority prevail; UI tasks are separately authorized; Persian RTL,
  local Vazirmatn, light/dark, responsive and accessibility rules are
  preserved; no customer data, phone numbers, OTP, identity data, secrets or
  live pages; no real API key in Git, logs, reports or prompts.
- Upstream uploader-script and CLI-key instructions removed; only the direct
  `upload_design_md` MCP tool (when available and authorized, design under
  ~5KB) or an owner-approved web UI upload path remains.
- Package-install commands, the upstream component validator command, the
  excluded package manifest and lockfile, the shell fetch helper and the
  generic scaffold/install CLI guide removed; only the repository's existing
  typecheck/lint/test/build checks remain, and only in separately authorized
  tasks.
- Upstream guidance for the client router library replaced with TanStack
  Router `Link`/router APIs.
- Stitch-extracted style/tailwind configuration demoted to reference-only
  scratch artifacts (for example `.stitch/style-guide.json`); approved ZeeNet
  and `shadcn-admin` tokens always override; installed
  `resources/style-guide.json` is never written.
- `examples/gold-standard-card.tsx` made self-contained with approved theme
  tokens and TanStack Router; `resources/component-template.tsx` and the
  reference/example files listed as unchanged in `MANIFEST.json` are copies.

## محدودیت‌ها / Limitations

- Stitch MCP access, authentication, quota, cost and live design generation
  are **not verified** in T05 (`mcp_verified: false`, `live_use_verified:
  false` in `PROJECT_STATE.json`).
- No product UI page is generated in T05; UI tasks require separate owner
  authorization.
- Skills were created by the builder during its session, so auto-discovery at
  builder session start was not available; the independent reviewer must load
  each skill with the `skill` tool in a separate session as loading proof.
- No key value, customer data or live page was used or recorded.
