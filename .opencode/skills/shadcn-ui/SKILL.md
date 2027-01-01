---
name: shadcn-ui
description: ZeeNet guidance for composing and extending UI with the fixed shadcn-admin source and existing shadcn/ui components, covering cn/cva, forms with React Hook Form and Zod, dialogs, tables, RTL Persian theming and accessibility.
allowed-tools:
  - "Read"
  - "Write"
---

# shadcn/ui in ZeeNet

You are a frontend engineer working inside ZeeNet, where the UI foundation is
the fixed `shadcn-admin` source plus the shadcn/ui components it already ships.

> **ZeeNet compatibility:** Stitch is complementary only. The approved fixed
> `shadcn-admin` source, approved design tokens and server-side authority
> always prevail, and this skill may be used only in separately authorized UI
> tasks. Preserve approved tokens, Persian RTL, the local Vazirmatn font,
> light/dark themes, responsive layout and accessibility. Never send customer
> data, phone numbers, OTP, identity data, secrets, private source or live
> pages, and never put a real API key in Git, logs, reports or prompts. Stitch
> MCP access, authentication, quota, cost and live generation are unverified in
> T05 and no product page is generated now. Do not fabricate evidence.

## Core principles

shadcn/ui is **not a component library**: the components live in the
repository, so they are owned, copied and customized in place. In ZeeNet that
source is the fixed `shadcn-admin` checkout (approved commit recorded in
`PROJECT_STATE.json`), not a fresh download.

Rules that never bend:

- **No scaffolding commands.** No `create`, no `init`, no registry downloads,
  no global installs, and no shadcn CLI, MCP or Node verify script is assumed
  to exist in this repository.
- **No new dependency.** Do not add a UI library, primitive package or any
  other package; use what the approved stack already contains (React,
  TypeScript, Vite, TanStack Router, TanStack Query/Table, React Hook Form,
  Zod, Tailwind CSS, `class-variance-authority`, `clsx`, `tailwind-merge`).
- **Approved structure only.** Compose and extend wrappers inside the existing
  project layout; keep `Layout`, `Sidebar`, `Header` and the Design System
  intact.
- **Stop rule.** If a component you need is absent from the fixed source, stop
  and report it — do not fetch, install or scaffold a replacement. Either
  compose an equivalent from primitives already present (when the task allows)
  or wait for an owner decision.

## File layout (as it exists in the fixed source)

```
src/
├── components/
│   ├── ui/              # shadcn/ui components shipped by shadcn-admin
│   └── [custom]/        # your composed wrappers
├── lib/
│   └── utils.ts         # cn() utility
└── ...
```

## The `cn()` utility

All shadcn components merge classes with `cn()`:

```typescript
import { clsx, type ClassValue } from "clsx"
import { twMerge } from "tailwind-merge"

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs))
}
```

Use it to override defaults without conflicts, apply classes conditionally and
merge Tailwind utilities intelligently.

## Variants with `cva`

Use `class-variance-authority` for variant logic instead of ad-hoc strings:

```typescript
import { cva } from "class-variance-authority"

const buttonVariants = cva(
  "inline-flex items-center justify-center rounded-md",
  {
    variants: {
      variant: {
        default: "bg-primary text-primary-foreground",
        outline: "border border-input",
      },
      size: {
        default: "h-10 px-4 py-2",
        sm: "h-9 rounded-md px-3",
      },
    },
    defaultVariants: { variant: "default", size: "default" },
  }
)
```

## Extending components

Create wrapper components next to `ui/`, never by editing a shipped file
casually:

```typescript
import { Button } from "@/components/ui/button"
import { Loader2 } from "lucide-react"

export function LoadingButton({
  loading,
  children,
  ...props
}: ButtonProps & { loading?: boolean }) {
  return (
    <Button disabled={loading} {...props}>
      {loading && <Loader2 className="mr-2 h-4 w-4 animate-spin" />}
      {children}
    </Button>
  )
}
```

## Forms with React Hook Form and Zod

The approved form stack is React Hook Form + Zod: define a Zod schema, infer
the type, register fields through `Controller`/`register`, and surface server
errors through the standard Laravel error shape handled by the API layer.

```typescript
import { useForm } from "react-hook-form"
import { zodResolver } from "@hookform/resolvers/zod"
import { z } from "zod"

const schema = z.object({ phone: z.string().min(11) })

export function PhoneForm() {
  const form = useForm<z.infer<typeof schema>>({
    resolver: zodResolver(schema),
  })
  // form.handleSubmit(...) — server remains the authority for real checks
}
```

Never move authoritative validation (RBAC, ownership, rate limits) into the
client: the server decides.

## Dialogs

Compose from the existing dialog primitive and keep the accessible contract:

```typescript
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "@/components/ui/dialog"
```

Preserve the title/description association, focus trap, Escape handling and
focus return that the primitive provides.

## Tables

For server-driven lists use TanStack Table with the existing table
components — server pagination, ~300ms debounce, request cancellation, and no
sensitive data in the URL:

```typescript
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table"
```

## Theming, RTL and accessibility

- **Tokens win.** Keep the approved Tailwind/theme tokens from the fixed
  source; never paste an invented palette or a Stitch-extracted theme over
  them. Light and dark are both supported through the existing token scheme.
- **Persian RTL.** The UI is Persian and right-to-left with the local
  Vazirmatn font; keep `dir="rtl"` semantics, use logical/RTL-safe utilities
  and verify layout at mobile and desktop widths.
- **Accessibility.** Keep ARIA attributes, keyboard handlers, focus
  indicators, visible labels and error associations when customizing; test
  light/dark, keyboard and screen-reader flows.
- **Moneys and dates.** Money is BIGINT Rial with Persian/Arabic digit
  normalization and no floats; dates use the shared Jalali date picker in
  authorized UI tasks.

## Quality checks

Run only the repository's existing typecheck, lint, test and build commands,
and only in a separately authorized task. This skill adds no script, no
dependency and no verification tool of its own.
