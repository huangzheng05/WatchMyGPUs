# 创建邮箱配置文件模板
email_config_template = '''{
    "sender_email": "your_email@qq.com",
    "password": "your_app_password",
    "receiver_email": "receiver@qq.com",
    "smtp_server": "smtp.qq.com",
    "smtp_port": 587
}'''

with open('email_config_template.json', 'w', encoding='utf-8') as f:
    f.write(email_config_template)

# 创建Docker环境的requirements.txt
requirements = '''# GPU监控脚本依赖包
# 基本Python标准库已包含所需模块，无需额外安装
# 需要系统级别安装：
# - nvidia-smi (通过NVIDIA驱动安装)
# - CUDA工具包 (可选，已在描述中提及已安装)'''

with open('requirements.txt', 'w', encoding='utf-8') as f:
    f.write(requirements)

# 创建启动脚本
start_script = '''#!/bin/bash
# GPU监控启动脚本

echo "=== GPU监控脚本启动器 ==="
echo

# 检查nvidia-smi是否可用
if ! command -v nvidia-smi &> /dev/null; then
    echo "❌ nvidia-smi命令不可用，请确保已安装NVIDIA驱动"
    exit 1
fi

# 显示可用GPU
echo "📋 可用GPU列表："
nvidia-smi --list-gpus
echo

# 检查邮箱配置文件
if [ ! -f "email_config.json" ]; then
    echo "⚠️  邮箱配置文件不存在，正在创建模板..."
    cp email_config_template.json email_config.json
    echo "📝 请编辑 email_config.json 文件，填入正确的邮箱配置"
    echo "   sender_email: 发送方QQ邮箱"
    echo "   password: QQ邮箱授权码（不是登录密码）"
    echo "   receiver_email: 接收方邮箱"
    echo
    echo "🔗 QQ邮箱授权码获取方法："
    echo "   1. 登录QQ邮箱 → 设置 → 账户"
    echo "   2. 开启POP3/IMAP/SMTP/Exchange服务"
    echo "   3. 生成授权码并填入password字段"
    echo
    exit 1
fi

# 默认参数
DEFAULT_GPUS="0"
DEFAULT_INTERVAL="30"

# 读取用户输入
echo "🖥️  请输入要监控的GPU编号 (空格分隔，默认: $DEFAULT_GPUS):"
read -r GPU_INPUT
GPUS=${GPU_INPUT:-$DEFAULT_GPUS}

echo "⏱️  请输入检查间隔秒数 (默认: $DEFAULT_INTERVAL):"
read -r INTERVAL_INPUT
INTERVAL=${INTERVAL_INPUT:-$DEFAULT_INTERVAL}

echo
echo "🚀 启动GPU监控..."
echo "   监控GPU: $GPUS"
echo "   检查间隔: ${INTERVAL}秒"
echo "   按 Ctrl+C 停止监控"
echo

# 启动监控
python3 gpu_monitor.py --gpus $GPUS --interval $INTERVAL --config email_config.json'''

with open('start_monitor.sh', 'w', encoding='utf-8') as f:
    f.write(start_script)

# 创建使用说明文档
readme = '''# GPU监控脚本使用说明

## 功能特性

### 监控指标
- **GPU使用率**: 实时监控GPU计算使用情况
- **显存使用**: 监控显存占用情况和百分比
- **GPU温度**: 监控设备温度，防止过热
- **功耗监控**: 显示当前功耗和功耗限制

### 智能检测

#### 空闲检测
- **定义**: GPU使用率 < 10% 且显存使用 < 5%
- **适当频率**: 默认30秒检查一次，可自定义
- **通知机制**: 发现空闲时立即邮件通知

#### 卡死检测  
- **定义**: 连续5分钟内使用率和显存变化 < 2%
- **智能过滤**: 排除正常空闲状态，只检测异常卡死
- **持续监控**: 基于历史数据滑动窗口分析

#### 温度报警
- **阈值**: 超过85°C自动报警
- **预防措施**: 及时发现过热问题

## 安装和配置

### 1. 环境要求
- Linux Docker环境
- 已安装NVIDIA驱动和nvidia-smi
- Python 3.6+

### 2. 邮箱配置
1. 复制并编辑邮箱配置文件：
   ```bash
   cp email_config_template.json email_config.json
   ```

2. 获取QQ邮箱授权码：
   - 登录QQ邮箱 → 设置 → 账户
   - 开启POP3/IMAP/SMTP服务
   - 生成授权码（不是登录密码）

3. 填写配置文件：
   ```json
   {
       "sender_email": "your_email@qq.com",
       "password": "your_app_password",  
       "receiver_email": "receiver@qq.com",
       "smtp_server": "smtp.qq.com",
       "smtp_port": 587
   }
   ```

## 使用方法

### 方法1: 使用启动脚本（推荐）
```bash
chmod +x start_monitor.sh
./start_monitor.sh
```

### 方法2: 直接运行
```bash
# 监控单个GPU
python3 gpu_monitor.py --gpus 0

# 监控多个GPU，自定义检查间隔
python3 gpu_monitor.py --gpus 0 1 2 --interval 60

# 指定配置文件
python3 gpu_monitor.py --gpus 0 --config my_email_config.json
```

## 参数说明

- `--gpus`: 要监控的GPU编号列表（必需）
- `--interval`: 检查间隔秒数（默认30秒）
- `--config`: 邮箱配置文件路径（默认email_config.json）

## 阈值配置

可在脚本中修改以下阈值：
- `idle_threshold = 10`: GPU使用率空闲阈值(%)
- `memory_idle_threshold = 5`: 显存使用空闲阈值(%)
- `stuck_threshold = 300`: 卡死检测时间窗口(秒)
- `temperature_alert = 85`: 温度报警阈值(°C)

## 通知机制

### 防重复通知
- 同类型通知间隔至少30分钟
- 避免频繁发送相同警报

### 邮件内容
- 详细的GPU状态信息
- 时间戳和具体数值
- 清晰的状态描述

## 日志记录

- 控制台实时输出
- 自动生成`gpu_monitor.log`日志文件
- 记录所有监控事件和错误信息

## 停止监控

按 `Ctrl+C` 优雅停止监控程序。

## 故障排除

1. **nvidia-smi命令不可用**
   - 确认NVIDIA驱动已正确安装
   - 检查Docker容器GPU权限

2. **邮件发送失败**
   - 验证QQ邮箱授权码正确性
   - 检查网络连接和防火墙设置

3. **GPU编号错误**
   - 使用`nvidia-smi --list-gpus`查看可用GPU
   - 确认输入的GPU编号存在

## Docker运行建议

```bash
# 运行时需要GPU访问权限
docker run --gpus all -v /path/to/scripts:/app -it your_image
```
'''

with open('README.md', 'w', encoding='utf-8') as f:
    f.write(readme)

print("✅ 相关文件已创建完成:")
print("📁 gpu_monitor.py - 主监控脚本")  
print("📁 email_config_template.json - 邮箱配置模板")
print("📁 start_monitor.sh - 启动脚本")
print("📁 requirements.txt - 依赖说明")
print("📁 README.md - 详细使用说明")