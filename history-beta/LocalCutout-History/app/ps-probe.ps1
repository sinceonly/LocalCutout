$ErrorActionPreference = 'Stop'
function Get-Photoshop {
    $paths = [Collections.Generic.List[string]]::new()
    foreach ($process in @(Get-Process Photoshop -ErrorAction SilentlyContinue)) {
        try { if ($process.Path) { $paths.Add($process.Path) } } catch {}
    }
    foreach ($root in @('HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\Photoshop.exe', 'HKCU:\SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\Photoshop.exe')) {
        try { $p = (Get-Item -LiteralPath $root).GetValue(''); if ($p) { $paths.Add($p.Trim('"')) } } catch {}
    }
    foreach ($root in @('HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall', 'HKLM:\SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall', 'HKCU:\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall')) {
        foreach ($k in @(Get-ChildItem -LiteralPath $root -ErrorAction SilentlyContinue)) {
            try {
                $r = Get-ItemProperty -LiteralPath $k.PSPath
                if ($r.DisplayName -like '*Photoshop*' -and $r.InstallLocation) { $paths.Add((Join-Path $r.InstallLocation 'Photoshop.exe')) }
            } catch {}
        }
    }
    if ($env:ProgramFiles) {
        foreach ($f in @(Get-ChildItem -Path "$env:ProgramFiles\Adobe\Adobe Photoshop*\Photoshop.exe" -ErrorAction SilentlyContinue)) { $paths.Add($f.FullName) }
    }
    foreach ($p in @($paths | Select-Object -Unique)) {
        if (Test-Path -LiteralPath $p -PathType Leaf) {
            try {
                $v = [Diagnostics.FileVersionInfo]::GetVersionInfo($p)
                if ($v.ProductName -notlike '*Photoshop*') { continue }
                $version = [version]::new($v.FileMajorPart, $v.FileMinorPart, $v.FileBuildPart)
                [pscustomobject]@{Path=$p; Version=$version}
            } catch {}
        }
    }
}
$versions = @(Get-Photoshop | ForEach-Object { $_.Version.ToString() } | Select-Object -Unique)
$ccx = try { [bool](Get-Item 'Registry::HKEY_CLASSES_ROOT\.ccx').GetValue('') } catch { $false }
$cloud = [bool](Get-Process 'Creative Cloud' -ErrorAction SilentlyContinue)
foreach ($base in @($env:ProgramFiles, [Environment]::GetEnvironmentVariable('ProgramFiles(x86)'))) {
    if ($base -and (Test-Path -LiteralPath "$base\Adobe\Adobe Creative Cloud\ACC\Creative Cloud.exe")) { $cloud = $true }
}
[pscustomobject]@{ versions=$versions; association=$ccx; cloud=$cloud; running=[bool](Get-Process Photoshop -ErrorAction SilentlyContinue) } | ConvertTo-Json -Compress
