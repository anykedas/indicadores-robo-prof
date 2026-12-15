$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
if (-not (Get-Command docker -ErrorAction SilentlyContinue)) {
    throw 'Instale Docker Desktop com containers Linux e reinicie este script.'
}
$ErrorActionPreference = 'Continue'
docker info --format '{{.ServerVersion}}' 2>$null
$ErrorActionPreference = 'Stop'
if ($LASTEXITCODE -ne 0) {
    docker desktop start
    if ($LASTEXITCODE -ne 0) { throw 'Inicie Docker Desktop antes de continuar.' }
}
docker compose build api web
if ($LASTEXITCODE -ne 0) { throw 'Falha ao construir imagens. Confira a internet e o espaco em disco.' }
docker compose up -d
if ($LASTEXITCODE -ne 0) { throw 'Falha ao iniciar. Confira a porta 3080 e o Docker Desktop.' }
for ($tentativa=0; $tentativa -lt 45; $tentativa++) {
    try {
        $estado=Invoke-RestMethod 'http://127.0.0.1:3080/api/status' -Headers @{'x-studio'='1'} -TimeoutSec 4
        if($estado.provider) {
            Write-Host 'Aplicacao iniciada em http://localhost:3080. A primeira indexacao pode levar alguns minutos.'
            return
        }
    } catch { }
    Start-Sleep -Seconds 2
}
throw 'Verifique docker compose logs --tail 30 api web.'
