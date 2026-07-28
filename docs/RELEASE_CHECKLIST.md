# Release checklist

The local gate is executable; checkboxes are a human audit aid, not a substitute for commands.

## Local gate

- [ ] `python -m pip install -e ".[dev]"` succeeds in the release checkout.
- [ ] `python scripts/verify.py` passes lint, format, strict type, demo drift, 80% coverage,
  tests, and isolated build.
- [ ] Stable, congested, and roaming fixtures resolve to Clear, Cloudy, and Storm.
- [ ] `python scripts/audit_dependencies.py -r requirements.lock --strict` reports no known
  vulnerabilities.
- [ ] `python scripts/scan_secrets.py` reports no high-confidence secret shape.
- [ ] `python scripts/package_release.py --skip-build` creates the complete artifact set.
- [ ] `python scripts/release_check.py` passes clean-tree, version, changelog, marker, author,
  checksum, wheel install, CLI runtime, and sdist extraction checks.
- [ ] CSV mode completes without elevated privileges.
- [ ] English and Chinese README commands and local links are validated.
- [ ] The screenshot and static demo match the current code and fixtures.

## Repository and CI gate

- [ ] Public repository owner matches the authenticated `gh api user`.
- [ ] Repository description, topics, and homepage are accurate.
- [ ] CI Linux quality/build and Windows/macOS jobs are green on `main`.
- [ ] Security dependency/secret job is green on `main`.
- [ ] Pages workflow is green and the public HTTPS demo returns the generated content.
- [ ] Repository history contains only the authenticated author and committer.
- [ ] No commit contains a `Co-authored-by` trailer.

## Tag and Release gate

- [ ] `main` is clean and points to the fully verified release commit.
- [ ] Annotated tag `v0.1.0` points to the same commit as `main`.
- [ ] Tag-triggered Release workflow reruns quality, package, and release checks successfully.
- [ ] GitHub Release is public, not draft, and not prerelease.
- [ ] Every local `dist-release/` artifact appears in the GitHub Release.
- [ ] Downloaded asset hashes match `SHA256SUMS.txt`.
- [ ] GitHub contributors list contains only the expected authenticated account.

## Required evidence commands

```bash
git status --short
git log --format="%h %an <%ae> | %cn <%ce> %s"
git log --format="%B" | grep -i "Co-authored-by" || true
gh run list --branch main --limit 10
gh release view v0.1.0 --json tagName,isDraft,isPrerelease,url,assets
git rev-parse main
git rev-list -n 1 v0.1.0
```
