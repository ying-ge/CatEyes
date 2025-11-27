# 硬件实现文件

## Arduino代码

### arduino_stimulator.ino

基于Arduino的多通道神经刺激控制器。

**功能**：
- 16通道独立控制
- 串口命令控制
- 安全电流限制
- PWM精确控制

**使用方法**：
1. 安装Arduino IDE
2. 安装库：Adafruit_PWMServoDriver
3. 上传代码到Arduino
4. 通过串口发送命令

**命令格式**：
- `SET,通道号,电流值` - 设置单个通道
- `ALL,电流值` - 设置所有通道
- `OFF` - 关闭所有通道
- `STATUS` - 显示状态

**示例**：
```
SET,0,1.5    # 通道0设置为1.5mA
ALL,0.5      # 所有通道设置为0.5mA
OFF          # 关闭所有
```

## 连接示意图

```
Arduino Nano
  ↓ (I2C: SDA, SCL)
PCA9685 PWM模块
  ↓ (PWM输出 × 16)
LM317恒流源模块 × 16
  ↓
限流电阻 1kΩ × 16
  ↓
电极接口
```

## 元件购买

所有元件可在淘宝购买：
- Arduino Nano
- PCA9685模块
- LM317模块
- 电阻、连接线等

详见 `docs/hardware_procurement.md`

