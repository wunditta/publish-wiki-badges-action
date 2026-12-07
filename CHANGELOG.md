# Changelog

Format: [Keep a Changelog](https://keepachangelog.com), versions: [Semantic Versioning](https://semver.org).

## [Unreleased]

## [v1.2.0] - 2026-12-07

### Added

- Input `mode`: `overwrite` (online edits are overwritten), `guard` (default: an online edit blocks the publish), `sync` (publish on a push, reverse update on the `gollum` event - one workflow for both directions)
- Input `first-run`: `reverse` imports a wiki written online into the pages folder on the first run (the folder is created when missing); `publish` (default) replaces the wiki
- Template `copy/workflows/wiki.yml` for all three modes (the `mode` line decides); its `paths` filter runs on any Markdown file, and it runs on the `gollum` event, so an online edit is overwritten, reported or brought back at once

### Fixed

- Badges with an icon were invalid SVG when the icon file carried `<metadata>` (an editor's content credentials) and showed as their alt text; metadata, comments, title and description of an icon are dropped when it is inlined

### Changed

- `font`, `fontSize`, `baseline`, `radius` and `padding` belong to `defaults` and can be set per type in `type_specs` (their old place in `global` is still read)
- The default pages folder is `docs` (was `wiki`)
- The first publish into a wiki this action never wrote to needs no `force`: the wiki is replaced without a word (an online edit is only one after a publish)
- `check-edits` is deprecated in favour of `mode` (still read); `reverse` is the manual reverse update (a checkbox of the manual run in the template) for mode `guard`

### Removed

- Templates `copy/workflows/wiki_badges.yml` and `wiki_reverse.yml` (`wiki.yml` with its `mode` line replaces them)

## [v1.1.1] - 2026-12-01

### Changed

- The start page `Home.md` is the first of: a `home.md` in the pages folder (any letter case); a `readme.md` there (any letter case); the first page of the folder; with no page at all the repository's root `readme.md`; otherwise a generated page. The chosen file is renamed to `Home.md` and the links to it are rewritten; every other file is published as it is (a `README.md` next to a `Home.md` stays a page). The reverse update maps `Home.md` back by the same rule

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
