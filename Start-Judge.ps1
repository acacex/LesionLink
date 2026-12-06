$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
$env:LESIONLINK_RUNTIME_ROOT = Join-Path $PSScriptRoot 'public_demo'
$env:LESIONLINK_RUNTIME_DESCRIPTOR_SHA256 = 'c84bba2d78fe4c387ce72c6a960ad1bc383714f48cdcf62c3304e6b6c422d520'
$env:HF_HUB_OFFLINE = '1'
$env:HF_HOME = Join-Path $PSScriptRoot '.judge-venv/hf-cache'
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:STREAMLIT_BROWSER_GATHER_USAGE_STATS = 'false'
& .\.judge-venv\Scripts\python.exe -I -B -m streamlit run dashboard/app.py --server.address=127.0.0.1 --server.port=18501 --server.headless=true --server.fileWatcherType=none --server.enableCORS=true --server.enableXsrfProtection=true --server.enableStaticServing=false --client.toolbarMode=viewer --client.showErrorDetails=none
exit $LASTEXITCODE
