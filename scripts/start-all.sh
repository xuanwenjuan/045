#!/bin/bash
# 联邦学习医疗影像诊断平台 - 一键启动脚本 (Linux/Mac)
# 使用方法: bash scripts/start-all.sh

set -e

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

echo "========================================"
echo -e "\033[36m  联邦学习医疗影像诊断平台 - 启动脚本\033[0m"
echo "========================================"
echo ""

# 检查证书
echo -e "\033[33m[1/6] 检查TLS证书...\033[0m"
CERT_FILES=("ca.crt" "server.crt" "server.key" "client-a.crt" "client-a.key" "client-b.crt" "client-b.key" "client-c.crt" "client-c.key")
ALL_CERTS_EXIST=true
for cert in "${CERT_FILES[@]}"; do
    if [ ! -f "$PROJECT_ROOT/certs/$cert" ]; then
        ALL_CERTS_EXIST=false
        break
    fi
done
if [ "$ALL_CERTS_EXIST" = false ]; then
    echo -e "\033[35m  证书不存在，正在生成...\033[0m"
    python3 "$PROJECT_ROOT/certs/generate_certs.py"
fi
echo -e "\033[32m  ✓ 证书检查完成\033[0m"
echo ""

# 安装Python依赖
echo -e "\033[33m[2/6] 安装Python依赖...\033[0m"
PYTHON_DIRS=("aggregator" "clients/center-a" "clients/center-b" "clients/center-c")
for dir in "${PYTHON_DIRS[@]}"; do
    REQ_PATH="$PROJECT_ROOT/$dir/requirements.txt"
    if [ -f "$REQ_PATH" ]; then
        echo -e "\033[36m  安装 $dir 依赖...\033[0m"
        pip3 install -r "$REQ_PATH"
    fi
done
echo -e "\033[32m  ✓ Python依赖安装完成\033[0m"
echo ""

# 检查前端依赖
echo -e "\033[33m[3/6] 检查前端依赖...\033[0m"
if [ ! -d "$PROJECT_ROOT/frontend/node_modules" ]; then
    echo -e "\033[35m  前端依赖不存在，正在安装...\033[0m"
    cd "$PROJECT_ROOT/frontend"
    npm install
fi
echo -e "\033[32m  ✓ 前端依赖检查完成\033[0m"
echo ""

# 定义清理函数
cleanup() {
    echo ""
    echo -e "\033[31m正在停止所有服务...\033[0m"
    for pid in "${PIDS[@]}"; do
        if kill -0 "$pid" 2>/dev/null; then
            kill -9 "$pid" 2>/dev/null || true
        fi
    done
    echo -e "\033[32m所有服务已停止\033[0m"
    exit 0
}
trap cleanup SIGINT SIGTERM

# 启动服务
echo -e "\033[33m[4/6] 启动服务...\033[0m"
PIDS=()

# 启动聚合服务器
echo -e "\033[36m  启动聚合服务器 (端口: 8000)...\033[0m"
cd "$PROJECT_ROOT/aggregator"
python3 -m uvicorn main:app --host 0.0.0.0 --port 8000 \
    --ssl-keyfile ../certs/server.key --ssl-certfile ../certs/server.crt &
PIDS+=($!)
sleep 3

# 启动客户端A
echo -e "\033[36m  启动中心A - 北京协和医院 (端口: 5001)...\033[0m"
cd "$PROJECT_ROOT/clients/center-a"
python3 app.py &
PIDS+=($!)
sleep 1

# 启动客户端B
echo -e "\033[36m  启动中心B - 上海瑞金医院 (端口: 5002)...\033[0m"
cd "$PROJECT_ROOT/clients/center-b"
python3 app.py &
PIDS+=($!)
sleep 1

# 启动客户端C
echo -e "\033[36m  启动中心C - 广州中山医院 (端口: 5003)...\033[0m"
cd "$PROJECT_ROOT/clients/center-c"
python3 app.py &
PIDS+=($!)
sleep 1

echo -e "\033[32m  ✓ 所有后端服务已启动\033[0m"
echo ""

# 启动前端开发服务器
echo -e "\033[33m[5/6] 启动前端开发服务器 (端口: 5173)...\033[0m"
cd "$PROJECT_ROOT/frontend"
npm run dev &
PIDS+=($!)
sleep 5

echo -e "\033[32m  ✓ 前端开发服务器已启动\033[0m"
echo ""

# 显示访问信息
echo "========================================"
echo -e "\033[32m  服务启动完成！\033[0m"
echo "========================================"
echo ""
echo -e "\033[33m  前端访问地址:\033[0m"
echo -e "\033[37m    http://localhost:5173\033[0m"
echo ""
echo -e "\033[33m  后端API地址:\033[0m"
echo -e "\033[37m    https://localhost:8000\033[0m"
echo -e "\033[37m    https://localhost:8000/docs (Swagger文档)\033[0m"
echo ""
echo -e "\033[33m  客户端地址:\033[0m"
echo -e "\033[37m    中心A: https://localhost:5001\033[0m"
echo -e "\033[37m    中心B: https://localhost:5002\033[0m"
echo -e "\033[37m    中心C: https://localhost:5003\033[0m"
echo ""
echo -e "\033[33m  默认登录账号:\033[0m"
echo -e "\033[37m    用户名: admin\033[0m"
echo -e "\033[37m    密码: admin123\033[0m"
echo ""
echo -e "\033[31m  按 Ctrl+C 停止所有服务\033[0m"
echo ""

# 等待所有进程
for pid in "${PIDS[@]}"; do
    wait "$pid" 2>/dev/null || true
done
