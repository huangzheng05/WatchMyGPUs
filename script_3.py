# 创建测试脚本
test_script = '''#!/usr/bin/env python3
"""
GPU监控测试脚本
用于验证nvidia-smi可用性和邮箱配置
"""

import subprocess
import json
import smtplib
import email.mime.text
import email.mime.multipart
import sys
import os

def test_nvidia_smi():
    """测试nvidia-smi是否可用"""
    print("🔍 测试nvidia-smi可用性...")
    try:
        result = subprocess.run(['nvidia-smi'], capture_output=True, text=True, check=True)
        print("✅ nvidia-smi可用")
        
        # 显示GPU列表
        result = subprocess.run(['nvidia-smi', '--list-gpus'], capture_output=True, text=True, check=True)
        gpus = result.stdout.strip().split('\\n')
        print(f"📊 发现 {len(gpus)} 个GPU:")
        for i, gpu in enumerate(gpus):
            print(f"   GPU {i}: {gpu.split(':', 1)[1].strip() if ':' in gpu else gpu}")
        
        return True
    except subprocess.CalledProcessError as e:
        print("❌ nvidia-smi不可用")
        print(f"错误: {e}")
        return False
    except FileNotFoundError:
        print("❌ 未找到nvidia-smi命令")
        print("请确保已安装NVIDIA驱动")
        return False

def test_email_config():
    """测试邮箱配置"""
    print("\\n📧 测试邮箱配置...")
    
    config_file = 'email_config.json'
    if not os.path.exists(config_file):
        print(f"❌ 配置文件不存在: {config_file}")
        print("请先复制email_config_template.json并重命名为email_config.json")
        return False
    
    try:
        with open(config_file, 'r', encoding='utf-8') as f:
            config = json.load(f)
        
        required_keys = ['sender_email', 'password', 'receiver_email', 'smtp_server', 'smtp_port']
        missing_keys = [key for key in required_keys if key not in config]
        
        if missing_keys:
            print(f"❌ 配置文件缺少字段: {missing_keys}")
            return False
        
        # 检查是否还是模板内容
        if config['sender_email'] == 'your_email@qq.com':
            print("⚠️  配置文件似乎还是模板内容，请填入真实的邮箱信息")
            return False
        
        print("✅ 配置文件格式正确")
        print(f"   发送方: {config['sender_email']}")
        print(f"   接收方: {config['receiver_email']}")
        print(f"   SMTP服务器: {config['smtp_server']}:{config['smtp_port']}")
        
        return config
        
    except json.JSONDecodeError:
        print("❌ 配置文件JSON格式错误")
        return False
    except Exception as e:
        print(f"❌ 读取配置文件失败: {e}")
        return False

def test_email_connection(config):
    """测试邮箱连接"""
    print("\\n🔐 测试邮箱连接...")
    
    try:
        # 测试邮件内容
        subject = "GPU监控测试邮件"
        content = f"""这是GPU监控系统的测试邮件。

如果您收到这封邮件，说明邮箱配置正确！

发送时间: {subprocess.run(['date'], capture_output=True, text=True).stdout.strip()}
测试来源: GPU监控脚本配置测试

---
GPU Monitor Test Email
"""
        
        # 创建邮件
        msg = email.mime.multipart.MIMEMultipart()
        msg['From'] = config['sender_email']
        msg['To'] = config['receiver_email']
        msg['Subject'] = subject
        msg.attach(email.mime.text.MIMEText(content, 'plain', 'utf-8'))
        
        # 连接SMTP服务器
        print("🔄 连接SMTP服务器...")
        server = smtplib.SMTP(config['smtp_server'], config['smtp_port'])
        server.starttls()
        
        print("🔄 登录邮箱...")
        server.login(config['sender_email'], config['password'])
        
        print("🔄 发送测试邮件...")
        server.sendmail(config['sender_email'], config['receiver_email'], msg.as_string())
        server.quit()
        
        print("✅ 测试邮件发送成功！")
        print(f"   请检查 {config['receiver_email']} 的收件箱")
        return True
        
    except smtplib.SMTPAuthenticationError:
        print("❌ 邮箱认证失败")
        print("请检查:")
        print("   1. 邮箱地址是否正确")
        print("   2. 授权码是否正确（不是登录密码）")
        print("   3. 是否已开启POP3/SMTP服务")
        return False
    except Exception as e:
        print(f"❌ 邮件发送失败: {e}")
        return False

def main():
    """主测试函数"""
    print("🧪 GPU监控系统配置测试")
    print("=" * 40)
    
    # 测试nvidia-smi
    nvidia_ok = test_nvidia_smi()
    
    # 测试邮箱配置
    email_config = test_email_config()
    
    if not nvidia_ok:
        print("\\n❌ nvidia-smi测试失败，请检查NVIDIA驱动安装")
        sys.exit(1)
    
    if not email_config:
        print("\\n❌ 邮箱配置测试失败，请检查配置文件")
        sys.exit(1)
    
    # 询问是否测试邮件发送
    print("\\n❓ 是否发送测试邮件验证邮箱配置？(y/N): ", end="")
    response = input().strip().lower()
    
    if response in ['y', 'yes']:
        email_ok = test_email_connection(email_config)
        if not email_ok:
            print("\\n❌ 邮件发送测试失败")
            sys.exit(1)
    else:
        print("⏭️  跳过邮件发送测试")
    
    print("\\n🎉 所有测试通过！GPU监控系统配置正确")
    print("\\n💡 现在可以运行以下命令启动监控:")
    print("   ./start_monitor.sh")
    print("   或")
    print("   python3 gpu_monitor.py --gpus 0 1")

if __name__ == "__main__":
    main()
'''

# 保存测试脚本
with open('test_config.py', 'w', encoding='utf-8') as f:
    f.write(test_script)

# 创建systemd服务文件模板（可选）
service_template = '''[Unit]
Description=GPU Monitor Service
After=graphical.target

[Service]
Type=simple
User=your_username
WorkingDirectory=/path/to/gpu/monitor
ExecStart=/usr/bin/python3 gpu_monitor.py --gpus 0 1 --interval 30
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
'''

with open('gpu-monitor.service.template', 'w', encoding='utf-8') as f:
    f.write(service_template)

print("✅ 附加文件已创建:")
print("📁 test_config.py - 配置测试脚本")
print("📁 gpu-monitor.service.template - systemd服务模板")
print()
print("🚀 快速开始:")
print("1. chmod +x test_config.py start_monitor.sh")
print("2. ./test_config.py  # 测试配置")
print("3. ./start_monitor.sh  # 启动监控")