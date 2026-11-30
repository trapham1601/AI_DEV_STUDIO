# Locate a locally installed Inno Setup command-line compiler. No installation or network access.
$ErrorActionPreference = 'SilentlyContinue'
[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)
function Find-Compiler([string]$path) {
    if ([string]::IsNullOrWhiteSpace($path)) { return }
    $path = [Environment]::ExpandEnvironmentVariables($path.Trim().Trim('"'))
    if (Test-Path -LiteralPath $path -PathType Container) { $path = Join-Path $path 'ISCC.exe' }
    if ((Split-Path $path -Leaf) -ieq 'ISCC.exe' -and (Test-Path -LiteralPath $path -PathType Leaf)) {
        (Get-Item -LiteralPath $path).FullName
    }
}
$roots = @(${env:ProgramFiles(x86)}, $env:ProgramFiles, $env:ProgramW6432)
if ($env:LOCALAPPDATA) { $roots += (Join-Path $env:LOCALAPPDATA 'Programs'); $roots += $env:LOCALAPPDATA }
$keys = @('HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\*', 'HKLM:\Software\Microsoft\Windows\CurrentVersion\Uninstall\*', 'HKLM:\Software\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall\*', 'HKCU:\Software\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall\*')
foreach ($key in $keys) {
    foreach ($entry in (Get-ItemProperty -Path $key | Where-Object { $_.DisplayName -match '^Inno Setup\b' })) {
        $p = Find-Compiler $entry.InstallLocation
        if ($p) { Write-Output $p; exit 0 }
        foreach ($value in @($entry.DisplayIcon, $entry.UninstallString, $entry.QuietUninstallString)) {
            if ($value -match '^\s*"([^\"]+\.exe)"' -or $value -match '^\s*([^\"]+?\.exe)(?:\s|,|$)') {
                $exe = $Matches[1]
                $p = Find-Compiler (Split-Path $exe -Parent)
                if ($p) { Write-Output $p; exit 0 }
            }
        }
    }
}
foreach ($root in ($roots | Where-Object { $_ } | Select-Object -Unique)) {
    foreach ($dir in (Get-ChildItem -LiteralPath $root -Directory -Filter 'Inno Setup*' | Sort-Object Name -Descending)) {
        $p = Find-Compiler $dir.FullName
        if ($p) { Write-Output $p; exit 0 }
    }
}
exit 1
