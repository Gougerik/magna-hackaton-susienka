# @magna/ui

App-agnostic UI primitives: bare [shadcn/ui](https://ui.shadcn.com) (Radix, preset
`radix-nova`, base colour `neutral`) – see `docs/decisions.md` D21a. Tags `type:ui`,
`scope:shared`: may not import `libs/queries` or any app.

## Use

```ts
import { Button } from '@magna/ui/components/button'
import { cn } from '@magna/ui/lib/utils'
```

The app's `styles.css` imports the theme once: `@import '@magna/ui/styles.css';`
(after `@import 'tailwindcss';`).

Components: `badge`, `button`, `card`, `chart`, `dialog`, `input`, `select`, `slider`,
`sonner` (toasts), `table`, `tabs`, `tooltip` (wrap the app in `TooltipProvider`).

## Theme variables (reuse in the SVG layout)

All colours are CSS variables on `:root` in `src/styles/globals.css` (`.dark` variant
exists but is unused). Only `--primary` differs from the shadcn default.

| Variable                             | Meaning                       | SVG use                           |
| ------------------------------------ | ----------------------------- | --------------------------------- |
| `--primary` / `--primary-foreground` | brand colour / text on it     | highlighted material, active slot |
| `--background` / `--foreground`      | page / text                   | canvas background, labels         |
| `--card` / `--card-foreground`       | raised surface                | supermarket block fill            |
| `--muted` / `--muted-foreground`     | subdued fill / secondary text | empty positions, axis labels      |
| `--accent`                           | hover fill                    | hovered position                  |
| `--border`                           | lines                         | grid lines, rack outlines         |
| `--destructive`                      | error / danger                | line-stop risk, stock-out         |
| `--ring`                             | focus outline                 | selected element outline          |
| `--chart-1` … `--chart-5`            | series colours                | material families, flows          |
| `--radius`                           | corner radius                 | `rx` of rounded rects             |

In SVG use them directly: `<rect fill="var(--card)" stroke="var(--border)" />`, or as
Tailwind classes: `className="fill-primary stroke-border"`.

## Adding a component

`pnpm dlx shadcn@4.23.0 add <name> -c libs/ui`, then: move the file from
`src/components/ui/` to `src/components/`, make `@/components/ui/x` imports relative
(`./x`), and check `pnpm-lock.yaml` still lists platform binaries for other OSes
(e.g. `@rolldown/binding-darwin-arm64`) – the CLI's install step dropped them once.
