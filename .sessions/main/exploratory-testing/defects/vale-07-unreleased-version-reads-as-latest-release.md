# vale-07: the version badge calls a version /version just set "the latest release", and a v1.3 tag counts as released for the badge but not for /release

- **Charter:** 5, install and release. **Tester:** Vale.
- **Build:** clone of `16e09201d`, sandbox commit `645c207b5 Version v1.3.0`.
- **Story:** move-work-forward-from-chat-bar version badge; release module context: "the chat bar's version badge shows it green (current) ...".
- **Module and class:** `harness/release/cdd_version.py` `CddVersion.summary` / `standing`; `harness/release/project_version.py` `Version.standing_against`, `Version.from_tag`; `harness/release/release.py` `CddRelease.check_green`.
- **Severity:** misleading message.

## Steps

Sandbox env as in vale-01; latest tag on origin is v1.2.1.

1. `CddVersion.load(project=work/cdd).set_next()` (`/version`): pyproject says 1.3.0, nothing is released.
2. Read the answer (what the chat bar's badge reads through `cdd-version.read` / `check`).
3. Tag HEAD `v1.3` (major.minor, the form `Version.label` writes and `RELEASE_TAG` accepts), then call `check()` and `release(publish=False)`.

## Expected

2. The badge says the chat runs v1.3, not yet released, ahead of the latest release v1.2.1.
3. Either the badge and `/release` both read v1.3 as the release of 1.3.0, or neither does.

## Actual

2. `{'version': 'v1.3', 'latest': 'v1.2.1', 'standing': 'current', 'summary': 'CDD v1.3 is the latest release.'}`: an unreleased version is announced as the latest release, because `standing_against` answers CURRENT for any version at or above the latest tag.
3. `check()` answers `latest: v1.3, standing current, "CDD v1.3 is the latest release."`, while `release(publish=False)` previews `tag v1.3.0` with no *ReleaseAlreadyTagged*, so a publish would put a second tag on the same version.

## Tier that should catch it

Unit (`cdd_version_spec.py`): a running version above the latest tag, and a tag without its patch number against a pyproject version with one.
