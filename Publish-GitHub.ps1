# Run from a fresh extraction with Git and GitHub CLI installed.
# This creates a new public repository. It does not overwrite any remote.
param([string]$Name = 'zippto-night-owl')
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
function Invoke-CheckedCommand {
    param([string]$Program, [string[]]$Arguments)
    & $Program @Arguments
    if ($LASTEXITCODE -ne 0) { throw "Failed to run $Program $($Arguments -join ' ')" }
}
if (-not (Get-Command git -ErrorAction SilentlyContinue) -or -not (Get-Command gh -ErrorAction SilentlyContinue)) {
    throw 'Install Git and GitHub CLI, reopen PowerShell and run this script again.'
}
if (Test-Path -LiteralPath '.git') { throw 'Use a fresh copy of the extracted project without a .git directory.' }
& gh auth status --hostname github.com
if ($LASTEXITCODE -ne 0) { Invoke-CheckedCommand gh @('auth','login','--hostname','github.com','--web','--git-protocol','https') }
$owner = & gh api user --jq '.login'
if ($LASTEXITCODE -ne 0 -or -not $owner) { throw 'Sign in with GitHub CLI first.' }
Invoke-CheckedCommand git @('init','-b','main')
Invoke-CheckedCommand git @('add','--','.gitignore','README.md','Publish-GitHub.ps1','requirements.txt','requirements-analysis.txt','build.py','streamlit_app.py','report/*.pdf','dashboard/instant.template','dashboard/metrics.json','dashboard/streamlit.html','scripts/*.py','sql/*.sql','results/*.csv')
Invoke-CheckedCommand git @('-c',"user.name=$owner",'-c',"user.email=$owner@users.noreply.github.com",'commit','-m','Analyse night delivery economics and the fee waiver')
Invoke-CheckedCommand gh @('repo','create',"$owner/$Name",'--public','--source=.','--remote=origin','--push')
Invoke-CheckedCommand gh @('repo','view',"$owner/$Name",'--json','url,visibility,createdAt')
