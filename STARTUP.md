# CoPaw 启动脚本

## 一键启动命令

### 方式 1: 使用 pip 安装后启动 (推荐)

```bash
# 安装 Copaw
pip install copaw

# 初始化 (首次运行)
copaw init --defaults

# 启动应用
copaw app
```

### 方式 2: 从源码开发模式启动

```bash
# 1. 克隆项目
git clone https://github.com/agentscope-ai/CoPaw.git
cd CoPaw

# 2. 安装依赖
pip install -e ".[dev,full]"

# 3. 初始化配置
copaw init --defaults

# 4. 启动应用
copaw app
```

### 方式 3: Windows 一键脚本

```powershell
# PowerShell (推荐)
irm https://copaw.agentscope.io/install.ps1 | iex

# 或 CMD
curl -fsSL https://copaw.agentscope.io/install.bat -o install.bat && install.bat
```

### 方式 4: macOS/Linux 一键脚本

```bash
# 基本安装
curl -fsSL https://copaw.agentscope.io/install.sh | bash

# 带 Ollama 支持
curl -fsSL https://copaw.agentscope.io/install.sh | bash -s -- --extras ollama

# 多个 extras
curl -fsSL https://copaw.agentscope.io/install.sh | bash -s -- --extras ollama,llamacpp
```

---

## 启动后访问

- **Web Console**: http://127.0.0.1:8088/
- 首次启动后可在浏览器中配置 API Key、添加频道等

---

## 常用命令

```bash
# 启动应用
copaw app

# 查看版本
copaw --version

# 查看帮助
copaw --help

# 初始化
copaw init

# 管理技能
copaw skills list
copaw skills install <skill_name>

# 管理渠道
copaw channels list
copaw channels add <channel_name>

# 管理模型提供商
copaw providers list
```

---

## 开发相关命令

```bash
# 运行测试
pytest

# 运行单个测试文件
pytest tests/unit/providers/test_openai_provider.py

# 运行预提交检查
pre-commit run --all-files

# 前端开发
cd console && npm run dev

# 前端构建
cd console && npm run build
```
