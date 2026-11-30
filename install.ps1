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
Write-Host "`nNext: open your agent in a project and say 'set up agent os' (or run: aos onboard)."
