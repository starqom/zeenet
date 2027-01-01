# Architecture Quality Gate

ZeeNet checklist for a component produced in a separately authorized UI task.
The repository's own typecheck/lint/test/build commands are the only quality
checks; no extra validator, script or dependency may be added.

### Structural integrity
- [ ] Logic extracted to custom hooks in `src/hooks/`.
- [ ] No monolithic files; strictly Atomic/Composite modularity.
- [ ] All static text/URLs moved to a data module such as `src/data/mockData.ts`.
- [ ] Composed from the fixed `shadcn-admin` source and existing shadcn/ui components; no new UI library or dependency.

### Type safety and syntax
- [ ] Props use `Readonly<T>` interfaces.
- [ ] File is syntactically valid TypeScript (no red squiggles).
- [ ] Placeholders from templates (e.g., `StitchComponent`) have been replaced with actual names.

### Styling and theming
- [ ] Approved ZeeNet tokens and the fixed `shadcn-admin` theme win over anything extracted from Stitch.
- [ ] Dark mode (`dark:`) applied to all color classes.
- [ ] No hardcoded hex values; use theme-mapped Tailwind classes.
- [ ] Persian RTL layout with the local Vazirmatn font; directional utilities are RTL-safe.

### Routing and accessibility
- [ ] Navigation uses TanStack Router `<Link>`/router APIs; no `href="#"` placeholders.
- [ ] Keyboard navigation, focus indicators, ARIA attributes and contrast are preserved.

### Excluded artifacts
- [ ] Nothing written under `.opencode/skills/`; no excluded script, package file or test file added.
- [ ] No shell download/upload script and no credential value in any command, argument or log.
