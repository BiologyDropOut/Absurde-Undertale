# Remet le data.win d'origine
. (Join-Path $PSScriptRoot 'commun.ps1')
Write-Host ''
Write-Host '=== Undertale traduit 22 fois : desinstallation ===' -ForegroundColor Cyan
$jeu = Trouver-Jeu
$sauv = Join-Path $jeu 'data.win.original'
if (Test-Path $sauv) {
    Copy-Item $sauv (Join-Path $jeu 'data.win') -Force
    Write-Host 'Le jeu est revenu a sa version d''origine.' -ForegroundColor Green
} else {
    Write-Host 'Aucune sauvegarde trouvee : le mod n''est pas installe, rien a faire.'
}
