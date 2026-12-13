---
name: themis-acceptance
description: Verify Themis evaluation records, interpret the nine-model behavior profiles, or design a fresh timed first-submission and handoff trial for Themis. Use for baseline verification rather than general model selection.
---

Start with the [verification guide](../../../docs/evaluation/README.md). Distinguish a records check from a new trial.

- For recorded results run `python3 -B tests/test_evaluation.py -v` at the repository root under the applicable resource policy. Identify the model, version and cell. Compare the [profile](../../../docs/evaluation/profiles.md) with the underlying rows. A disagreement between a report and an artifact requires independent inspection. Mark unavailable evidence explicitly.
- For a fresh trial follow the [protocol](../../../docs/evaluation/methods.md). Pre-register new tasks and stop conditions. Keep evaluators, historical answers and participant inputs separate. Verify the requested model, effort, capability and delegation authority before dispatch. Do not silently replace a missing role or tool.
- Seal each initial answer and artifact digest once. Score out of band. Keep timeouts, scope violations and incomplete work visible. Distinguish self-correction before submission from correction after feedback. Restart the streak on a changed candidate with new cases.
- Report per-model observations with denominators, task limits, provenance and uncertainty. Redact before export. A passing experiment grants no authority to publish, tag or update installations.
