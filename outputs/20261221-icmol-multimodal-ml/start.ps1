$ErrorActionPreference='Stop'
Set-Location -LiteralPath $PSScriptRoot
$base=Join-Path $env:TEMP 'icmol-jev-20261221'
$py="$base\env\Scripts\python.exe"
if (!(Test-Path -LiteralPath $py)) {
    uv venv --python 3.11 "$base\env"
    if ($LASTEXITCODE) {throw '無法建立 Python 環境'}
}
uv pip sync --python $py requirements.lock
if ($LASTEXITCODE) {throw '無法安裝鎖定套件'}
& $py app.py serve
