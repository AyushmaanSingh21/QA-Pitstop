$ErrorActionPreference = 'Stop'
$project = (Resolve-Path "$PSScriptRoot/..").Path
Set-Location $project
npm ci --no-audit --no-fund
if ($LASTEXITCODE) { throw 'Frontend dependency installation failed' }
npm run build
if ($LASTEXITCODE) { throw 'Frontend build failed' }
$env:PLAYWRIGHT_BROWSERS_PATH = "$PSScriptRoot/runtime/browsers"
uv run --locked --extra ai python -m playwright install chromium --only-shell
if ($LASTEXITCODE) { throw 'Chromium provisioning failed' }
uv run --locked --extra ai --with pyinstaller==6.16.0 pyinstaller --noconfirm --onedir --name pitstop-runner --paths . --distpath desktop/runtime --workpath desktop/build --specpath desktop/build --collect-all playwright --collect-submodules uvicorn --hidden-import sqlalchemy.dialects.sqlite --copy-metadata playwright --add-data "$project/dist;dist" --add-data "$project/pitstop/agents/prompts;pitstop/agents/prompts" --add-data "$project/node_modules/axe-core/axe.min.js;node_modules/axe-core" --add-data "$project/node_modules/axe-core/LICENSE;node_modules/axe-core" desktop/runner_entry.py
if ($LASTEXITCODE) { throw 'Backend packaging failed' }
uv run --locked --extra ai python desktop/notices.py
if ($LASTEXITCODE) { throw 'Notice collection failed' }
