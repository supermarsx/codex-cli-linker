class CodexCliLinker < Formula
  desc "Configure Codex CLI for a compatible model server"
  homepage "https://github.com/supermarsx/codex-cli-linker"
  version "26.8"
  license "MIT"

  livecheck do
    url :stable
    strategy :github_latest
    regex(/^v?(\d{2}\.\d+)$/i)
  end

  on_macos do
    on_arm do
      url "https://github.com/supermarsx/codex-cli-linker/releases/download/v26.8/codex-cli-linker-macos-arm64", using: NoUnzipCurlDownloadStrategy
      sha256 "f5c54aa1c22e6ddb59097e71a1d319902b3d9859e5092412d18689f73b117052"
    end

    on_intel do
      url "https://github.com/supermarsx/codex-cli-linker/releases/download/v26.8/codex-cli-linker-macos-x64", using: NoUnzipCurlDownloadStrategy
      sha256 "f94cf084405d380ceb5c088ad1228c82df84824f3b9a46340c5a7ffc20129ae9"
    end
  end

  on_linux do
    on_arm do
      url "https://github.com/supermarsx/codex-cli-linker/releases/download/v26.8/codex-cli-linker-linux-arm64", using: NoUnzipCurlDownloadStrategy
      sha256 "6110b4913895e7bbb4a1a5c6e50fd988084a3cdd191653d635a852460dffcdfa"
    end

    on_intel do
      url "https://github.com/supermarsx/codex-cli-linker/releases/download/v26.8/codex-cli-linker-linux-x64", using: NoUnzipCurlDownloadStrategy
      sha256 "1afd38adce6e2be8db0f40db6eace936c7a02e8a1f8f8cf88a930fc8d71c4116"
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
