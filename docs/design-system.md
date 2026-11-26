# JalSetu design system

## Tokens

- Brand: navy `#12324A`, teal `#087E8B` (hover `#066875`), river blue `#2563A6`, emerald `#16856D`
- Surfaces: canvas `#F5F9FC`, card `#FFFFFF`, soft teal `#E6F5F3`, soft blue `#EAF4F8`, line `#D9E5EC`
- Data semantics: surface water = teal; groundwater = river blue; rainfall = amber `#D59A36`; AI explanation = purple `#7658B5`; warning = `#C58B22`; critical = `#C94C4C`.

Do not communicate environmental benefit/harm through color alone. Pair indicators with a text label and supporting evidence.

Typography is Manrope for headings and Inter for body/measurements; numeric values use tabular figures. Layout is based on 8px increments, 1280px public content, 1440px application content, 252px desktop sidebar, and 14px cards / 10px controls.

## Components

Import from `src/components/ui`: `Button`, `IconButton`, `Card`, `MetricCard`, `ChartContainer`, `SectionReveal`, `StaggerContainer`, `StaggerItem`, feedback states, overlay patterns, and data primitives. `MapPanel` in `components/maps` is an empty, styled map host, not a source of fabricated locations.

Use `SectionReveal` and `StaggerContainer` only for public/editorial sections. Keep workspace motion limited to selection, panel, and loading transitions. Every motion primitive honors `prefers-reduced-motion`.

`/design-system` is a development-only visual showcase. It demonstrates patterns without environmental assertions.

## Applying to future pages

1. Use `AppShell` automatically through the router: public pages use the public header; workspace routes use dashboard sidebar/header.
2. Start dense analysis views with `FilterBar`, a real loading/empty/error state, then `MapPanel`/`ChartContainer` once validated data exists.
3. Use semantic chart colors and state the unit/source beside charts; do not put unrelated units on one scale.
4. Use `StickyStorySection` only for the landing-page How JalSetu Works section. Its illustration must be labeled whenever it is not data.
