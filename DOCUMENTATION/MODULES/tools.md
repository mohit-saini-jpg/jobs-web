# Module: tools (free online tools pages)

`tools/` me ~48 haath se likhe pages (image resize, PDF, etc.). Generator inhe nahi chhoota.
`tools/tool-ui.css` ya `tools/tool-ui.js` badlo to tool pages par `?v=` badhao.

## Files

| File | Kaam | Kahan lagta | Safe to modify |
|---|---|---|---|
| `tools/tool-ui.js` | har tool ka guided layout: file chuno, set karo, download | 41 tool pages | **careful: saare tools** |
| `tools/real-tools.js` | 5 tools ka asli kaam (image-to-pdf, pdf-to-word, video-to-mp3, video-trim, screen-recorder) | 5 pages | careful |
| `tools/image/preset-picker.js` | exam/size preset chunna | 4 pages | yes |
| `tools-share.js` | "Share This Tool" box | 41 pages | yes |
| `tools-mobile-zoom.js` | tool pages ki usability | 41 pages | yes |

Config: `tools.json` (tool list).

## Key functions

| naam | file | purpose | params -> return | logic | calls / called-by | side effects | errors | safe | tests |
|---|---|---|---|---|---|---|---|---|---|
| `setFile()` | `tools/tool-ui.js` | file chunne par UI badlo | file -> None | - | `paint()` / input | DOM | - | careful | browser |
| `loadScript()` | `tools/real-tools.js` | library CDN se lazy load | url -> Promise | - | / tools | network | reject | careful | browser |
| `buildMessage()` | `tools-share.js` | share text | () -> str | title se naam | `deriveNameFromTitle()` / `init()` | - | - | yes | - |
