# Tutorial Checks

The checks that the [code-not-found](https://github.com/code-not-found) tutorial repos share, as GitHub Actions.

## README check

Fails in two cases. The rules are at the top of each script.

- **The README is out of date:** the code or the versions (Maven, Spring Boot, Java, …) it shows no longer match the source code. See [`check_readme_code.py`](readme-check/check_readme_code.py).
- **[codenotfound.com](https://codenotfound.com) can't publish the tutorial:** it has no title, no row in the root README, a broken link, or no image on the site. See [`check_site.py`](readme-check/check_site.py).

**A new tutorial needs its image first.** Merge it in [codenotfound.com](https://github.com/code-not-found/codenotfound.com), then run the failed check again.

Use it in a workflow, after the checkout:

```yaml
steps:
  - uses: actions/checkout@v7
  - uses: code-not-found/tutorial-checks/readme-check@main
```

Run it locally, from the root of a tutorial repo, with this repo cloned next to it:

```bash
python ../tutorial-checks/readme-check/check_readme_code.py
python ../tutorial-checks/readme-check/check_site.py
```

## Changing a check

The tutorial repos use `main`, so a merged change applies to all of them at once. Before you merge, run the tests, and run the changed script on every tutorial repo that uses it.

```bash
python -I readme-check/tests/test_check_readme_code.py
python -I readme-check/tests/test_check_site.py
```

## License

[MIT](LICENSE)
