$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
$m = Get-Content -LiteralPath 'manifest.json' -Raw | ConvertFrom-Json
if ($m.source_commit -ne '4ecde86c8700ede0ee6fd8375daeea3700f95663' -or $m.iso -ne 'AboRawya-150.iso') { throw 'Unexpected checkpoint manifest' }
$target = Join-Path $PSScriptRoot 'AboRawya-150.iso'
if (Test-Path -LiteralPath $target) { throw 'Output already exists; move it aside first' }
$temp = "$target.partial"
if (Test-Path -LiteralPath $temp) { throw 'Move aside previous partial file first' }
$i=0
foreach ($part in $m.parts) {
    $i++
    if ($part.name -ne ('AboRawya-150.iso.part{0:D2}' -f $i)) { throw 'Invalid part order or name' }
    $p=Get-Item -LiteralPath $part.name
    if ($p.Length -ne $part.bytes -or (Get-FileHash -LiteralPath $p.FullName -Algorithm SHA256).Hash -ne $part.sha256) { throw "Invalid part $($part.name)" }
}
$dst=[System.IO.File]::Open($temp,[System.IO.FileMode]::CreateNew)
try {
    foreach ($part in $m.parts) {
        $src=[System.IO.File]::OpenRead((Join-Path $PSScriptRoot $part.name))
        try { $src.CopyTo($dst) } finally { $src.Dispose() }
    }
} finally { $dst.Dispose() }
if ((Get-Item -LiteralPath $temp).Length -ne $m.bytes -or (Get-FileHash -LiteralPath $temp -Algorithm SHA256).Hash -ne $m.sha256) { throw 'Final ISO verification failed' }
Move-Item -LiteralPath $temp -Destination $target
Write-Host "PASS: Verified original ISO: $target"
