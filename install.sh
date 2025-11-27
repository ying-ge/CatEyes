#!/bin/bash
# CatEyes 安装脚本

echo "========================================="
echo "CatEyes 盲猫视觉辅助系统 - 安装脚本"
echo "========================================="

# 检查Python版本
echo "检查Python版本..."
python3 --version || { echo "错误: 未找到Python3"; exit 1; }

# 创建虚拟环境（可选）
read -p "是否创建虚拟环境? (y/n): " create_venv
if [ "$create_venv" = "y" ]; then
    echo "创建虚拟环境..."
    python3 -m venv venv
    source venv/bin/activate
    echo "虚拟环境已激活"
fi

# 安装依赖
echo "安装Python依赖..."
pip3 install --upgrade pip
pip3 install -r requirements.txt

# 检查是否在树莓派上
if [ -f /proc/device-tree/model ]; then
    echo "检测到树莓派设备"
    
    # 启用I2C（如果需要）
    read -p "是否启用I2C接口? (y/n): " enable_i2c
    if [ "$enable_i2c" = "y" ]; then
        echo "启用I2C..."
        sudo raspi-config nonint do_i2c 0
    fi
    
    # 启用摄像头（如果需要）
    read -p "是否启用摄像头接口? (y/n): " enable_camera
    if [ "$enable_camera" = "y" ]; then
        echo "启用摄像头..."
        sudo raspi-config nonint do_camera 0
    fi
fi

# 创建必要的目录
echo "创建必要的目录..."
mkdir -p logs/images
mkdir -p models

# 设置权限
echo "设置脚本执行权限..."
chmod +x main.py

echo "========================================="
echo "安装完成！"
echo "========================================="
echo "使用以下命令运行系统:"
echo "  python3 main.py"
echo ""
echo "或使用调试模式:"
echo "  python3 main.py --debug"
echo "========================================="

