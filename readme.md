# Codex CLI Linker

<img width="920" alt="Codex CLI Linker project artwork" src="assets/intro-image.png" />

Create a Codex CLI configuration for a compatible model server you control. Linker can discover local endpoints and generate configuration; it does not launch Codex or make an incompatible API work.

[![Release](https://img.shields.io/github/v/release/supermarsx/codex-cli-linker?style=flat-square)](https://github.com/supermarsx/codex-cli-linker/releases/latest)
[![CI](https://img.shields.io/github/actions/workflow/status/supermarsx/codex-cli-linker/ci.yml?branch=main&style=flat-square)](https://github.com/supermarsx/codex-cli-linker/actions)
[![License](https://img.shields.io/badge/license-MIT-31748f?style=flat-square)](license.md)

## Install

| Platform or manager | Install |
| --- | --- |
| macOS / Linux · Homebrew | `brew tap supermarsx/linker https://github.com/supermarsx/codex-cli-linker`<br>`brew install supermarsx/linker/codex-cli-linker` |
| Windows · Scoop | `scoop bucket add linker https://github.com/supermarsx/codex-cli-linker`<br>`scoop install linker/codex-cli-linker` |
| Windows, macOS or Linux · pipx | `pipx install https://github.com/supermarsx/codex-cli-linker/releases/download/v26.8/codex_cli_linker-26.8-py3-none-any.whl` |
| Windows, macOS or Linux · uv | `uv tool install https://github.com/supermarsx/codex-cli-linker/releases/download/v26.8/codex_cli_linker-26.8-py3-none-any.whl` |
| Windows · WinGet or Chocolatey | [Local package recipes](https://supermarsx.github.io/codex-cli-linker/site/#windows-packages) |
| Debian / Ubuntu · APT | [Download the DEB](https://github.com/supermarsx/codex-cli-linker/releases/latest) and run `sudo apt install ./codex-cli-linker_26.8_all.deb` |
| Fedora / RPM-based Linux · DNF | [Download the RPM](https://github.com/supermarsx/codex-cli-linker/releases/latest) and run `sudo dnf install ./codex-cli-linker-26.8-1.noarch.rpm` |
| Direct download | [Latest release](https://github.com/supermarsx/codex-cli-linker/releases/latest), with native x64 and ARM64 executables and SHA-256 checksums |

The Homebrew tap and Scoop bucket are maintained in this repository, not in Homebrew Core or the Scoop Main bucket. The WinGet and Chocolatey recipes are local installs, not community listings. The DEB and RPM use system Python 3.11 or later; install the downloaded file locally, not from an APT or DNF feed. GitHub Releases carries the current release; PyPI’s 0.2.0 is a historical build and lacks the newer preview safeguards. Check your installation with `codex-cli-linker --version`.

## Quick start

1. Start a compatible server, such as LM Studio or Ollama.
2. Preview for a known endpoint and model:

```sh
codex-cli-linker --base-url http://127.0.0.1:1234/v1 --model example-model --no-update-check --dry-run
```

Replace the example model ID before use. Start with a separate `CODEX_HOME` if you already have a Codex configuration. Preview and diagnostics can contact your selected server; do not combine preview with config removal, key management, logging destinations, or diagnostics.

## Learn more

[Handbook](https://supermarsx.github.io/codex-cli-linker/site/) · [Configuration](https://supermarsx.github.io/codex-cli-linker/site/configuration.html) · [Troubleshooting](https://supermarsx.github.io/codex-cli-linker/site/diagnostics.html) · [Contributing](contributing.md) · [Security](security.md)
