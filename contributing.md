# Contributing

For larger changes, start with the problem and expected behavior. Small, test-backed fixes are welcome. Use synthetic paths and mocked provider responses in tests. Do not commit credentials, private server details, or actual configurations.

Run `python -m pytest`, `python -m black --check .`, and `python -m ruff check .`. New file and credential paths should test both intended behavior and failure. See the [development guide](https://supermarsx.github.io/codex-cli-linker/development.html).
