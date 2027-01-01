# Maintaining home-asistant-MELCloud

## Start of each work session

1. Run `git status -sb`, `git remote -v` and `git fetch --prune --tags`.
   Confirm the current branch and the [project repository](https://github.com/OMendozaG/home-asistant-MELCloud).
   Preserve any local changes.
2. Run `python tools/check_upstream.py` from the repository root. Compare the
   latest stable release and the `dev` branch of Home Assistant Core with the
   table below. Check both the [integration](https://github.com/home-assistant/core/tree/dev/homeassistant/components/melcloud)
   and its [tests](https://github.com/home-assistant/core/tree/dev/tests/components/melcloud).
   This project supports classic MELCloud. Exclude the separate `melcloud_home`
   integration and its `aiomelcloudhome` client.
3. The script compares files against the original import. To find changes
   since the last review, inspect commits between the recorded and current
   SHAs for both paths. Use the GitHub commits API with `path`, `sha` and
   pagination or a separate Core checkout. If history changed, compare the
   trees. Review patches, tests and open pull requests for classic MELCloud.
   Check the manifest and python-melcloud for changes to command payloads,
   pending responses, service limits and authentication.
4. Apply relevant fixes on a temporary branch. Preserve local improvements
   and record patch origins. Avoid replacing the entire directory or importing
   other Core integrations. Document what you applied and what you deferred.
   The first commit preserves the official files and license for comparison.
5. After **each** check, record the actual UTC date and time, stable tag,
   Core SHAs, most recent changes to both paths, decisions and remaining work.
   If GitHub is unavailable, keep the last verified review and record the
   failed attempt separately.

## Compatibility and testing

- Retain the Apache 2.0 license, credits and modification notices. Preserve
  the `melcloud` domain, identifiers and Core config entries. Use Home
  Assistant's shared HTTP session. Never publish tokens, addresses, account
  details or screenshots of real installations.
- Check that batched writes run once and that only an independent GET can
  confirm a pending change. Startup, environmental readings and local command
  echoes must not count as manual changes. After an independent GET confirms
  a direct user adjustment, advance only the general timestamp. External
  adjustments advance both timestamps. Test both vane directions, fan
  speed, modes, target temperature, power, zones and domestic hot water.
- `controls.py` relies on python-melcloud 0.1.3 internals, including `_state`,
  `_client`, zone mode conversion and write flags. Verify these contracts
  whenever the dependency changes.
- Use Python 3.14 on Linux. Install the packages in `requirements-test.txt`
  and run `ruff check .`, `python -m compileall -q custom_components tests tools`
  and `python -m pytest -q`. With Node.js and playwright-core installed, run
  `CHROME_BIN=/path/to/chrome node tests/card.cjs` to test both English and
  Spanish. To refresh the README screenshots, set `SCREENSHOTS=1` for that
  command, then copy `dist/pending.png` and `dist/active.png` into `docs/`.
- Check Hassfest and Marketplace. A warning about overriding a built-in
  integration is expected. Report simulated and physical tests separately.
  Verify that the tag matches the manifest version and that the ZIP contains
  `manifest.json` at its root. Keep branch installation from `main` working
  without `zip_release`. Publish releases only with user approval.

## Last verified upstream review

2027-01-01 14:02 UTC. Original import at `7c28e8e8dce6bf98d904d6629af4703df8d3170b`.
All 17 integration files in that import match the stable release. Neither
path has changed since the December 30 review.

| Branch or tag | Core SHA | Last integration change | Last test change |
| --- | --- | --- | --- |
| 2026.12.4 | cd52891c1d391d0dcb625381e3a9462a06baab25 | 879a049771dbcb9e2e176f76bb6166fb408bc430 | 5bcfc58d8d8184f93517c233ad8f6a6ee8b6dec1 |
| dev | 4738da19cbd1bdcae344a55ce2277ad9d8fd2fc1 | 8e821db7d6f21715cc8a21a4bc9344d8ad4ba64d | 862a1b760eadbb2693b34d615385d23a9e1ad0a5 |

The only component change on `dev` since the stable release is Core PR #195969
in `climate.py`. We adopted `ClimateServiceArgument` and verified it on 2026.12.4.
PR #197161 changes Core snapshot tests. PR #193947 proposes reducing the
configuration cache from 30 to 5 minutes and awaits upstream review. Keep
the 30-minute cache and the standard 15-minute polling interval for now.
PR #199382 affects MELCloud Home and is out of scope.

The latest published python-melcloud is still 0.1.3. Upstream PRs #12
(zone flow temperatures) and #20 (write failures) remain open. Keep the
existing transport and independent readback. No upstream changes imported.
Check both timestamps on real hardware and a live account after simulated
testing of direct user actions, automated calls and external changes.
