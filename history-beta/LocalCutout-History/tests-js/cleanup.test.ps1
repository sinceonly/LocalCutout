param([string]$Helper)
$ErrorActionPreference='Stop'
. $Helper
$base=Join-Path ([System.IO.Path]::GetTempPath()) ('cutout-cleanup-'+[guid]::NewGuid().ToString('N'))
$root=Join-Path $base 'installed'
$outside=Join-Path $base 'exported'
New-Item -ItemType Directory -Force -Path (Join-Path $root 'data/history'),$outside | Out-Null
Set-Content -LiteralPath (Join-Path $root '.localcutout-gpu-install') -Value 'LocalCutout GPU Beta 1.5.0'
Set-Content -LiteralPath (Join-Path $root 'launcher.ps1') -Value 'marker'
Set-Content -LiteralPath (Join-Path $root 'unrelated.txt') -Value 'keep'
Set-Content -LiteralPath (Join-Path $outside 'keep.png') -Value 'exported image'
Set-Content -LiteralPath (Join-Path $root 'data/history/result.png') -Value 'history'
New-Item -ItemType SymbolicLink -Path (Join-Path $root 'data/outside-link') -Target $outside | Out-Null
try {
 Clear-ApplicationData $root
 if(Test-Path -LiteralPath (Join-Path $root 'data')) {throw 'data still exists'}
 if(-not(Test-Path -LiteralPath (Join-Path $outside 'keep.png'))) {throw 'followed external link'}
 if(-not(Test-Path -LiteralPath (Join-Path $root 'unrelated.txt'))) {throw 'removed unrelated file'}
 $bad=Join-Path $base 'unmarked';New-Item -ItemType Directory -Path (Join-Path $bad 'data') | Out-Null
 $rejected=$false
 try{Clear-ApplicationData $bad}catch{$rejected=$true}
 if(-not $rejected){throw 'unmarked folder accepted'}
 '4 cleanup scenarios passed'
}finally{Remove-Item -LiteralPath $base -Recurse -Force}
