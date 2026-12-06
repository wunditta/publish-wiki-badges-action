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
    * All links are automatically converted to work on Github as intended (e.g. a link to a heading in another document in the same folder is normally written as `[text](file2.md#heading)`, which GitHub confusingly expects as `[text](../file2#heading)`).
    * Links from the repo (e.g. a link from the repo README.md to the wiki) has to be written as `[text](../../wiki/<page w/o md>#anchor)` (e.g. to starting page Home: `../../wiki/Home`)
2. If configured it also converts certain "text tokens" (e.g. a variable type written as '[string]') into graphical badges (SVG), which replace the text tokens.

## Setup

1. Do you already have pages in the wiki?
    * **No**: Enable the wiki of your repository:
      1. **Settings › General › Features › Wikis**: Create any first page on GitHub (this is mandatory as the wiki repository does not exist and cannot be written to until a page was created once).
      2. **Decide who may edit online**: Under the same setting, "Restrict editing to collaborators only" keeps strangers out.
    * **Yes**: If those pages should
      * **be kept** then you can initially convert the current wiki pages to markdown files in your repo, which you can sync and edit on your computer in the usual way. To do this remove the comment mark `#` for the line `# first-run:reverse` in the workflow and skip step 2.
      * **not be kept** then nothing to do now as by default the wiki is completely replaced with the first run.
2. **Put markdown files to GitHub**: Put all files in your repository on GitHub in one folder (can have subfolders). By default the workflow expects the folder `docs/`.
3. **Add the Workflow**: Copy the template `copy/workflows/wiki.yml` of this repository into your repository into folder `.github/workflows/`.
4. **Set Parameters**: Check and set at least these parameters (see details in [**Workflow Parameters**](#workflow-parameters)):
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
            description: "Overwrite the wiki (even if it was edited online)"
            type: boolean
            default: false
          reverse:
            description: "Revers wiki to markdown files into the pages folder"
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
              mode: guard                              # overwrite / guard / sync, see the top of this file
              path: docs                               # folder with the pages (default)
              force: ${{ inputs.force || false }}      # from the manual trigger; false on a push
              reverse: ${{ inputs.reverse || false }}  # from the manual trigger; false on a push
              # first-run: reverse                     # take over a wiki written online: its pages are imported into the folder once
              # badges: .github/wiki_badges            # folder with badges.json and the icons
    ```

5. **Badges (optional):** See [**Badges**](#badges). If you want this feature remove comment mark `#` for line `badges: ...`.
6. **First run:** You can either commit the markdown files to start the workflow or do it manually from the Actions tab ("Run workflow"). Note: As noted before, uncomment `first-run: reverse` if you want your current wiki to be the base, i.e. it is converted to markdown files in the specified folder. Otherwise, the **first run only** will overwrite the wiki, regardless of the mode.

## Resolving Conflicts

When a run fails, e.g. with mode `guard` and the wiki was changed online you can resolve by:
* **Forcefully write the markdown to the wiki**: Go to **Actions > Select the workflow on the left > Run Workflow (top right) > Check "Overwrite the wiki..."
* **Take over the wiki changes done online**: Go to **Actions > Select the workflow on the left > Run Workflow (top right) > Check "Overwrite the wiki..."

## Advanced Features

### Workflow Parameters

| Input | Default | Description |
|---|---|---|
| `path` | `docs` | Folder in the repository that holds the pages. |
| `mode` | `guard` | `overwrite`: online edits are overwritten. `guard`: fail when the wiki's last commit was not made by this action. `sync`: like `guard` on a push; on the `gollum` event the reverse update instead (see *Three modes*). All three templates run on `gollum` too, so an online edit is handled at once. |
| `first-run` | `publish` | What the first run does with a wiki this action never wrote to: `publish` replaces its content by the pages folder, `reverse` imports its pages into the pages folder and commits them. Ignored afterwards. |
| `badges` | disabled | Folder holding `badges.json` and the icon files, e.g. `.github/wiki_badges`. Empty: no conversion, the pages are published as they are. |
| `wiki-repository` | the current repository | `owner/repo` whose wiki receives the pages. See [**Publish to Other Repo**](#publish-to-other-repo). |
| `token` | `${{ github.token }}` | Token to publish in into another repository's wiki. See [**Publish to Other Repo**](#publish-to-other-repo). |

### Publish to Other Repo

1. Create or receive a GitHub token
2. Goto **Settings > Secrets and variables > Actions > New repository secret:
    * Name: WIKI_TOKEN
    * Secret: the token code
3. Edit the workflow and add the lines for `wiki-repository` (change values), `token`, and optionally `commit-message`

```yaml
        steps:
          - uses: actions/checkout@v5
    
          - uses: wunditta/publish-wiki-badges-action@v1
            with:
              mode: guard
              path: docs
              wiki-repository: <owner>/<other-repo>        # publish into another repository's wiki ...
              token: ${{ secrets.WIKI_TOKEN }}             # a personal access token with write access there
              commit-message: "Docs update"                # instead of "Publish wiki from <sha>"
```

### Outputs

| Output | Values |
|---|---|
| `published` | `true` when a commit was pushed, `false` when the wiki was already up to date. Set on successful runs only. |
| `result` to wiki | `published`, `unchanged`, `conflict` (the wiki was edited online), or `error` (anything else, details in log). |
| `result` from wiki | `updated` (pages were committed into the repository), `unchanged`, or `error` (anything else, details in log). |

### React to Failures

A failed step fails the job, and GitHub mails the person who triggered the run (**Profile Settings › Notifications › Actions**). To react in the workflow itself, give the step an `id` and test the result in a later step:

```yaml
        steps:
          - uses: actions/checkout@v5
    
          - id: wiki
            uses: wunditta/publish-wiki-badges-action@v1
            with:
              mode: guard                                  # overwrite / guard / sync
              path: docs                                   # folder with the pages (default)
              force: ${{ inputs.force || false }}          # from the manual trigger; false on a push
              # first-run: reverse                         # take over a wiki written online: its pages are imported into the folder once
              # badges: .github/wiki_badges                # folder with badges.json and icons

          - if: failure() && steps.wiki.outputs.result == 'conflict'
            run: echo "::warning::The wiki was edited online - copy the change into docs/ and push again."
```

# Badges

Basically text within squared brackets is treated as badge (including links). Although the function is generic, it was written for variable types in mind. Therefore, some special syntax is supported. Examples:

| You write | You get |
|---|---|
| `[str]`, `[num]`, `[bool]`, … | A badge with a definable name (only letters, digits, `_`, `.`, `-`). By default only listed names are recognized (setting `colors_per_badge`) and others are ignored. If you set `only_named_badges` to false, any text within [...] is converted to a badge. |
| `[str{}]`, `[str++]`, `[*num?]` | Decoration (characters which are not allowed as name (see above)) before or after a name are included in the badge: e.g. `str{}` for "table of strings", `str++` for whatever this is.<br>This can be changed with setting `strict_name_check: true`: the whole content between the brackets is the name: `[str{}]` is a different name as `[str]`. The special meaning of `/` and `( )` are then off. You need to list each name as separate entry in the color list. |
| `[str/num]` | Alternatives (separated by a slash `/`): Each part becomes each own badge with a tiny gap inbetween (can be set in `altGap`). This feature can be disabled with `strict_name_check: true`. |
| `[(str/tab){}]` | Group alternatives (combined by paranthesis `(..)`): This becomes only one badge `str/tab{}` colored according to the **last** listed item. This feature can be disabled with `strict_name_check: true`. |
| `` `f(x [num])` `` | Tokens inside `` `code spans` `` become badges too (configurable with `badgesInCodeSpans`) |
| `[core](core.md)`, `[*core*](core.md)`, `[**core**](core.md)`, `[***core***](core.md)`, `` [`core`](core.md) `` | Everything linking to another wiki page (i.e. another markdown file converted to a wiki page) **and** the displayed text is equal to the file name, is also converted to a badge with type `file`. (So, [go to the page readme.md](core.md) would not generate a badge). The label's emphasis is kept in the badge: italic, bold, bold italic (`_` spellings too), and monospace if in code spans. |

* A table column whose cells hold nothing but badges gets its header widened invisibly, so the column cannot squeeze the badges. This can be disabled by setting `tableMinWidth` to `false`.
* The badge images are written to `<wiki>/badges/` (`dir`) and referenced relatively, so they work on the wiki without any external service. Badge text is measured with Verdana's metrics; the font list in `font` should therefore start with Verdana.

## Installation

1. Create a folder, recommended is `.github/wiki_badges/`
2. Copy the template below into it as `badges.json`, you can also upload the file `copy/wiki_badges/badges.json` of this repo.
3. If you want to use icons copy them as SVG files into the same folder (an example, `module-icon.svg` shaped as a puzzle tile, is provided also in `copy/wiki_badges/`).
4. Customize parameters. They are all explained directly in `badges.json`.
5. (To try the conversion locally: `python3 badges.py <folder> badges.json` converts the pages of `<folder>` in place.)

## Badges.json

### How badges.json is organised

* **`global`**: Basic settings needed by the action. Those settings cannot be changed per type.
* **`defaults`**: Default settings for each badge. All those values can be changed per **type**..
* **`type_specs`**: This defines badge **types** and the type specific values (those defined in `defaults`). The first two types always exist:
  * `default`: for the standard tokens (`[name]`), and as fallback if nothing else applies
  * `file`: for page links to other wiki documents;
  * You can add your own types. A name belongs to the first type that lists it in `colors_per_badge`, so a type is simply a group of names with shared settings.
* **`colors_per_badge`**: Defines the background color per token (name). They are grouped by type as this also defines to which type a name belongs. So best to make the names unique. The names under `file` are other markdown/page names (without `.md`). A name with `""` or without an entry gets the background color of its type as defined in `type_specs` (key `color`).

### Custom Icons

* An icon is an SVG file stored in the same folder as `badges.json`.
* Shapes with `fill="currentColor"` (or `stroke="currentColor"`) take whatever color is defined in `icon.color`. Shapes in the SVG with other colors keep them. The simplest way to make an icon: draw it in any vector editor, export as SVG, open the file in a text editor, replace the `fill="#…"` of the shapes by `fill="currentColor"`. `module-icon.svg` in this repository is an example.
* Width and height attributes in the SVG are ignored, the icon is scaled to `icon.height` × global `height` and keeps its aspect ratio.
* Set the icon parameters in setting `icon`, which can be in `defaults` or per type in `type_specs`.

### Template

```json
{
    "//": "Keys starting with // are comments and are ignored. An empty string \"\" means: inherit. Trailing commas are tolerated.",

    "//global": "Settings for the page and between badges (cannot be set per type).",
    "global": {
        "dir": "badges",        "//": "Folder inside the wiki that receives the generated SVG files.",
        "align": "absmiddle",   "//": "Vertical alignment of a badge in the text line (<img align>): baseline, middle, absmiddle, absbottom, texttop, top, bottom.",
        "height": 14,           "//": "Height of a badge in px (GitHub's body text is 16 px); everything else scales with it.",
        "codeHeight": 14,       "//": "Height inside a code span (GitHub renders code at 85 %); set equal to height for one size everywhere.",
        "altGap": "&vert;",     "//": "Between alternatives ([str/num]). '&thinsp;' a thin space, '&vert;' is a pipe, or just /, etc.",
        "tableMinWidth": true,  "//": "A table column of badge-only cells is rendered very small and the badges shrink with it. True makes the column wider by adding some whitespace characters.",
        "only_named_badges": true,  "//": "True: a [name] becomes a badge only if the name is listed in colors_per_badge. False: every [name] becomes a badge (of type default or other if named there).",
        "strict_name_check": false, "//": "False: a name is letters, digits, or '_.-', other characters before/after are decoration and ignored for name check. True: everything between [ ] is the name as written."
    },

    "//defaults": "Settings every badge inherits; a type (type_specs) may override any of them.",
    "defaults": {
        "textColor": "#000000",
        "color": "#888888",       "//": "Background colour of a badge whose name has no entry in colors_per_badge.",
        "scale": 1,                  "//": "Size factor: the badge is height * scale (codeHeight * scale in code spans) high.",
        "shift": -0.05,              "//": "Fine positioning as a multiple of the height: positive moves the badge up, negative down.",
        "codeShift": -0.05,          "//": "The same inside code spans (default: shift).",
        "badgesInCodeSpans": true,   "//": "Tokens inside `code spans` become badges too (fenced code blocks never).",
        "font": "Verdana, DejaVu Sans, sans-serif",   "//": "Badge text is measured with Verdana's metrics.",
        "fontSize": 0.8,             "//": "Text size as a multiple of the badge height.",
        "baseline": 0.37,            "//": "Baseline below the badge centre as a multiple of the text size (centres the x-height).",
        "radius": 0.25,              "//": "Corner radius as a multiple of the height (0 = square corners).",
        "padding": 0.16,             "//": "Space between the badge edge and the text, as a multiple of the height.",
        "//icon": "name.SVG in same folder as this. rotate is in degrees. height, padding (left of the icon) and gap (between icon and text) as multiples of the badge height. color applies only if the SVG uses currentColor.",
        "icon": {
            "name": "",              "//": "Icons in same folder as this. Give 'name.ext' here.",
            "rotate": 0,             "//": "Rotation in degrees",
            "height": 0.84,          "//": "The height of the icon (relative to global 'height')",
            "padding": 0.2,          "//": "The empty space left of the icon.",
            "gap": 0.12,             "//": "Distance between the icon and the text.",
            "color": "",             "//": "The fallback color is nothing else spec."
        }
    },

    "//type_specs": "Badge types. 'default' is for normal tokens [name], 'file' for page links [**name**](name.md). Add your own types (applied to the token names defined in 'colors_per_badge'). You can use any setting from 'defaults'.",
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

    "//colors_per_badge": "Background colour per badge name, grouped by type. The name should be unique as they define the group and the basic settings as defined in 'type_specs'.",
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

# Good to know

* The wiki's sidebar and footer are ordinary pages: `_Sidebar.md` and `_Footer.md` in the pages folder.
* GitHub's wiki table of contents lists every heading of a page; keep the heading count in mind when writing.
* Publishing into the wiki of *another* repository needs a token with write access there (`token` and `wiki-repository`).

# License

GPL-3.0-or-later. Copyright wunditta.

Repository: https://github.com/wunditta/publish-wiki-badges-action