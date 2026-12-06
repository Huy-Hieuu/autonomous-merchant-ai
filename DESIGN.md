---
version: "DESIGN.md"
name: Autonomous Merchant AI
description: "The design language of the Autonomous Merchant AI web console - a warm paper canvas with near-black ink, one persimmon accent used like a rubber stamp, and till-receipt cards that show the tool calls behind every answer. Light and dark themes share the same roles."

colors:
  primary: "#1B1813"
  on-primary: "#FFFDF8"
  canvas: "#F4F0E6"
  surface: "#FFFDF8"
  surface-subtle: "#ECE6D8"
  surface-sunken: "#E4DDCC"
  ink: "#1B1813"
  ink-muted: "#5C5546"
  ink-subtle: "#8A8271"
  hairline: "#D9D1BF"
  hairline-soft: "#E7E0D0"
  accent: "#E5532A"
  accent-ink: "#B93A12"
  accent-tint: "#FBE3D8"
  on-accent: "#FFFDF8"
  positive: "#1F7A4D"
  positive-tint: "#DDEEDF"
  warning: "#9A5B00"
  warning-tint: "#F6E6C4"
  negative: "#B3261E"
  negative-tint: "#F9DDD8"
  info: "#2F5D8A"
  info-tint: "#DCE6F0"
  # Dark theme: the same roles on a roasted-brown black.
  dark-primary: "#F4EFE3"
  dark-on-primary: "#121110"
  dark-canvas: "#121110"
  dark-surface: "#1B1A17"
  dark-surface-subtle: "#25231F"
  dark-surface-sunken: "#0D0C0B"
  dark-ink: "#F4EFE3"
  dark-ink-muted: "#B0A898"
  dark-ink-subtle: "#7F7869"
  dark-hairline: "#38342C"
  dark-hairline-soft: "#2B2823"
  dark-accent: "#FF7648"
  dark-accent-ink: "#FF8A61"
  dark-accent-tint: "#3B2016"
  dark-on-accent: "#121110"
  dark-positive: "#5FC592"
  dark-positive-tint: "#16301F"
  dark-warning: "#E8AE45"
  dark-warning-tint: "#33270E"
  dark-negative: "#F2877D"
  dark-negative-tint: "#3C1A16"
  dark-info: "#8AB4DE"
  dark-info-tint: "#16283A"

typography:
  display-xl:
    fontFamily: Bricolage Grotesque
    fontSize: 64px
    fontWeight: 650
    lineHeight: 64px
    letterSpacing: -2.2px
  display:
    fontFamily: Bricolage Grotesque
    fontSize: 44px
    fontWeight: 650
    lineHeight: 48px
    letterSpacing: -1.3px
  title:
    fontFamily: Bricolage Grotesque
    fontSize: 28px
    fontWeight: 620
    lineHeight: 32px
    letterSpacing: -0.6px
  heading:
    fontFamily: Bricolage Grotesque
    fontSize: 18px
    fontWeight: 620
    lineHeight: 24px
    letterSpacing: -0.2px
  figure:
    fontFamily: Bricolage Grotesque
    fontSize: 30px
    fontWeight: 650
    lineHeight: 34px
    letterSpacing: -0.6px
  body-lg:
    fontFamily: Inter
    fontSize: 16px
    fontWeight: 400
    lineHeight: 26px
    letterSpacing: 0
  body:
    fontFamily: Inter
    fontSize: 14px
    fontWeight: 400
    lineHeight: 22px
    letterSpacing: 0
  ui-strong:
    fontFamily: Inter
    fontSize: 14px
    fontWeight: 560
    lineHeight: 20px
    letterSpacing: 0
  caption:
    fontFamily: Inter
    fontSize: 12px
    fontWeight: 450
    lineHeight: 16px
    letterSpacing: 0
  eyebrow:
    fontFamily: JetBrains Mono
    fontSize: 11px
    fontWeight: 500
    lineHeight: 16px
    letterSpacing: 0.9px
  mono:
    fontFamily: JetBrains Mono
    fontSize: 12.5px
    fontWeight: 450
    lineHeight: 20px
    letterSpacing: 0

rounded:
  none: 0px
  xs: 4px
  sm: 6px
  md: 10px
  lg: 14px
  xl: 20px
  frame: 28px
  full: 9999px

spacing:
  xxs: 2px
  xs: 4px
  sm: 8px
  md: 12px
  lg: 16px
  xl: 24px
  xxl: 32px
  section: 64px

components:
  button-primary:
    backgroundColor: "{colors.primary}"
    textColor: "{colors.on-primary}"
    typography: "{typography.ui-strong}"
    rounded: "{rounded.md}"
    padding: 0 16px
    height: 40px
  button-secondary:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.ink}"
    typography: "{typography.ui-strong}"
    rounded: "{rounded.md}"
    padding: 0 14px
    height: 40px
  button-ghost:
    textColor: "{colors.ink-muted}"
    typography: "{typography.ui-strong}"
    rounded: "{rounded.md}"
    padding: 0 10px
    height: 36px
  send-button:
    backgroundColor: "{colors.accent}"
    textColor: "{colors.on-accent}"
    rounded: "{rounded.full}"
    size: 40px
  chip:
    backgroundColor: "{colors.surface-subtle}"
    textColor: "{colors.ink-muted}"
    typography: "{typography.caption}"
    rounded: "{rounded.full}"
    padding: 0 10px
    height: 24px
  status-pill:
    typography: "{typography.eyebrow}"
    rounded: "{rounded.xs}"
    padding: 2px 6px
  stamp:
    textColor: "{colors.accent-ink}"
    typography: "{typography.eyebrow}"
    rounded: "{rounded.xs}"
    padding: 3px 8px
  composer:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.ink}"
    typography: "{typography.body-lg}"
    rounded: "{rounded.xl}"
    padding: 12px 12px 12px 20px
  user-bubble:
    backgroundColor: "{colors.primary}"
    textColor: "{colors.on-primary}"
    typography: "{typography.body-lg}"
    rounded: "{rounded.lg}"
    padding: 10px 16px
  receipt:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.ink}"
    typography: "{typography.mono}"
    rounded: "{rounded.sm}"
    padding: 14px 16px 18px
  card:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.ink}"
    rounded: "{rounded.lg}"
    padding: 20px
  suggestion-card:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.ink}"
    typography: "{typography.body}"
    rounded: "{rounded.lg}"
    padding: 14px 16px
  input:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.ink}"
    typography: "{typography.body}"
    rounded: "{rounded.md}"
    padding: 0 12px
    height: 40px
  rail:
    backgroundColor: "{colors.canvas}"
    textColor: "{colors.ink}"
    width: 232px
  nav-item:
    textColor: "{colors.ink-muted}"
    typography: "{typography.ui-strong}"
    rounded: "{rounded.md}"
    padding: 0 12px
    height: 38px
  nav-item-active:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.ink}"
    typography: "{typography.ui-strong}"
    rounded: "{rounded.md}"
    padding: 0 12px
    height: 38px
  tab-bar:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.ink-muted}"
    typography: "{typography.caption}"
    height: 60px
---

## Overview

Autonomous Merchant AI is a console where a shop owner asks a question and gets an answer backed by tool calls over real data.
The interface is built around that promise: every answer comes with a receipt.

The page is a sheet of warm paper, `{colors.canvas}` (#F4F0E6), written in a brown-black ink, `{colors.ink}` (#1B1813).
There is no pure white and no pure black anywhere.
Cards are a slightly lighter paper, `{colors.surface}` (#FFFDF8), and they separate from the page with a hairline rather than a heavy shadow.

Color is rationed.
The committed action is ink, not a brand hue.
One accent, persimmon `{colors.accent}` (#E5532A), is used like a rubber stamp: the send button, the live cursor while an answer streams, the leading bar of a chart, and the "NOT SENT" stamp on a message draft.
Green, amber and red appear only as data states: in stock, running low, error.

Type has three voices.
Bricolage Grotesque, a warm grotesk with tight tracking, speaks in headlines and big figures.
Inter runs every sentence and control.
JetBrains Mono is the till printer: tool names, arguments, ids, token counts and eyebrow labels.

**Key Characteristics:**
- Warm paper canvas and brown-black ink; never pure white or pure black.
- Ink is the primary fill; persimmon is a stamp, spent on one thing per view.
- Tool calls render as receipts: mono type, dashed rules, a torn zigzag bottom edge.
- Assistant answers are plain text on the page, with no bubble; only the merchant's message gets a bubble.
- Numbers come from tools, so figures are set large and tabular, and always sit next to their source.
- Hairlines and 14px corners for cards; pills for chips and status; soft shadows only for floating pieces.
- The dark theme keeps every role and swaps the paper for a roasted brown-black.

## Colors

Every color is a CSS custom property on `:root`, and the dark theme overrides the same names under `[data-theme="dark"]`.
Components never reference a hex value directly.

### Brand & Accent
- **Ink Fill** (`{colors.primary}` - #1B1813): primary buttons, the merchant's message bubble, the active segment of a control.
- **On Ink** (`{colors.on-primary}` - #FFFDF8): text and icons on ink fills.
- **Persimmon** (`{colors.accent}` - #E5532A): the send button, the streaming cursor, the first bar in a chart, the brand mark.
- **Persimmon Ink** (`{colors.accent-ink}` - #B93A12): persimmon as text on paper, such as the "NOT SENT" stamp and changed values.
- **Persimmon Tint** (`{colors.accent-tint}` - #FBE3D8): the fill behind accent chips and the highlighted suggestion.

### Surface
- **Paper** (`{colors.canvas}` - #F4F0E6): the page, the rail and the conversation column.
- **Card** (`{colors.surface}` - #FFFDF8): cards, receipts, the composer, inputs, the active nav item.
- **Kraft** (`{colors.surface-subtle}` - #ECE6D8): chips, table headers, hover fills, skeleton blocks.
- **Sunken** (`{colors.surface-sunken}` - #E4DDCC): bar-chart tracks, code blocks, the pressed state.

### Text
- **Ink** (`{colors.ink}` - #1B1813): headings, answers, values.
- **Ink Muted** (`{colors.ink-muted}` - #5C5546): descriptions, labels, inactive nav items.
- **Ink Subtle** (`{colors.ink-subtle}` - #8A8271): placeholders, timestamps, helper text. Never used below 12px.

### Semantic
- **Hairline** (`{colors.hairline}` - #D9D1BF): card outlines, input borders, the rail divider.
- **Hairline Soft** (`{colors.hairline-soft}` - #E7E0D0): table row rules and the dashed rules inside receipts.
- **Basil** (`{colors.positive}` - #1F7A4D) on `{colors.positive-tint}`: paid and shipped orders, healthy stock, a tool that returned.
- **Amber** (`{colors.warning}` - #9A5B00) on `{colors.warning-tint}`: pending orders, stock running low.
- **Brick** (`{colors.negative}` - #B3261E) on `{colors.negative-tint}`: failed tool calls, provider errors, cancelled and refunded orders, out of stock.
- **Slate Blue** (`{colors.info}` - #2F5D8A) on `{colors.info-tint}`: model-routing facts, such as the router's pick and capability chips.

### Dark Theme
The dark theme is not an inversion.
Paper becomes `{colors.dark-canvas}` (#121110), cards rise to `{colors.dark-surface}` (#1B1A17), and ink becomes a warm cream, `{colors.dark-ink}` (#F4EFE3).
The primary fill flips to cream with dark text, so the committed action is still the highest-contrast thing on screen.
Persimmon brightens to `{colors.dark-accent}` (#FF7648) and semantic colors move to lighter tints on deep tinted fills.

## Typography

### Font Family
**Bricolage Grotesque** (variable, 200-800) sets display type, page titles, card headings and large figures.
**Inter** (variable) sets body copy, labels and controls.
**JetBrains Mono** (variable) sets receipts, ids, arguments, token counts and uppercase eyebrows.
All three are open-source (SIL OFL 1.1) and are served from the app itself, so the console works offline.

### Hierarchy

| Token | Size | Weight | Line Height | Letter Spacing | Use |
|---|---|---|---|---|---|
| `{typography.display-xl}` | 64px | 650 | 64px | -2.2px | Showcase covers and marketing headlines |
| `{typography.display}` | 44px | 650 | 48px | -1.3px | The empty-state question on Ask |
| `{typography.title}` | 28px | 620 | 32px | -0.6px | Page titles: "Models", "Tools", "Shop" |
| `{typography.heading}` | 18px | 620 | 24px | -0.2px | Card titles, section headings |
| `{typography.figure}` | 30px | 650 | 34px | -0.6px | Revenue, order counts, cost totals |
| `{typography.body-lg}` | 16px | 400 | 26px | 0 | Assistant answers, the merchant's message, the composer |
| `{typography.body}` | 14px | 400 | 22px | 0 | Descriptions, table cells, form fields |
| `{typography.ui-strong}` | 14px | 560 | 20px | 0 | Buttons, nav items, tabs, table values |
| `{typography.caption}` | 12px | 450 | 16px | 0 | Chips, helper text, meta lines |
| `{typography.eyebrow}` | 11px | 500 | 16px | 0.9px, uppercase | Section labels, status pills, receipt headers |
| `{typography.mono}` | 12.5px | 450 | 20px | 0 | Tool names, arguments, ids, JSON, token counts |

### Principles
Hierarchy comes from switching voice, not from piling on weight.
A headline is Bricolage, the sentence under it is Inter, and the fact that proves it is mono.
Figures always use tabular numerals so columns of money line up.
Body text never goes below 14px and helper text never below 12px.
Uppercase is reserved for the mono eyebrow.

## Layout

### Spacing System
A 4px base with an 8px rhythm: `{spacing.xs}` 4px inside chips, `{spacing.sm}` 8px between related controls, `{spacing.md}` 12px inside receipts, `{spacing.lg}` 16px card gutters, `{spacing.xl}` 24px page padding, `{spacing.xxl}` 32px between sections and `{spacing.section}` 64px above the empty-state headline.

### Grid & Container
The console is a three-part shell: a fixed 232px rail, a fluid main column, and on Ask a 340px run inspector on the right.
The conversation column is capped at 760px so answers keep a readable measure.
Models, Tools and Shop use a 1080px container with a 12-column feel: route cards three-up, provider cards two-up, the tool detail as a 320px list beside a fluid form.

### Whitespace Philosophy
The empty Ask page is mostly paper around one question.
Inside a conversation, turns are separated by 32px of air instead of rules.
Density is allowed only inside receipts and tables, where the reader is checking facts.

## Elevation & Depth

| Level | Treatment | Use |
|---|---|---|
| 0 | Flat on `{colors.canvas}` | The rail, answers, page headers |
| 1 | 1px `{colors.hairline}` outline, no shadow | Cards, tables, inputs, suggestion cards |
| 2 | `0 1px 0 rgba(27,24,19,0.04), 0 10px 24px -14px rgba(27,24,19,0.28)` | Receipts and the composer |
| 3 | `0 16px 40px -16px rgba(27,24,19,0.35)` plus the hairline | Menus, toasts, the mobile inspector sheet |

Depth is paper on paper.
A receipt looks lifted because it has a soft drop shadow and a torn bottom edge, not because it is brighter.
In the dark theme shadows are replaced by a 1px `{colors.dark-hairline}` outline, since shadows do not read on a dark page.

## Shapes

### Border Radius Scale

| Token | Value | Use |
|---|---|---|
| `{rounded.none}` | 0px | The torn edge of a receipt, table rows |
| `{rounded.xs}` | 4px | Status pills, stamps, inline code |
| `{rounded.sm}` | 6px | The top corners of a receipt, bar-chart bars |
| `{rounded.md}` | 10px | Buttons, inputs, nav items |
| `{rounded.lg}` | 14px | Cards, suggestion cards, the merchant's bubble |
| `{rounded.xl}` | 20px | The composer, panels |
| `{rounded.frame}` | 28px | Showcase frames around screenshots |
| `{rounded.full}` | 9999px | Chips, the send button, segmented tabs |

## Components

### Buttons

**`button-primary`** - the committed action: "Run tool", "Ask about this".
- `{colors.primary}` fill, `{colors.on-primary}` label in `{typography.ui-strong}`, `{rounded.md}`, 40px tall, padding 0 16px. Hover lifts the fill 8% toward the surface; focus shows a 2px `{colors.accent}` ring offset by 2px; disabled drops to 45% opacity.

**`button-secondary`** - neutral actions: "Retry", "New conversation", "Copy".
- `{colors.surface}` fill, 1px `{colors.hairline}` border, `{colors.ink}` label, same size as the primary so pairs line up. Hover fills with `{colors.surface-subtle}`.

**`button-ghost`** - low-emphasis actions inside cards: "Raw JSON", "Show all".
- No fill or border, `{colors.ink-muted}` label, 36px tall. Hover fills with `{colors.surface-subtle}` and darkens the label to `{colors.ink}`.

**`send-button`** - the round button at the right end of the composer.
- A 40px `{colors.accent}` circle with a `{colors.on-accent}` arrow. It is the only persimmon fill on the Ask page. While a turn runs it becomes an ink circle with a stop square.

### Conversation

**`user-bubble`** - the merchant's message, right aligned.
- `{colors.primary}` fill, `{colors.on-primary}` text in `{typography.body-lg}`, `{rounded.lg}` with the bottom-right corner tightened to 4px, padding 10px 16px, max width 80% of the column.

**`assistant-answer`** - the answer, left aligned, directly on the paper.
- No bubble. `{typography.body-lg}` in `{colors.ink}`; bold figures stay ink, never accent. While streaming, a 2px by 18px `{colors.accent}` cursor blinks at the end of the text. Markdown tables inside an answer use the `table` component.

**`receipt`** - the signature component: one tool call and its result.
- `{colors.surface}` fill, level 2 shadow, `{rounded.sm}` top corners and a zigzag torn bottom edge.
- Header row: a `status-pill`, the tool name in `{typography.mono}` at weight 600, and the step number right aligned in `{colors.ink-subtle}`.
- Arguments print as `key  value` lines in `{typography.mono}`, keys in `{colors.ink-subtle}`.
- A dashed `{colors.hairline}` rule, then the result rendered for its tool: KPI tiles for a sales summary, bar rows for top products, stock meters for the catalog, order rows, contact rows, a draft card.
- A ghost "Raw JSON" toggle reveals the exact tool output in a `code-block`.
- A failed call swaps the pill to `{colors.negative}` and prints the error text in `{colors.negative}`.

**`composer`** - the message box, pinned to the bottom of the column.
- `{colors.surface}` fill, 1px `{colors.hairline}` border, `{rounded.xl}`, level 2 shadow, text in `{typography.body-lg}`. Focus darkens the border to `{colors.ink}`. The `send-button` sits inside at the right; a caption line under it names the model that will answer.

**`suggestion-card`** - starter prompts on the empty Ask page.
- `{colors.surface}` fill, 1px `{colors.hairline}` border, `{rounded.lg}`, padding 14px 16px. An `{typography.eyebrow}` label in `{colors.ink-subtle}` names the workflow, and the prompt follows in `{typography.body}` `{colors.ink}`. Hover raises the border to `{colors.ink}` and slides an arrow in from the right.

**`trace`** - the run inspector's timeline.
- A vertical 1px `{colors.hairline}` line with 8px dots: `{colors.info}` for the router's pick, `{colors.ink}` for model steps, `{colors.positive}` for tool results, `{colors.negative}` for errors. Each row has an `{typography.eyebrow}` label and one `{typography.mono}` line. Totals at the foot use `{typography.figure}` at 22px.

### Data

**`kpi-tile`** - one figure with its label.
- An `{typography.eyebrow}` label in `{colors.ink-subtle}` above a `{typography.figure}` value in `{colors.ink}`, with the unit in `{typography.caption}`. No border of its own; tiles sit in a row separated by 1px `{colors.hairline-soft}` rules.

**`bar-row`** - one row of a ranked chart.
- Name in `{typography.ui-strong}`, a 6px tall track in `{colors.surface-sunken}` with a `{rounded.full}` fill, and the value right aligned in `{typography.mono}`. The first row's fill is `{colors.accent}`; the rest are `{colors.ink}`.

**`stock-meter`** - how much of a product is left.
- A 48px wide, 6px tall track. The fill is `{colors.positive}` above 20 units, `{colors.warning}` from 1 to 20, and an empty `{colors.negative-tint}` track at zero.

**`status-pill`** - a small state label.
- `{typography.eyebrow}`, `{rounded.xs}`, padding 2px 6px, tinted fill with the matching strong text: Basil for paid, shipped and ok; Amber for pending; Brick for cancelled, refunded and error; Slate Blue for capabilities and routes.

**`stamp`** - the "NOT SENT" mark on a draft.
- `{typography.eyebrow}` in `{colors.accent-ink}`, a 1.5px `{colors.accent-ink}` border, `{rounded.xs}`, rotated -4 degrees. It never has a fill and is never used for anything except unsent drafts.

**`table`** - orders, products, customers.
- Header cells in `{typography.eyebrow}` `{colors.ink-subtle}` on `{colors.surface-subtle}`; rows 44px tall with 1px `{colors.hairline-soft}` rules; ids in `{typography.mono}`; money right aligned with tabular numerals. On narrow screens the table scrolls sideways inside its card.

### Cards & Containers

**`card`** - the default container on Models, Tools and Shop.
- `{colors.surface}` fill, 1px `{colors.hairline}` border, `{rounded.lg}`, padding 20px. A card title uses `{typography.heading}`.

**`route-card`** - one model route, such as `llm.router`.
- A `card` with the route name in `{typography.mono}`, the model in `{typography.heading}`, a provider chip, and a footer of three small figures: requests, tokens and estimated cost.

**`code-block`** - YAML, JSON and schemas.
- `{colors.surface-sunken}` fill, `{rounded.md}`, padding 12px 14px, `{typography.mono}`. Keys are `{colors.ink-muted}`, strings `{colors.ink}`, numbers `{colors.accent-ink}`.

**`empty-state`** - a view with nothing to show yet.
- Centered in its container: a 40px line icon in `{colors.ink-subtle}`, a `{typography.heading}` line, one `{typography.body}` sentence in `{colors.ink-muted}`, and one `button-secondary` that leads to the action that fills it.

**`error-card`** - a request that failed.
- `{colors.negative-tint}` fill, 1px `{colors.negative}` border at 30% opacity, `{rounded.lg}`. The message is `{typography.body}` in `{colors.negative}`, followed by a "Retry" `button-secondary`.

**`skeleton`** - loading placeholders.
- `{colors.surface-subtle}` blocks at `{rounded.sm}` with a slow shimmer; they take the exact size of the content they stand in for, so nothing jumps when data arrives.

### Inputs & Forms

**`input`** and **`select`** - tool arguments and filters.
- `{colors.surface}` fill, 1px `{colors.hairline}` border, `{rounded.md}`, 40px tall, `{typography.body}`. The label sits above in `{typography.caption}` `{colors.ink-muted}`, with the field's type in `{typography.mono}` `{colors.ink-subtle}`. Focus darkens the border to `{colors.ink}`.

**`segmented-tabs`** - Catalog, Orders, Customers, Drafts.
- A `{colors.surface-subtle}` track at `{rounded.full}`, 36px tall; the active segment is a `{colors.surface}` pill with `{colors.ink}` text and a level 1 outline.

### Navigation

**`rail`** - the left navigation on desktop.
- 232px wide on `{colors.canvas}`, with a 1px `{colors.hairline}` right border. The brand mark and name sit at the top, four `nav-item`s in the middle, and the model chip and theme toggle at the bottom.

**`nav-item`** / **`nav-item-active`**
- 38px tall, `{rounded.md}`, a 18px line icon and a `{typography.ui-strong}` label. Inactive items are `{colors.ink-muted}` with no fill; the active item is `{colors.ink}` on `{colors.surface}` with a level 1 outline.

**`tab-bar`** - the bottom navigation on phones.
- 60px tall plus the safe-area inset, `{colors.surface}` fill, 1px `{colors.hairline}` top border, four equal items with an icon above a `{typography.caption}` label. The active item is `{colors.ink}` with a 2px `{colors.accent}` bar above it.

## Do's and Don'ts

### Do
- Show the receipt next to every number. A figure without its tool call is a guess.
- Use ink for the action you want taken and persimmon for the one thing that is live or new.
- Set ids, arguments and tokens in mono so they read as machine output.
- Let answers breathe on the paper; keep density for receipts and tables.
- Give every view its four states: loading skeleton, empty state, populated, error card.
- Keep both themes in step: any new color needs a light and a dark value under the same name.

### Don't
- Don't use pure white, pure black or a cool grey; they break the paper.
- Don't put the assistant's answer in a bubble or tint it.
- Don't use persimmon for errors or for more than one filled element per view.
- Don't use gradients, glows or glass; depth is hairlines and one soft shadow.
- Don't show a customer message as sent. Drafts always carry the stamp.
- Don't hide a failed tool call. It prints on the receipt in Brick, like any other result.

## Responsive Behavior

### Breakpoints

| Name | Width | Behavior |
|---|---|---|
| wide | 1280px and up | Rail, conversation and the run inspector side by side |
| desktop | 1024px to 1279px | The inspector collapses into a "Trace" line under each answer |
| tablet | 720px to 1023px | Route and provider cards drop to two columns; the tool list stacks above its form |
| phone | below 720px | The rail becomes the bottom `tab-bar`; everything is one column |

### Touch Targets
Buttons, inputs and nav items are at least 38px tall on desktop and 44px on phones.
The send button is 40px and has 12px of clear space around it.

### Collapsing Strategy
The inspector goes first, then multi-column grids, then the rail.
Receipts never shrink their type; wide results such as order rows wrap their items onto a second line instead.
Tables scroll sideways inside their card and keep the first column visible.
The composer stays pinned above the tab bar and respects the safe-area inset.

## Agent Prompt Guide

### Quick Color Reference
- Page: `#F4F0E6` (dark `#121110`)
- Card: `#FFFDF8` (dark `#1B1A17`)
- Text: `#1B1813` (dark `#F4EFE3`), muted `#5C5546` (dark `#B0A898`)
- Hairline: `#D9D1BF` (dark `#38342C`)
- Primary fill: `#1B1813` with `#FFFDF8` text (dark: `#F4EFE3` with `#121110` text)
- Accent: `#E5532A` (dark `#FF7648`)
- Positive `#1F7A4D`, warning `#9A5B00`, negative `#B3261E`, info `#2F5D8A`

### Ready-to-Use Prompts
- "Build a new console page following DESIGN.md: a `{typography.title}` heading with a one-line `{colors.ink-muted}` description, then `card`s on a 1080px container. Include the loading skeleton, the empty state and the error card."
- "Render this tool result as a `receipt`: status pill, mono tool name, arguments as key and value lines, a dashed rule, then the result. Add the Raw JSON toggle."
- "Add a ranked chart using `bar-row`: first bar persimmon, the rest ink, values in mono with tabular numerals."
- "Make this view work on a phone: one column, 44px touch targets, tables scrolling inside their card, the composer pinned above the tab bar."
