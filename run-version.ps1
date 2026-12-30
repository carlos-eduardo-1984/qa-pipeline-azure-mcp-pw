<#
.SYNOPSIS
  Executa os testes Playwright de uma versão e gera o relatório Allure datado.
.EXAMPLE
  .\run-version.ps1 v.0010
.EXAMPLE
  .\run-version.ps1 0010 -Headed
#>
param(
    [Parameter(Position = 0)][string]$Version = 'v.0001',
    [string]$ProjectDir = 'C:\work\now\qa-pipeline-mcp-pw',
    [switch]$Headed
)

$ErrorActionPreference = 'Stop'
Set-Location $ProjectDir

if ($Version -notmatch '^v\.') { $Version = "v.$Version" }
$versionDir = Join-Path $ProjectDir "versions\$Version"
if ($Version -notmatch '^v\.\d+(\.\d+)*$' -or -not (Test-Path $versionDir -PathType Container)) {
    $names = (Get-ChildItem (Join-Path $ProjectDir 'versions') -Directory -Filter 'v.*').Name -join ', '
    Write-Error "Versão '$Version' não encontrada. Disponíveis: $names"
}

$testDir = Join-Path $versionDir 'generated'
if (-not (Test-Path $testDir -PathType Container)) {
    Write-Error "Pasta de testes não encontrada: $testDir"
}

$files = @(Get-ChildItem $testDir -Recurse -File -Filter '*.ts' | Where-Object { $_.Name -notlike '*.d.ts' })
if ($files.Count -eq 0) { Write-Error "Não há ficheiros TypeScript em $testDir" }
Write-Host "Pasta de testes: $testDir"
$files | ForEach-Object { Write-Host "  $($_.Name)" }

# Os specs importam '../fixtures'; se faltar na versão, copia o do projeto.
$needsFixtures = $files | Select-String -Pattern "['""]\.\./fixtures['""]" -List
$hasFixtures = (Test-Path (Join-Path $versionDir 'fixtures.ts')) -or (Test-Path (Join-Path $versionDir 'fixtures/index.ts'))
if ($needsFixtures -and -not $hasFixtures) {
    $found = @(Get-ChildItem $ProjectDir -Recurse -File -Filter 'fixtures.ts' -ErrorAction SilentlyContinue |
        Where-Object { $_.FullName -notmatch '[\\/](node_modules|versions|\.venv)[\\/]' })
    if ($found.Count -ne 1) {
        $list = ($found.FullName -join "`n  ")
        Write-Error "Copie o fixtures.ts correto para $versionDir. Encontrados $($found.Count):`n  $list"
    }
    Copy-Item $found[0].FullName $versionDir
    Write-Host "Copiado $($found[0].FullName) para $versionDir"
}

# Sem *.spec.ts nem *.test.ts, trata todos os .ts da pasta como testes.
$match = ''
if (-not ($files | Where-Object { $_.Name -match '\.(spec|test)\.ts$' })) { $match = "testMatch: '**/*.ts'," }

$missing = @('@playwright/test', 'allure-playwright', 'allure') |
    Where-Object { -not (Test-Path (Join-Path $ProjectDir "node_modules/$_")) }
if ($missing) {
    Write-Error "Dependências em falta. Execute: npm install -D $($missing -join ' ')"
}

$stamp = Get-Date -Format 'yyyy-MM-dd_HH-mm-ss'
$relRun = "versions/$Version/runs/$stamp"
$runDir = Join-Path $ProjectDir $relRun
New-Item -ItemType Directory -Force $runDir | Out-Null

# Configuração temporária: herda o playwright.config.ts e aponta para a versão.
$tempConfig = Join-Path $ProjectDir 'playwright.version.config.ts'
$import = "const base: any = {};"
if (Test-Path 'playwright.config.ts') { $import = "import base from './playwright.config';" }
@"
$import

export default {
  ...base,
  testDir: './versions/$Version/generated',
  $match
  outputDir: './$relRun/artifacts',
  projects: (base as any).projects?.map((p: any) => ({ ...p, testDir: './versions/$Version/generated', $match })),
  reporter: [['list'], ['allure-playwright', { resultsDir: './$relRun/allure-results' }]],
};
"@ | Set-Content $tempConfig -Encoding UTF8

try {
    $testArgs = @('playwright', 'test', '--config', 'playwright.version.config.ts')
    if ($Headed) { $testArgs += '--headed' }
    # Guarda a saída num log; 'Continue' evita que o stderr interrompa o script.
    $log = Join-Path $runDir 'playwright.log'
    $env:FORCE_COLOR = '0'
    $ErrorActionPreference = 'Continue'
    & npx @testArgs 2>&1 | ForEach-Object { "$_" } | Tee-Object -FilePath $log
    $testExit = $LASTEXITCODE
    $ErrorActionPreference = 'Stop'
}
finally {
    Remove-Item $tempConfig -ErrorAction SilentlyContinue
}

if (-not (Test-Path (Join-Path $runDir 'allure-results'))) {
    Write-Host "`n--- Saída do Playwright ($log) ---" -ForegroundColor Yellow
    Get-Content $log | Select-Object -First 40 | Write-Host
    Write-Error "O Playwright falhou (código $testExit) sem gerar resultados. A causa está na saída acima."
}

& node node_modules/allure/cli.js generate "$relRun/allure-results" --output "$relRun/allure-report" --report-name "$Version - $(Get-Date -Format 'dd/MM/yyyy HH:mm')"
if ($LASTEXITCODE -ne 0) { Write-Error 'Falha ao gerar o relatório Allure.' }

Write-Host "Relatório: $runDir\allure-report"
Write-Host "Abrir:     node node_modules/allure/cli.js open $relRun/allure-report"
exit $testExit