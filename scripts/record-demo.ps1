# Windows PowerShell wrapper for scripts/record-demo.sh. The cluster work runs in WSL 2 (Ubuntu) with Docker Desktop's WSL integration,
# because the demonstration scripts are bash scripts. Usage (in PowerShell, from any folder):
#     .\scripts\record-demo.ps1 [--pause] [--with-ollama] [--no-build] [--keep] [--local] [--load]
# The options are passed on unchanged. Ports 8080 (shop), 3000 (Grafana) and 9090 (Prometheus) are reachable from Windows as localhost.
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
if (-not (Get-Command wsl.exe -ErrorAction SilentlyContinue)) {
    Write-Host "MISSING: WSL 2. Install it with 'wsl --install' (Administrator PowerShell), restart, then run this script again. See docs/DEMO.md."
    exit 1
}
$distros = (wsl.exe -l -q) -replace "`0", "" | Where-Object { $_.Trim() -ne "" }
if (-not $distros) {
    Write-Host "MISSING: no WSL distribution. Run 'wsl --install -d Ubuntu', finish the Ubuntu setup, then run this script again."
    exit 1
}
$wslPath = (wsl.exe wslpath -a "$root").Trim()
$missing = @()
foreach ($tool in "docker", "kind", "kubectl", "curl") {
    wsl.exe bash -lc "command -v $tool >/dev/null 2>&1"
    if ($LASTEXITCODE -ne 0) { $missing += $tool }
}
if ($missing.Count -gt 0 -and -not ($args -contains "--local")) {
    Write-Host ("MISSING in WSL: " + ($missing -join ", "))
    Write-Host "docker: Docker Desktop > Settings > Resources > WSL integration > enable your Ubuntu distribution."
    Write-Host "kind and kubectl: run these in the WSL terminal (see docs/DEMO.md, step 2):"
    Write-Host "  curl -Lo kind https://kind.sigs.k8s.io/dl/v0.23.0/kind-linux-amd64 && chmod +x kind && sudo mv kind /usr/local/bin/"
    Write-Host "  curl -LO https://dl.k8s.io/release/v1.30.0/bin/linux/amd64/kubectl && chmod +x kubectl && sudo mv kubectl /usr/local/bin/"
    exit 1
}
$quoted = ($args | ForEach-Object { "'$_'" }) -join " "
wsl.exe bash -lc "cd '$wslPath' && bash scripts/record-demo.sh $quoted"
exit $LASTEXITCODE
