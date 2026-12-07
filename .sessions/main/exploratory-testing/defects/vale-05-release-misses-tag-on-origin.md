# vale-05: /release passes a version already tagged on origin until someone fetches, and its publish would push HEAD before failing on the tag

- **Charter:** 5, install and release. **Tester:** Vale.
- **Build:** clone of `16e09201d` (release steps of 989ff0ba5), with the sandbox's own commits `d262a3bc1` and `645c207b5 Version v1.3.0`.
- **Story:** no scenario covers a release tag that exists on origin only. The release module context: "It refuses with *ReleaseAlreadyTagged* when that version already has its tag".
- **Module and class:** `harness/release/release.py` `CddRelease.check_green` (checks `refs/tags/<tag>` in the local repository only) and `CddRelease.publish` (pushes HEAD before tagging).
- **Severity:** wrong result.

## Steps

Sandbox env as in vale-01; `work/cdd` is a clone of `work/origin.git` (bare, holds v1.2.1).

1. In `work/cdd`: `CddVersion.load(project=work/cdd).set_next()` (`/version`): writes 1.3.0, commits `Version v1.3.0`, pushes to origin.
2. Seed the test-run record with e2e and heavy passed on HEAD (`TestRunRecord(CDD_HOME, work/cdd).save(...)`).
3. Tag the same version on origin from elsewhere (another machine or chat): `git -C work/origin.git tag v1.3.0 645c207b5`. `git ls-remote --tags origin` shows `refs/tags/v1.3.0`.
4. `CddVersion.load(project=work/cdd).release(publish=False)` (the `/release` preview, step 4 of its command).
5. `CddVersion...check()` (fetches tags), then the preview again.

## Expected

Step 4 refuses with *ReleaseAlreadyTagged*, as the release's own steps promise ("refuses ... with ReleaseAlreadyTagged when the version already has its tag").

## Actual

Step 4 answers `{"version": "1.3.0", "tag": "v1.3.0", "notes": ...}` with no refusal, so step 5 of the command asks the person to publish. Only after a `cdd-version.check` fetched the tags (step 5 of these steps) does the preview raise `ReleaseAlreadyTagged: Not released, v1.3.0 is already released.` Had the person said yes, `publish()` runs `git push origin HEAD` first, then `git tag` and `git push origin v1.3.0`, which origin rejects: HEAD is already pushed and the release half done. (Publish was not called, by the charter's rule; the order is read from `CddRelease.publish`.)

## Tier that should catch it

Unit (`harness/release/release_spec.py`) with a fake git whose origin holds the tag; heavy (`release_heavy_spec.py`) with a real bare origin tagged after the clone. Both specs tag the local repository only.
