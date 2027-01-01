---
name: zn-shadcn-admin-enforcer
description: Local ZeeNet guardrail for future authorized UI work using the fixed shadcn-admin source, Persian RTL accessibility and approved shadcn/ui composition rules.
---

# ZeeNet shadcn-admin Enforcer

## Purpose

This is a local ZeeNet project skill created in S00-T06 because the external
`zn-shadcn-admin-enforcer` tool was not available. It is a review and
implementation guardrail for future authorized UI tasks; it is not proof that
UI work is authorized and it does not replace the server, CI or independent
review.

## Authority and preconditions

1. Follow the precedence order: owner instruction, approved decision register,
   official `docs/`, then technical proposal.
2. Before any UI task starts, verify `PROJECT_STATE.json` authorizes that exact
   task and all required prerequisites are satisfied. This skill grants no permission
   and does not start T07 or later tasks by itself. This dedicated skill file
   lives under `.agents/skills` so the T05-pinned `.opencode/skills` tree remains
   unchanged.
3. Keep the fixed upstream source identity:
   `satnaing/shadcn-admin` commit
   `6cef976363b88a997c375f40c2a029d8a8006bba`, preserving its MIT license and
   upstream metadata when T07 is separately authorized.
4. Keep the installed Stitch Skills under `.opencode/skills` unchanged. Stitch
   is complementary only and requires separate authorization before live use.

## Required checks for authorized UI work

- Reuse the approved shadcn-admin Layout, Sidebar, Header and design system.
  Do not replace them with another dashboard shell or a second UI library.
- Add components only by composing existing shadcn/ui primitives when no
  equivalent exists; do not add a competing component library or package.
- Preserve Persian RTL, local Vazirmatn font, light/dark themes, responsive
  layouts and keyboard/screen-reader accessibility.
- Keep authorization, tenant scope and record ownership enforced on the server.
  UI checks are not a security boundary.
- Keep monetary values as integer Rial BIGINT values; do not use floating point
  for money and do not invent rounding rules while OPEN-012 is open.
- Never put secrets, customer data, OTPs, identities, private URLs or live
  production data into source, prompts, screenshots, logs or graph artifacts.
- Obtain real build, lint, type-check and test evidence plus desktop/mobile and
  light/dark browser screenshots for authorized UI tasks. Unavailable tools or
  unexecuted checks must be reported explicitly, never fabricated.

## Review response

Report concrete violations with file paths and required fixes. Treat missing
evidence as not verified rather than passed. Independent review remains
mandatory under DEC-070; this local skill never self-approves a change.
