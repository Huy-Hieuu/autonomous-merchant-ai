# Showcase

Screenshots of the web console, ready to drop into a portfolio or a slide.
Each image is 1600x900 and comes with a one-line caption.

Every screenshot is the real app, not a mockup.
It runs the seeded demo shop (`configs/demo.yaml`, a fictional coffee shop with fictional customers) and the offline demo model.
The tool calls, the data and the numbers are real; the demo model plans and words its answers by rule.

## Cover

![Autonomous Merchant AI cover](images/showcase/01-cover.png)

`01-cover.png` - Autonomous Merchant AI: an AI assistant that answers shop questions with real numbers and shows the tool calls behind them.

## Capabilities

![Answers with receipts](images/showcase/02-answers-with-receipts.png)

`02-answers-with-receipts.png` - Ask in plain language: the agent calls the sales and product tools and shows each call as a receipt next to the streamed answer.

![Agent trace](images/showcase/03-agent-trace.png)

`03-agent-trace.png` - Full trace of every question: a router model picks the tools, the main model plans in steps, with token counts and a request id.

![Catalog update](images/showcase/04-catalog-update.png)

`04-catalog-update.png` - Update prices and stock by asking: the change goes through a validated tool and the receipt shows the old and the new value.

![Safe drafts](images/showcase/05-safe-drafts.png)

`05-safe-drafts.png` - Human in the loop by design: the agent writes customer messages from real order data, saves them as drafts and never sends them.

![Model routing](images/showcase/06-model-routing.png)

`06-model-routing.png` - Model routing in one YAML file: hosted or self-hosted LLMs per task, with calls, tokens and cost tracked per route.

![Typed tools](images/showcase/07-typed-tools.png)

`07-typed-tools.png` - Typed tools with schema validation: bad arguments are rejected before they touch the data, and every tool can be run by hand.

![Shop data](images/showcase/08-shop-data.png)

`08-shop-data.png` - Orders, catalog, customers and drafts in one console, read through the same tools the agent uses.

## Dark mode and mobile

![Dark mode](images/showcase/09-dark-mode.png)

`09-dark-mode.png` - Dark mode built from the same design tokens, with no UI framework and no build step.

![Mobile](images/showcase/10-mobile.png)

`10-mobile.png` - Fully responsive: chat, receipts and order tables work on a phone with a bottom tab bar.

![Responsive, dark](images/showcase/11-responsive-dark.png)

`11-responsive-dark.png` - One layout from phone to desktop, in light and dark themes.

## How these were made

1. Start the demo: `uv run uvicorn --factory autonomous_merchant_ai.api.app:create_app`.
2. Ask the suggested questions in the console and capture the browser window at 2x.
3. Place each capture in a 1600x900 frame with its headline.

The demo shop is seeded relative to today, so the dates and totals in a fresh capture differ from the ones here.
