# ADR-0003: Next.js frontend

## Status

Accepted on 2026-12-29.

## Context

The product needs 18 routes, authenticated workspaces and heavy client-side viewers.

## Decision

Next.js 16 App Router with React 19, TypeScript and Tailwind CSS 4. Backend status is read server-side at runtime; viewers will be client components loaded on demand.

## Alternatives

- Vite single-page app: simpler, but loses server-side session handling and route-level splitting defaults.
- Server-rendered templates: unsuited to imaging and graph views.

## Rationale

Mature routing and rendering options, and it matches the brief.

## Consequences

- TypeScript stays at 6.0.x until typescript-eslint supports 7.
- Business logic stays in FastAPI; no parallel API is built in Next.js.

## Review conditions

Next.js upgrades repeatedly block work, or the app proves to be entirely client-side.
