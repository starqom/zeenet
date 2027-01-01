# Stitch API reference

This document describes the data structures returned by the Stitch MCP server to ensure accurate component mapping.

### Metadata schema

#### V2 (`/mcp/v2`)
When calling `canvas_list` with `{"projectId": "{projectId}"}`, the server returns `canvasNodes[]`, where each node has:
* **name**: Resource name (`projects/{projectId}/canvasNodes/{nodeId}`).
* **sourceUri**: Project-relative file path (e.g., `screens/home/index.html`, `DESIGN.md`). Pass one or more paths to `file_get` (`{"projectId": "{projectId}", "paths": [...]}`) to retrieve plain UTF-8 `content` (or base64 `data` for images) in a single batch.
* **sourceType**: `SCREEN`, `HTML`, `DESIGN_SYSTEM`, `DOCUMENT`, `IMAGE`, etc.
* **deviceType**, **width**, **height**, **x**, **y**: Target form factor (`DESKTOP`, `MOBILE`, `TABLET`) and canvas geometry.

#### V1 (`/mcp/v1`)
When calling `get_screen` with `{"name": "projects/{projectId}/screens/{screenId}"}`, the server returns a JSON object with these key properties:
* **htmlCode**: Contains `name` (`projects/{projectId}/files/{fileId}`). Pass this to the `download_file` MCP tool to retrieve the raw HTML string (`html`). Do **not** fetch `downloadUrl` with unauthenticated `curl` or `web_fetch` (it requires credentials and returns a JSON wrapper).
* **screenshot**: When present, includes `name` (`projects/{projectId}/files/{fileId}`). Pass this to `download_file` to retrieve the full-resolution base64-encoded PNG (`image`) for verifying layout intent.
* **deviceType**: Usually set to `DESKTOP`. All generated components should prioritize the corresponding viewport (2560px width) as the base layout.

### Technical mapping rules
1. **Element tracking**: Preserve `data-stitch-id` attributes as comments in the TSX to allow for future design synchronization.
2. **Asset handling**: Treat background images in the HTML as dynamic data. Extract the URLs into a data module rather than hardcoding them into the component styles.
3. **Style extraction is reference only**: The HTML `<head>` may contain a localized `tailwind.config`. Read it only to understand the design's intent, record it in an authorized task scratch artifact such as `.stitch/style-guide.json`, and never merge it into the project theme: the approved ZeeNet tokens and the fixed `shadcn-admin` theme always win, and no Stitch value may override an approved token.
