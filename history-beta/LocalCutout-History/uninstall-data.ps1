param([string]$InstallDirectory)
$ErrorActionPreference='Stop'
function Remove-OwnedTree([string]$Path) {
    try { $attributes=[System.IO.File]::GetAttributes($Path) }
    catch {
        $cause=$_.Exception.GetBaseException()
        if ($cause -is [System.IO.FileNotFoundException] -or $cause -is [System.IO.DirectoryNotFoundException]) { return }
        throw
    }
    $isDirectory=($attributes -band [System.IO.FileAttributes]::Directory) -ne 0
    $reparse=($attributes -band [System.IO.FileAttributes]::ReparsePoint) -ne 0
    if ($reparse) {
        if ($isDirectory) { [System.IO.Directory]::Delete($Path,$false) }
        else { [System.IO.File]::Delete($Path) }
        return
    }
    if ($isDirectory) {
        foreach ($child in [System.IO.Directory]::EnumerateFileSystemEntries($Path)) { Remove-OwnedTree $child }
        [System.IO.Directory]::Delete($Path,$false)
    } else {
        [System.IO.File]::SetAttributes($Path,[System.IO.FileAttributes]::Normal)
        [System.IO.File]::Delete($Path)
    }
}
function Clear-ApplicationData([string]$Root) {
    if ([string]::IsNullOrWhiteSpace($Root)) { throw 'Missing installation folder.' }
    $full=[System.IO.Path]::GetFullPath($Root).TrimEnd([char[]]@([System.IO.Path]::DirectorySeparatorChar,[System.IO.Path]::AltDirectorySeparatorChar))
    $drive=[System.IO.Path]::GetPathRoot($full).TrimEnd([char[]]@([System.IO.Path]::DirectorySeparatorChar,[System.IO.Path]::AltDirectorySeparatorChar))
    if ($full -eq $drive) { throw 'Cannot remove the drive root.' }
    $marker=Join-Path $full '.localcutout-gpu-install'
    if (-not (Test-Path -LiteralPath $marker -PathType Leaf)) { throw 'Missing installation marker.' }
    $identity=[System.IO.File]::ReadAllText($marker)
    if (-not $identity.StartsWith('LocalCutout GPU Beta')) { throw 'Invalid LocalCutout installation marker.' }
    Remove-OwnedTree (Join-Path $full 'data')
    foreach ($remaining in [System.IO.Directory]::EnumerateFileSystemEntries($full)) {
        if ([System.IO.Path]::GetFileName($remaining) -ieq 'data') { throw 'Check permissions and close files in the data directory.' }
    }
}
if ($MyInvocation.InvocationName -ne '.') {
    try { Clear-ApplicationData $InstallDirectory; exit 0 }
    catch { Write-Error -Message $_.Exception.Message -ErrorAction Continue; exit 1 }
}
