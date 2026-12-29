# Design System

Owner: Codex. Tokens: [`packages/design-system/tokens.css`](../../packages/design-system/tokens.css). The values live there; this page explains how to use them.

## Idea

One device carries the identity: the **evidence path**, the ordered line every finding must travel from input to report. A filled stage can run, a hollow one cannot. The logo repeats it: two traces meeting in one supported point. Everything around it stays quiet: flat surfaces, thin dividers, one type family, no gradients, no decorative shadows.

## Colour

| Token | Use |
| --- | --- |
| `canvas`, `surface`, `raised` | Page, panel, selected or hovered |
| `line` | Dividers. Decorative; never the only boundary of a control |
| `control` | Outline of buttons and inputs, at least 3:1 |
| `ink`, `muted` | Primary and secondary text |
| `primary` with `on-primary` | One main action per view |
| `link` | Blue as text. Brand blue `#2563EB` is too dark to read on the dark canvas |
| `accent` | Evidence that exists or a stage that can run |
| `success`, `warning`, `error` | Outcomes as text |
| `error-mark` | Brand red `#EF4444` for marks and borders; it is not a text colour |

Dark uses the brief's palette. Light is designed for reading documents: a cool blue-white canvas, white panels, and darker accent, success, warning and error values. `tests/contrast.test.ts` checks every text colour on every background at 4.5:1 and control outlines at 3:1 in both themes.

Tailwind's default palette is switched off, so `bg-red-500` does not compile to anything. Add a token instead.

### Clinical meaning

- Colour never carries meaning alone; a word is always present.
- `success` is not "medically correct". It means a service or capability is available, or that a named reviewer approved something. Model output is never green.
- Contradictions use `warning` with both sides visible, not `error`.
- Confidence is shown only when the contract carries it, with its method; uncalibrated values say so (SAFE-08). There is no confidence gauge.

## Type

Geist Sans for everything; Geist Mono only for commands and code. Numbers in tables use `tabular-nums`.

| Role | Size | Weight |
| --- | --- | --- |
| Landing heading | 48 px, 60 px from `md` | 600, tight tracking |
| Page heading | 30 px | 600 |
| Section heading | 20 px | 600 |
| Lead | 18 px | 400 |
| Body | 16 px | 400, 500 for names |
| Secondary | 14 px | 400; the smallest size allowed |

Text blocks stay under 65 characters (`max-w-prose`). Sentence case everywhere, no all-caps labels.

## Shape and space

Controls have a 6 px radius. Panels are square with a 4 px status edge when they report a state. Lists use dividers rather than cards. Spacing follows Tailwind's 4 px step; sections are 40 px apart.

## Words

- Name things the way a clinician or researcher would: "Command center", not "Dashboard module M02".
- Say what is true now. "Not built yet", "Interface only", "Status unknown".
- Errors say what failed and what to do next.
- "Finding", "observation" and "claim" follow the shared contracts. Never "diagnosis" or "result" for model output.

## Themes

`data-theme` on `<html>` forces light or dark; without it the system preference applies. The server reads the choice from the `vaidya-theme` cookie, so the first paint is already correct.
