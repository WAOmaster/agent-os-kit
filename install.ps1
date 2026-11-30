# Agent OS Kit installer (Windows). Shows every change, then asks before writing.
$ErrorActionPreference = 'Stop'
$kit = Split-Path -Parent $MyInvocation.MyCommand.Path
$cmd = Get-Command python -ErrorAction SilentlyContinue; $py = if ($cmd) { $cmd.Source } else { $null }
if (-not $py) { Write-Host 'Python 3.10+ is required: https://www.python.org/downloads/'; exit 1 }
& $py -c 'import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)'
if ($LASTEXITCODE -ne 0) { Write-Host 'Python 3.10+ is required.'; exit 1 }
& $py "$kit\scripts\aos.py" install @args
$ok = Read-Host "`nApply these changes? [y/N]"
if ($ok -notmatch '^(y|yes)$') { Write-Host 'Nothing changed.'; exit 0 }
& $py "$kit\scripts\aos.py" install --yes @args

Write-Host "`nUse Agent OS in EVERY project on this machine (global), or set it up project by project?"
$mode = Read-Host "You can switch either way later (aos mode global / aos mode project). [g = global / P = per project]"
if ($mode -match '^(g|global)$') {
    & $py "$kit\scripts\aos.py" mode global
    $ok = Read-Host "`nApply these changes? [y/N]"
    if ($ok -match '^(y|yes)$') { & $py "$kit\scripts\aos.py" mode global --yes } else { Write-Host 'Staying per project.' }
} else {
    Write-Host "Per project: open your agent in a project and say 'set up agent os' (or run: aos onboard)."
}
