# Changes after the CartCompass launch feedback

Source: `Group_05_CartCompass_Aggregate_Feedback.pdf` (November 30 feedback, 39 reviews). The working tree was updated to GitHub `main` at `102701a` before these changes, on `feat/launch-feedback-improvements`.

The priority is a usable first trip and trustworthy results. Additional retailer coverage is not simulated when data is unavailable. All application changes remain in Jac; Python is used for independent tests.

## Feedback mapped to changes

| Feedback | Implemented behavior | Verification |
|---|---|---|
| Login prevents trying the product | An interactive sample on the sign-in page lets visitors change a small list and compare fictional options. It is labeled illustrative, makes no shopping API requests, and saves nothing. | Browser: sample without an account; existing account-isolation flow |
| Recipes obscure the shopping list | Quick entry, trip details and the next step come first. Dish ideas start collapsed and fetch only after the user opens them. The assistant can be hidden on desktop. | Browser: no automatic recipe request; hide/show assistant |
| No obvious next step or history after starting over | Explicit trip-detail prompts remain beside the list. New accounts must choose transport. Trip history has a permanent top-bar entry, even before an address is set. | Browser: manual first trip, New trip, history before setup |
| “No car” silently becomes walking | The assistant asks whether walking, cycling or bus works. It removes driving from saved choices and holds planning until a choice is confirmed. | Synthetic conversation and planner-context tests |
| A trip budget becomes a weekly budget | A budget without an explicit weekly scope is stored as a trip override. Preferences expose separate trip and weekly fields. New trip clears the override. | Scope, reset and validation regression tests |
| “Saturday afternoon” invents hours; a time reply triggers an address error | Vague day periods request start/end times. A time reply cannot replay an old numbered address choice. | Conversation regressions |
| Switching to Meijer leaves old Target options | A store/chain filter applies before the bounded provider search is ranked. Old proposals are invalidated; no match is reported explicitly. Filtered searches exclude entered delivery quotes and never silently substitute another chain. | Store scope and no-match tests |
| Raw lists and technical configuration messages leak into the UI | Saved changes use readable travel, time and budget summaries. The first-trip headline uses normal text spacing instead of per-word animation. Optional reminder settings are folded and email availability is explained without SMTP or environment-file instructions. | English-output tests; UI review |
| Recipe opens invisibly or ignores changes supplied with it | The recipe dialog is mounted at the document body so first-use layout cannot hide it. Explicit address and preference updates are processed before opening a recipe. | Empty-list dialog/close browser test; combined request regression |
| Chat changes do not reach the form while another request runs | A synchronous request lock prevents overlapping panel actions; refreshes requested while busy are queued. Wait indicators show elapsed time, not a fabricated percentage. | Browser: held shopping request followed by a chat refresh |
| “Options fit” confuses route feasibility with price coverage | The count now means “available to review.” An expandable comparison includes every returned option, including blocked and route-only options, with price coverage, stock evidence, total, time, transport and status. Unknown totals cannot certify budget fit. | Populated cards and expanded comparisons at 11 viewport widths |
| No useful recovery when a plan fails | Options expose editing of travel/time/carrying limits and explicit radius expansion. Radius, store filter and bounded-search coverage remain visible. | Responsive browser checks; unchanged server limits |
| Entered bus fare has no effect | A user-supplied whole-trip bus estimate is included in current-price comparisons and labeled as an estimate. An absent fare remains Unknown; explicitly entered zero is distinguished from absence. | Synthetic fare tests |
| Purchased items without prices look like zero spending | Budget reports missing purchase amounts, labels known spending as a subtotal, and leaves the remaining weekly budget Unknown when this week's purchases are incomplete. Receipt amounts can be added after New trip; retries do not duplicate entries. Purchase summaries preserve the same distinction. | Graph tests: missing amount, explicit zero, archived trip, retries, invalid input, other-user rejection; mobile correction form |

## Try the changes locally

From the repository root, use the pinned environment:

```bash
source .venv/bin/activate
jac start
```

Open `http://localhost:8000`. Restart an already-running server after updating the code, then reload the page.

1. Sign out and select **Try a sample trip · no account needed**. Change the list and compare. This does not call Geoapify, Kroger or the model.
2. Sign in and start **New trip**. Choose manual entry or use the assistant. Enter items, a starting point, a time range and a transport mode. A nearby landmark or ZIP code can be used instead of a home address; review the resolved point.
3. In **Preferences**, set **Budget for this trip** independently of **Weekly budget**. If using chat, try “I have $30 for this trip,” “I don't have a car,” and “Saturday afternoon”; answer the follow-up questions.
4. Find options. Use **Compare coverage and costs for every option**. Try a store filter such as `Meijer`. Missing product data should stay Unknown; absence of a match should not produce a different store.
5. Record a purchased item with a blank amount. Open **Budget**: the missing item must be listed and the remaining amount must be Unknown. Start a new trip, then use **Trip history** or **Budget** to add the receipt amount. It should be counted once using the original purchase date.
6. Open dish ideas deliberately. A recipe requested in chat should also show a visible, dismissible dialog on an empty list.

Real store search still needs Geoapify. Current Kroger snapshots need the configured Kroger credentials. Conversational extraction needs the configured model backend. No new credentials are required by this feedback work. The sample and automated regressions use neither paid model calls nor live retailer requests.

## Automated checks

```bash
CARTCOMPASS_ENV_LOADED=1 .venv/bin/python -m unittest discover -s tests -p 'test_*.py'
CARTCOMPASS_ENV_LOADED=1 .venv/bin/jac test
CARTCOMPASS_ENV_LOADED=1 .venv/bin/jac build main.jac
# With requirements-browser.txt and Chromium installed:
python scripts/verify_mobile.py
```

Local verification on 2026-12-06: **189 Python tests and 178 Jac tests passed**, the client build passed, and the mobile/browser suite passed with no JavaScript errors. Layout checks cover 11 widths from 320 to 1440 px, expanded comparisons, landscape and 125% zoom.

The mobile script starts an isolated server and includes `verify_plan_layout.py` and `verify_feedback_ui.py`. It does not use the local app's database. Synthetic snapshots are created by `scripts/ui_plan_fixture.jac` and `scripts/ui_feedback_fixture.jac`. Compiler success and mocked API contracts are not evidence of live third-party availability.

## Remaining limitations and next evaluation

- Only existing supported providers supply product evidence. Filtering for Meijer or Target does not create a current product API for those stores. Historical Open Prices coverage remains uneven.
- Bus service is scheduled TheRide GTFS, not live arrivals/cancellations. A saved fare is the user's estimate and must cover the whole trip.
- The model can still misunderstand language beyond the guarded cases. No paid live-model acceptance run was performed for this change. Test the feedback's original prompts against the deployment's configured model before presentation.
- Recipe name matching, ingredient/package conversion and dietary filtering remain bounded by TheMealDB. Shared ingredients across recipes are not automatically summed into a reliable combined meal plan. Recipe-file upload is not implemented.
- The public sample is not a persistent guest workspace. Personal real-store plans still require an account.
- Elapsed-time indicators explain waiting; they do not provide server cancellation or guarantee a provider response time.

Next measurable milestone: have three new users independently create a first trip, compare an option with incomplete price data, and record/correct a purchase. Measure completion rate, time to first comparison, incorrect assumptions, and whether they correctly identify Unknown totals. This usability acceptance is still outstanding.
