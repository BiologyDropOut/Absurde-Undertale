# Fonctions communes a l'installeur et au desinstalleur
$ErrorActionPreference = 'Stop'

function Trouver-Jeu {
    # 1) Steam : on lit l'emplacement de Steam puis toutes ses bibliotheques de jeux
    $candidats = @()
    try {
        $steam = (Get-ItemProperty 'HKCU:\Software\Valve\Steam').SteamPath -replace '/', '\'
        $candidats += Join-Path $steam 'steamapps\common\Undertale'
        $vdf = Join-Path $steam 'steamapps\libraryfolders.vdf'
        if (Test-Path $vdf) {
            foreach ($ligne in Get-Content $vdf) {
                if ($ligne -match '"path"\s+"(.+)"') {
                    $candidats += Join-Path ($Matches[1] -replace '\\\\', '\') 'steamapps\common\Undertale'
                }
            }
        }
    } catch {}
    # 2) Emplacements habituels (Steam, GOG)
    $candidats += 'C:\Program Files (x86)\Steam\steamapps\common\Undertale'
    $candidats += 'C:\Program Files (x86)\GOG Galaxy\Games\Undertale'
    $candidats += 'C:\GOG Games\Undertale'
    foreach ($c in $candidats) {
        if (Test-Path (Join-Path $c 'data.win')) { return $c }
    }
    # 3) Sinon on demande a l'utilisateur
    Write-Host 'Je ne trouve pas Undertale tout seul : choisis son dossier dans la fenetre qui s''ouvre.'
    Add-Type -AssemblyName System.Windows.Forms
    $dlg = New-Object System.Windows.Forms.FolderBrowserDialog
    $dlg.Description = 'Choisis le dossier du jeu Undertale (celui qui contient UNDERTALE.exe et data.win)'
    if ($dlg.ShowDialog() -ne 'OK') { throw 'Aucun dossier choisi.' }
    if (-not (Test-Path (Join-Path $dlg.SelectedPath 'data.win'))) { throw 'Ce dossier ne contient pas data.win.' }
    return $dlg.SelectedPath
}
