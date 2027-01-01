---
name: manage-design-system
description: >-
  Manage design systems in Stitch using MCP tools. Includes retrieval of assets,
  creating/updating design systems in Stitch, and applying them to screens.
allowed-tools:
  - "stitch*:*"
  - "Read"
  - "Write"
  - "web_fetch"
---

# Design-System

Create a "source of truth" for your project's design language to ensure
consistency across all future screens.

> **ZeeNet compatibility:** Stitch is complementary only. The approved fixed
> `shadcn-admin` source, approved design tokens and server-side authority
> always prevail, and this skill may be used only in separately authorized UI
> tasks. Preserve approved tokens, Persian RTL, the local Vazirmatn font,
> light/dark themes, responsive layout and accessibility. Never send customer
> data, phone numbers, OTP, identity data, secrets, private source or live
> pages, and never put a real API key in Git, logs, reports or prompts. Stitch
> MCP access, authentication, quota, cost and live generation are unverified in
> T05 and no product page is generated now. Do not fabricate evidence.

> [!NOTE]
> Refer to your system prompt for instruction on handling MCP tool prefixes for
> all tools mentioned in this skill.
>
> **Stitch MCP Version (V2 & V1):**
> - **V2 (`/mcp/v2`):** Use `project_list`, `canvas_list`, `file_get`,
>   `file_save`, `canvas_add`, and `conversation_send_message`.
> - **V1 (`/mcp/v1`):** If your server exposes `list_projects` /
>   `list_screens` / `apply_design_system`, use the V1 steps below.
> - **Legacy V1 projects on `/mcp/v2`:** If `canvas_*`, `file_*`, or
>   `conversation_*` rejects a project because it is a legacy (non-`DESIGN_V2`)
>   project, tell the user to open
>   `https://stitch.withgoogle.com/projects/<projectId>` to upgrade it to Canvas,
>   or switch to/create a Canvas project.

## 📥 Retrieval

To analyze a Stitch project, retrieve its metadata and assets using Stitch MCP:

### V2 (`/mcp/v2`)

1. **Project lookup**: Call `project_list` to find the target `projectId`.
2. **Canvas lookup**: Call `canvas_list` (`projectId`) to find `DESIGN.md`
   (`sourceType: "DESIGN_SYSTEM"`) and representative `SCREEN` nodes with their
   `sourceUri` file paths.
3. **Batch file read**: Call `file_get` with `projectId` and
   `paths: [node.sourceUri, ...]` to read raw HTML and/or `DESIGN.md` in one
   call.

### V1 (`/mcp/v1`)

1. **Project lookup**: Use `list_projects` to find the target `projectId`.
2. **Screen lookup**: Use `list_screens` for that `projectId` to find
   representative screens (e.g., "Home", "Main Dashboard").
3. **Metadata fetch**: Call `get_screen` with `name` set to the full resource
   name (`projects/{projectId}/screens/{screenId}`) to retrieve `htmlCode.name`
   and `screenshot.name` (when present).
4. **Asset download**: Call `download_file` with `name` set to `htmlCode.name`
   to retrieve the raw HTML (`html` field), and optionally with
   `screenshot.name` for the base64-encoded screenshot (`image` field). Do
   **not** fetch `downloadUrl` directly with `read_url_content`, `web_fetch`, or
   `curl`.

## 🧠 Synthesis from Description

If you need to extract a design system from existing screens, use the `design-md` skill installed beside this skill.

If there are no existing screens (new project), or the user provides a direct description (e.g., "dark theme, blue and purple, rounded, Inter font"):

1. Map the user's vague terms to precise values using the design mappings (see the `design-md` and `generate-design` skills installed in `.opencode/skills/`).
2. Select concrete values, but only from the approved ZeeNet design system: for a ZeeNet UI task the `shadcn-admin` source and approved tokens decide colors, fonts and roundness. Never invent a palette or let Stitch decide ZeeNet styling.
3. Generate the `DESIGN.md` file (refer to the `design-md` skill for structure) and write it only to an authorized task artifact path such as `.stitch/DESIGN.md`; never modify the installed skill files.
4. Proceed to the "Create or Update Design System in Stitch" step below, only when Stitch MCP is configured and verified for this task.

## 📝 Output Structure

The `DESIGN.md` file should follow the structure defined in the `design-md` skill installed in `.opencode/skills/`.

## 🚀 Create or Update Design System in Stitch

After generating `.stitch/DESIGN.md`, make sure to also create or update the
design system in Stitch.

> [!WARNING]
> **Checkpoint — User Confirmation Required.**
> Before uploading, you **MUST** pause and ask the user for
> confirmation. Present a summary of the design system you are about to create
> (display name, key colors, fonts, and roundness) and wait for explicit approval
> before proceeding. Do **NOT** upload until the user confirms.

### V2 (`/mcp/v2`)

1. **Save `DESIGN.md`**: Call `file_save` with `projectId` and
   `files: [{path: "DESIGN.md", content: "<DESIGN.md text>", mimeType: "text/markdown"}]`.
2. **Place on Canvas (first time only)**: If `canvas_list` does not already
   have a node for `DESIGN.md`, call `canvas_add` with `projectId`,
   `sourceUri: "DESIGN.md"`, `sourceType: "DESIGN_SYSTEM"`, and
   `title: "Design System"`. Updating `DESIGN.md` later via `file_save` updates
   its canvas node automatically.

### V1 (`/mcp/v1` — Two-Step Design System Creation)

> [!IMPORTANT]
> **ZeeNet V1 upload path.** The upstream uploader script and the excluded
> `upload-to-stitch` skill are not installed and must never be recreated: do
> not write, fetch or run any uploader script, and never pass an API key on a
> command line, in an argument, in a log or in a prompt.

1. **Upload `DESIGN.md`**:
   - **Only permitted path (Direct MCP Tool)**: If the `DESIGN.md` is small
     (under ~5KB) and the `upload_design_md` MCP tool is available and
     authorized for this task, call it directly, passing the base64-encoded
     design markdown content as `designMdBase64`.
   - **Otherwise stop**: if the tool is unavailable, unauthorized, or the
     design exceeds the ~5KB token limit, stop and ask the user to upload the
     file through the Stitch web UI or another owner-approved path. Never
     invent an alternative uploader.
2. **Create Design System**: Call the `create_design_system_from_design_md` tool immediately after the upload, passing the `projectId` and the `selectedScreenInstance` (containing the `id` and `sourceScreen` returned from the upload step).

Once saved, Stitch holds the design tokens at the project level — you do NOT
need to repeat them in generation prompts.

## 🎨 Apply Design System to Screens

### V2 (`/mcp/v2`)

Call `conversation_send_message` with `canvasNodeIds` set to the target screen
node ID(s) (from `canvas_list`) and `contextPaths: ["DESIGN.md"]` (or the
`DESIGN_SYSTEM` node ID in `canvasNodeIds`):

```json
{
  "projectId": "...",
  "canvasNodeIds": ["<screen-node-id>"],
  "contextPaths": ["DESIGN.md"],
  "text": "Apply the attached DESIGN.md design system consistently to the selected screen(s)."
}
```

### V1 (`/mcp/v1`)

Use `apply_design_system` to apply a design system to existing screens.

> [!IMPORTANT]
> `selectedScreenInstances` must contain **only** `id` and `sourceScreen` — do
> NOT include position/dimension fields (`x`, `y`, `width`, `height`) or the
> request will fail with "invalid argument". Get the screen instance IDs from
> `get_project`.

```json
{
  "projectId": "...",
  "assetId": "...",
  "selectedScreenInstances": [
    {
      "id": "...",
      "sourceScreen": "projects/.../screens/..."
    }
  ]
}
```

**How to get the required IDs:**
1. Call `get_project` to retrieve `screenInstances` — each has an `id` and
   `sourceScreen`.
2. Call `list_design_systems` to retrieve the design system `name` (format:
   `assets/{assetId}`) — use the part after `assets/` as the `assetId`.
3. Filter out any instances with `type: "DESIGN_SYSTEM_INSTANCE"` — only pass
   real screens.

## 📋 Update Project Metadata

After writing `.stitch/DESIGN.md`, also create or update `.stitch/metadata.json`
to track the `projectId`, `title`, all known screens, and design system summary.
See [examples/metadata.json](examples/metadata.json) for the format.

## Schema Reference

See [reference/tool-schema.md](reference/tool-schema.md) for the full
`designSystem` object schema with all available options.

## 💡 Best Practices

Refer to the `design-md` skill installed in `.opencode/skills/` for best practices on describing design elements.
