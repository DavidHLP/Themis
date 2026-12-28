---
name: webapp-testing
description: "Test local web apps with Playwright, inspect screenshots and console logs, or diagnose readiness, click timeouts, narrow-screen overflow and lost focus."
license: Complete terms in LICENSE.txt
---

## Anti-patterns

Waiting only for network idle or a fixed delay, reusing stale elements, clicking submit again after a timeout or hiding page overflow to mask clipping.

## Steps

1. Inspect static HTML first. For dynamic apps, verify and reuse an existing server. If startup is needed, check `python scripts/with_server.py --help` before using the bundled helper. Use isolated data and a headless Python Playwright session for local scripts.
2. Verify the tab, frame and a business readiness signal such as a loaded record or enabled action. Locate by role and accessible name. Check uniqueness and actionability. Resolve locators again after navigation.
3. After a submit timeout, check the authoritative result by request ID or business key. An empty first listing may reflect delayed visibility. Do not replay an uncertain submission.
4. Exercise long content at narrow and wide widths. Tab into, operate and leave controls. Trace overflowing elements up through their containers and inspect minimum widths, wrapping, clipping and local scroll boundaries.

## Verification

Check for unintended page scrolling, unreadable content or hidden controls. Verify visible focus and restoration, and exactly one submission effect. Capture redacted screenshots and console errors when needed. Close only resources created for this run.
