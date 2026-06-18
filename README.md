# 基于联邦学习的多中心医疗影像辅助诊断平台

## 项目概述

本项目是一个完整的联邦学习医疗影像诊断平台，实现了多中心协同训练的肺结节辅助诊断系统。采用 **FedAvg** 联邦平均算法，支持3个独立医疗中心协同训练ResNet18模型，同时保护各中心数据隐私。

## 技术架构

```
┌─────────────────────────────────────────────────────────────┐
│                    前端 (Vue 3 + TypeScript)            │
│  仪表盘 | 影像上传 | 训练监控 | 模型管理 | 日志检索 │
└──────────────────────┬──────────────────────────────┘
                       │ HTTPS (TLS 1.3)
                       ▼
┌─────────────────────────────────────────────────────────────┐
│              聚合服务器 (FastAPI)                        │
│  FedAvg聚合 | 差分隐私 | 梯度加密 | 模型管理       │
└─────────┬───────────┬───────────┬───────────────────┘
          │           │           │
          ▼           ▼           ▼
┌──────────┐ ┌──────────┐ ┌──────────┐
│ 中心A    │ │ 中心B    │ │ 中心C    │
│ 北京协和  │ │ 上海瑞金  │ │ 广州中山  │
│ Flask     │ │ Flask     │ │ Flask     │
│ ResNet18 │ │ ResNet18 │ │ ResNet18 │
│ 本地训练  │ │ 本地训练  │ │ 本地训练  │
└──────────┘ └──────────┘ └──────────┘
```

## 核心特性

### 🔒 **隐私保护
- **TLS 1.3 全链路加密通信
- **差分隐私** (ε=0.1) 梯度加噪
- **Fernet** 对称加密梯度传输
- **数据不出域**：各中心原始数据永不离开本地

🤝 **联邦学习**
- **FedAvg** 加权聚合算法
- 按样本数加权聚合
- 异步训练调度
- 模型自动广播

🏥 **医疗影像**
- **DICOM** 格式支持
- **ResNet18** 预训练模型
- 肺结节二分类任务
- 窗宽窗位调节📊 **监控与日志
- **Elasticsearch** 日志检索
- **PostgreSQL** 元数据存储
- 实时训练状态监控
- 准确率趋势图表

## 目录结构

```
045/
├── aggregator/                 # 聚合服务器 (FastAPI)
│   ├── main.py              # 应用入口
│   ├── app/
│   │   ├── api/            # API路由
│   │   ├── fl/              # 联邦学习核心
│   │   ├── models/          # 数据库模型
│   │   ├── services/        # 业务服务
│   │   ├── clients/         # 外部客户端
│   │   └── repositories/   # 数据访问层
│   └── requirements.txt
│   └── .env
│
├── clients/                    # 医疗中心客户端 (Flask)
│   ├── center-a/            # 中心A - 北京协和医院
│   ├── center-b/            # 中心B - 上海瑞金医院
│   └── center-c/            # 中心C - 广州中山医院
│
├── frontend/                   # 前端 (Vue 3 + TypeScript)
│   ├── src/
│   │   ├── api/            # API模块
│   │   ├── components/     # 组件
│   │   ├── pages/          # 页面
│   │   ├── stores/         # 状态管理
│   │   ├── router/        # 路由
│   │   └── types/          # 类型定义
│   └── package.json
│
├── certs/                     # TLS证书
│   ├── generate_certs.py   # Python证书生成脚本
│   ├── generate_certs.ps1  # PowerShell证书生成脚本
│   └── generate_certs.sh   # Shell证书生成脚本
│
├── sql/                       # 数据库脚本
│   └── init_database.sql  # 数据库初始化脚本
│
├── scripts/                   # 启动脚本
│   ├── start-all.ps1        # Windows一键启动
│   └── start-all.sh         # Linux/Mac一键启动
│
└── README.md
```

## 快速开始

### 环境要求

- **Python**: 3.9+
- **Node.js**: 18+
- **PostgreSQL**: 13+
- **Elasticsearch**: 7.x+
- **npm** 或 **yarn**

### 一键启动

#### Windows

```powershell
# 打开PowerShell，进入项目目录
cd d:\AA_code\045

# 运行启动脚本
powershell -ExecutionPolicy Bypass -File scripts\start-all.ps1
```

#### Linux/Mac

```bash
cd /path/to/045

# 添加执行权限
chmod +x scripts/start-all.sh

# 运行启动脚本
bash scripts/start-all.sh
```

### 手动启动

#### 1. 生成TLS证书

```bash
# Python方式（推荐，跨平台）
python certs/generate_certs.py

# 或PowerShell
powershell -ExecutionPolicy Bypass -File certs/generate_certs.ps1

# 或Shell
bash certs/generate_certs.sh
```

#### 2. 初始化数据库

```sql
-- 在PostgreSQL中执行
psql -U postgres -f sql/init_database.sql
```

#### 3. 安装依赖

```bash
# 后端依赖
pip install -r aggregator/requirements.txt
pip install -r clients/center-a/requirements.txt
pip install -r clients/center-b/requirements.txt
pip install -r clients/center-c/requirements.txt

# 前端依赖
cd frontend
npm install
```

#### 4. 启动服务

```bash
# 启动聚合服务器
cd aggregator
python -m uvicorn main:app --host 0.0.0.0 --port 8000 \
    --ssl-keyfile ../certs/server.key --ssl-certfile ../certs/server.crt

# 启动中心A
cd ../clients/center-a
python app.py

# 启动中心B
cd ../clients/center-b
python app.py

# 启动中心C
cd ../clients/center-c
python app.py

# 启动前端
cd ../../frontend
npm run dev
```

## 访问地址

启动完成后，可以通过以下地址访问：

| 服务 | 地址 | 说明 |
|------|------|------|
| 前端 | http://localhost:5173 | 主界面 |
| 聚合服务器API | https://localhost:8000 | 后端API |
| Swagger文档 | https://localhost:8000/docs | API文档 |
| 中心A | https://localhost:5001 | 北京协和医院 |
| 中心B | https://localhost:5002 | 上海瑞金医院 |
| 中心C | https://localhost:5003 | 广州中山医院 |

## 默认账号

| 用户名 | 密码 | 角色 |
|--------|------|------|
| admin | admin123 | 管理员 |

## 功能模块

### 1. 首页仪表盘
- 全局模型准确率展示
- 各中心训练状态监控
- 统计卡片（总训练轮次、参与中心数、当前准确率
- 准确率趋势图表

### 2. 影像上传
- DICOM格式影像上传
- DICOM影像预览
- 窗宽窗位调节
- AI辅助诊断
- 诊断历史记录

### 3. 训练监控
- 开始/停止训练
- 训练参数配置
- 训练轮次历史
- 实时训练进度展示

### 4. 模型管理
- 当前模型信息
- 历史版本列表
- 模型下载

### 5. 中心管理
- 参与中心列表
- 中心详情查看
- 梯度上传历史
- 中心注册管理

### 6. 日志检索
- 多维度日志筛选
- 训练日志查看
- 聚合记录查询
- 日志统计分析

## 技术栈

### 前端
- **Vue 3** + **TypeScript** + **Vite**
- **Element Plus** (UI组件库)
- **Pinia** (状态管理)
- **Vue Router** (路由)
- **ECharts** (图表)
- **Axios** (HTTP请求)
- **Cornerstone.js** (医学影像)
- **dicom-parser** (DICOM解析)
- **Tailwind CSS** (样式)

### 后端
- **FastAPI** (聚合服务器)
- **Flask** (客户端)
- **PyTorch** (深度学习)
- **ResNet18** (基础模型)
- **SQLAlchemy** (ORM)
- **PostgreSQL** (关系数据库)
- **Elasticsearch** (日志搜索引擎)

### 安全与隐私
- **TLS 1.3** (通信加密)
- **Fernet** (梯度加密)
- **差分隐私** (ε=0.1)

## 联邦学习流程

```
1. 初始化
   │
   ▼
2. 广播全局模型
   │
   ▼
3. 各中心本地训练
   ├─ 加载本地CT数据集
   ├─ 训练ResNet18模型
   ├─ 计算梯度
   ├─ 差分隐私加噪 (ε=0.1)
   └─ Fernet加密梯度
   │
   ▼
4. 上传加密梯度
   │
   ▼
5. FedAvg加权聚合
   ├─ 解密梯度
   ├─ 按样本数加权
   └─ 生成新全局模型
   │
   ▼
6. 广播新模型
   │
   └─ 回到步骤3，循环训练
```

## 医疗中心配置

| 中心ID | 名称 | 端口 | 数据集大小 |
|--------|------|------|-----------|
| center-a | 北京协和医院 | 5001 | 100 |
| center-b | 上海瑞金医院 | 5002 | 120 |
| center-c | 广州中山医院 | 5003 | 90 |

## API接口

### 认证接口
- `POST /api/auth/login` - 用户登录

### 仪表盘接口
- `GET /api/dashboard/stats` - 统计数据
- `GET /api/dashboard/accuracy-history` - 准确率历史

### 训练接口
- `POST /api/training/start` - 开始训练
- `POST /api/training/stop` - 停止训练
- `GET /api/training/status` - 训练状态

### 中心接口
- `GET /api/centers` - 中心列表
- `GET /api/centers/{id}` - 中心详情

### 模型接口
- `GET /api/models/current` - 当前模型
- `GET /api/models/versions` - 模型版本列表

### 日志接口
- `GET /api/logs` - 日志列表
- `GET /api/logs/search` - 日志搜索

### 影像接口
- `POST /api/upload/dicom` - 上传DICOM
- `POST /api/upload/diagnose` - 影像诊断

## 数据库设计

### 核心表
- **centers** - 医疗中心
- **global_models** - 全局模型
- **model_versions** - 模型版本
- **training_rounds** - 训练轮次
- **gradient_uploads** - 梯度上传记录
- **diagnosis_records** - 诊断记录
- **users** - 用户表

## 安全说明

⚠️ **本项目仅用于学习和研究目的**

- 所有通信使用TLS 1.3加密
- 梯度传输使用Fernet对称加密
- 梯度添加差分隐私噪声 (ε=0.1)
- 各中心原始数据永不离开本地
- 支持双向TLS认证

## 常见问题

### 1. 证书问题
如果遇到证书相关错误，请重新生成证书：
```bash
python certs/generate_certs.py
```

### 2. 数据库连接
请确保PostgreSQL已启动，并正确配置.env文件中的数据库连接。

### 3. Elasticsearch连接
确保Elasticsearch服务已启动，默认连接地址为http://localhost:9200。

### 4. 前端跨域
前端开发服务器已配置代理，API请求会自动转发到后端。

## 开发说明

### 前端开发
```bash
cd frontend
npm run dev      # 开发模式
npm run build    # 生产构建
npm run check    # 类型检查
```

### 后端开发
```bash
cd aggregator
python -m uvicorn main:app --reload
```

## 许可证

MIT License

## 联系方式

如有问题或建议，请提交Issue。
