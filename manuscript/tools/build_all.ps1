# Rebuild every manuscript artefact from the stored results, check consistency, compile and package.
# Usage (from the repository root):  powershell -ExecutionPolicy Bypass -File manuscript\tools\build_all.ps1
# Requires: .venv with the project requirements (+ pymupdf for page renders), tectonic on PATH or at $env:TECTONIC.
$ErrorActionPreference = "Stop"
$root = Resolve-Path (Join-Path $PSScriptRoot "..\..")
$py = Join-Path $root ".venv\Scripts\python.exe"
$tec = if ($env:TECTONIC) { $env:TECTONIC } else { "tectonic" }
$env:PYTHONIOENCODING = "utf-8"
Set-Location $root
& $py manuscript\tools\build_bib.py;          if ($LASTEXITCODE) { throw "build_bib failed" }
& $py manuscript\tools\make_tables.py;        if ($LASTEXITCODE) { throw "make_tables failed" }
& $py manuscript\tools\make_figures.py;       if ($LASTEXITCODE) { throw "make_figures failed" }
& $py manuscript\tools\make_supp_figures.py;  if ($LASTEXITCODE) { throw "make_supp_figures failed" }
& $py manuscript\tools\ref_audit.py;          if ($LASTEXITCODE) { throw "ref_audit failed" }
& $py manuscript\tools\check_consistency.py;  if ($LASTEXITCODE) { throw "consistency check failed" }
Set-Location (Join-Path $root "manuscript")
foreach ($d in "main", "supplementary", "highlights") { & $tec -X compile "$d.tex" --keep-logs; if ($LASTEXITCODE) { throw "LaTeX failed: $d" } }
$zip = "manuscript_package.zip"
if (Test-Path $zip) { Remove-Item $zip }
$items = @("main.tex", "main.bib", "main.pdf", "macros.tex", "highlights.tex", "highlights.pdf", "supplementary.tex", "supplementary.pdf",
           "README.md", "sections", "tables", "figures", "audit", "tools")
Compress-Archive -Path $items -DestinationPath $zip
Write-Host "built main.pdf, supplementary.pdf, highlights.pdf and $zip"
