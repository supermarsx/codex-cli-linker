# Codex CLI Linker

<img width="920" alt="Codex CLI Linker project artwork" src="assets/intro-image.png" />

Create a Codex CLI configuration for a compatible model server you control. Linker can discover local endpoints and generate configuration; it does not launch Codex or make an incompatible API work.

[![PyPI](https://img.shields.io/pypi/v/codex-cli-linker?style=flat-square)](https://pypi.org/project/codex-cli-linker/)
[![Release](https://img.shields.io/github/v/release/supermarsx/codex-cli-linker?style=flat-square)](https://github.com/supermarsx/codex-cli-linker/releases/latest)
[![CI](https://img.shields.io/github/actions/workflow/status/supermarsx/codex-cli-linker/ci.yml?branch=main&style=flat-square)](https://github.com/supermarsx/codex-cli-linker/actions)
[![License](https://img.shields.io/badge/license-MIT-31748f?style=flat-square)](license.md)

## Quick start

> **Published build warning:** PyPI and GitHub Releases currently offer 0.2.0, which predates the dry-run safety and Python wheel entry-point fixes on main. Do not rely on 0.2.0’s dry run when using options that change files. If testing it, use a disposable `CODEX_HOME` with no real credentials or existing configuration.

1. Start a compatible server, such as LM Studio or Ollama.
2. Install Linker with `pipx install codex-cli-linker`, or choose an asset from [Releases](https://github.com/supermarsx/codex-cli-linker/releases).
3. Preview for a known endpoint and model:

```sh
codex-cli-linker --base-url http://127.0.0.1:1234/v1 --model example-model --no-update-check --dry-run
```

Replace the example model ID before use. Start with a separate `CODEX_HOME` if you already have a Codex configuration. Preview and diagnostics can contact your selected server; do not combine preview with config removal, key management, logging destinations, or diagnostics.

## Learn more

[Handbook](https://supermarsx.github.io/codex-cli-linker/site/) · [Configuration](https://supermarsx.github.io/codex-cli-linker/site/configuration.html) · [Troubleshooting](https://supermarsx.github.io/codex-cli-linker/site/diagnostics.html) · [Contributing](contributing.md) · [Security](security.md)
