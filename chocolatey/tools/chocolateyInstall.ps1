$ErrorActionPreference = 'Stop'
$toolsDir = Split-Path -Parent $MyInvocation.MyCommand.Definition

$native = $env:PROCESSOR_ARCHITEW6432
if ([string]::IsNullOrWhiteSpace($native)) { $native = $env:PROCESSOR_ARCHITECTURE }
switch ($native) {
    'AMD64' { $arch = 'x64'; $checksum = 'e07d5b1027f0002174f2db99000b3164a5d1882b044098c636d463e69f50a8ad' }
    'ARM64' { $arch = 'arm64'; $checksum = 'f2c32b1621283a52e3981ae2d85790df72460e66152c87da2c237e12cd1b2420' }
    default { throw "Codex CLI Linker has no package for Windows architecture '$native'." }
}

$download = @{
    PackageName = $env:ChocolateyPackageName
    FileFullPath = Join-Path $toolsDir 'codex-cli-linker.exe'
    Url = "https://github.com/supermarsx/codex-cli-linker/releases/download/v26.8/codex-cli-linker-windows-$arch.exe"
    Checksum = $checksum
    ChecksumType = 'sha256'
}
Get-ChocolateyWebFile @download
