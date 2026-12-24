"""Check that codenotfound.com can publish the tutorials of this repo.

The site turns the README.md of each tutorial into a blog article, with tools/sync_tutorials.py in
https://github.com/code-not-found/codenotfound.com. This check fails on what would stop the build
of the site, or publish an incomplete article:

* The root README.md and each tutorial README.md start with a "# title".
* Each tutorial has a row in a table of the root README.md, "| [title](folder/README.md) | what you
  will learn |", and each row has a tutorial.
* The relative links and images in these READMEs point to a file or folder in this repo. Links in
  code blocks, and the #anchor of a link, are not checked.
* Each tutorial has an image on the main branch of the site: assets/img/tutorials/<folder>.svg.
  Merge the image first, then run this check again.

Set GITHUB_TOKEN to avoid the low rate limit of the GitHub API for anonymous requests.

Usage: python check_site.py [repository root]
"""

import json
import os
import pathlib
import re
import sys
import time
import urllib.request

IMAGES = "https://api.github.com/repos/code-not-found/codenotfound.com/contents/assets/img/tutorials?ref=main"

# The same patterns as tools/sync_tutorials.py of the site: change them together
TITLE = re.compile(r"# (.+)\n")
ROW = re.compile(r"^\| \[[^]]+\]\(([^)/]+)/README\.md\) \| (.+?) \|$", re.MULTILINE)
FENCE = re.compile(r"^```.*?^```[ \t]*$", re.DOTALL | re.MULTILINE)
LINK = re.compile(r"!?\[(?:[^][]|\[[^]]*\])*\]\(([^)\s]+)\)")
NOT_RELATIVE = re.compile(r"[a-z]+:|#|/")


def site_images():
    """The names of the images on the site, without .svg."""
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "tutorial-checks"}
    if os.environ.get("GITHUB_TOKEN"):
        headers["Authorization"] = f"Bearer {os.environ['GITHUB_TOKEN']}"
    for attempt in range(3):
        time.sleep(5 * attempt)
        try:
            request = urllib.request.Request(IMAGES, headers=headers)
            with urllib.request.urlopen(request, timeout=30) as response:
                files = json.load(response)
            return {file["name"][:-len(".svg")] for file in files if file["name"].endswith(".svg")}
        except OSError as problem:
            error = problem
    sys.exit(f"Cannot read the images of the site: {error}")


def check_readme(readme, root):
    where = readme.relative_to(root).as_posix()
    text = readme.read_text(encoding="utf-8")
    problems = []
    if not TITLE.match(text):
        problems.append(f"{where}:1: the first line must be a '# title'")
    # Blank out the code blocks, but keep their line breaks for the line numbers
    prose = FENCE.sub(lambda block: "\n" * block.group().count("\n"), text)
    for link in LINK.finditer(prose):
        target = link.group(1)
        if NOT_RELATIVE.match(target):
            continue
        path = (readme.parent / target.partition("#")[0]).resolve()
        if not path.exists() or not path.is_relative_to(root):
            line = prose.count("\n", 0, link.start()) + 1
            problems.append(f"{where}:{line}: {target} is not a file or folder in this repo")
    return problems


def check(root, images):
    root = pathlib.Path(root).resolve()
    tutorials = sorted(readme.parent.name for readme in root.glob("*/README.md"))
    rows = [module for module, _ in ROW.findall((root / "README.md").read_text(encoding="utf-8"))]
    problems = check_readme(root / "README.md", root)
    for name in tutorials:
        problems += check_readme(root / name / "README.md", root)
        if name not in rows:
            problems.append(f"README.md: no row for {name} in the table of tutorials: "
                            f"| [title]({name}/README.md) | what you will learn |")
        if name not in images:
            problems.append(f"{name}: no image on codenotfound.com. Merge "
                            f"assets/img/tutorials/{name}.svg there first, then run this check again")
    for name in rows:
        if name not in tutorials:
            problems.append(f"README.md: the table lists {name}, but {name}/README.md doesn't exist")
    return tutorials, problems


def main():
    tutorials, problems = check(sys.argv[1] if len(sys.argv) > 1 else ".", site_images())
    for problem in problems:
        print(problem)
    print(f"Checked {len(tutorials)} tutorials for codenotfound.com: {len(problems)} problem(s).")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
