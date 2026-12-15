# Installe le mod "Undertale traduit 22 fois"
. (Join-Path $PSScriptRoot 'commun.ps1')

$racine   = Split-Path -Parent $PSScriptRoot
$version  = '0.9.2.0'
$urlUtmt  = "https://github.com/UnderminersTeam/UndertaleModTool/releases/download/$version/UTMT_CLI_v$version-Windows.zip"
$hashUtmt = 'e7573e45d107be34f81f955c6e4afc3c7c8f2628e5a6f307a871e3825b3dfb40'
$temp     = Join-Path $env:TEMP 'undertale-mod'

Write-Host ''
Write-Host '=== Undertale traduit 22 fois : installation ===' -ForegroundColor Cyan
Write-Host 'Ferme le jeu s''il est ouvert.'
$jeu = Trouver-Jeu
Write-Host "Jeu trouve : $jeu"
$rep = Read-Host 'Installer le mod dans ce dossier ? (O/N)'
if ($rep -notmatch '^[OoYy]') { throw 'Installation annulee.' }

# Sauvegarde de l'original (une seule fois) : on repart toujours de lui
$data = Join-Path $jeu 'data.win'
$sauv = Join-Path $jeu 'data.win.original'
if (-not (Test-Path $sauv)) {
    Copy-Item $data $sauv
    Write-Host 'Original sauvegarde : data.win.original'
}

# Telechargement d'UndertaleModTool (l'outil qui modifie data.win), verifie par son empreinte
New-Item -ItemType Directory -Force $temp | Out-Null
$zip = Join-Path $temp 'utmt.zip'
$outil = Join-Path $temp 'utmt'
if (-not (Test-Path (Join-Path $outil 'UndertaleModCli.exe'))) {
    Write-Host 'Telechargement d''UndertaleModTool (environ 60 Mo)...'
    [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
    Invoke-WebRequest -Uri $urlUtmt -OutFile $zip -UseBasicParsing
    if ((Get-FileHash $zip -Algorithm SHA256).Hash.ToLower() -ne $hashUtmt) {
        Remove-Item $zip
        throw 'Le fichier telecharge n''a pas la bonne empreinte : installation arretee par securite.'
    }
    Expand-Archive $zip $outil -Force
}

# Fabrication du nouveau data.win dans le dossier temporaire
Write-Host 'Application des textes (1 a 3 minutes)...'
$env:UT_REMPLACEMENTS = Join-Path $racine 'donnees\traductions_fr.json'
$nouveau = Join-Path $temp 'data.win'
$vide = Join-Path $temp 'vide.txt'
Set-Content $vide ''
if (Test-Path $nouveau) { Remove-Item $nouveau }
$script = Join-Path $PSScriptRoot 'remplacer_textes.csx'
$p = Start-Process -FilePath (Join-Path $outil 'UndertaleModCli.exe') -Wait -NoNewWindow -PassThru `
     -RedirectStandardInput $vide `
     -ArgumentList @('load', "`"$sauv`"", '-s', "`"$script`"", '-o', "`"$nouveau`"", '-f')
if ($p.ExitCode -ne 0 -or -not (Test-Path $nouveau)) {
    throw 'La fabrication a echoue (voir les messages ci-dessus). Ton jeu n''a pas ete modifie.'
}
Copy-Item $nouveau $data -Force
Write-Host ''
Write-Host 'Termine ! Lance Undertale normalement.' -ForegroundColor Green
Write-Host 'Pour revenir au jeu d''origine : double-clique sur DESINSTALLER.bat'
