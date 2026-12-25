# Contributing to Starboard

How to set up, build and test Starboard is in [docs/DEVELOP.md](docs/DEVELOP.md). Releases follow
[docs/RELEASING.md](docs/RELEASING.md).

## Changelog fragments

Do not change `CHANGELOG.md` in a pull request. Add one file in `changelog.d/` instead, named after the task, for
example `changelog.d/DASH-897.md`. Two pull requests then never change the same lines, so neither needs a rebase for
the changelog.

A fragment holds one or more sections. Each is a heading with one of the changelog's types (Added, Changed,
Deprecated, Removed, Fixed or Security) and its entries, written as they will read in the changelog:

```markdown
### Added
- **Changelog fragments (DASH-897):** each pull request adds a file in `changelog.d/` instead of changing the changelog.

### Fixed
- **A short title (DASH-900):** what changed for the reader, in one plain sentence.
```

Each entry starts with `- `, and a line under it starts with two spaces. Every security fix goes under Security.

- `python3 tools/changelog.py check` checks the fragments. It fails when a pull request changes `CHANGELOG.md`, unless
  it is the release, which also changes `VERSION`. The done-check runs it as the step `changelog`.
- `python3 tools/changelog.py preview` prints the Unreleased section as it will be, with the fragments joined in.
- At release, `python3 tools/changelog.py release X.Y.Z` joins the fragments into `CHANGELOG.md` and removes them.

The API changelog (`docs/help/developers/api-changelog.md`) is still changed directly. Each of its sections belongs to
the API version the same pull request sets, and other files link to those sections.
