# Contributing to Themis

Contributions to the shared rules, setup documentation, and Linux workload launcher are welcome. Start with the [repository overview](README.md), then use [SYSTEM.md](SYSTEM.md) to find the guidance that applies to your change.

## Scope the change

- Keep each pull request focused on a change that can be reviewed independently.
- Check existing discussions before opening an issue. For changes to authorization, rule loading, or `run-lim` compatibility, describe the affected runtimes and users and how existing setups can migrate. Wording fixes, small bug fixes, and regression tests can go straight to a pull request.
- Keep each shared rule in the file that owns it and link to that file from the appropriate entry point. Write shared rules in English and keep setup changes aligned across the [English](README.md) and [Chinese](README.zh-CN.md) guides. Add new tracked paths to the [.gitignore](.gitignore) allowlist.

## Verify the change

- **Documentation and rules.** Review the diff, run `git diff --check`, and check relative links, heading anchors, and conditional file references. For changes to setup or rule loading, follow the [setup verification](README.md#3-verify-the-setup) in a fresh session of each affected client.
- **Launcher.** Run the regression suite on Linux. This suite is a light check that uses mocked host readings and short subprocesses.

  ```sh
  python3 -B -m unittest discover -s tests -p 'test_run_lim.py'
  ```

  For resource controls, cancellation, or process cleanup, also exercise the launcher on a host that meets the [runtime prerequisites](rules/PERFORMANCE.md#launch-a-cpu-only-job).

- **CI.** GitHub Actions runs the launcher suite on the minimum and current Python versions and checks local Markdown links and anchors. [Verification workflow](.github/workflows/verify.yml)

## Submit for review

- Use commit titles such as `docs: clarify runtime setup` and include an authorized human sign-off. Verify the effective signer before using `git commit --signoff`. [Commit message requirements](rules/GIT.md#commit-message-requirements)
- Explain the problem, changes, checks, and any verification gaps in the pull request. Use `Fixes #123` only for an issue the change resolves on merge. Use `Refs #123` for other related issues.
- Keep credentials, local authorization records, private thread links, and unredacted logs out of public material. [Git and GitHub delivery](rules/GIT.md)
