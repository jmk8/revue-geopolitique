# Installation de la Revue géopolitique (Windows).
# Lancé par « Installer.bat » ; peut être relancé sans risque (après un déplacement du dossier, par exemple).
#   1. trouve Python 3.9 ou plus récent ;
#   2. crée l'environnement .venv dans ce dossier et y installe les dépendances (requirements.txt) ;
#   3. crée le raccourci « Revue géopolitique » sur le Bureau de l'utilisateur.

$ErrorActionPreference = "Stop"
$Root = $PSScriptRoot
$MinVersion = [Version]"3.9"
$ShortcutName = "Revue géopolitique.lnk"

function Wait-Close {
    Write-Host ""
    Read-Host "Appuyez sur Entrée pour fermer"
}

function Stop-Install($message) {
    Write-Host ""
    Write-Host $message -ForegroundColor Red
    Wait-Close
    exit 1
}

# Toute erreur non prévue (fichier verrouillé, raccourci impossible à écrire…) : message, et la fenêtre reste ouverte
trap { Stop-Install "Erreur : $_" }

# 1. Python : le lanceur « py » d'abord, puis « python ». Chaque candidat est réellement lancé, ce qui écarte
#    aussi le faux python.exe du Microsoft Store (il ne fait qu'ouvrir le Store).
function Get-PythonVersion($exe, $prefix) {
    try {
        $out = & $exe $prefix -c "import sys; print('%d.%d' % sys.version_info[:2])" 2>$null
        if ($LASTEXITCODE -eq 0 -and $out) { return [Version]($out | Select-Object -Last 1).Trim() }
    } catch {}
    return $null
}

$python = $null
foreach ($candidate in @(@{ exe = "py"; prefix = @("-3") }, @{ exe = "python"; prefix = @() })) {
    if (-not (Get-Command $candidate.exe -ErrorAction SilentlyContinue)) { continue }
    $v = Get-PythonVersion $candidate.exe $candidate.prefix
    if ($v -and $v -ge $MinVersion) { $python = $candidate; $python.version = $v; break }
}
if (-not $python) {
    Stop-Install ("Python $MinVersion ou plus récent est introuvable.`n" +
        "Installez-le depuis https://www.python.org/downloads/ (cochez « Add python.exe to PATH »),`n" +
        "puis relancez Installer.bat.")
}
Write-Host "Python $($python.version) trouvé."

# 2. Environnement .venv, recréé s'il est absent ou inutilisable (copié d'un autre dossier ou d'une autre machine) ;
#    pip est relancé à chaque fois (presque instantané si tout est déjà installé) : requirements.txt fait foi
$venv = Join-Path $Root ".venv"
$venvPython = Join-Path $venv "Scripts\python.exe"
$venvPythonw = Join-Path $venv "Scripts\pythonw.exe"
$ok = $false
if (Test-Path -LiteralPath $venvPython) {
    # try : sous PowerShell 5.1, un message d'erreur de Python redirigé devient une erreur PowerShell
    try { & $venvPython -c "pass" 2>$null; $ok = ($LASTEXITCODE -eq 0) } catch {}
}
if (-not $ok) {
    Write-Host "Création de l'environnement Python…"
    & $python.exe $python.prefix -m venv --clear $venv
    if ($LASTEXITCODE -ne 0) { Stop-Install "Échec de la création de l'environnement Python (.venv)." }
}
Write-Host "Installation des dépendances (connexion Internet nécessaire)…"
& $venvPython -m pip install --disable-pip-version-check -q -r (Join-Path $Root "requirements.txt")
if ($LASTEXITCODE -ne 0) { Stop-Install "Échec de l'installation des dépendances (pip). Vérifiez la connexion Internet." }

# 3. Raccourci sur le Bureau (GetFolderPath suit un Bureau déplacé, dans OneDrive par exemple)
$desktop = [Environment]::GetFolderPath("Desktop")
$lnkPath = Join-Path $desktop $ShortcutName
$shell = New-Object -ComObject WScript.Shell
$lnk = $shell.CreateShortcut($lnkPath)
$lnk.TargetPath = $venvPythonw
$lnk.Arguments = '"' + (Join-Path $Root "server.py") + '"'
$lnk.WorkingDirectory = $Root
$lnk.Description = "Revue géopolitique : revue de presse locale"
$lnk.Save()

Write-Host ""
Write-Host "Installation terminée." -ForegroundColor Green
Write-Host "Raccourci créé : $lnkPath"
Write-Host "Double-cliquez dessus pour ouvrir la revue (la première récupération des flux prend environ 1 min)."
Write-Host "Si vous déplacez ce dossier, relancez Installer.bat."
Wait-Close
