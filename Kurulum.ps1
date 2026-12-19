param([switch]$Test)
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
function Assert-JarvisStep([string]$Step) {
    if ($LASTEXITCODE -ne 0) { throw "$Step failed (exit $LASTEXITCODE)" }
}
$python = '.\.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $python)) {
    if (Get-Command python.exe -ErrorAction SilentlyContinue) {
        python.exe -c 'import sys; sys.exit(sys.version_info[:2] != (3,12))'
        if ($LASTEXITCODE -eq 0) { python.exe -m venv .venv }
        else { py.exe -3.12 -m venv .venv }
    } else { py.exe -3.12 -m venv .venv }
    Assert-JarvisStep "Python 3.12 venv"
}
& $python -c 'import sys; sys.exit(sys.version_info[:2] != (3,12))'
Assert-JarvisStep "Python 3.12"
node.exe -e 'process.exit(Number(process.versions.node.split(".")[0]) >= 22 ? 0 : 1)'
Assert-JarvisStep "Node.js 22+"
$requirements = if ($Test) {'requirements-dev.txt'} else {'requirements.txt'}
if (Get-Command uv.exe -ErrorAction SilentlyContinue) {
    uv.exe --system-certs pip install --python $python --cache-dir .cache/uv -r $requirements -c constraints.txt
} else {
    & $python -m ensurepip --upgrade
    Assert-JarvisStep 'pip'
    & $python -m pip install -r $requirements -c constraints.txt
}
Assert-JarvisStep 'Python packages'
$env:NODE_USE_SYSTEM_CA = '1'
npm.cmd --prefix frontend ci --no-audit --no-fund --cache .cache/npm-ca
Assert-JarvisStep 'npm ci'
npm.cmd --prefix frontend run build
Assert-JarvisStep 'React build'
if ($Test) {
    & $python -m pytest -q
    Assert-JarvisStep 'pytest'
    npm.cmd --prefix frontend test
    Assert-JarvisStep 'vitest'
}
Write-Host 'JARVIS hazir. Baslat.cmd ile acabilirsiniz.'
