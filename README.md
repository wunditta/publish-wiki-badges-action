# Publish Wiki with Badges

A GitHub Action that publishes a folder with Markdown files from your repository to the repository's wiki. It has three modes, either publish to wiki and ignore edits there, or publish refuses to overwrite an edited wiki page, or even reverse the process, i.e. convert the changed wiki pages back to the corresponding markdown files. As an optional feature it can also convert certain text tokens like `[str]` or `[**core**](core.md)` into small graphical inline badges.

No dependencies: it runs Python 3 and git, both present on every GitHub runner.

## What it does

You store the markdown files, which should be converted to the wiki into one folder of your choice (default is `docs/`). Whenever a document in that folder change, or a wiki page is edited, the workflow triggers.

1. Depending on the set `mode` the following happens:
    * **Overwrite**: Regardless which side changed, the markdown files in the repo are converted and overwrite the wiki pages, i.e. a change on a wiki page is reversed within a minute.
    * **Guard** (safest): Checks if the wiki's last commit was made by this action.
      * If yes (i.e. wiki was not changed), the markdown files in the folder are converted to the wiki pages.
      * If not (i.e. someone edited the wiki in the meantime), the action fails (with naming who and when did it). You can then decide how to proceed. See [**Resolving Conflicts**](#resolving-conflicts).
    * **Sync**: Does the same check as above and
      * if wiki was not edited, the markdown files overwrite the wiki pages (as above),
      * otherwise the wiki pages are converted back and stored as markdown files in the folder.
    * All files/pages replace all pages/files always (so there is never a mix from different sources).
    * The wiki landing page on GitHub has to be "Home" (case sensitive). This page will be created from markdown files in the following order:<br>`Home.md` (any case) **>>** `Readme.md` (any case) **>>** First file in folder **>>** `Readme.md` in the repo root (any case) **>>** A dummy welcome page.
    * For all other files, their filenames become the page name.
    * All links are automatically converted to work on Github as intended (e.g. a link to a heading in another document in the same folder is normally written as `[text](file2.md#heading)`, which GitHub confusingly expects as `[text](../file2#heading)`)
2. If configured it also converts certain "text tokens" (e.g. a variable type written as '[string]') into graphical badges (SVG), which replace the text tokens.

## Setup

### Step by Step

1. Do you already have pages in the wiki?
    * **No**: Enable the wiki of your repository:
      1. **Settings › General › Features › Wikis**: Create any first page on GitHub (this is mandatory as the wiki repository does not exist and cannot be written to until a page was created once).
      2. **Decide who may edit online**: Under the same setting, "Restrict editing to collaborators only" keeps strangers out.
    * **Yes**: If those pages should
      * **be kept** then you can initially convert the current wiki pages to markdown files in your repo, which you can sync and edit on your computer in the usual way. To do this remove the comment mark `#` for the line `# first-run:reverse` in the workflow and skip step 2.
      * **not be kept** then nothing to do now as by default the wiki is completely replaced with the first run.
2. **Put markdown files to GitHub**: Put all files in your repository on GitHub in one folder (can have subfolders). By default the workflow expects the folder `docs/`.
3. **Add the Workflow**: Copy the template `copy/workflows/wiki.yml` of this repository into your repository into folder `.github/workflows/`.
4. **Set Parameters**: Check and set at least these parameters (see details in [**Workflow Parameters](#workflow-parameters)):
    * **`path`**: Set the path to the subfolder in your repo where the markdown files are
    * **`mode`**: Again a short overview:

    | Mode | Trigger | Wiki Unchanged | Wiki Changed
    |---|---|---|---|
    | `overwrite` | Repo or Wiki changed | Repo => Wiki | Repo => Wiki
    | `guard` (default) | Repo or Wiki changed | Repo => Wiki | Stop
    | `sync` | Repo or Wiki changed | Repo => Wiki | Wiki => Repo
    
    The template:

    ```yaml
    name: Publish wiki
    
    on:
      push:
        branches: [main]
        paths:                            # run only when something relevant changed
          - "**/*.md"                     # any Markdown file in any folder
          - ".github/wiki_badges/**"      # badges.json and the icon files
          - ".github/workflows/*.yml"
      gollum:                             # a wiki page was created or edited online
      workflow_dispatch:                  # manual start from the Actions tab ("Run workflow")
        inputs:
          force:
            description: "Overwrite the wiki even if it was edited online (mode guard and sync)"
            type: boolean
            default: false
    
    permissions:
      contents: write                     # the default token may push to the wiki
    
    concurrency:                          # never two runs at the same time
      group: wiki
      cancel-in-progress: false
    
    jobs:
      wiki:
        runs-on: ubuntu-latest
        steps:
          - uses: actions/checkout@v5
    
          - uses: wunditta/publish-wiki-badges-action@v1
            with:
              mode: guard                              # overwrite / guard / sync
              path: docs                               # folder with the pages (default)
              force: ${{ inputs.force || false }}      # from the manual trigger; false on a push
              # first-run: reverse                     # take over a wiki written online: its pages are imported into the folder once
              # badges: .github/wiki_badges              # folder with badges.json and the icons; remove this line to publish without badges
    ```

5. **Badges (optional):** See [**Badges**](#badges). If you want this feature remove comment mark `#` for line `badges: ...`.
6. **First run:** You can either commit the markdown files to start the workflow or do it manually from the Actions tab ("Run workflow"). Note: As noted before uncomment `first-run: reverse` if you want your current wiki to be the base, i.e. it is converted to markdown files in the specified folder. Otherwise the **first run only** will always overwrite the wiki, regardless of the mode.

### Workflow Parameters

| Input | Default | Description |
|---|---|---|
| `path` | `docs` | Folder in the repository that holds the pages. |
| `mode` | `guard` | `overwrite`: online edits are overwritten. `guard`: fail when the wiki's last commit was not made by this action. `sync`: like `guard` on a push; on the `gollum` event the reverse update instead (see *Three modes*). All three templates run on `gollum` too, so an online edit is handled at once. |
| `first-run` | `publish` | What the first run does with a wiki this action never wrote to: `publish` replaces its content by the pages folder, `reverse` imports its pages into the pages folder and commits them. Ignored afterwards. |
| `badges` | disabled | Folder holding `badges.json` and the icon files, e.g. `.github/wiki_badges`. Empty: no conversion, the pages are published as they are. |
| `wiki-repository` | the current repository | `owner/repo` whose wiki receives the pages. See [**Publish to Other Repo**](#publish-to-other-repo). |
| `token` | `${{ github.token }}` | Token to publish in into another repository's wiki. See [**Publish to Other Repo**](#publish-to-other-repo). |

## Outputs and failures

| Output | Values |
|---|---|
| `published` | `true` when a commit was pushed, `false` when the wiki was already up to date. Set on successful runs only. |
| `result` | `published`, `unchanged`, or — when the step failed — `conflict` (the wiki was edited online, see step 7) or `error` (anything else, the log says what). |

For a reverse update (mode `sync` on the `gollum` event): `result` is `updated` (pages were committed into the repository), `unchanged` or `error`; `published` is not set.

A failed step fails the job, and GitHub mails the person who triggered the run (profile Settings › Notifications › Actions). To react in the workflow itself, give the step an `id` and test the result in a later step:

```yaml
      - id: wiki
        uses: wunditta/publish-wiki-badges-action@v1
        with:
          badges: .github/wiki_badges

      - if: failure() && steps.wiki.outputs.result == 'conflict'
        run: echo "::warning::The wiki was edited online - copy the change into docs/ and push again."
```

## Three modes

* **overwrite** - the wiki is a copy of your pages folder, nothing else. An edit made online is overwritten by the next publish without a word. For wikis nobody edits online.
* **guard** (default) - the same, but an online edit blocks the next publish (the run fails and names the editor and the date) until you copy the change into your pages folder by hand. `force` publishes anyway. A wiki without any commit of this action is treated as never published: the first run replaces it without asking.
* **sync** - both directions in one workflow: a push publishes; a page edited online (`gollum` event) is copied back into the pages folder and committed. The action clones the wiki, takes the pages the event names (every page on a manual run), turns the badges back into their tokens and writes the pages into the pages folder: a badge becomes `[name]`, alternatives `[a/b]`, a grouped badge `[(a/b){}]`, a page badge `[**name**](name.md)`; `Home.md` goes back to the file it was made from (`Home.md`, `README.md` of the pages folder, or the repository's `README.md`). Lines the edit did not touch keep your wording, and every token comes back as written, since the badges carry it in their `alt` attribute. The pages are committed as `github-actions[bot]` with the action's trailer and pushed; then the wiki gets an empty commit with the trailer, so the next publish passes the edit guard (and republishes the page from the repository, which normally changes nothing). A `gollum` run right after the action's own publish finds nothing to bring back and ends with `unchanged`. The reverse commit is pushed with the workflow's own token, and GitHub starts no workflow for such a push, so it does not trigger a publish - none is needed, wiki and repository already agree. The concurrency group `wiki` keeps a publish and a reverse update from running at the same time. What the rendering cannot tell apart comes back best effort: two tokens standing directly next to each other in a code span become one token with alternatives.

## Resolving Conflicts

7. **When a run fails with "the wiki was changed online"** (mode `guard`): look at the wiki's history, copy the change into your pages folder, commit and push. Only if the online change should really be dropped, run the workflow manually with *force*.


# Badges

Basically text within squared brackets is treated as page (including links). Although the function is generic, it allows some variations as it was written for variable types in mind. Examples:

| You write | You get |
|---|---|
| `[str]`, `[num]`, `[bool]`, … | A badge per name; the name must be listed in `colors_per_badge` (unless `only_named_badges` is false), anything else is left as text |
| `[str{}]`, `[str++]`, `[*num?]` | Decoration: characters that cannot be part of a name (anything but letters, digits, `_` `.` `-`) before or after it are kept in the badge text and ignored for the color — `str{}` for "table of strings", `str++` for whatever this is |
| `[str/num]` | Alternatives: one badge each, `altGap` between them |
| `[(str/tab){}]` | A group: treated as one badge `str/tab{}` colored like its last item (reading "a table whose items are strings or tables") |
| `` `f(x [num])` `` | Tokens inside code spans become badges too (if `badgesInCodeSpans`) |
| `[core](core.md)`, `[*core*](core.md)`, `[**core**](core.md)`, `[***core***](core.md)`, `` [`core`](core.md) `` | Everything linking to another wiki page (i.e. another markdown file converted to a wiki page) and the displayed text is equal to the file name is treated as type `file`. (So, [go to the page core](core.md) would not generate a badge). The label's emphasis is kept in the badge: italic, bold, bold italic (`_` spellings too), monospace for the code form. |

Every badge image carries the token as written in its `alt` attribute (`**core**`, `(str/tab){}`), which is what the reverse update reads; it is only shown when an image fails to load.

With `strict_name_check: true` the whole content between the brackets is the name as written: `[str{}]` is a badge only if `str{}` itself is listed. The special meaning of `/` and `( )` are then off.

A table column whose cells hold nothing but badges gets its header widened invisibly, so the column cannot squeeze the badges (`tableMinWidth`). The badge images are written to `<wiki>/badges/` (`dir`) and referenced relatively, so they work on the wiki without any external service. Badge text is measured with Verdana's metrics; the font list in `font` should therefore start with Verdana.

## Installation

1. Create a folder, recommended is `.github/wiki_badges/`
2. Copy the template below into it as `badges.json`. See below for how to configure.
3. If you want to use icons copy them as SVG files into the same folder (an example `module-icon.svg` shaped as a puzzle tile is provided).

## Badges.json

### How badges.json is organised

* **`global`** — what acts on the page or between badges: the SVG folder, alignment, the two heights in pixels (an `<img>` in the wiki can only be sized in pixels; GitHub's body text is 16 px and code 85 % of it, hence `codeHeight`), font, corner radius, padding, the gap between alternatives (`altGap`; inside code spans a gap that is only white space is dropped, because monospace would show it as a full space — `&vert;` or `/` are visible alternatives), the table guard, `only_named_badges` and `strict_name_check`.
* **`defaults`** — what every badge inherits: text color, fallback background color, `scale`, the vertical fine positioning `shift`/`codeShift`, whether tokens in code spans are converted, and the icon.
* **`type_specs`** — badge *types*. `default` (the `[name]` tokens) and `file` (the page links) always exist; any other key is a type of your own. A type may override any key of `defaults`; `""` inherits. A name belongs to the first type that lists it in `colors_per_badge`, so a type is simply a group of names with shared settings — there is no marker in the token.
* **`colors_per_badge`** — the background color per name, grouped by type; under `file` the names are page names. A name with `""` or without an entry gets the type's `color`.

Keys starting with `//` are comments; trailing commas are tolerated.

### Custom Icons

* An icon is an SVG file next to `badges.json`, referenced there as `icon.name` within `defaults` or for a specific type.
* Shapes with `fill="currentColor"` (or `stroke="currentColor"`) take whatever is defined `icon.color`, falling back to the badge's `textColor`. Shapes with any other colors keep them. The simplest way to make an icon: draw it in any vector editor, export as SVG, open the file in a text editor, replace the `fill="#…"` of the shapes by `fill="currentColor"`. `module-icon.svg` in this repository is such a file.
* The space left of the icon is `icon.padding`, between icon and text `icon.gap`, both as multiples of the badge height.
* Width and height attributes are ignored, the icon is scaled to `icon.height` × badge height. It keeps its aspect ratio and is rotated by `icon.rotate` degrees around its centre.

### Template

Copy this to `.github/wiki_badges/badges.json` and adjust names and colors (the folder holds everything the badges need: the json and the icon files). The folder `copy/wiki_badges/` in this repository holds this file and the icon it names (`module-icon.svg`) ready to be copied into your `.github/`.

```json
{
    "//": "Keys starting with // are comments and are ignored. An empty string \"\" means: inherit. Trailing commas are tolerated.",

    "//global": "Settings for the page and between badges (cannot be set per type).",
    "global": {
        "//dir": "Folder inside the wiki that receives the generated SVG files.",
        "dir": "badges",
        "//align": "Vertical alignment of a badge in the text line (<img align>): baseline, middle, absmiddle, absbottom, texttop, top, bottom.",
        "align": "absmiddle",
        "//height": "Height of a badge in px (GitHub's body text is 16 px); everything else scales with it.",
        "height": 16,
        "//codeHeight": "Height inside a code span (GitHub renders code at 85 %); set equal to height for one size everywhere.",
        "codeHeight": 16,
        "font": "Verdana, DejaVu Sans, sans-serif",
        "//fontSize": "Text size as a multiple of the badge height.",
        "fontSize": 0.8,
        "//baseline": "Baseline below the badge centre as a multiple of the text size (centres the x-height).",
        "baseline": 0.37,
        "//radius": "Corner radius as a multiple of the height (0 = square corners).",
        "radius": 0.25,
        "//padding": "Space between the badge edge and the text, as a multiple of the height.",
        "padding": 0.16,
        "//altGap": "Between the badges of alternatives ([str/num]); a gap that is only white space is dropped inside code spans (monospace would show it as a full space). &vert; or / are visible alternatives.",
        "altGap": "&thinsp;",
        "//tableMinWidth": "A table column of badge-only cells gets its header widened so the column cannot shrink the images.",
        "tableMinWidth": true,
        "//only_named_badges": "true: a [name] becomes a badge only if the name is listed in colors_per_badge. false: every [name] becomes a badge (of type default or other if named there).",
        "only_named_badges": true,
        "//strict_name_check": "false: a name is letters, digits, _ . -; other characters before/after it are decoration kept in the badge text ([str++] is a str badge reading str++), / separates alternatives, (...) groups them. true: everything between [ ] is the name as written, / and () have no meaning, so str{} must be listed itself.",
        "strict_name_check": false
    },

    "//defaults": "Settings every badge inherits; a type (type_specs) may override any of them.",
    "defaults": {
        "textColor": "#000000",
        "//color": "Background colour of a badge whose name has no entry in colors_per_badge.",
        "color": "#888888",
        "//scale": "Size factor: the badge is height * scale (codeHeight * scale in code spans) high.",
        "scale": 1,
        "//shift": "Fine positioning as a multiple of the height: positive moves the badge up, negative down.",
        "shift": -0.05,
        "//codeShift": "The same inside code spans (default: shift).",
        "codeShift": -0.05,
        "//badgesInCodeSpans": "Tokens inside `code spans` become badges too (fenced code blocks never).",
        "badgesInCodeSpans": true,
        "//icon": "SVG file next to this json (empty double quotes = no icon), see README. rotate in degrees; height, padding (left of the icon) and gap (between icon and text) as multiples of the badge height; color applies only if the SVG uses currentColor.",
        "icon": {
            "name": "",
            "rotate": 0,
            "height": 0.84,
            "padding": 0.2,
            "gap": 0.12,
            "color": ""
        }
    },

    "//type_specs": "Badge types. 'default' ([name] tokens) and 'file' (page links [**name**](name.md)) always exist; add any other type as a group of names with their own settings. A name belongs to the first type that lists it in colors_per_badge.",
    "type_specs": {
        "default": {
        },
        "file": {
            "scale": 1.2,
            "shift": 0.05,
            "color": "#ececec",
            "icon": {
                "name": "module-icon.svg",
                "color": "#e5cc4c"
            }
        }
    },

    "//colors_per_badge": "Background colour per badge name, grouped by type. Names under 'file' are page names.",
    "colors_per_badge": {
        "default": {
            "name":  "#ececec",
        },
        "file": {
            "name": "#666666"
        }
    }
}
```

To try the conversion locally: `python3 badges.py <folder> badges.json` converts the pages of `<folder>` in place (work on a copy).

# Good to know

* The wiki's sidebar and footer are ordinary pages: `_Sidebar.md` and `_Footer.md` in the pages folder.
* GitHub's wiki table of contents lists every heading of a page; keep the heading count in mind when writing.
* Publishing into the wiki of *another* repository needs a token with write access there (`token` and `wiki-repository`).

# License

GPL-3.0-or-later. Copyright wunditta.

Repository: https://github.com/wunditta/publish-wiki-badges-action