# Power BI Doc Facil - Iniciar app desktop (Electron) + API Python isolada por sessao
# Requer: Node.js, npm, Python com venv ativado
$ErrorActionPreference = "Stop"
$projectRoot = $PSScriptRoot
$viteUrl = "http://localhost:5173"

function New-FreeTcpPort {
    $listener = [System.Net.Sockets.TcpListener]::new([System.Net.IPAddress]::Parse("127.0.0.1"), 0)
    $listener.Start()
    try {
        return $listener.LocalEndpoint.Port
    } finally {
        $listener.Stop()
    }
}

$apiPort = New-FreeTcpPort
$apiToken = [guid]::NewGuid().ToString("N") + [guid]::NewGuid().ToString("N")
$apiInstanceId = [guid]::NewGuid().ToString()
$apiUrl = "http://127.0.0.1:$apiPort"
$healthUrl = "$apiUrl/api/health"

# Ativar venv se existir
$venvActivate = Join-Path $projectRoot ".venv\Scripts\Activate.ps1"
if (Test-Path $venvActivate) {
    & $venvActivate
}
$pythonExe = Join-Path $projectRoot ".venv\Scripts\python.exe"
if (-not (Test-Path $pythonExe)) {
    $pythonExe = "python"
}

# Iniciar API em background
$apiDir = Join-Path $projectRoot "aplicacao"
$apiJob = Start-Job -ScriptBlock {
    param($workdir, $pythonCmd, $port, $token, $instanceId)
    Set-Location $workdir
    $env:PBDOC_API_PORT = "$port"
    $env:PBDOC_API_TOKEN = $token
    $env:PBDOC_API_INSTANCE_ID = $instanceId
    & $pythonCmd run_api.py
} -ArgumentList $apiDir, $pythonExe, $apiPort, $apiToken, $apiInstanceId

# Aguardar API responder com a sessao correta
$maxAttempts = 40
for ($i = 0; $i -lt $maxAttempts; $i++) {
    try {
        $headers = @{ "X-PBDOC-Session" = $apiToken }
        $response = Invoke-RestMethod -Uri $healthUrl -Headers $headers -TimeoutSec 1
        if ($response.ok -and $response.instance_id -eq $apiInstanceId) {
            break
        }
    } catch {
        if ($i -eq $maxAttempts - 1) {
            Stop-Job $apiJob -ErrorAction SilentlyContinue
            Remove-Job $apiJob -ErrorAction SilentlyContinue
            Write-Error "A API local nao iniciou a tempo com a sessao isolada esperada."
        }
        Start-Sleep -Milliseconds 250
    }
}

# Iniciar Vite (frontend) em background com proxy dinâmico
$frontendDir = Join-Path $projectRoot "aplicacao\frontend"
$viteJob = Start-Job -ScriptBlock {
    param($workdir, $port, $token)
    Set-Location $workdir
    $env:PBDOC_API_PORT = "$port"
    $env:PBDOC_API_TOKEN = $token
    npm run dev
} -ArgumentList $frontendDir, $apiPort, $apiToken

# Aguardar Vite responder
for ($i = 0; $i -lt $maxAttempts; $i++) {
    try {
        $null = Invoke-WebRequest -Uri $viteUrl -TimeoutSec 1 -UseBasicParsing
        break
    } catch {
        if ($i -eq $maxAttempts - 1) {
            Stop-Job $viteJob -ErrorAction SilentlyContinue
            Remove-Job $viteJob -ErrorAction SilentlyContinue
            Stop-Job $apiJob -ErrorAction SilentlyContinue
            Remove-Job $apiJob -ErrorAction SilentlyContinue
            Write-Error "O frontend (Vite) nao iniciou a tempo. Verifique se a porta 5173 esta livre."
        }
        Start-Sleep -Milliseconds 250
    }
}

try {
    Set-Location $frontendDir
    $env:PBDOC_API_PORT = "$apiPort"
    $env:PBDOC_API_TOKEN = $apiToken
    $env:PBDOC_API_INSTANCE_ID = $apiInstanceId
    if ($env:PBDOC_UI_QUERY) {
        $env:PBDOC_UI_QUERY = $env:PBDOC_UI_QUERY
    }
    npm run electron:dev
} finally {
    Stop-Job $viteJob -ErrorAction SilentlyContinue
    Remove-Job $viteJob -ErrorAction SilentlyContinue
    Stop-Job $apiJob -ErrorAction SilentlyContinue
    Remove-Job $apiJob -ErrorAction SilentlyContinue
}
