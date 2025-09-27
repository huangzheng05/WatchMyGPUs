# 创建GPU监控脚本
gpu_monitor_script = '''#!/usr/bin/env python3
"""
GPU监控脚本
用于监控指定GPU的使用情况，并在空闲或卡死时发送邮件通知
"""

import subprocess
import json
import time
import smtplib
import email.mime.text
import email.mime.multipart
from datetime import datetime
import logging
import argparse
import sys
import os
from collections import defaultdict, deque

class GPUMonitor:
    def __init__(self, gpu_ids, email_config, check_interval=30):
        """
        GPU监控器初始化
        
        Args:
            gpu_ids: 要监控的GPU编号列表
            email_config: 邮箱配置字典
            check_interval: 检查间隔（秒），默认30秒
        """
        self.gpu_ids = gpu_ids
        self.email_config = email_config
        self.check_interval = check_interval
        
        # 状态定义阈值
        self.idle_threshold = 10  # GPU使用率低于10%视为空闲
        self.memory_idle_threshold = 5  # 显存使用低于5%视为空闲
        self.stuck_threshold = 300  # 5分钟内状态无变化视为卡死
        self.temperature_alert = 85  # 温度超过85°C报警
        
        # 历史状态记录，用于检测卡死
        self.gpu_history = defaultdict(lambda: deque(maxlen=10))  # 保留最近10次记录
        self.last_notification = defaultdict(dict)  # 避免重复通知
        
        # 设置日志
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler('gpu_monitor.log'),
                logging.StreamHandler()
            ]
        )
        self.logger = logging.getLogger(__name__)
        
    def get_gpu_info(self):
        """
        获取GPU信息
        """
        try:
            # 使用nvidia-smi获取GPU信息
            cmd = [
                'nvidia-smi',
                '--query-gpu=index,name,utilization.gpu,memory.used,memory.total,temperature.gpu,power.draw,power.limit',
                '--format=csv,noheader,nounits'
            ]
            
            result = subprocess.run(cmd, capture_output=True, text=True, check=True)
            lines = result.stdout.strip().split('\\n')
            
            gpu_info = {}
            for line in lines:
                if line.strip():
                    parts = [p.strip() for p in line.split(',')]
                    gpu_id = int(parts[0])
                    
                    if gpu_id in self.gpu_ids:
                        gpu_info[gpu_id] = {
                            'id': gpu_id,
                            'name': parts[1],
                            'utilization': float(parts[2]),
                            'memory_used': float(parts[3]),
                            'memory_total': float(parts[4]),
                            'temperature': float(parts[5]),
                            'power_draw': float(parts[6]) if parts[6] != '[N/A]' else 0,
                            'power_limit': float(parts[7]) if parts[7] != '[N/A]' else 0,
                            'timestamp': datetime.now()
                        }
                        
                        # 计算显存使用百分比
                        gpu_info[gpu_id]['memory_percent'] = (
                            gpu_info[gpu_id]['memory_used'] / 
                            gpu_info[gpu_id]['memory_total'] * 100
                        )
            
            return gpu_info
            
        except subprocess.CalledProcessError as e:
            self.logger.error(f"执行nvidia-smi失败: {e}")
            return {}
        except Exception as e:
            self.logger.error(f"获取GPU信息时发生错误: {e}")
            return {}
    
    def is_gpu_idle(self, gpu_info):
        """
        判断GPU是否空闲
        
        定义：GPU使用率 < 10% 且 显存使用率 < 5%
        """
        return (gpu_info['utilization'] < self.idle_threshold and 
                gpu_info['memory_percent'] < self.memory_idle_threshold)
    
    def is_gpu_stuck(self, gpu_id, gpu_info):
        """
        判断GPU是否卡死
        
        定义：连续5分钟内使用率和显存使用没有显著变化（变化 < 2%）
        """
        self.gpu_history[gpu_id].append({
            'utilization': gpu_info['utilization'],
            'memory_percent': gpu_info['memory_percent'],
            'timestamp': gpu_info['timestamp']
        })
        
        history = list(self.gpu_history[gpu_id])
        if len(history) < 2:
            return False
        
        # 检查最近5分钟的记录
        now = datetime.now()
        recent_records = [
            record for record in history 
            if (now - record['timestamp']).total_seconds() < self.stuck_threshold
        ]
        
        if len(recent_records) < 5:  # 需要至少5个数据点
            return False
        
        # 计算使用率和显存的变化范围
        utilizations = [r['utilization'] for r in recent_records]
        memory_percents = [r['memory_percent'] for r in recent_records]
        
        util_range = max(utilizations) - min(utilizations)
        memory_range = max(memory_percents) - min(memory_percents)
        
        # 如果使用率和显存变化都很小，且GPU不是完全空闲，可能是卡死
        if util_range < 2 and memory_range < 2:
            # 排除完全空闲的情况
            avg_util = sum(utilizations) / len(utilizations)
            avg_memory = sum(memory_percents) / len(memory_percents)
            
            if avg_util > 5 or avg_memory > 5:  # 不是完全空闲
                return True
        
        return False
    
    def send_email_notification(self, subject, content):
        """
        发送邮件通知
        """
        try:
            # 创建邮件
            msg = email.mime.multipart.MIMEMultipart()
            msg['From'] = self.email_config['sender_email']
            msg['To'] = self.email_config['receiver_email']
            msg['Subject'] = subject
            
            # 添加邮件内容
            msg.attach(email.mime.text.MIMEText(content, 'plain', 'utf-8'))
            
            # 连接SMTP服务器
            server = smtplib.SMTP(self.email_config['smtp_server'], self.email_config['smtp_port'])
            server.starttls()
            server.login(self.email_config['sender_email'], self.email_config['password'])
            
            # 发送邮件
            text = msg.as_string()
            server.sendmail(self.email_config['sender_email'], self.email_config['receiver_email'], text)
            server.quit()
            
            self.logger.info(f"邮件通知已发送: {subject}")
            return True
            
        except Exception as e:
            self.logger.error(f"发送邮件失败: {e}")
            return False
    
    def should_notify(self, gpu_id, notification_type):
        """
        检查是否应该发送通知（避免重复通知）
        """
        now = datetime.now()
        last_notify_time = self.last_notification[gpu_id].get(notification_type)
        
        if last_notify_time is None:
            return True
        
        # 同类型通知间隔至少30分钟
        if (now - last_notify_time).total_seconds() > 1800:
            return True
            
        return False
    
    def update_notification_time(self, gpu_id, notification_type):
        """
        更新通知时间
        """
        self.last_notification[gpu_id][notification_type] = datetime.now()
    
    def format_gpu_status(self, gpu_info):
        """
        格式化GPU状态信息
        """
        return f"""
GPU {gpu_info['id']} ({gpu_info['name']})
├─ 使用率: {gpu_info['utilization']:.1f}%
├─ 显存: {gpu_info['memory_used']:.0f}MB / {gpu_info['memory_total']:.0f}MB ({gpu_info['memory_percent']:.1f}%)
├─ 温度: {gpu_info['temperature']:.0f}°C
├─ 功耗: {gpu_info['power_draw']:.1f}W / {gpu_info['power_limit']:.1f}W
└─ 时间: {gpu_info['timestamp'].strftime('%Y-%m-%d %H:%M:%S')}
        """
    
    def monitor(self):
        """
        开始监控
        """
        self.logger.info(f"开始监控GPU: {self.gpu_ids}")
        self.logger.info(f"检查间隔: {self.check_interval}秒")
        self.logger.info(f"空闲阈值: GPU使用率 < {self.idle_threshold}%, 显存 < {self.memory_idle_threshold}%")
        self.logger.info(f"卡死检测: {self.stuck_threshold}秒内状态无变化")
        
        try:
            while True:
                gpu_info_dict = self.get_gpu_info()
                
                if not gpu_info_dict:
                    self.logger.warning("未能获取到GPU信息")
                    time.sleep(self.check_interval)
                    continue
                
                for gpu_id, gpu_info in gpu_info_dict.items():
                    # 检查空闲状态
                    if self.is_gpu_idle(gpu_info):
                        if self.should_notify(gpu_id, 'idle'):
                            subject = f"🟢 GPU {gpu_id} 空闲通知"
                            content = f"GPU {gpu_id} 现在处于空闲状态，可以使用：\\n\\n{self.format_gpu_status(gpu_info)}"
                            
                            if self.send_email_notification(subject, content):
                                self.update_notification_time(gpu_id, 'idle')
                    
                    # 检查卡死状态
                    if self.is_gpu_stuck(gpu_id, gpu_info):
                        if self.should_notify(gpu_id, 'stuck'):
                            subject = f"🔴 GPU {gpu_id} 疑似卡死警报"
                            content = f"GPU {gpu_id} 可能已经卡死，请检查：\\n\\n{self.format_gpu_status(gpu_info)}"
                            
                            if self.send_email_notification(subject, content):
                                self.update_notification_time(gpu_id, 'stuck')
                    
                    # 检查温度过高
                    if gpu_info['temperature'] > self.temperature_alert:
                        if self.should_notify(gpu_id, 'temperature'):
                            subject = f"🌡️ GPU {gpu_id} 温度过高警报"
                            content = f"GPU {gpu_id} 温度过高 ({gpu_info['temperature']:.0f}°C)：\\n\\n{self.format_gpu_status(gpu_info)}"
                            
                            if self.send_email_notification(subject, content):
                                self.update_notification_time(gpu_id, 'temperature')
                    
                    # 打印当前状态
                    status = "空闲" if self.is_gpu_idle(gpu_info) else "忙碌"
                    self.logger.info(
                        f"GPU {gpu_id}: {status} | "
                        f"使用率: {gpu_info['utilization']:.1f}% | "
                        f"显存: {gpu_info['memory_percent']:.1f}% | "
                        f"温度: {gpu_info['temperature']:.0f}°C"
                    )
                
                time.sleep(self.check_interval)
                
        except KeyboardInterrupt:
            self.logger.info("监控已停止")
        except Exception as e:
            self.logger.error(f"监控过程中发生错误: {e}")

def main():
    """
    主函数 - 解析命令行参数并启动监控
    """
    parser = argparse.ArgumentParser(description='GPU监控脚本')
    parser.add_argument('--gpus', nargs='+', type=int, required=True,
                       help='要监控的GPU编号列表，例如: --gpus 0 1 2')
    parser.add_argument('--interval', type=int, default=30,
                       help='检查间隔（秒），默认30秒')
    parser.add_argument('--config', type=str, default='email_config.json',
                       help='邮箱配置文件路径')
    
    args = parser.parse_args()
    
    # 读取邮箱配置
    if not os.path.exists(args.config):
        print(f"邮箱配置文件不存在: {args.config}")
        print("请创建配置文件，格式如下:")
        print("""{
    "sender_email": "your_email@qq.com",
    "password": "your_app_password",
    "receiver_email": "receiver@qq.com",
    "smtp_server": "smtp.qq.com",
    "smtp_port": 587
}""")
        sys.exit(1)
    
    try:
        with open(args.config, 'r', encoding='utf-8') as f:
            email_config = json.load(f)
    except Exception as e:
        print(f"读取邮箱配置文件失败: {e}")
        sys.exit(1)
    
    # 验证GPU编号
    try:
        result = subprocess.run(['nvidia-smi', '--list-gpus'], 
                              capture_output=True, text=True, check=True)
        available_gpus = len(result.stdout.strip().split('\\n'))
        
        for gpu_id in args.gpus:
            if gpu_id >= available_gpus or gpu_id < 0:
                print(f"GPU {gpu_id} 不存在，可用GPU编号: 0-{available_gpus-1}")
                sys.exit(1)
                
    except subprocess.CalledProcessError:
        print("无法执行nvidia-smi命令，请确保已安装NVIDIA驱动")
        sys.exit(1)
    
    # 启动监控
    monitor = GPUMonitor(args.gpus, email_config, args.interval)
    monitor.monitor()

if __name__ == "__main__":
    main()
'''

# 保存脚本文件
with open('gpu_monitor.py', 'w', encoding='utf-8') as f:
    f.write(gpu_monitor_script)

print("✅ GPU监控脚本已创建: gpu_monitor.py")