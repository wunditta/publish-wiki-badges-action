# Changelog

Format: [Keep a Changelog](https://keepachangelog.com), versions: [Semantic Versioning](https://semver.org).

## [Unreleased]

## [v1.1.0] - 2026-12-01

### Added

- Reverse update (optional, input `reverse: true`, template `copy/workflows/wiki_reverse.yml` on the `gollum` event): the pages edited online are copied back into the pages folder, badges turned back into their tokens exactly as written (`[a/b]`, `[(a/b){}]`, `[**name**](name.md)`), lines the edit did not touch keep the repository's wording, `Home.md` goes back to the file it was made from; committed as `github-actions[bot]` with the action's trailer; the wiki gets an empty commit with the trailer, so the next publish passes the edit guard. A run after the action's own publish does nothing. Result `updated` / `unchanged`

### Changed

- Page-link badges keep the label's emphasis: `[*name*](name.md)` italic, `[**name**](name.md)` bold, `[***name***](name.md)` bold italic (`_` spellings too), rendered in the badge text; the code form `` [`name`](name.md) `` renders the label in a monospace font
- Every badge carries the token as written in its `alt` attribute (`**core**`, `` `name` ``, `(str/num){}`), so the reverse update restores every token exactly
- When the repository's root `README.md` becomes `Home.md`, links from the pages to `../README.md` are rewritten to `Home` as well
- The wiki's start page (`Home.md`) is taken from the first of: `Home.md` in the pages folder; `README.md` in the pages folder (renamed, links to it rewritten; a `README.md` next to an existing `Home.md` is not published, the log says so); the repository's root `README.md` (links into the pages folder rewritten to wiki links); otherwise a generated page "Welcome to the <repository> wiki!"

## [v1.0.0] - 2026-11-14

### First release

- Publishes a folder of Markdown pages to the repository wiki: clone, replace, commit as `github-actions[bot]`, push
- Edit guard: fails when the wiki was edited online since the last publish; `force` overrides (needed once for the first publish)
- Badges from a `badges.json` folder
  - type tokens `[str]`, `[str{}]`, `[str/num]`, `[(str/tab){}]`, page badges for links to existing pages
  - types with their own settings, icons from SVG files, strict or lenient name matching
- Inputs `path`, `token`, `check-edits`, `force`, `badges`, `commit-message`, `wiki-repository`
- Outputs `published`, `result` (`published` / `unchanged` / `conflict` / `error`)
- Template files under `copy/`: `badges.json`, `module-icon.svg`, `wiki_badges.yml`
- `README.md` in the pages folder is published as `Home.md`, the wiki's start page
  - unless a `Home.md` exists as well; links to it are rewritten
- The example workflow uses `actions/checkout@v5` (Node 24)
