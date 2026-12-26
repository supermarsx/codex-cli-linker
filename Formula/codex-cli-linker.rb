class CodexCliLinker < Formula
  desc "Configure Codex CLI for a compatible model server"
  homepage "https://github.com/supermarsx/codex-cli-linker"
  version "26.5"
  license "MIT"

  livecheck do
    url :stable
    strategy :github_latest
    regex(/^v?(\d{2}\.\d+)$/i)
  end

  on_macos do
    on_arm do
      url "https://github.com/supermarsx/codex-cli-linker/releases/download/v26.5/codex-cli-linker-macos-arm64", using: NoUnzipCurlDownloadStrategy
      sha256 "656ab42597b8dd12f1d3dbab9ba924ec1a461156c45f778ad2f75da1f450487c"
    end

    on_intel do
      url "https://github.com/supermarsx/codex-cli-linker/releases/download/v26.5/codex-cli-linker-macos-x64", using: NoUnzipCurlDownloadStrategy
      sha256 "5f10cacc37976146aa89e6ddce7f2142443b0bc6efc066f3949a2feb78468a2a"
    end
  end

  on_linux do
    on_arm do
      url "https://github.com/supermarsx/codex-cli-linker/releases/download/v26.5/codex-cli-linker-linux-arm64", using: NoUnzipCurlDownloadStrategy
      sha256 "d2323cc1021cbec1205e15c1171670538793e7002f81b0534262d3ee29b48a19"
    end

    on_intel do
      url "https://github.com/supermarsx/codex-cli-linker/releases/download/v26.5/codex-cli-linker-linux-x64", using: NoUnzipCurlDownloadStrategy
      sha256 "421295210a140773a5a6f7312e96f3acfe71c7ae3ad24204a661a15759e9d032"
    end
  end

  def install
    platform = OS.mac? ? "macos" : "linux"
    arch = Hardware::CPU.arm? ? "arm64" : "x64"
    bin.install "codex-cli-linker-#{platform}-#{arch}" => "codex-cli-linker"
  end

  test do
    assert_equal version.to_s, shell_output("#{bin}/codex-cli-linker --version").strip
  end
end
