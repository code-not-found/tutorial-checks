"""Tests for readme-check/check_site.py. Run after every change to it:

    python -I readme-check/tests/test_check_site.py
"""

import pathlib
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).parents[1]))
from check_site import check

ROOT_README = """# Demo Tutorials

| Tutorial | What you will learn |
| --- | --- |
| [Demo Hello World](demo-hello-world/README.md) | Say `hello` |
"""
README = """# Demo Hello World

See the [pom](pom.xml), the [folder](src), [all tutorials](../README.md#demo), [below](#run-it)
and [Spring](https://spring.io).

```text
[not a link](missing.txt)
```
"""


def problems(root_readme=ROOT_README, readme=README, images=("demo-hello-world",)):
    with tempfile.TemporaryDirectory() as root:
        tutorial = pathlib.Path(root, "demo-hello-world")
        (tutorial / "src").mkdir(parents=True)
        (tutorial / "pom.xml").write_text("<project/>", encoding="utf-8")
        (tutorial / "README.md").write_text(readme, encoding="utf-8")
        pathlib.Path(root, "README.md").write_text(root_readme, encoding="utf-8")
        return check(root, set(images))[1]


class CheckSiteTest(unittest.TestCase):

    def test_a_complete_tutorial_passes(self):
        self.assertEqual([], problems())

    def test_a_tutorial_without_an_image_fails(self):
        found = problems(images=["demo"])
        self.assertEqual(1, len(found), found)
        self.assertIn("demo-hello-world: no image on codenotfound.com", found[0])

    def test_a_tutorial_without_a_row_fails(self):
        found = problems(root_readme="# Demo Tutorials\n")
        self.assertEqual(1, len(found), found)
        self.assertIn("no row for demo-hello-world", found[0])

    def test_a_row_without_a_tutorial_fails(self):
        found = problems(root_readme=ROOT_README + "| [Gone](demo-gone/README.md) | Nothing |\n")
        self.assertIn("README.md: the table lists demo-gone, but demo-gone/README.md doesn't exist",
                      found)

    def test_a_readme_without_a_title_fails(self):
        self.assertEqual(["demo-hello-world/README.md:1: the first line must be a '# title'"],
                         problems(readme="Demo\n"))

    def test_a_broken_link_or_image_fails(self):
        found = problems(readme=README + "\n[code](src/Gone.java)\n![diagram](gone.png)\n")
        self.assertEqual(
            ["demo-hello-world/README.md:10: src/Gone.java is not a file or folder in this repo",
             "demo-hello-world/README.md:11: gone.png is not a file or folder in this repo"], found)

    def test_a_link_out_of_the_repo_fails(self):
        self.assertEqual(["demo-hello-world/README.md:3: ../.. is not a file or folder in this repo"],
                         problems(readme="# Demo\n\n[up](../..)\n"))


if __name__ == "__main__":
    unittest.main()
