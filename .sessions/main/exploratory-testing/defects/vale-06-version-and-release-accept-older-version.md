# vale-06: /version sets, commits and pushes a version older than the latest release, and /release previews it as a release

- **Charter:** 5, install and release. **Tester:** Vale.
- **Build:** clone of `16e09201d`, sandbox commits up to `645c207b5 Version v1.3.0`.
- **Story:** no scenario covers a next version at or below the latest release. `set_next` promises "the version given, such as 0.2 or 1.0.1, or with none given the next minor version"; the module context says "nothing raises the version by itself".
- **Module and class:** `harness/release/cdd_version.py` `CddVersion.set_next` / `_next_version_from`; `harness/release/release.py` `CddRelease.check_green`.
- **Severity:** wrong result.

## Steps

Sandbox env as in vale-01; origin is the sandbox's `work/origin.git` holding v1.0.0, v1.1.0, v1.2.0, v1.2.1.

1. `CddVersion.load(project=work/cdd).set_next("1.0.5")` (`/version 1.0.5`, a typo for 1.3.5 say).
2. `git -C work/origin.git log -1 main`.
3. Seed e2e and heavy as passed on HEAD, then `release(publish=False)` (`/release`'s preview).
4. Also: `set_next("1.3.0")` when pyproject already says 1.3.0.

## Expected

`/version` refuses a version that is not above the latest release tag (v1.2.1), naming it, before it commits or pushes anything; `/release` refuses to release a version older than the latest release. Step 4: a plain refusal that the version is already 1.3.0.

## Actual

1. Answers `set_next ok: {'version': 'v1.0.5', 'latest': 'v1.2.1', 'standing': 'behind minor', 'summary': 'CDD v1.0.5 is behind the v1.2.1 release, a minor update. Press to update and reinstall.'}`.
2. Origin's main is now `b824eb030 Version v1.0.5`: every chat's badge on that checkout now offers to "update" to v1.2.1.
3. The preview answers `version 1.0.5`, `tag v1.0.5`, notes "Since v1.2.1." with no refusal, so the command's step 5 asks to publish v1.0.5 as a new release after v1.2.1.
4. Raises a bare `RepoConnectError: Cannot connect git: git commit -m Version v1.3.0 -- pyproject.toml failed ... nothing to commit, working tree clean.`: it reads as a broken git, not as "already 1.3.0".

## Tier that should catch it

Unit (`cdd_version_spec.py`, `release_spec.py`): a next version at or below the newest `v*` tag. Neither spec gives a version lower than the latest tag.
