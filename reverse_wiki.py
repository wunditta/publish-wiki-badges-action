#!/usr/bin/env python3
"""Reverse update: copy pages edited online in the GitHub wiki back into the pages folder of the repository.

Meant for a workflow on the `gollum` event (a wiki page was created or edited online). Steps: clone the wiki,
stop if its last commit is from this action (our own publish - nothing to bring back), take the pages named in
the event (all pages on a manual run), turn the badges back into their tokens, map Home.md back to the file it
was made from, write the pages into the folder, commit them in the repository with the action's trailer and push;
finally mark the wiki with an empty commit carrying the trailer, so the next publish does not see a conflict.
Environment (set by action.yml):
  INPUT_PATH, INPUT_TOKEN, INPUT_BADGES, INPUT_WIKI_REPOSITORY   as for publish_wiki.py
  INPUT_COMMIT_MESSAGE  message of the commit in the repository
  GITHUB_EVENT_NAME, GITHUB_EVENT_PATH, GITHUB_WORKSPACE, GITHUB_REPOSITORY, GITHUB_OUTPUT   provided by GitHub Actions
Outputs: result=updated|unchanged|error. Every badge carries its token as written in the alt attribute, so the
reverse conversion restores the tokens exactly ([name], [a/b], [(a/b){}], [**name**](name.md)).
"""
import os, re, sys, json, html, shutil, subprocess, tempfile, pathlib, difflib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from publish_wiki import MARKER, BOT_NAME, BOT_MAIL, env, flag, output, fail, git

IMG = r'<img alt="(?P<alt>[^"]*)" src="(?:\./)?%s/[^"]+\.svg"[^>]*>'
LINK = r'<a href="\./(?P<page>[A-Za-z0-9_-]+)">%s</a>'


class Reverser(object):
    def __init__(self, badgedir, gap, gapcode):
        self.img = re.compile(IMG % re.escape(badgedir))
        plain = (IMG % re.escape(badgedir)).replace("(?P<alt>", "(?:")
        self.link = re.compile(LINK % (IMG % re.escape(badgedir)))
        self.runs = {g: re.compile("%s(?:%s%s)*" % (plain, re.escape(g), plain)) for g in (gap, gapcode)}
        self.gap, self.gapcode = gap, gapcode

    def tokens(self, text, gap):
        """every run of badge images separated by the gap becomes one token [a/b]"""
        run = self.runs[gap]

        def tok(m):
            alts = [html.unescape(a) for a in self.img.findall(m.group(0))]     # alt = the token part as written
            return "[%s]" % "/".join(alts)
        return run.sub(tok, text)

    def line(self, text):
        text = self.link.sub(lambda m: "[%s](%s.md)" % (html.unescape(m.group("alt")), m.group("page")), text)
        parts = re.split(r"(<code>.*?</code>)", text)
        for i in range(1, len(parts), 2):                     # converted code spans back to backticks
            inner = parts[i][6:-7]
            if self.img.search(inner):
                inner = self.tokens(inner, self.gapcode)
                parts[i] = "`" + html.unescape(inner) + "`"
        for i in range(0, len(parts), 2):
            parts[i] = self.tokens(parts[i], self.gap)
        return "".join(parts)

    def page(self, src):
        out, fence, table = [], False, False
        for line in src.split("\n"):
            if line.strip().startswith("```"):
                fence = not fence
            elif not fence:
                is_row = line.lstrip().startswith("|")
                if is_row and not table:                       # table header: the &nbsp; padding of badge columns
                    line = "|".join(re.sub(r"^\s*(?:&nbsp;)+|(?:&nbsp;)+\s*$", " ", c) if "&nbsp;" in c else c for c in line.split("|"))
                table = is_row
                line = self.line(line)
            out.append(line)
        return "\n".join(out)


def badge_settings(folder):
    """(badge folder name, gap between alternatives, gap inside code spans) from badges.json, defaults without one"""
    badgedir, gap = "badges", "&thinsp;"
    if folder:
        cfg = pathlib.Path(folder) / "badges.json"
        if cfg.is_file():
            try:
                sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
                from badges import load_config
                g = load_config(cfg).get("global", {})
                badgedir, gap = g.get("dir", badgedir), g.get("altGap", gap)
            except Exception as e:
                print("Note: badges.json not readable (%s), defaults used" % e)
    gapcode = "" if re.fullmatch(r"(\s|&(thinsp|nbsp|ensp|emsp|hairsp|#x?[0-9a-fA-F]+);)*", gap) else gap
    return badgedir, gap, gapcode


def normalized(src, badges, rev, work):
    """{page name: the repository page after a round trip through the badge conversion and back} - what the wiki page
    would read as if nobody had edited it; lines equal to this keep the repository's original wording"""
    out = {}
    tmp = work / "norm"
    shutil.copytree(src, tmp, ignore=shutil.ignore_patterns(".git"))
    if badges and (pathlib.Path(badges) / "badges.json").is_file():
        here = pathlib.Path(__file__).resolve().parent
        subprocess.run([sys.executable, "-I", str(here / "badges.py"), str(tmp), str(pathlib.Path(badges, "badges.json").resolve())],
                       text=True, stdout=subprocess.DEVNULL)
    for p in tmp.rglob("*.md"):
        out[p.relative_to(tmp).as_posix()] = rev.page(p.read_text(encoding="utf-8"))
    return out


def merge(original, norm, new):
    """new (the reversed wiki page) with every line that the round trip merely re-spelled taken from original"""
    o, n, w = original.split("\n"), norm.split("\n"), new.split("\n")
    if len(o) != len(n):
        return new
    out = []
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, n, w, autojunk=False).get_opcodes():
        out += o[i1:i2] if tag == "equal" else w[j1:j2]
    return "\n".join(out)


def event_pages():
    """page names from a gollum event payload, None when every page is meant (manual run, other events)"""
    if env("GITHUB_EVENT_NAME") != "gollum":
        return None
    path = env("GITHUB_EVENT_PATH")
    try:
        with open(path, encoding="utf-8") as f:
            pages = json.load(f).get("pages") or []
        return [p["page_name"] for p in pages if p.get("page_name")] or None
    except (OSError, ValueError, KeyError):
        return None




def home_source(src, workspace):
    """The file that becomes the wiki's start page Home.md, and its kind: a home.md of the pages folder (any letter case,
    "home"); else a readme.md there ("page"); else the first page of the folder ("page"); with no page at all the
    repository's root readme.md ("root"); (None, None) when there is nothing."""
    pages = sorted((p for p in src.glob("*.md") if p.is_file()), key=lambda p: p.name.lower())
    for p in pages:
        if p.name.lower() == "home.md":
            return p, "home"
    for p in pages:
        if p.name.lower() == "readme.md":
            return p, "page"
    if pages:
        return pages[0], "page"
    for p in sorted(workspace.glob("*.md"), key=lambda p: p.name.lower()):
        if p.name.lower() == "readme.md":
            return p, "root"
    return None, None



def home_target(src, workspace):
    """Where Home.md goes back to (the same rule as the publish, see home_source): (file, kind); a new Home.md with no
    source yet goes to pages/Home.md."""
    source, kind = home_source(src, workspace)
    if source is None:
        return src / "Home.md", None
    return source, kind


def main():
    workspace = pathlib.Path(env("GITHUB_WORKSPACE") or ".").resolve()
    src = workspace / env("INPUT_PATH", "docs")
    src.mkdir(parents=True, exist_ok=True)                 # a first-run import may create the pages folder
    token = env("INPUT_TOKEN")
    repo = env("INPUT_WIKI_REPOSITORY") or env("GITHUB_REPOSITORY")
    message = env("INPUT_COMMIT_MESSAGE") or "Update wiki pages from online edits"
    badgedir, gap, gapcode = badge_settings(env("INPUT_BADGES"))

    work = pathlib.Path(tempfile.mkdtemp(prefix="wiki-"))
    clone = work / "wiki"
    url = env("WIKI_CLONE_URL") or "https://x-access-token:%s@github.com/%s.wiki.git" % (token, repo)
    r = subprocess.run(["git", "clone", "--quiet", url, str(clone)], text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    if r.returncode != 0:
        fail("Could not clone the wiki of %s.\n%s" % (repo, r.stdout.replace(token or "\0", "***")))
    last = git(["log", "-1", "--format=%an%n%B"], clone, capture=True)
    if MARKER in last:
        print("The last wiki commit is this action's own publish - nothing to bring back")
        output("result", "unchanged")
        return

    wanted = event_pages()
    rev = Reverser(badgedir, gap, gapcode)
    norm = normalized(src, env("INPUT_BADGES"), rev, work)
    home_file, home_kind = home_target(src, workspace)
    back = None                                            # what links to Home were before the publish
    if home_kind == "root":
        back = "../" + home_file.name
    elif home_kind in ("home", "page") and home_file.name != "Home.md":
        back = home_file.name
    changed = []
    for page in sorted(clone.rglob("*.md")):
        rel = page.relative_to(clone)
        if rel.parts[0] == badgedir or (wanted is not None and rel.stem not in wanted):
            continue
        text = rev.page(page.read_text(encoding="utf-8"))
        if back:
            text = re.sub(r"(\]\()Home(?=[)#])", r"\1" + back, text)
        if rel.as_posix() == "Home.md":
            target, kind = home_file, home_kind
            if kind == "root":
                folder = src.relative_to(workspace).as_posix()
                names = set(p.stem for p in src.glob("*.md"))
                text = re.sub(r"(\]\()([A-Za-z0-9_-]+)(?=[)#])",
                              lambda m: "%s%s/%s.md" % (m.group(1), folder, m.group(2)) if m.group(2) in names else m.group(0), text)
        else:
            target, kind = src / rel, None
        if target.is_file():
            original = target.read_text(encoding="utf-8")
            key = target.relative_to(src).as_posix() if kind != "root" else None
            if key in norm:
                text = merge(original, norm[key], text)
            if original == text:
                continue
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")
        changed.append(str(target.relative_to(workspace)))
    if not changed:
        print("The pages in the repository already match the wiki")
        output("result", "unchanged")
    else:
        git(["config", "user.name", BOT_NAME], workspace)
        git(["config", "user.email", BOT_MAIL], workspace)
        git(["add", "--"] + changed, workspace)
        git(["commit", "--quiet", "-m", message, "-m", MARKER], workspace)
        git(["push", "--quiet"], workspace)
        print("Updated in the repository:\n  " + "\n  ".join(changed))
        output("result", "updated")
    # the wiki now counts as published: an empty commit with the trailer satisfies the edit guard of the next publish
    git(["config", "user.name", BOT_NAME], clone)
    git(["config", "user.email", BOT_MAIL], clone)
    git(["commit", "--quiet", "--allow-empty", "-m", "Online edits taken over into the repository", "-m", MARKER], clone)
    git(["push", "--quiet"], clone)


if __name__ == "__main__":
    main()
