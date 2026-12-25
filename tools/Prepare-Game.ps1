<#
.SYNOPSIS
  Prepares YOUR OWN copy of GTA Vice City Stories (PSP) for the JASH GTA VCS PortMaster port.
.DESCRIPTION
  Windows PowerShell 5.1+ only. No WSL, no Linux. Nothing is downloaded or decrypted here.
  Inputs:
    -Iso            your game ISO (needs 7-Zip installed; .cso/.pbp must be converted to .iso first), OR
    -PspGameFolder  an already extracted folder that contains PSP_GAME
    -DecryptedElf   the DECRYPTED EBOOT.BIN of that game as an ELF (see README.md, step 2)
  Output (-Destination): EBOOT.ELF and PSP_GAME\  -> copy this folder to <SD>\roms\ports\gtavcs\game
.EXAMPLE
  .\Prepare-Game.ps1 -Iso "D:\psp\VCS.iso" -DecryptedElf "D:\psp\EBOOT.ELF" -Destination "E:\roms\ports\gtavcs\game"
#>
param(
    [string]$Iso = "",
    [string]$PspGameFolder = "",
    [Parameter(Mandatory=$true)][string]$DecryptedElf,
    [Parameter(Mandatory=$true)][string]$Destination,
    [switch]$AllowUnverifiedElf
)
$ErrorActionPreference = "Stop"
$expectedSha256 = "fee2e86c7fe457ab6da463d9fdc16f156a0900adcdaa2fd260206c11907c5d65"

if (($Iso -eq "") -eq ($PspGameFolder -eq "")) { throw "Give exactly one of -Iso or -PspGameFolder." }

# 1. the decrypted executable
$elf = (Resolve-Path $DecryptedElf).Path
$head = [System.IO.File]::ReadAllBytes($elf)[0..3]
if (!($head[0] -eq 0x7F -and $head[1] -eq 0x45 -and $head[2] -eq 0x4C -and $head[3] -eq 0x46)) {
    throw "$elf is not an ELF file. It must be the DECRYPTED EBOOT (starts with 7F 'ELF')."
}
$sha = (Get-FileHash -Algorithm SHA256 $elf).Hash.ToLowerInvariant()
if ($sha -ne $expectedSha256 -and !$AllowUnverifiedElf) {
    throw "Wrong executable. SHA-256 is $sha, expected $expectedSha256. This port only fits the matching version of the game."
}
Write-Host "Executable OK (SHA-256 $sha)"

# 2. PSP_GAME
$temp = $null
if ($Iso -ne "") {
    $iso = (Resolve-Path $Iso).Path
    $sevenZip = @("$env:ProgramFiles\7-Zip\7z.exe", "${env:ProgramFiles(x86)}\7-Zip\7z.exe") | Where-Object { Test-Path $_ } | Select-Object -First 1
    if (!$sevenZip) { throw "7-Zip not found in Program Files. Install it, or extract the ISO yourself and use -PspGameFolder." }
    $temp = Join-Path $env:TEMP ("vcs-prep-" + [guid]::NewGuid().ToString("N"))
    New-Item -ItemType Directory $temp | Out-Null
    Write-Host "Extracting PSP_GAME from the ISO with 7-Zip..."
    & $sevenZip x $iso "PSP_GAME" "-o$temp" -y | Out-Null
    if ($LASTEXITCODE -ne 0) { throw "7-Zip could not extract PSP_GAME (exit $LASTEXITCODE). Is this a plain .iso?" }
    $root = $temp
} else {
    $root = (Resolve-Path $PspGameFolder).Path
}
$pspGame = Join-Path $root "PSP_GAME"
if (!(Test-Path (Join-Path $pspGame "PARAM.SFO"))) { throw "PSP_GAME\PARAM.SFO not found under $root." }
if (!(Test-Path (Join-Path $pspGame "USRDIR"))) { throw "PSP_GAME\USRDIR not found under $root." }

# 3. copy
New-Item -ItemType Directory -Force $Destination | Out-Null
$destGame = Join-Path $Destination "PSP_GAME"
Write-Host "Copying PSP_GAME (this can take a while)..."
robocopy $pspGame $destGame /E /NFL /NDL /NJH /NJS /NP | Out-Null
if ($LASTEXITCODE -ge 8) { throw "robocopy failed (exit $LASTEXITCODE)." }
Copy-Item -Force $elf (Join-Path $Destination "EBOOT.ELF")
if ($temp) { Remove-Item -Recurse -Force $temp }

Write-Host ""
Write-Host "Done. Game folder ready: $Destination"
Write-Host "Copy it to <SD card>\roms\ports\gtavcs\game (the folder that contains EBOOT.ELF and PSP_GAME)."
