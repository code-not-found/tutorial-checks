# Tutorial Checks

The checks that the [code-not-found](https://github.com/code-not-found) tutorial repos share, as GitHub Actions.

## README check

Fails when the code or the versions (Maven, Spring Boot, Java, …) shown in a tutorial README no longer match the source code. The rules are at the top of [`check_readme_code.py`](readme-check/check_readme_code.py).

Use it in a workflow, after the checkout:

```yaml
steps:
  - uses: actions/checkout@v7
  - uses: code-not-found/tutorial-checks/readme-check@main
```

Run it locally, from the root of a tutorial repo, with this repo cloned next to it:

```bash
python ../tutorial-checks/readme-check/check_readme_code.py
```

## Changing a check

The tutorial repos use `main`, so a merged change applies to all of them at once. Before you merge, run the tests, and run the changed script on every tutorial repo.

```bash
python -I readme-check/tests/test_check_readme_code.py
```

## License

[MIT](LICENSE)
