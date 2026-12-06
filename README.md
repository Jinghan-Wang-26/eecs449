# 🛒 CartCompass — A Personalized Shopping Agent for Everyday Life in the U.S.

> An agent that remembers where you live, how you travel, and what you need—helping you decide **what to buy, where to buy it, when to buy it, and whether to shop in person or use delivery.**

CartCompass is a shopping-assistant prototype built around **Jac**, with three connected modules: **User Profile, Interest Pool, and Shopping Plan**. It combines everyday needs, product information, and practical transportation constraints to produce shopping plans that are explainable, adjustable, and responsive to change.

**Status: Jac prototype with accounts, PWA and real-store planning.** The design sections below describe the broader product vision. Current implementation and verification are tracked in [Issue #8 status](docs/ISSUE8_STATUS.md); remaining work is listed in [product gaps](docs/PRODUCT_GAPS.md).

| Data | What works | Limits |
|---|---|---|
| Real stores (the app) | Conversational setup, actual address/nearby-store search, Open Prices historical evidence, dated single-store visits, regular-hours checks where supported, scheduled TheRide bus round trips, partial purchase outcomes and saved chat | Current snapshots only where supported; no guaranteed inventory, live transit predictions or automatic delivery checkout. Bounded two-store plans and entered delivery quotes are supported. |

**Using the workspace:** a trip summary shows the key numbers for the current step, and the workspace follows the trip: **List** (current needs and items from your interests), **Options** (one recommended plan, alternatives, address lookup and delivery quotes), **Route** (the trip in time order, carrying check and acceptance) and **Shop** (tick items into your basket, then record what you paid). **Budget**, **Preferences** and **Trip history** open from the top bar. Trip and weekly budgets are separate, and missing purchase amounts can be completed from Budget. The assistant stays beside the workspace on desktop and behind a Plan / Assistant switch on mobile; when a reply changes your plan, a change card shows what changed. **New trip** starts a fresh trip while retaining your profile and purchase history. Design notes: [UI redesign plan](docs/UI_REDESIGN_PLAN.md).

**Real plans never use fictional fallback data.** The sign-in page offers a clearly labeled, local-only interactive sample without an account. Saved shopping plans always use real stores near your confirmed address; there is no Demo data switch. The fictional catalog in `data/mock/` remains only as an offline fixture for tests and `scripts/verify_e2e.py` (they set `data_mode = "mock"` explicitly), and limited real coverage never falls back to fictional offers. Profiles saved in the old demo mode switch to real stores the next time the page opens. The interface uses English, with translation opt-out metadata and English form-validation and connection-error messages even in a Chinese-language browser. Model instructions require English, and CJK clarification prose falls back to an English prompt. Geoapify requests English address/place labels. User-entered history and original proper names remain unchanged. Browser/OS-owned permission dialogs, date pickers and installation menus follow the device language; translation extensions can override the site preference.

Scheduled bus journeys are available for Ann Arbor/Ypsilanti through TheRide GTFS, with Geoapify-verified walking connections and no additional transit API key. See [bus setup and limits](docs/TRANSIT.md).

All first-party application runtime code is implemented in Jac, including the UI, accounts, shopping rules, model transport and external adapters. Python remains in independent verification scripts and regression tests; Jac uses Python standard-library APIs for networking, storage and concurrency. Named accounts have isolated shopping workspaces; see [account setup and limits](docs/USER_ACCOUNTS.md).

For a public cloud course demo, see [Deploy to Render](docs/DEPLOY_RENDER.md). The deployment keeps the pinned Jac runtime, uses a model API, and persists accounts and their separate workspaces on a disk.

**Mobile app:** install CartCompass on your phone as a PWA with the same account and shopping workspace. See [installation, offline behavior and testing](docs/MOBILE_APP.md). The mobile shell and business interface remain in Jac.

**Dish ideas:** open the collapsed dish-ideas section below your list to load dishes with photos based on your items. Open a recipe, choose servings, and add only the ingredients you still need, with Undo. Recipes and photos come from TheMealDB. See [dish ideas and recipe ingredients](docs/RECIPES.md).

**Launch feedback improvements:** first-trip guidance, trip budget scope, store filtering, coverage comparisons, receipt completion and recovery are documented in [feedback changes and local walkthrough](docs/LAUNCH_FEEDBACK_IMPROVEMENTS.md).

## Table of Contents

- [Overview and Design Principles](#overview-and-design-principles)
- [Three Core Modules](#three-core-modules)
- [Interactions and Feedback](#interactions-and-feedback)
- [Shopping Planning Rules](#shopping-planning-rules)
- [Interest Updates and Proactive Reminders](#interest-updates-and-proactive-reminders)
- [System Architecture](#system-architecture)
- [Data Sources and Refresh Strategy](#data-sources-and-refresh-strategy)
- [Example Interactions](#example-interactions)
- [Proposed Project Structure](#proposed-project-structure)
- [Core Workflow Pseudocode](#core-workflow-pseudocode)
- [Configuration](#configuration)
- [Demo and Evaluation](#demo-and-evaluation)
- [Roadmap](#roadmap)
- [Getting Started](#getting-started)
- [Design Decisions](#design-decisions)
- [Course Reference](#course-reference)

## Overview and Design Principles

Shopping involves more than comparing product prices. A nearby store may be out of stock. A cheaper store may require multiple bus transfers. Delivery can add fees. A larger package may have a lower unit price but be too heavy to carry or too large to use before it expires.

CartCompass aims to reduce this decision burden, especially for people who do not own a car, rely on walking or public transit, and regularly purchase groceries and household essentials.

A user might say:

> “I need milk, eggs, laundry detergent, and rice this week. I don't have a car, I'm free on Saturday afternoon, and my budget is $60. Delivery is fine for the rice and detergent if they're too heavy.”

The agent combines persistent preferences with available product information to propose a small set of comparable plans. Each plan explains its shopping list, estimated cost, time commitment, and uncertainties.

Four principles guide the design:

1. **Start with the user's circumstances.** Location, transportation, budget, and carrying capacity determine whether a plan is practical.
2. **Optimize the whole shopping trip.** Compare the complete basket, store combinations, transportation expenses, and delivery fees.
3. **Maintain memory through feedback.** Purchases, stockouts, postponements, and dislikes should produce different updates.
4. **Make recommendations explainable and traceable.** Show the reasoning and data timestamps, and label unknown availability and estimated charges.

### Project Focus

The core technical work includes matching product specifications, checking store availability and delivery conditions, comparing total basket costs, enforcing transportation and carrying constraints, selecting alternative plans, and replanning when conditions change.

Conversation and reminders provide access to these capabilities. The three-module architecture connects persistent user preferences, evolving shopping interests, and concrete shopping decisions through bidirectional feedback and event synchronization.

## Three Core Modules

### 1. User Profile — `UserProfile`

The profile stores long-term information that affects shopping decisions. Users can inspect and modify it at any time.

| Information | Examples | Planning Impact |
|---|---|---|
| Common locations | Home, campus, workplace | Determine outbound and return routes; support shopping on the way home |
| Location precision | Neighborhood or full address | Use an approximate area for initial filtering; verify exact delivery coverage when needed |
| Transportation | Walking, bus, car, bicycle, rideshare | Select routes and estimate round-trip time and cost |
| Travel limits | At most one transfer; no more than 15 minutes of walking | Exclude inconvenient routes |
| Carrying capacity | Up to 6 kg; access to a shopping trolley | Decide whether heavy items are practical to collect in person |
| Availability | Saturday, 2–5 p.m. | Match trips with store hours and delivery windows |
| Budget | Per-trip or weekly spending limit | Constrain estimated total spending |
| Product preferences | Brands, package sizes, flavors, dietary restrictions | Match products and acceptable substitutes |
| Memberships and discount eligibility | Active membership; eligibility for first-order offers | Apply only discounts the user can actually use |
| Trade-off preferences | Lower cost, less time, fewer transfers | Rank feasible plans |

**Persistent preferences and current-trip constraints are stored separately.** “I don't want to take the bus this week” affects the current plan. “Prefer delivery from now on” changes the default. Automatically learned preferences cannot override user-locked conditions.

### 2. Shopping Interest Pool — `InterestPool`

The interest pool tracks immediate needs, recurring purchases, products worth watching, and items the user may want to explore.

| Category | Meaning | Example | Default Behavior |
|---|---|---|---|
| `NEED` | Explicit purchase intent | Dish soap needed tomorrow | Include in the list to be planned |
| `REPLENISH` | Items that may need regular replacement | Milk, eggs, paper towels | Ask when the estimated replenishment date approaches |
| `WATCH` | Products awaiting a suitable price or availability | An air fryer below a target price | Notify the user about qualifying price drops or restocks |
| `DISCOVER` | Suggested products related to existing preferences | A new yogurt flavor or small ingredient package | Show in a recommendation area; add to the shopping list only after confirmation |

**Required purchases and optional recommendations remain separate.** Discovery suggestions do not automatically consume the budget. The agent does not add unnecessary products simply to reach a delivery threshold.

Each interest item includes:

| Attribute | Meaning |
|---|---|
| `product_spec` | Product type, brand, package size, quantity, and substitution rules |
| `kind` / `status` | Category and active, paused, or archived state |
| `priority` / `needed_by` | Purchase priority and latest acceptable acquisition time |
| `target_price` | Desired price threshold for a specified package or quantity |
| `interest_score` | Interest in an optional product; does not replace explicit need priority |
| `last_purchased_at` | Most recent user-confirmed purchase time |
| `replenishment_interval` | User-defined or historically estimated replenishment interval |
| `source` / `confidence` | User input, purchase history, or system inference, with inference confidence |
| `feedback_history` | Reasons such as too expensive, unavailable, disliked, or not needed yet |
| `locked` / `snoozed_until` | Protection from automatic changes and reminder snooze time |

Product needs are stored separately from store offers. For example, “buy one gallon of milk” is a need; each store's price, package, availability, and fulfillment conditions belong to a separate `Offer`.

### 3. Shopping Plan — `ShoppingPlan`

A shopping plan turns needs into actionable arrangements:

- **What to buy:** Products, quantities, specifications, acceptable substitutes, and unmet needs.
- **Where to buy:** One or more stores or delivery providers.
- **How to obtain the items:** In-store shopping, supported pickup options, delivery, or a combination.
- **When to obtain them:** Suggested departure and return times or available delivery windows.
- **What it costs:** A breakdown of merchandise, discounts, taxes, transportation, and delivery-related charges.
- **Why the plan is recommended:** Trade-offs, supporting evidence, and uncertainty.

The agent presents up to three options: **cost-first, convenience-first, and balanced**. It does not manufacture additional options when only one feasible plan exists.

Plan states follow `DRAFT → PROPOSED → ACCEPTED → IN_PROGRESS → COMPLETED`, with additional `CANCELLED` and `NEEDS_REVIEW` states. Individual items track purchased, unavailable, postponed, or canceled outcomes, allowing a trip to be partially completed.

## Interactions and Feedback

The three modules communicate in both directions, producing six interactions.

| Direction | Example Trigger | System Behavior |
|---|---|---|
| User → Interest Pool | “Watch this coffee and tell me when it's below $12.” | Create a watch item with a target price |
| Interest Pool → Shopping Plan | Several essentials are due, or the user requests a weekly trip | Gather needs, query offers, and generate candidates |
| Shopping Plan → Interest Pool | Milk was purchased, but paper towels were unavailable | Update the milk purchase date; retain the unmet paper towel need |
| User → Shopping Plan | “I can't go on Saturday. Use delivery instead.” | Recompare options under current-trip constraints |
| Shopping Plan → User | A key product becomes unavailable before departure | Explain the change and propose alternatives |
| Interest Pool → User | A watched product drops in price or replenishment may be due | Send a reminder supported by available evidence |

### Updates Based on Feedback Reasons

| User Feedback | Update |
|---|---|
| “I was too busy to shop this week.” | Reschedule without reducing product interest |
| “That's too expensive.” | Try a cheaper option or substitute for this trip; let the user decide whether to change the long-term target price |
| “The store was out of stock.” | Record the observation, preserve the need, and check other channels |
| “I still have some at home.” | Postpone replenishment and adjust inventory or interval estimates |
| “I tried it and didn't like that flavor.” | Reduce recommendations for that flavor without rejecting the entire category |
| “The trip was too inconvenient.” | Prioritize convenience for the current plan; ask whether to save this preference |
| “I already bought it somewhere else.” | Mark the need as satisfied and avoid duplicate reminders |

### Preventing Update Loops

- Assign each action a unique event ID and make feedback processing idempotent to avoid counting a purchase twice.
- Batch price and availability updates; replan only when feasibility or recommendations materially change.
- Refresh draft plans automatically. Mark accepted plans as `NEEDS_REVIEW` when substantive changes occur and show the differences.
- Keep purchased items out of the current shopping list while preserving their long-term replenishment records.
- Respect locked conditions and explicit instructions over inferred preferences.

## Shopping Planning Rules

### 1. Identify Needs and Hard Constraints

Extract products, quantities, deadlines, budget, transportation, and substitution rules. Clarify missing information that affects feasibility and use saved defaults for the rest.

Check dietary restrictions, required specifications, transportation access, store hours, delivery coverage, arrival deadlines, and user-defined spending limits. Unknown inventory is not treated as confirmed stock, and unknown fees are not treated as zero.

If no plan meets all requirements, identify the unmet needs and explain why. Offer possible adjustments, such as a different package size, an additional trip, or postponing a nonurgent item, without silently relaxing constraints.

### 2. Calculate Total Basket Cost

```text
Estimated out-of-pocket cost
  = merchandise subtotal - eligible discounts
  + applicable taxes and deposits
  + delivery fees, service fees, and user-configured estimated tips
  + transportation and parking costs
```

Evaluate delivery thresholds, minimum order amounts, membership discounts, promotion stacking rules, and store-specific prices using the relevant offers. Show ranges for charges that cannot be verified; checkout totals still require confirmation.

Display both unit price and purchase cost. A larger package may be cheaper per unit but exceed the budget, be difficult to carry, or create waste.

### 3. Evaluate Convenience

Distance is one consideration alongside:

- Round-trip travel, waiting, transfers, and shopping time.
- Walking distance after shopping, carrying weight, and the number of separate trips.
- Whether a pickup option supports the user's transportation mode and whether someone can receive a delivery.
- Transport duration and suitable handling for refrigerated or frozen items.
- Opportunities to shop along a route from campus or work.

For public transit users, actual accessibility and the return trip matter more than straight-line distance alone.

### 4. Compare Candidate Plans

The MVP limits its search to one city, a small set of stores, and at most two fulfillment channels. It enumerates and ranks bounded candidate combinations rather than attempting unrestricted route optimization.

For plans satisfying the same required needs, a possible ranking function is:

```text
Plan score (lower is better)
  = w_cost   × normalized total cost
  + w_time   × normalized active time
  + w_effort × travel and carrying burden
  + w_risk   × data uncertainty
```

Map each metric to a 0–1 range using fixed reference scales, with weights summing to 1. Check hard constraints first: a low price cannot offset a missed deadline or exceeded carrying limit. Present incomplete plans separately rather than ranking them as the best complete solution.

Separate delivery lead time from the user's active time. Timely arrival is a feasibility requirement; two days awaiting a shipment do not equal two days spent traveling.

### 5. Recheck Conditions and Explain Trade-offs

Explain the recommended option and alternatives, including the sources of cost differences. For example:

> “Have the heavy items delivered and buy groceries nearby. This costs about $4 more than buying everything in person but reduces your carrying load by about 5 kg. Delivery charges still need to be confirmed at checkout.”

Refresh evidence and replan when prices, inventory, or delivery windows become invalid. The MVP provides shopping lists, route references, and merchant links. Users complete payment and report actual purchase outcomes.

## Interest Updates and Proactive Reminders

Updates are triggered by user actions, refreshes when the app opens, and scheduled background checks. Background checks require a running service. The MVP starts with manual refresh and in-app reminders; background scheduling is a later milestone.

| Trigger | Reminder | Follow-up |
|---|---|---|
| A purchase deadline approaches | Required items still outstanding | Include them in the next planning request |
| Estimated replenishment is due | “You may be running low on milk. Add it?” | Add a need after confirmation; do not claim to know household inventory |
| A watched product reaches its target price | Price, package, eligibility, and observation time | Let the user add it or keep watching |
| A watched item returns to stock | Relevant store or delivery channel | Provide the channel and verify freshness |
| A relevant new product is found | Connection to existing preferences | Place it in the discovery area |
| An accepted plan's conditions change | Stockout, price increase, or unavailable delivery window | Show the change and alternatives |

In real-store mode, suggestions come from the shopper's own purchases (`interests/live.jac`, `interests/suggest.jac`): an item bought on two or more different days is suggested again once its usual gap has passed, and current Kroger promotions on things the shopper has bought or saved are shown as sale cards for two days. They are checked on page load, Check for updates and background checks, at most every six hours unless forced, and nothing is added to the list until the shopper taps Add to list. Discovery operates on the available product catalog or connected sources. Label a product as newly released only when supported by reliable release or listing evidence; otherwise describe it as something the user has not tried.

Limit discovery recommendations, support quiet hours and snoozing, and deduplicate notifications about the same event. Repeatedly ignored reminders reduce notification frequency. Explicit negative feedback updates preferences. A single purchase does not automatically imply lasting interest.

## System Architecture

### Graph Model

The proposed architecture uses Jac graph models and walkers. Exact syntax and dependency versions will be validated during implementation.

```mermaid
flowchart TD
    U[User Profile] -->|Owns| I[Interest Pool]
    U -->|Constraints and choices| P[Shopping Plan]
    I -->|Needs and preferences| P
    P -->|Purchase and cancellation feedback| I
    I -->|Replenishment and discovery| U
    P -->|Options and change notices| U
    D[Store, offer, and route evidence] -->|Candidate evidence| P
    D -->|Price and stock changes| I
```

| Node | Stored Information |
|---|---|
| `UserProfile` | Locations, transportation, budget, preferences, and constraints |
| `InterestPool` / `InterestItem` | Long-term interests, replenishment patterns, and immediate needs |
| `Product` | Standardized product identity, specifications, units, and category |
| `Store` / `Offer` | Stores, fulfillment channels, timestamped prices, and availability observations |
| `ShoppingPlan` / `PlanItem` | Plans, cost breakdowns, need coverage, and item outcomes |
| `FulfillmentLeg` | Conditions for one shopping trip segment or delivery order |
| `FeedbackEvent` / `Reminder` | User feedback and deduplicated reminders |

An `InterestItem` connects to products through `Wants`. An `Offer` connects to a product through `ForProduct` and a store through `AtStore`. Plans connect to needs through `Satisfies` and offers through `UsesOffer`.

Feedback follows these relationships to update the relevant product, store experience, or preference, keeping a local issue from incorrectly affecting the entire profile.

### Walker Responsibilities

| Walker | Responsibility |
|---|---|
| `update_profile` | Save persistent preferences and current-trip constraints |
| `update_interest` | Create, modify, pause, or archive interests |
| `refresh_offers` | Query providers and store prices, availability, and timestamps |
| `build_candidates` | Match products and construct in-store, delivery, and mixed candidates |
| `plan_shopping` | Check constraints, calculate total costs, and rank options |
| `plan_action` | Accept, modify, cancel, or record item outcomes |
| `feedback` | Update needs and preferences according to feedback reasons |
| `discover_products` | Select potentially relevant products from the catalog |
| `check_reminders` | Check replenishment, price-drop, and plan-change events |
| `sync` | Deduplicate and batch events; trigger replanning when needed |
| `chat` | Interpret intent and route requests to the appropriate operation |

### LLM and Deterministic Logic

The LLM interprets ambiguous requests, assists with product matching, classifies feedback, and explains recommendations. Structured tools query external data. Deterministic logic handles arithmetic, discount eligibility, time and weight constraints, ranking, and reminder deduplication.

Suggested substitutes must pass specification and constraint checks. Missing prices, routes, or inventory remain unknown rather than being invented by the model.

## Data Sources and Refresh Strategy

Real data integration is a significant dependency. The project does not assume that every U.S. retailer provides an accessible real-time API.

| Data | MVP Approach | Possible Extension |
|---|---|---|
| Profiles and needs | Manual input and conversation updates | Optional purchase-history import |
| Products, prices, and stock | Fixed mock dataset and manually maintained snapshots | Selected accessible, permitted sources or retailer APIs |
| Store locations and hours | A small set of configured stores | Mapping and places services |
| Routes and travel times | Fixed routes for demo scenarios | Routing and public transit data |
| Delivery coverage and fees | Simulated areas, time windows, and fee rules | Address-specific delivery verification |
| Product discovery | A limited catalog with product tags | Regular catalog and release updates |

Each external record stores its `source`, `observed_at`, applicable store or area, data mode, and validity period. Expired records are marked for refresh. If a query fails, cached information may be displayed with its timestamp, but not presented as current live data.

The prototype focuses on groceries and household consumables in one city. Live integration starts with one verifiable source. The interface always distinguishes `mock` and `live` data.

Use location information only as needed: an approximate area supports initial exploration, while a full address is requested for exact routing or delivery coverage. Keep credentials in environment configuration and use fictional addresses in demos and public repository data.

## Example Interactions

These examples illustrate intended behavior. All numeric values are simulated and do not represent current merchant conditions.

### 1. Create a Profile and Add Needs

> **User:** I live in Ann Arbor and usually take the bus. I don't have a car, can carry up to 6 kg, and spend around $60 per week on groceries. I like Asian ingredients.
>
> **Agent:** I've saved your transportation mode, carrying limit, weekly budget, and food preferences. You can start with your neighborhood and provide a full address later if we need to verify delivery.
>
> **User:** I need milk, eggs, rice, and laundry detergent by Saturday.
>
> **Agent:** I've added those needs. Rice and detergent may be heavy, so I'll compare in-store shopping and delivery. What size bag of rice do you need, and are other brands acceptable?

### 2. Compare Shopping Plans

Assume product specifications are confirmed, all required items are matched, and all three options meet the deadline. The budget is $60 and the carrying limit is 6 kg.

| Cost or Constraint | A: All In-Store | B: All Delivered | C: Groceries In-Store, Heavy Items Delivered |
|---|---:|---:|---:|
| Merchandise after discounts | $42 | $45 | $43 |
| Estimated taxes | $2 | $2 | $2 |
| Transportation | $2 | $0 | $2 |
| Delivery and service fees | $0 | $5 | $3 |
| Estimated tip | $0 | $4 | $2 |
| **Estimated total** | **$46** | **$56** | **$52** |
| Active time | 95 min | 10 min | 40 min |
| Load carried from stores | 9 kg | None | 3 kg |
| Within carrying limit | No | Yes | Yes |

> **Agent:** Option A exceeds your 6 kg carrying limit, so I won't recommend it as executable. Option C is the balanced recommendation: it meets your needs within budget and saves $4 compared with B, but requires about 40 minutes outside. Choose B if convenience matters more this week. Taxes and delivery-related charges are estimates and need verification before checkout.

### 3. Record Purchase Outcomes

> **User:** I bought the milk and eggs, and the rice arrived. The detergent was out of stock.
>
> **Agent:** I've recorded the three completed purchases. Detergent remains on your shopping list, and I'll check other channels. This stockout will not reduce its priority.

### 4. Maintain the Interest Pool

> **User:** Keep an eye on unsweetened yogurt. You can suggest similar new products, but don't automatically add them to my shopping list.
>
> **Agent:** I've added it to your interest pool. Relevant suggestions will appear separately with a reason and offer timestamp. They'll enter the shopping budget only after you confirm them.

### 5. Replan After a Change

> **Agent:** The delivery window selected for your heavy items is no longer available. The replacement window is after your deadline, so your plan needs review. Another provider could meet the deadline for an estimated $3 more. Would you like to use that option?

## Proposed Project Structure

The following directories and files are planned and remain to be implemented.

| Path | Responsibility |
|---|---|
| `main.jac` | Application entry point and conversation routing |
| `models/` | Graph models for users, interests, products, offers, plans, and events |
| `profile/` | Persistent profiles and current-trip constraints |
| `interests/` | Interest management, replenishment estimates, and discovery |
| `planning/` | Matching, constraints, candidates, costs, and ranking |
| `providers/` | Product, location, route, and delivery adapters |
| `feedback/` | Feedback classification, purchase outcomes, and preference updates |
| `sync/` | Event idempotency, cache refresh, and replanning triggers |
| `notify/` | In-app reminders and later background scheduling |
| `ai/` | Structured parsing, matching assistance, and explanations |
| `data/mock/` | Fictional users, catalogs, stores, and change events |
| `ui/` | Profile forms, interest pool, and plan comparison views |
| `tests/` | Cost, constraint, feedback, and event replay validation |

## Core Workflow Pseudocode

This pseudocode describes intended logic; it is not validated executable Jac code.

```text
plan_shopping(user, request):
    context = merge_profile_and_session_constraints(user, request)
    needs = collect_confirmed_needs(user.interest_pool, request)
    offers = providers.query(needs, context.location)
    offers = validate_specs_sources_and_freshness(offers)

    candidates = build_store_delivery_and_mixed_plans(needs, offers)
    evaluated = compute_cost_time_weight_and_coverage(candidates, context)
    feasible = enforce_hard_constraints(evaluated, context)

    if feasible is empty:
        return explain_unmet_needs_and_possible_relaxations(evaluated)

    alternatives = select_cost_convenience_balanced_options(feasible)
    return explain_with_evidence(alternatives)

record_feedback(event):
    if event.id already processed:
        return
    update_plan_item_outcomes(event)
    update_interest_by_reason(event)
    mark_event_processed(event.id)
    enqueue_replan_only_if_needed()
```

## Configuration

Application settings live in `app.toml` and are validated by `app_settings.jac`. They are separate from Jac framework settings in `jac.toml` and model credentials in `.env`. Planning, discovery, reminders, and synchronization read these settings when called. Unsupported live mode and automatic purchases are rejected explicitly.

| Setting | Initial Default | Purpose |
|---|---|---|
| `data_mode` | `live` | Real stores; `mock` is only for offline tests with the fixture catalog |
| `timezone` | `America/New_York` | User-editable time zone for trips and reminders |
| `max_fulfillment_channels` | 2 | Bound the initial search space |
| `max_plan_options` | 3 | Limit the number of presented plans |
| `max_discovery_items_per_week` | 3 | Control recommendation frequency |
| `reminder_cooldown_hours` | 24 | Avoid repeated reminders when conditions have not materially changed |
| `allow_substitutions` | Ask per item | Do not assume permission to change brands, specifications, or dietary requirements |
| `auto_purchase` | `false` | Users complete purchases on merchant pages in the initial version |

Configure cache validity separately for prices, availability, and routes by source. A single freshness threshold does not represent the reliability of every data type.

## Demo and Evaluation

### Reproducible Demo

The proposed demo uses a fixed dataset covering one city, three stores, approximately 30 product offers, and a small set of delivery rules. Dataset size may be adjusted as development progresses.

The demonstration will:

1. Create a profile for a user without a car.
2. Add groceries and heavy household items.
3. Compare in-store, delivery, and mixed plans.
4. Inject a stockout or price change and update the plan.
5. Record a partially completed shopping list.
6. Update the interest pool and produce a price-drop or replenishment reminder.

### Baselines and Metrics

| Baseline or Ablation | Evaluation Question |
|---|---|
| Nearest-store-first | Does distance alone overlook availability, fees, and carrying limits? |
| Lowest listed price per item | Can splitting purchases across stores increase total basket cost? |
| No persistent profile | Does remembering travel and carrying constraints reduce unsuitable plans? |
| No feedback updates | Can feedback prevent repeated suggestions for purchased or explicitly disliked items? |

Measure required-item coverage, hard-constraint violations, estimated total basket cost, active time, the rate of recovering a feasible plan after a change, and duplicate reminders. Compare costs only across plans satisfying the same needs and constraints.

Key acceptance scenarios include known budget overruns, excessive carrying weight, ineligible membership discounts, unknown inventory, stockouts across all channels, duplicate purchase events, and invalid delivery windows. When no feasible solution exists, the system should explain why rather than produce a superficially complete but unusable plan.

## Roadmap

### Phase 1: Core Feedback Loop — MVP

- [x] Persist user profiles, interests, and plan states.
- [x] Convert natural-language requests into structured shopping needs.
- [x] Implement mock product, store, route, and delivery adapters.
- [x] Compare costs and constraints for in-store, delivery, and mixed plans.
- [x] Explain recommendations and record individual purchase outcomes.
- [x] Support manual refresh and in-app price-drop and replenishment reminders.
- [x] Build basic profile, interest pool, and plan comparison interfaces.

### Phase 2: Dynamic Updates and Live Data

- [x] Integrate one verified source with documented coverage: Geoapify + Open Prices historical store records (not real-time inventory).
- [x] Handle stale data, query failures, and plan change comparisons.
- [x] Add scheduled refresh, notification deduplication, and quiet hours.
- [x] Add catalog-based discovery and explicit preference feedback.
- [ ] Run fixed scenario replays and baseline comparisons.

### Phase 3: Future Extensions

- [ ] Extract purchase records from user-provided receipts.
- [ ] Support shared household needs and budgets.
- [ ] Expand route planning across more stores.
- [ ] Integrate verifiable shopping carts with user confirmation before purchase.

The course project prioritizes Phase 1, with selected Phase 2 features as time permits. Nationwide retailer coverage, comprehensive real-time inventory, and automatic payment are outside the initial delivery commitment.

## Getting Started

Sign in or create an account before using the shopping workspace. Each account has separate lists, chat, preferences, plans, and budget history. See [account setup and isolation checks](docs/USER_ACCOUNTS.md).

The **List** step keeps item entry visible and shows your saved starting point,
shopping time and travel mode in **Trip details**. Select a detail to edit it,
or follow the **Next step** button to fill what is missing. Saving preferences
returns to the list. **Find shopping options** appears when the trip is ready.
On phones, **Plan / Assistant** stays at the bottom of the screen. **+ New trip**
explains what will be cleared and lets you keep the current trip instead.

The app includes a persistent shopping workspace and chat. `main.jac` mounts `ui/mobile.cl.jac`, which gates `ui/chat.cl.jac` behind the account login. `harness/agent.jac` routes chat through the validated intent parser in `ai/intents.jac`; chat saves explicitly requested needs/profile fields, asks for missing planning information, and generates proposals automatically. Feedback and plan acceptance still require confirmation. Structured controls work without an LLM. `server/workflows.jac` implements profile, address, store, product and plan operations, and `server/walkers.jac` exposes the eleven named API walkers.

Real locations use Geoapify. The default product source is **Open Prices historical store price records**, with dates, currency and proof links. Coverage is incomplete and current price/stock remain unknown. Kroger branch snapshots now feed the same visit workflow with uncached acceptance rechecks and explicit review of changes; production OAuth, retailer queries and a scheduled-bus visit with quote rechecking were verified on 2026-10-27 at a public Ann Arbor address ([evidence](docs/samples/current-prices-verification.json)). See [current prices and credentials](docs/CURRENT_PRICES.md). Real mode also compares up to two physical stores and clearly labeled user-entered delivery checkout quotes, with continuous routes and explicit acceptance review. See [multi-store and delivery walkthrough](docs/MULTISTORE_DELIVERY.md). See [live setup](docs/SETUP_LIVE.md), [API research and real samples](docs/ISSUE6_API_RESEARCH.md), and [issue #8 implementation status](docs/ISSUE8_STATUS.md).

`models/` holds the graph model: profile, interests, catalog (`Product`, `Store`, `Offer`), plans (`ShoppingPlan`, `FulfillmentLeg`, `PlanItem`), and events (`FeedbackEvent`, `Reminder`), with edges and helpers in `models/graph.jac`. `providers/mock.jac` loads the fictional dataset in `data/mock/catalog.json`, and `feedback/apply.jac` applies feedback reasons idempotently. `planning/` turns the catalog and the user's needs into up to three ranked plans (cost-first, convenience-first, balanced), checks hard constraints, prices active time at the user's `time_value_per_hour` (default $25/h), and runs the plan lifecycle; its entry point is `plan_shopping` in `planning/lifecycle.jac`. `interests/discovery.jac` provides catalog recommendations, `notify/reminders.jac` checks replenishment/target-price/restock conditions, and `sync/engine.jac` batches offer and feedback events with persistent replay receipts. `server/shopping.jac` exposes the structured panel operations. `integrations/` contains Geoapify/Kroger adapters and a separate Open Prices historical-record adapter. Historical observations never receive a new offer-expiry timestamp or enter current-price planning.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
test -f .env || cp .env.example .env
jac start
jac test
```

Use Python 3.13 and the project virtual environment. `requirements.txt` pins the verified combination `jaclang==0.16.7` and `jac-client==0.3.25`; do not use a globally installed Jac 0.37 CLI for this project. With the pinned runtime, bare `jac test` honors the configured test directory. `jac build` checks the client bundle (the first build downloads Bun and npm dependencies).

The shopping panel works without an LLM key:

1. Open **Preferences**, confirm where you start from, and save your profile (transport, budget and available time).
2. Save a need, a price watch with a target, or a replenishment interest with the last purchase date and interval.
3. Accept or dismiss discoveries. Accepting an alternative merges it into an existing need for that category; recommendations never become shopping needs without confirmation.
4. Refresh to check reminders. Add a reminded item to shopping needs, snooze it, dismiss it, or choose **Show less often**. Paused interests, snoozed items, stale offers, and quiet hours suppress reminders.
5. Click **Find shopping options**, accept one, then record individual purchases. One-time needs are archived; replenishment interests retain their history and are deferred until their next cycle.

The fixture is fictional and its prices expire on October 17, 2026. Refresh reloads its offer observations through the event pipeline but never pretends that an expired fixture is current. For a later demo, update the fixture observation/expiry timestamps intentionally. Catalog membership, routes, and delivery rules are loaded initially; refresh currently updates existing offers only.

### Tasks #10–13 implementation and validation

- **#10 Feedback/sync:** validate a complete batch before applying it; reject conflicting event IDs; ignore older provider observations; apply feedback once; coalesce proposal updates into one replan; mark accepted/in-progress plans `NEEDS_REVIEW` on material changes. Explicit trip overrides do not alter long-term preferences. Output plans and reminders are not re-enqueued as input events.
- **#11 Reminders:** replenishment, target-price, and fresh OUT→IN_STOCK/LOW transitions; event deduplication, timezone/quiet hours, snoozing, and increasing delay after ignored notifications. Available on manual refresh, and on a schedule for users who turn on background checks (see below).
- **#12 Discovery:** deterministic catalog/category and brand matching, exclusion of disliked/previously matched products, dietary evidence checks, weekly limits, reasons, and confirmation/dismissal. A missing dietary tag is not treated as verified compatibility. Discovery does not claim products are newly released.
- **#13 Configuration:** `app.toml` controls mode, timezone, channel/plan limits, weekly discovery limits, reminder cooldown/quiet hours, and material price-change threshold. The bounded search currently supports 1–2 channels and 1–3 options. Substitutions remain confirmation-only; auto-purchase is unsupported.

`tests/test_tasks.jac` covers these behaviors and the structured panel service. Existing model, catalog, planning, feedback, and chat tests remain in place. Natural-language intent proposals, the profile editor and plan comparison are now connected. Real LLM-provider execution still requires a configured key; offline parser and confirmation tests do not claim an authenticated LLM request.

For integrations, `ShoppingAction(action="sync", data={"events": [...]})` accepts offer or feedback events in demo mode; live mode rejects externally supplied offer updates and only provider fetches can update current offers. Each event requires a stable, nonempty `id`. Reusing an ID with different content is an error. An offer event supplies `key` and `fields` (`price`, `member_price`, `availability`, plus required `observed_at`/`valid_until`). A feedback event supplies `target` (interest category), `reason`, and an explicit future `until` for `BUSY`/`HAVE_AT_HOME`; optional `trip` supports a nonnegative budget and allowed transport modes. Stockout/dislike feedback requires an accepted plan item to identify the affected offer/product. The per-user graph stores receipts, reminder history, and discovery counts. This MVP uses the local Jac server; distributed worker coordination is not implemented.

### Background reminders, notifications and budget

- **Background checks:** under **Preferences → Reminders**, turn on **Check for reminders in the background**. While `jac start` runs, `server/background.jac` (Jac `@schedule`, every minute) refreshes each opted-in user every `background_check_minutes` (default 30) outside quiet hours. New reminders show as a notification card and, if allowed, a browser notification.
- **Email reminders:** the same section emails new reminders through your SMTP account: one digest per check, once per reminder, nothing in quiet hours, exponential retry on failure. A phone's mail app shows them as notifications. Setup: [docs/NOTIFICATIONS.md](docs/NOTIFICATIONS.md).
- **Budget tab:** a spending ledger with this week's spent and remaining budget (Monday to Sunday), category totals and four weeks of history. Entries come from manual records and from actual amounts paid on store visits; corrections keep history and removal only voids. Plans whose known cost exceeds the remaining budget show an advisory note; acceptance is not blocked and the planners' weekly-budget checks are unchanged.
- **End-to-end check:** `python scripts/verify_e2e.py` runs these features against an isolated server and a local fake SMTP server (about two minutes, offline). `--copy-data` runs it on a copy of your local graph.

Open http://localhost:8000. Put your key in `.env`. The checked-in example points at DeepSeek (`https://api.deepseek.com`, model `deepseek-chat`). `jac start` reads `.env` from the project directory; restart it after changing the file. Without `LLM_API_KEY`, the page still opens and the reply tells you the key is missing.

## Design Decisions

**Why keep a separate interest pool?** A shopping list describes current needs. An interest pool also retains replenishment patterns, products awaiting discounts, and categories the user wants to explore, creating continuity across trips.

**Why separate essentials from discovery?** Essentials prioritize obtaining required items on time. Discovery depends on preferences and optional spending. Separating them protects the budget for necessities.

**Why not delegate all planning to an LLM?** Arithmetic, discount eligibility, and constraint validation need reproducible results. The LLM is used for interpreting needs and explaining decisions.

**Why start with mock data?** A controlled dataset makes it possible to validate planning and feedback before integrating external services. It also supports reproducible course demonstrations and makes the boundaries of live functionality explicit.

**Why does a purchase not automatically increase interest?** Buying rice may simply replenish a staple, and trying a flavor does not imply liking it. Purchases update factual history; explicit feedback is the main signal for preference changes.

## Course Reference

Course repository: [marsninja/CSE449-F26](https://github.com/marsninja/CSE449-F26).

This document is a project proposal. Final scope and technology choices remain subject to the course requirements and team implementation decisions.

### Follow-up demo and chat checks

The demo now renews expired fictional quotes and shows package/unit prices. For local ChatGPT-authenticated Codex chat, set `LLM_BACKEND=codex` in the ignored `.env`; no model API key is needed for that mode. Requests consume the CLI account's quota. API mode remains available. See [local setup, demo and verification](docs/SETUP_LIVE.md#use-the-existing-local-codex-login-no-new-model-api-key) and the [updated task evidence](docs/ISSUE8_STATUS.md).

```bash
python scripts/check_credentials.py
python -m unittest discover -s tests -p 'test_*.py' -v
jac test
jac build main.jac
# Optional real model calls, outside CI:
python scripts/verify_llm.py --limit 2
jac run scripts/verify_chat.jac
```

### Real-address shopping visits

Confirm a typed address or browser location, save your needs and travel/free-time constraints, then select **Compare store options**. Review up to three nearby store visits with Open Prices historical evidence, routes and per-item purchase feedback. Geoapify is required; Kroger and an LLM are not required for these controls. Current prices, stock and opening hours remain unknown. Follow the [real-store walkthrough](docs/REAL_STORE_VISITS.md).

### Conversational setup and planning

Tell chat what you want to buy and ask for a plan. It saves your stated needs/profile values, asks for missing address/transport/free-time information, and updates the shopping panel after each answer. Reply with an address result's number when asked. Once required information is available, the plan appears both in chat and in the panel; no **Confirm changes** step is needed for routine setup. Purchase feedback and accepting a visit still require confirmation. See [the conversational walkthrough](docs/REAL_STORE_VISITS.md#conversational-setup). When a newly added item comes in many brands and flavors (chips, cereal, coffee, detergent and similar), the assistant asks once for a brand, flavor or package size; "any" lets it pick the cheapest suitable in-stock product. A stated flavor must appear in the product name and a brand must match, so CartCompass never substitutes a different product on its own.

### Jac business-rule migration

Missing-information questions and plan summaries (`ai/conversation.jac`), profile/need validation (`integrations/validation.jac`), and package/unit pricing (`pricing.jac`) are implemented directly in Jac. Their previous Python implementations have been removed. The remaining 18 runtime modules were migrated on 2026-11-14. See [Jac runtime migration](docs/JAC_MIGRATION.md) for the module inventory, verification and retained Python tooling.
