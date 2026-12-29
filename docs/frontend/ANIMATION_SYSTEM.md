# Animation System

Owner: Codex. Status: CSS motion tokens and one page-load sequence `WORKING`; everything else `PLANNED`.

## Principles

1. Motion explains a change: where something came from, what it is linked to, what just finished.
2. One unprompted sequence per page at most. Today only the landing page has one, the evidence path drawing itself once.
3. Motion never suggests progress that is not measured. No indeterminate "thinking" theatre: a job shows its real state and last event.
4. Clinical values appear at once. No count-up numbers, no typewriter text, no fading in of warnings or limitations.

## Tokens

`--motion-quick` 140 ms for feedback, `--motion-settle` 320 ms for elements that move or open, `--ease-settle` for both. With `prefers-reduced-motion: reduce` both durations are 0 and the page-load sequence is not applied.

## Planned motion

| Moment | Behaviour | Tool | Reduced motion |
| --- | --- | --- | --- |
| Select an extracted value | Source region in the document outlines and scrolls into view | CSS and `scrollIntoView` | Jumps |
| Open a case from the list | Shared-element transition of the case title | View Transitions API | Instant |
| Job stage completes | Its path stage fills once, on a real `JobEvent` | CSS | Instant fill |
| Expand evidence graph node | Neighbours settle from the node's position | Cytoscape layout | Final layout directly |
| Switch explanation overlay | Opacity change | CSS | Instant |

Start with CSS and the View Transitions API. Add Motion when an exit or layout animation needs it. GSAP is `DEFERRED`: no specified interaction needs a timeline library.

Animate only `transform` and `opacity`, never layout properties.
