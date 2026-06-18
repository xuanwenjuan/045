# 联邦学习医疗影像诊断平台 - 一键启动脚本 (Windows)
# 使用方法: powershell -ExecutionPolicy Bypass -File scripts\start-all.ps1

$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $PSScriptRoot

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  联邦学习医疗影像诊断平台 - 启动脚本" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# 检查证书
Write-Host "[1/6] 检查TLS证书..." -ForegroundColor Yellow
$certFiles = @("ca.crt", "server.crt", "server.key", "client-a.crt", "client-a.key", "client-b.crt", "client-b.key", "client-c.crt", "client-c.key")
$allCertsExist = $true
foreach ($cert in $certFiles) {
    if (-not (Test-Path "$ProjectRoot\certs\$cert")) {
        $allCertsExist = $false
        break
    }
}
if (-not $allCertsExist) {
    Write-Host "  证书不存在，正在生成..." -ForegroundColor Magenta
    python "$ProjectRoot\certs\generate_certs.py"
}
Write-Host "  ✓ 证书检查完成" -ForegroundColor Green
Write-Host ""

# 安装Python依赖
Write-Host "[2/6] 安装Python依赖..." -ForegroundColor Yellow
$pythonDirs = @("aggregator", "clients\center-a", "clients\center-b", "clients\center-c")
foreach ($dir in $pythonDirs) {
    $reqPath = "$ProjectRoot\$dir\requirements.txt"
    if (Test-Path $reqPath) {
        Write-Host "  安装 $dir 依赖..." -ForegroundColor Cyan
        pip install -r $reqPath
    }
}
Write-Host "  ✓ Python依赖安装完成" -ForegroundColor Green
Write-Host ""

# 检查前端依赖
Write-Host "[3/6] 检查前端依赖..." -ForegroundColor Yellow
if (-not (Test-Path "$ProjectRoot\frontend\node_modules")) {
    Write-Host "  前端依赖不存在，正在安装..." -ForegroundColor Magenta
    Set-Location "$ProjectRoot\frontend"
    npm install
}
Write-Host "  ✓ 前端依赖检查完成" -ForegroundColor Green
Write-Host ""

# 启动服务
Write-Host "[4/6] 启动服务..." -ForegroundColor Yellow
$processes = @()

# 启动聚合服务器
Write-Host "  启动聚合服务器 (端口: 8000)..." -ForegroundColor Cyan
$aggregatorArgs = "-m uvicorn main:app --host 0.0.0.0 --port 8000 --ssl-keyfile ..\certs\server.key --ssl-certfile ..\certs\server.crt"
$aggregatorProcess = Start-Process python -ArgumentList $aggregatorArgs `
    -WorkingDirectory "$ProjectRoot\aggregator" -PassThru -WindowStyle Normal
$processes += $aggregatorProcess
Start-Sleep -Seconds 3

# 启动客户端A
Write-Host "  启动中心A - 北京协和医院 (端口: 5001)..." -ForegroundColor Cyan
$centerAProcess = Start-Process python -ArgumentList "app.py" `
    -WorkingDirectory "$ProjectRoot\clients\center-a" -PassThru -WindowStyle Normal
$processes += $centerAProcess
Start-Sleep -Seconds 1

# 启动客户端B
Write-Host "  启动中心B - 上海瑞金医院 (端口: 5002)..." -ForegroundColor Cyan
$centerBProcess = Start-Process python -ArgumentList "app.py" `
    -WorkingDirectory "$ProjectRoot\clients\center-b" -PassThru -WindowStyle Normal
$processes += $centerBProcess
Start-Sleep -Seconds 1

# 启动客户端C
Write-Host "  启动中心C - 广州中山医院 (端口: 5003)..." -ForegroundColor Cyan
$centerCProcess = Start-Process python -ArgumentList "app.py" `
    -WorkingDirectory "$ProjectRoot\clients\center-c" -PassThru -WindowStyle Normal
$processes += $centerCProcess
Start-Sleep -Seconds 1

Write-Host "  ✓ 所有后端服务已启动" -ForegroundColor Green
Write-Host ""

# 启动前端开发服务器
Write-Host "[5/6] 启动前端开发服务器 (端口: 5173)..." -ForegroundColor Yellow
$frontendProcess = Start-Process npm -ArgumentList "run dev" `
    -WorkingDirectory "$ProjectRoot\frontend" -PassThru -WindowStyle Normal
$processes += $frontendProcess
Start-Sleep -Seconds 5

Write-Host "  ✓ 前端开发服务器已启动" -ForegroundColor Green
Write-Host ""

# 显示访问信息
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  服务启动完成！" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "  前端访问地址:" -ForegroundColor Yellow
Write-Host "    http://localhost:5173" -ForegroundColor White
Write-Host ""
Write-Host "  后端API地址:" -ForegroundColor Yellow
Write-Host "    https://localhost:8000" -ForegroundColor White
Write-Host "    https://localhost:8000/docs (Swagger文档)" -ForegroundColor White
Write-Host ""
Write-Host "  客户端地址:" -ForegroundColor Yellow
Write-Host "    中心A: https://localhost:5001" -ForegroundColor White
Write-Host "    中心B: https://localhost:5002" -ForegroundColor White
Write-Host "    中心C: https://localhost:5003" -ForegroundColor White
Write-Host ""
Write-Host "  默认登录账号:" -ForegroundColor Yellow
Write-Host "    用户名: admin" -ForegroundColor White
Write-Host "    密码: admin123" -ForegroundColor White
Write-Host ""
Write-Host "  按 Ctrl+C 停止所有服务" -ForegroundColor Red
Write-Host "  或手动关闭各终端窗口" -ForegroundColor Red
Write-Host ""

# 等待用户中断
try {
    $processes | Wait-Process
} catch {
    Write-Host ""
    Write-Host "正在停止所有服务..." -ForegroundColor Red
    foreach ($proc in $processes) {
        if (-not $proc.HasExited) {
            Stop-Process -Id $proc.Id -Force -ErrorAction SilentlyContinue
        }
    }
    Write-Host "所有服务已停止" -ForegroundColor Green
}
