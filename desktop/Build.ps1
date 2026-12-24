param([switch]$SkipUiBuild)
$ErrorActionPreference='Stop'
$root = Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath $root
$cache = (New-Item -ItemType Directory -Force .cache\desktop).FullName
$artifacts = (New-Item -ItemType Directory -Force artifacts).FullName
$stage = (New-Item -ItemType Directory (Join-Path $cache ([guid]::NewGuid().ToString('N')))).FullName
function Assert-BuildStep([string]$Name) {
    if ($LASTEXITCODE -ne 0) { throw "$Name failed ($LASTEXITCODE)" }
}
function Get-VerifiedPackage([string]$Name, [string]$Version, [string]$Hash) {
    $zip = Join-Path $cache "$Name.zip"
    if (-not (Test-Path $zip)) {
        Invoke-WebRequest "https://api.nuget.org/v3-flatcontainer/$Name/$Version/$Name.$Version.nupkg" -OutFile $zip
    }
    if ((Get-FileHash -LiteralPath $zip -Algorithm SHA256).Hash -ne $Hash) { throw "Unexpected package for $Name" }
    $dir=Join-Path $cache "$Name-$Version"
    if (-not (Test-Path "$dir\.complete")) {
        Expand-Archive -LiteralPath $zip -DestinationPath $dir -Force
        New-Item -ItemType File "$dir\.complete" | Out-Null
    }
    return $dir
}
$inno = Get-VerifiedPackage 'tools.innosetup' '6.7.3' 'F780898E402FF80612CC8D9FCB8C6E02932BD1CB4C900FFDAA31F9341CFB49F4'
$sdk = Get-VerifiedPackage 'microsoft.web.webview2' '1.0.4402.50' 'CE932A5FC2E49A050839434EEC3D31F8FF0B7CB8E2FFCC79CB541B256F4B1F2B'
$py = Get-VerifiedPackage 'python' '3.12.10' '0EB85C2DFCCCCF1B17352DE4C397F69194035B7D37149EACC16F1147D93DE3B8'
$version='0.5.2'
if (-not $SkipUiBuild) {
    $env:NODE_USE_SYSTEM_CA='1'
    npm.cmd --prefix desktop/ui ci --no-fund --no-audit --cache .cache/npm-ca
    Assert-BuildStep 'npm ci'
    npm.cmd --prefix desktop/ui run build
    Assert-BuildStep 'Desktop UI'
}
New-Item -ItemType Directory "$stage\python","$stage\jarvis","$stage\licenses" | Out-Null
Copy-Item -Path "$py\tools\*.dll","$py\tools\python.exe","$py\tools\LICENSE.txt","$py\tools\DLLs" -Destination "$stage\python" -Recurse
Copy-Item -LiteralPath "$py\tools\Lib" -Destination "$stage\python" -Recurse -Exclude 'site-packages','__pycache__','ensurepip','test'
uv.exe --system-certs pip install --cache-dir .cache/uv --python "$py\tools\python.exe" --target "$stage\python\Lib\site-packages" -r requirements.txt -c constraints.txt
Assert-BuildStep 'Python runtime'
Copy-Item -Path 'jarvis\*.py' -Destination "$stage\jarvis"
if ((Test-Path 'desktop\ui\dist\sw.js') -or (Test-Path 'desktop\ui\dist\manifest.webmanifest')) { throw 'Rebuild the desktop UI.' }
Copy-Item -LiteralPath 'desktop\ui\dist' -Destination "$stage\ui" -Recurse
Copy-Item -LiteralPath 'desktop\host.py' -Destination $stage
Copy-Item -Path "$sdk\lib\net462\Microsoft.Web.WebView2.Core.dll","$sdk\lib\net462\Microsoft.Web.WebView2.WinForms.dll","$sdk\runtimes\win-x64\native\WebView2Loader.dll" -Destination $stage
Copy-Item -Path "$sdk\LICENSE.txt","$sdk\NOTICE.txt" -Destination "$stage\licenses"
foreach ($module in @('react','react-dom','lucide-react','gsap','@gsap/react','@fontsource-variable/geist','scheduler')) {
    $license = Get-ChildItem "desktop\ui\node_modules\$module" -File | Where-Object { $_.Name -match '^(LICENSE|OFL)' } | Select-Object -First 1
    if ($license) {Copy-Item $license.FullName -Destination (Join-Path "$stage\licenses" ($module.Replace('/','-') + '.txt'))}
}
& "$PSScriptRoot\Icon.ps1" -OutputPath "$artifacts\jarvis.ico"
& "$env:WINDIR\Microsoft.NET\Framework64\v4.0.30319\csc.exe" /nologo /target:winexe /platform:x64 /optimize+ /codepage:65001 "/out:$stage\JARVIS.exe" "/win32icon:$artifacts\jarvis.ico" "/win32manifest:$PSScriptRoot\app.manifest" "/reference:$stage\Microsoft.Web.WebView2.Core.dll" "/reference:$stage\Microsoft.Web.WebView2.WinForms.dll" "$PSScriptRoot\Jarvis.cs" "$PSScriptRoot\WindowActivation.cs"
Assert-BuildStep 'WebView2 host'
$fx = "$env:WINDIR\Microsoft.NET\Framework64\v4.0.30319"
& "$fx\csc.exe" /nologo /target:exe /platform:x64 /optimize+ /codepage:65001 "/out:$stage\JarvisInspector.exe" "/reference:$fx\WPF\UIAutomationClient.dll" "/reference:$fx\WPF\UIAutomationTypes.dll" "/reference:$fx\WPF\WindowsBase.dll" /reference:System.Web.Extensions.dll "$PSScriptRoot\Inspector.cs"
Assert-BuildStep 'Windows inspector'
& "$stage\python\python.exe" -B -I -c "import fastapi, httpx, winrt.windows.media.control, winrt.windows.media.speechsynthesis, psutil, cryptography.fernet, PIL"
Assert-BuildStep 'Dependency check'
Write-Output "Payload: $stage"
& "$inno\tools\ISCC.exe" /Qp "/DPayload=$stage" "/DVersion=$version" "$PSScriptRoot\Jarvis.iss"
Assert-BuildStep 'Setup'
$installer = Join-Path $artifacts "JARVIS-Setup-$version-x64.exe"
$hash = (Get-FileHash -LiteralPath $installer -Algorithm SHA256).Hash
"$hash  JARVIS-Setup-$version-x64.exe" | Set-Content -Encoding ascii "$installer.sha256"
Write-Output "SHA256 $hash"
