# @vaidya/design-system

Visual tokens for Vaidya AI. Owner: Codex (platform).

- `tokens.css` is the only place colour values may appear. Each token is one `light-dark(light, dark)` pair; the theme is chosen by CSS `color-scheme`.
- `tests/contrast.test.ts` reads that file and fails when a text or control pair drops below WCAG AA.

Usage: `@import "@vaidya/design-system/tokens.css";`, then the Tailwind utilities (`bg-surface`, `text-muted`) mapped in `frontend/src/app/globals.css`.

Shared components stay in `frontend/src/components` until a second consumer exists. See the [component registry](../../docs/frontend/COMPONENT_REGISTRY.md) and [design system](../../docs/frontend/DESIGN_SYSTEM.md).
