$ErrorActionPreference = 'Stop'
$toolsDir = Split-Path -Parent $MyInvocation.MyCommand.Definition

$native = $env:PROCESSOR_ARCHITEW6432
if ([string]::IsNullOrWhiteSpace($native)) { $native = $env:PROCESSOR_ARCHITECTURE }
switch ($native) {
    'AMD64' { $arch = 'x64'; $checksum = '51eb2e4de609ff60073a74d1be5655223bf2d1fdfb776425294571617c4334b8' }
    'ARM64' { $arch = 'arm64'; $checksum = 'cde8a285dc21d4fcc91468ba9de666fd84b940c270b1aaccba7e2f3a7e99987b' }
    default { throw "Codex CLI Linker has no package for Windows architecture '$native'." }
}

$download = @{
    PackageName = $env:ChocolateyPackageName
    FileFullPath = Join-Path $toolsDir 'codex-cli-linker.exe'
    Url = "https://github.com/supermarsx/codex-cli-linker/releases/download/v26.5/codex-cli-linker-windows-$arch.exe"
    Checksum = $checksum
    ChecksumType = 'sha256'
}
Get-ChocolateyWebFile @download
