#!/usr/bin/env python3
"""Publish a folder of Markdown pages to the repository's GitHub wiki.

Steps: clone the wiki repository, refuse if it was edited online since the last publish (unless forced),
replace its content with the pages of the source folder, optionally expand the badge shorthands (badges.py),
commit and push. Driven by environment variables (set by action.yml):
  INPUT_PATH            folder with the pages (default "wiki")
  INPUT_TOKEN           token that may push to the wiki repository
  INPUT_CHECK_EDITS     "true": fail if the wiki's last commit was not made by this action
  INPUT_FORCE           "true": publish even then (the online edits are overwritten)
  INPUT_BADGES          folder holding badges.json and the icon files; empty = no badge conversion
  INPUT_COMMIT_MESSAGE  commit message in the wiki repository
  INPUT_WIKI_REPOSITORY "owner/repo" whose wiki receives the pages (default: GITHUB_REPOSITORY)
  GITHUB_REPOSITORY, GITHUB_SHA, GITHUB_OUTPUT  provided by GitHub Actions
Outputs: published=true|false (successful runs); result=published|unchanged|conflict|error (conflict and error with a failed step).
"""
import os, re, sys, shutil, subprocess, tempfile, pathlib

MARKER = "Published-by: publish-wiki-badges-action"
BOT_NAME = "github-actions[bot]"
BOT_MAIL = "41898282+github-actions[bot]@users.noreply.github.com"
HERE = pathlib.Path(__file__).resolve().parent


def env(name, default=""):
    return os.environ.get(name, default).strip()


def flag(name):
    return env(name).lower() in ("1", "true", "yes", "on")


def output(name, value):
    path = env("GITHUB_OUTPUT")
    if path:
        with open(path, "a", encoding="utf-8") as f:
            f.write("%s=%s\n" % (name, value))


def fail(text, result="error"):
    output("result", result)
    print("::error::" + text.replace("\n", "%0A"))
    sys.exit(1)


def git(args, cwd, check=True, capture=False):
    r = subprocess.run(["git"] + args, cwd=cwd, text=True,
                       stdout=subprocess.PIPE if capture else None, stderr=subprocess.STDOUT if capture else None)
    if check and r.returncode != 0:
        fail("Git %s failed%s" % (" ".join(args), (":\n" + r.stdout) if capture and r.stdout else ""))
    return (r.stdout or "").strip() if capture else r.returncode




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



def main():
    src = pathlib.Path(env("INPUT_PATH", "wiki"))
    if not src.is_dir():
        fail("The pages folder \"%s\" does not exist" % src)
    token = env("INPUT_TOKEN")
    if not token:
        fail("No token: pass \"token: ${{ github.token }}\" (and give the job \"permissions: contents: write\")")
    repo = env("INPUT_WIKI_REPOSITORY") or env("GITHUB_REPOSITORY")
    badges = env("INPUT_BADGES")
    message = env("INPUT_COMMIT_MESSAGE") or ("Publish wiki from " + env("GITHUB_SHA")[:7])
    check = flag("INPUT_CHECK_EDITS")
    force = flag("INPUT_FORCE")

    work = pathlib.Path(tempfile.mkdtemp(prefix="wiki-"))
    clone = work / "wiki"
    url = env("WIKI_CLONE_URL") or "https://x-access-token:%s@github.com/%s.wiki.git" % (token, repo)   # WIKI_CLONE_URL: for local tests
    r = subprocess.run(["git", "clone", "--quiet", url, str(clone)], text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    if r.returncode != 0:
        out = r.stdout.replace(token, "***")
        fail("Could not clone the wiki of %s.\nThe wiki must exist: enable it under Settings > Features and create any first page on GitHub once.\n%s" % (repo, out))

    # the edit guard: the last wiki commit must be one of ours
    last = git(["log", "-1", "--format=%an <%ae>%n%ad%n%B"], clone, capture=True)
    author, date = last.split("\n")[0], last.split("\n")[1]
    ours = MARKER in last
    if not ours:
        if check and not force:
            fail("The wiki was changed online since the last publish (last commit by %s on %s), or it is the first time published.\n"
                 "Either copy the online changes into your markdown files in \"%s\" and push again, or run the workflow manually from here and tick 'Overwrite the wiki even...' checkbox." % (author, date, src), "conflict")
        print("Note: the last wiki commit by %s on %s is not from this action - overwriting (%s)" % (author, date, "force" if force else "check-edits off"))

    # replace the content
    for item in clone.iterdir():
        if item.name == ".git":
            continue
        shutil.rmtree(item) if item.is_dir() else item.unlink()
    shutil.copytree(src, clone, dirs_exist_ok=True, ignore=shutil.ignore_patterns(".git"))

    # the start page Home.md (see home_source); every other file is published as it is
    home = clone / "Home.md"
    source, kind = home_source(src, pathlib.Path(env("GITHUB_WORKSPACE") or "."))
    if kind in ("home", "page"):
        if source.name != "Home.md":                       # the file is renamed in the wiki, the links to it follow
            (clone / source.name).rename(home)
            stem = re.escape(source.stem)
            for page in clone.rglob("*.md"):
                text = page.read_text(encoding="utf-8")
                new = re.sub(r"(\]\()(?:\./)?%s(?:\.md)?(?=[)#])" % stem, r"\1Home", text, flags=re.I)
                if new != text:
                    page.write_text(new, encoding="utf-8")
            print("%s published as Home.md" % source.name)
    else:
        root_readme = source
        if kind == "root":
            text = root_readme.read_text(encoding="utf-8")
            # links into the pages folder become wiki links: ](docs/core.md#x) -> ](core#x)
            folder = src.as_posix().strip("/")
            text = re.sub(r"(\]\()(?:\./)?%s/([^)#\s]+?)(?:\.md)?(?=[)#])" % re.escape(folder), r"\1\2", text)
            home.write_text(text, encoding="utf-8")
            for page in clone.rglob("*.md"):                 # links from the pages to the root README become links to Home
                if page == home:
                    continue
                t = page.read_text(encoding="utf-8")
                n = re.sub(r"(\]\()\.\./README(?:\.md)?(?=[)#])", r"\1Home", t)
                if n != t:
                    page.write_text(n, encoding="utf-8")
            print("The pages folder is empty: the repository's %s published as Home.md" % root_readme.name)
        else:
            home.write_text("# Welcome to the %s wiki!\n" % repo.split("/")[-1], encoding="utf-8")
            print("No page and no README.md: a welcome page was generated as Home.md")

    # badges
    if badges:
        folder = pathlib.Path(badges)
        cfg = folder / "badges.json"
        if not cfg.is_file():
            fail("No badges.json in the badges folder \"%s\"" % folder)
        r = subprocess.run([sys.executable, "-I", str(HERE / "badges.py"), str(clone), str(cfg.resolve())], text=True)
        if r.returncode != 0:
            fail("Badge conversion failed")

    git(["config", "user.name", BOT_NAME], clone)
    git(["config", "user.email", BOT_MAIL], clone)
    git(["add", "-A"], clone)
    if git(["diff", "--cached", "--quiet"], clone, check=False) == 0:
        print("Wiki is up to date - nothing to publish")
        output("published", "false")
        output("result", "unchanged")
        return
    git(["commit", "--quiet", "-m", message, "-m", MARKER], clone)
    git(["push", "--quiet"], clone)
    changed = git(["show", "--stat", "--format=", "HEAD"], clone, capture=True)
    print("Published to https://github.com/%s/wiki\n%s" % (repo, changed))
    output("published", "true")
    output("result", "published")


if __name__ == "__main__":
    main()
