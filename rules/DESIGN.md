# Interaction safeguards

Preserve the primary workflow, keyboard navigation, visible focus, contrast, non-color status cues, reduced motion and supported locales. Check the primary path and recovery at narrow and wide widths, in each supported theme. Respect the existing product's accessibility requirements and at least WCAG AA on the web.

For comparisons, put filters between the header and results, with pagination last. Collapse secondary filters and apply slow queries explicitly. Right-align amounts and keep mobile scrolling local to the grid. Preserve usable fields on partial loads. Offer retry on failure and let users clear filters from an empty result.

For destructive or costly actions, confirm the actual target, scope, impact and recoverability. Focus Cancel on opening and restore focus to the invoker on dismissal. Guard unsaved edits and prevent duplicate submission. Make failures and partial success visible. Apply access controls at the owning boundary.

For chat, preserve drafts and partial output through interruption. Respect input method composition before sending. Distinguish stop, completion and failure. Propagate cancellation upstream and verify retries do not duplicate messages. Identify required backend work without exceeding implementation or handoff authority.
