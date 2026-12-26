(() => {
  "use strict";
  const pages = [["index.html","Get started","Install Codex CLI Linker with Homebrew macOS Linux, Scoop Windows, pipx or uv using the verified GitHub Releases wheel. Local WinGet and Chocolatey Windows x64 ARM64 package recipes, checksum, portable binary. Start with a separate CODEX_HOME and use --dry-run to preview against a compatible model server that you control."],["providers.html","Servers & models","Servers and models Local options LM Studio commonly listens at http://127.0.0.1:1234/v1 ; Ollama commonly exposes a compatibility endpoint at http://127.0.0.1:11434/v1 . Start the model server before running Linker. Use --base-url for a known endpoint and --model for an exact model ID. Discovery and compatibility Automatic discovery probes local compatibility endpoints. Successful discovery only means the model listing was reachable. Current Codex requires a compatible Responses API; chat-only servers are not compatible. It does not prove that the configured server implements every API, streaming behavior, or tool call required by your Codex version and model. Hosted endpoints Use an endpoint you trust and HTTPS for remote traffic. Keep real keys out of pasted commands, config snapshots, and support tickets. An emitted environment-variable name is not the value of the key."],["configuration.html","Configuration","Configuration and backups Where files go CODEX_HOME selects the configuration directory; the default is ~/.codex . Linker can emit config.toml and optional JSON/YAML, plus a separate Linker state file. Treat generated files as private until you review the URLs, paths, and optional environment entries. Review and roll back Start in an empty test directory. Save a separate known-good copy of your current configuration before applying changes. A timestamped .bak file can help with recovery, but it does not replace your own backup. Inspect diffs locally because existing files can contain secrets. Remote defaults Only use configuration sources you trust. Prefer explicit command-line values for your endpoint and model. Remote defaults are not credential storage."],["diagnostics.html","Troubleshooting","Troubleshooting No model found Start the server, check its documented API port, and use the exact model ID. Confirm that you are contacting the intended endpoint. A browser page displaying a friendly greeting does not prove API compatibility. Doctor codex-cli-linker --doctor performs network and filesystem checks, including a small completion probe. Use an isolated configuration directory and a trusted endpoint. A hosted probe may incur usage charges. This is not a no-write preview. Report a problem Include the Linker and Python versions, operating system, and a synthetic command. Redact credentials, profile names, and private addresses."],["development.html","Development","Development python -m pip install -e '.[dev]' python -m pytest python -m ruff check . python -m black --check . Use a disposable home and mocked or loopback providers in tests. Native release validation should build and smoke-test each advertised target. Check the design spec for intended behavior, not a feature guarantee. Source map src/codex_linker contains the CLI, provider/model flows, emitters, diagnostics and file management. The top-level Python file is a compatibility launcher."]];
  const box = document.querySelector("#search");
  const results = document.querySelector("#results");
  box.addEventListener("input", () => {
    const words = box.value.toLowerCase().trim().split(/\s+/).filter(Boolean);
    results.replaceChildren();
    if (!words.length) return;
    for (const [path, title, body] of pages) {
      if (!words.every(word => (title + " " + body).toLowerCase().includes(word))) continue;
      const item = document.createElement("li"), link = document.createElement("a");
      link.href = path; link.textContent = title;
      item.append(link); results.append(item);
    }
    if (!results.childElementCount) {
      const item = document.createElement("li");
      item.textContent = "No matching pages.";
      results.append(item);
    }
  });
})();
