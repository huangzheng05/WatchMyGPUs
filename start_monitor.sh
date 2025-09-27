#!/bin/bash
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
python3 gpu_monitor.py --gpus $GPUS --interval $INTERVAL --config email_config.json