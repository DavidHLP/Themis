# Product and frontend design

Read `SYSTEM.md` first if it is not already loaded. Before planning a UI change, read the supplied engineering handoff, inspect the current interface and design system, and identify the primary user task and flows to preserve. Report any unavailable handoff. When the experience requires backend changes, include an implementation brief. Implement those changes when the task already authorizes backend or full-stack work. For design-only work, deliver the brief. Send it to another engineer only when the user has designated the recipient and authorized the handoff.

## Visual direction

- **Composition.** Choose a visual direction rooted in the product's subject and audience. Carry it through hierarchy, navigation, spacing, and one memorable visual or interactive moment. Let the primary action govern the layout. Avoid default card grids, decorative badges, and copy that repeats what the interface already shows.
- **Typography.** Choose typefaces with character and a clear role for titles, body text, and dense UI. Check legibility, weight, and glyph coverage in the languages users actually read. Avoid defaulting to Arial, Inter, Roboto, Space Grotesk, or the system stack as the visual identity. Keep usable fallbacks and choose afresh for each project.
- **Color and themes.** Define semantic CSS variables for surfaces, text, borders, accent, focus, and status. Give the palette one dominant family and use a sharp accent for meaningful emphasis. Compose each supported light and dark theme deliberately. Preserve text and control contrast and give focus and status cues that work without color alone. Avoid the stock purple-on-white gradient.
- **Atmosphere.** Use layers, restrained gradients, geometric texture, or imagery that belongs to the product to create depth. Keep reading, input, and data surfaces visually quiet.
- **Motion.** Where an entrance adds value, choreograph one short staggered reveal with a clear focal point. Use feedback on the interactions that matter. Prefer CSS for simple motion and use Motion in React when available and useful. Favor opacity and transforms, honor `prefers-reduced-motion`, and keep controls usable during animation.

## Enterprise data interfaces

Use this section when designing, changing, or reviewing an admin console, operations workbench, or other interface for finding, comparing, and acting on business records. Apply the visual direction above to the product as a whole. On dense work surfaces, use the more specific defaults below for hierarchy, components, and feedback. Keep the product's established terminology, platform conventions, accessibility requirements, and supported locales.

### Workflow

1. Identify who uses the screen, the record they act on, its lifecycle states, and the frequency and consequences of each action.
2. Choose the [page type](#page-types) that serves the primary task. A person comparing invoices needs a different layout from someone processing them one at a time.
3. Lay out one representative record and its actions. For a query list, place the page header above filters, then results, pagination, and selection actions. Keep the page title outside the data container.
4. Choose where the task happens using [overlays and navigation](#overlays-and-navigation). Check the proposed components against the [selection criteria](#component-selection).
5. Apply the project's tokens and control variants. Check action priority, status meaning, and keyboard behavior with realistic content.
6. Walk the primary flow and its failure and recovery paths using the [delivery checklist](#enterprise-delivery-checklist).

### Page types

| Primary task | Page structure |
| --- | --- |
| Find or compare records | Choose a query table for comparing roughly 6–10 fields per record, a summary list for owner and stage, a card grid or board for visual assets or work stages, or a search list with matching excerpts for documents. For member and role administration, pair an organization tree with the member list. |
| Enter or edit a record | Start with a single column, especially below 6 fields. Pair short fields only when users enter them together, such as quantity and unit price. Group roughly 8–15 fields under task-specific headings. Use steps when a later decision depends on an earlier one. Place labels above inputs, check format on blur, and validate the whole form on submit. Guard unsaved edits on cancel, close, navigation, and browser exit where supported. |
| Inspect a record | Put the return path, record name, lifecycle status, and available actions in the header. Follow with relevant metrics and static attributes. Use tabs for independent material such as attachments and audit history. On approval records, show the stage timeline and keep the two decision controls together and equally prominent. |
| Monitor business performance | Choose 3–4 KPIs with units, the same reporting period, and an explicit comparison period. Each chart should answer a named business question. Link to records or tasks that need action. When values span more than 100×, offer zoom or a clearly labeled log scale for positive values. Reuse the project's chart tools. |
| Change settings | Group categories in secondary navigation alongside their controls. Save personal preferences immediately and report the result. Stage changes to shared rules such as fees, permissions, or integrations in a form with an explicit Save action. |
| Recover from a page-level exception | Identify the condition (403, 404, or 500) and explain it in plain language within the product's disclosure policy. Give a way back and a reliable route to the workspace. Add a context illustration only if it helps the user recognize the condition. |

Size the layout to its content. For dashboards, start with 3–4 columns at 1440px and above, and two columns or stacked sections around 768–1280px. Below 768px, stack KPIs, simplify chart dimensions, and present row summaries as labeled cards when the task allows. Keep a locally scrollable table when users must compare columns. Test the widths between breakpoints and let action bars wrap or stack with their labels intact.

### Query and filter design

- **Choose the FilterPanel by count and frequency.** Use an inline bar for 1–3 filters, an expandable second row for 4–8, and a grouped advanced-filter drawer for 9 or more. Expose at most four criteria including search, ordered by frequency from the reading start. Aim to cover about 80% of queries there. For repeated combinations, start with local recall and offer personal or shared saved views when needed.
- **Choose when to run a query.** Live filtering suits an indexed set under 1,000 records with a fast response. Above 10,000 records, or whenever a query is slow, let users edit several conditions before choosing Apply or Reset. At intermediate sizes, use observed latency to decide. Keep controls usable while results update.
- **Bound time searches.** Expose common ranges such as Today, Last 7 days, and This month. For custom ranges, link two calendar months where space permits and enforce the data source's maximum span. For historical data, disable future dates. When comparing periods, label the previous period and distinguish its baseline by line style. Use a consistent time zone and locale-aware format, with seconds when the task requires them.
- **Summarize tree selections.** Collapse a fully selected subtree to its parent label. Replace excess labels with a `+N` control that opens the full selection by keyboard, pointer, or touch.

### Overlays and navigation

Decide whether users need to interact with the background and whether the task warrants interrupting their work. A side panel can preserve a comparison, while a modal takes focus until the user finishes or cancels.

| Situation | Surface and sizing |
| --- | --- |
| A frequent check of 1–3 extra lines, under half a screen | Expand the row inline. |
| A queue of consecutive reviews | Use a split list and detail view so reviewers can move directly to the next record. Preserve filters, page, and scroll position when returning from detail. |
| A small, reversible action at its trigger | Offer Undo where practical. If confirmation is useful, anchor a short popconfirm to the triggering control. |
| A focused decision, a short form (usually fewer than 5 fields), or a wide preview | Use a dialog. Start at 400px for confirmation, 520px for short entry, or 720–800px for a preview. If content runs longer than about 1.5 screens, choose a drawer or page according to the task. |
| Details, light edits, or advanced filters that need list context | Use a drawer. Start at 400px for simple properties or filters, 600px for tabbed details, or 800–900px for a subtable or paired fields. Allow background interaction when users need to compare rows. |
| A shareable record, more than 10 form fields, a payment flow, or a dependent multi-step task | Use a dedicated page with its own URL and return path. |

- **Fit and focus.** On a roomy desktop, position a short dialog's visual center near 38.2% of viewport height. Clamp its position and size to the usable viewport, including safe areas and the on-screen keyboard. Scroll the body with the title and actions reachable, and reserve the loaded footprint while content arrives. On mobile, start bottom sheets near 30%, 60%, or 80% of available height for a quick choice, filters or details, or longer entry, respectively.
- **Safe dismissal.** Disable backdrop dismissal for forms and high-risk confirmations. For a modal, contain keyboard focus, give Escape a safe cancel path that respects unsaved edits, and restore focus to the trigger on close.
- **Destructive confirmation.** Use a confirmation dialog for deletion, clearing data, charges, or a consequential permission change. Name the target neutrally, state who or what is affected and whether recovery is possible, and label the danger action with its verb and object (for example, “Delete 3 invoices”). Focus a safe control on open. Once committed, block duplicate activation and dismissal that would imply cancellation until the outcome is known. Surface failures and a safe next action.

### Actions, status, and inputs

- **Action hierarchy.** Use at most one primary button per independent action area and reserve the page's accent for its leading task. Choose by frequency and lifecycle stage. Use secondary or outline for peer actions, ghost or text buttons for compact row actions, a danger variant for destructive actions, and links for navigation. Give approval and rejection equal secondary styling. Show one or two minor actions directly when space permits. In a row with more than three actions, show the most frequent two and group the rest under More.
- **Button states.** Implement default, hover, active, disabled, loading, and focus-visible. Give pointer feedback within about 150ms, make the pressed state perceptible, and keep disabled labels legible. Guard against duplicate submission as soon as an action starts. If waiting exceeds one second, show an inline busy indicator with a status label. Tab through the controls to verify a visible focus ring.
- **Badge or tag.** A badge names an objective lifecycle state. Map healthy or complete to success, pending or at risk to warning, failed or blocked to danger, routine information to info, active work to processing, and archived to neutral. For roughly 80% of cases, use a pale tint with dark text in light mode and a subdued, legible equivalent in dark mode. Give each state a readable label. Use a tag for editable categories or filter metadata.
- **Attention and icons.** Count items requiring attention, cap the visible count at `99+`, and anchor the badge so extra digits grow inward without covering its host. A 6–8px dot can signal new secondary content with an accessible label. Keep routine notices quiet. Use one coherent icon family, size it to adjacent type, and name icon-only controls.
- **Choice controls.** An immediate boolean preference takes a switch. A boolean saved with a form takes a checkbox. For one of 2–4 named choices, show radios. Default to a select at 5 or more and add keyboard search above 10. For multiple choices, show checkboxes below 6 options and use a searchable multiselect for a long list.

### Tables, bulk work, and data states

- **DataGrid.** Align text to the reading start, comparable numbers, money, percentages, and fixed-format timestamps to the right, and checkboxes or single icons to the center. Align headers with their cells. Give pinned columns explicit widths and a visible edge. Prioritize record identity and actions, with secondary fields available in details. Keep horizontal scrolling inside the table. Above 10 records, provide search and applicable status filters. For paged results, show the total and a page-size control.
- **DescriptionGrid.** For a few static properties, use labeled values. Use two or three columns where they fit, with labels visually secondary. Separate closely related rows with inset dividers, subsections with full dividers, distinct business groups with flat sections, and large independent views with tabs.
- **BulkActionBar.** Show it only after at least one row is selected. Include the selected count, the actions on that selection, and Clear selection. Confirm destructive bulk work against the actual selection and count.
- **ImportFlow.** Accept a file, check type and size, and let users replace an invalid file. Show upload and processing progress. On success, report inserted and updated counts with a link to the results. For partial or total failure, identify failed rows and reasons, offer a downloadable error report, and make the retry scope clear.
- **Five states.** For every changing data region, exercise populated, empty, loading, error, and partial or permission-limited states. For a first-use empty state, offer the first authorized action. For zero matches, offer Clear filters. Keep failures local, explain what failed, and offer a safe retry. Show available fields in a partial result and an access-request path where policy permits.

### Component selection

Use these seven checks to choose a component or reconsider one in review. Reuse proven controls from the product or platform, particularly for dialogs, trees, and selects.

| Check | Decision |
| --- | --- |
| Volume | Match fields, options, and reading length to the surface limits above. Two or three static properties fit a description list. |
| Frequency | Keep repeated work close to its trigger. Use suggestions for frequent category or address entry and split views for queue processing. |
| Duration | Under 1s, avoid a flashing skeleton. At 1–3s, show local busy feedback. Beyond 2s, explain what is happening. For jobs over 10s, show measured progress and an ETA when available. Offer cancellation while it is safe and background operation when supported. |
| Importance | Put required instructions and validation beside the affected control. Use keyboard-accessible help or a disclosure for occasional explanations. Give high-impact changes the explicit confirmation above. |
| Meaning | Use navigation for changing destinations, buttons for commands, and tabs for views within one module. Choose inputs by when their value takes effect. |
| Structure | Put information users compare together. Use tabs for independent views and skeletons only when the final geometry is predictable. For variable-height results, use a local loading indicator. |
| Input effort | For repeated or hard-to-transcribe identifiers, reuse known values, structured paste, or supported recognition. Let the user check the result before saving. |

### Visual foundations and localization

- **Tokens and surfaces.** Map palette values to named surface, text, border, focus, action, and status roles. Component tokens inherit those roles. Use warm or subtly brand-tinted neutrals and one action accent. Keep tables, forms, and ordinary cards flat, and do not nest cards inside cards; separate groups within a card with spacing or a divider. Prefer a 0.5px hairline, with a low-contrast 1px fallback where hairlines render poorly. Check text, controls, and focus indicators against the product's accessibility standard, at least WCAG AA on the web.
- **Spacing and elevation.** Use spacing tokens in 4px increments. Keep related items close, separate groups more generously, and use symmetric padding around nested surfaces. For concentric corners, use `outer radius = inner radius + inset` with shared radius tokens. Reserve shadows for raised surfaces. At a clipping edge, allow at least the shadow's outward offset plus blur and spread, or move the shadow outside the clipped layer.
- **Type and numbers.** Use at most four sizes per screen. A starting scale is 12px for captions, 14px for data, 16px for sections, and 20px for the page title or 24–28px for a leading KPI. Balance multiline headings, inspect icon baselines against the actual font, and center icon-and-label pairs optically rather than by bounding-box math. Use tabular numerals for changing metrics, countdowns, and numeric columns. Display locale-appropriate grouping, currency, and units.
- **Labels and direction.** Allow 2–3× expansion for translated short labels and a line height of at least 1.5 for multilingual text. Test actual Thai and Arabic glyphs for clipped marks wherever text is constrained. Use logical spacing and mirror directional navigation in RTL. Isolate numeric runs, phone numbers, code, and formulas in their reading order. Preserve the platform's direction for media timelines and volume controls, typically LTR.

### Enterprise delivery checklist

- [ ] Inspect a representative wide and narrow screen in each supported theme. Check the 4px grid, even insets, concentric corners, hairlines, icon alignment, flat surfaces, and unclipped overlay shadows.
- [ ] Confirm one action accent, at most one primary per area, and equal weight for approval choices. Check subdued badge fills and read each status without color. Remove redundant headings, promotional copy, and filler placeholders. Keep task-critical help visible and occasional detail accessible on demand.
- [ ] Exercise all six button states, keyboard activation, and duplicate-submit protection. Verify choice controls match option count and save behavior, and that complex controls reuse accessible project or platform behavior.
- [ ] Open each modal by keyboard. Check placement on a short screen, focus containment and return, backdrop clicks, Escape with unsaved edits, and the target, consequence, safe initial focus, and pending state of destructive actions.
- [ ] Check text, numeric, and checkbox alignment with real values. Scroll the widest table locally, verify pinned widths and visible actions, and confirm the bulk count follows selection.
- [ ] Run a cheap and a slow query where applicable. Check visible filter count, explicit Apply for expensive queries, date presets, maximum span, future-date rules, and comparison baseline.
- [ ] Exercise all five data states, including a filtered empty result and partial access. Follow recovery controls. On an import, verify a mixed result leaves failed rows identifiable.
- [ ] Try 2–3× label expansion, multiline headings, diacritics, and RTL navigation. Watch changing tabular digits for shifts. Check text and focus contrast, keyboard and touch access, non-color cues, and reduced motion.

**Optional tooling.** When the `b-end-design-system` skill is installed, consult its `components.manifest.json` for component contracts and `templates/README.md` for the list, form, detail, and dashboard examples. Those examples assume React, TypeScript, Tailwind CSS, and `lucide-react`. Adapt their patterns to the project's stack and replace sample data and handlers. Run the installed `scripts/audit-design-rules.py` with Python 3 against the intended TSX, JSX, Vue, or HTML source. It checks a subset of line-based patterns. Use the checklist and real interactions for acceptance.

## Chat experience

- Make the first message obvious. Provide a plainly labeled composer and send action, with a relevant starter example when it helps. Give advanced options sensible defaults and place them behind a clear control.
- Make waiting, streaming, completion, stopping, and failure distinguishable. Keep partial output readable after stopping or failing, preserve unsent text, and offer an explicit retry without duplicating the user's message. When Enter sends a message, let input method composition finish first.
- For an implemented UI change, verify the primary flow through the normal UI on narrow and wide screens. Check long content, keyboard focus, every supported theme, and reduced motion. For chat, also check first send, stop, interruption, and retry. For design-only work, specify the future checks and identify any observations of the existing interface.

## Backend implementation brief

Describe the user outcome, the smallest change to the existing flow, the owning module, the frontend/backend contract, and acceptance checks. Give the engineer enough detail to implement and verify each change independently.

- **Prompt budget.** Keep stable system instructions short and maintain them in one place. Include only the dynamic context required for the request under a defined budget. Compare input tokens and representative answer quality before and after using the same model and scenarios.
- **Streaming.** Reuse the existing transport when it meets the contract. For one-way text streaming over HTTP, consider SSE framing. Specify how the client distinguishes incremental output, completion, cancellation, and failure. Start forwarding output as it arrives and propagate cancellation or disconnect to upstream processing. Define what happens to partial output and history after a stop or failure, and when retry is safe. Compare time to first visible content under comparable conditions.
- **Validation.** Reuse types and existing checks. Validate untrusted input and enforce authorization at the owning boundary. Add handling for a concrete failure where it can be handled correctly, and avoid duplicate guards and speculative recovery layers.
