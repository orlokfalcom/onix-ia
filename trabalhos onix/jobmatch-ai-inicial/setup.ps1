param(
    [switch]$InstallDockerDesktop
)

$ErrorActionPreference = 'Stop'

function Test-DockerEngine {
    docker info *> $null
    return $LASTEXITCODE -eq 0
}

if (-not (Get-Command docker -ErrorAction SilentlyContinue)) {
    if (-not $InstallDockerDesktop) {
        throw "Docker Desktop nao foi encontrado. Execute .\setup.ps1 -InstallDockerDesktop para baixar e iniciar o instalador oficial."
    }

    if (-not [Environment]::Is64BitOperatingSystem) {
        throw 'Docker Desktop requer Windows de 64 bits.'
    }

    $installer = Join-Path $env:TEMP 'DockerDesktopInstaller.exe'
    $installerUrl = 'https://desktop.docker.com/win/main/amd64/Docker%20Desktop%20Installer.exe'
    Write-Host 'Baixando o instalador oficial do Docker Desktop...'
    Invoke-WebRequest -Uri $installerUrl -OutFile $installer

    $signature = Get-AuthenticodeSignature -FilePath $installer
    if ($signature.Status -ne 'Valid' -or $signature.SignerCertificate.Subject -notmatch 'Docker Inc') {
        Remove-Item -LiteralPath $installer -Force
        throw 'A assinatura digital do instalador nao foi validada; o arquivo foi removido.'
    }

    Write-Host 'Abrindo o instalador. Aprove a solicitacao de administrador do Windows e conclua a instalacao.'
    Start-Process -FilePath $installer -Verb RunAs -Wait
    Remove-Item -LiteralPath $installer -Force

    throw 'Se o instalador solicitou reinicializacao, reinicie o Windows. Depois, abra um novo PowerShell e execute .\setup.ps1 novamente.'
}

if (-not (Test-DockerEngine)) {
    $dockerDesktop = Join-Path $env:ProgramFiles 'Docker\Docker\Docker Desktop.exe'
    if (Test-Path -LiteralPath $dockerDesktop) {
        Write-Host 'Iniciando Docker Desktop...'
        Start-Process -FilePath $dockerDesktop
    }

    $deadline = (Get-Date).AddMinutes(3)
    while ((Get-Date) -lt $deadline -and -not (Test-DockerEngine)) {
        Start-Sleep -Seconds 5
    }

    if (-not (Test-DockerEngine)) {
        throw 'O mecanismo Docker nao iniciou. Abra o Docker Desktop, conclua a configuracao do WSL 2/virtualizacao e execute este script novamente.'
    }
}

docker compose version
if ($LASTEXITCODE -ne 0) {
    throw 'Docker Compose nao esta disponivel. Atualize o Docker Desktop e tente novamente.'
}

$envFile = Join-Path $PSScriptRoot '.env'
if (-not (Test-Path -LiteralPath $envFile)) {
    Copy-Item -LiteralPath (Join-Path $PSScriptRoot '.env.example') -Destination $envFile
    Write-Host 'Criado .env a partir de .env.example. Para desenvolvimento local, altere os valores de senha antes de continuar.'
}

Write-Host 'Baixando imagens e dependencias e iniciando os servicos...'
docker compose up --build --detach --wait --wait-timeout 300
if ($LASTEXITCODE -ne 0) {
    throw 'Docker Compose nao conseguiu iniciar os servicos. Consulte a saida acima e tente: docker compose logs'
}

Write-Host ''
Write-Host 'JobMatch AI esta pronto:'
Write-Host '  Frontend: http://localhost:3000'
Write-Host '  API:      http://localhost:8000/docs'
