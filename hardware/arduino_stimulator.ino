/*
 * CatEyes 多通道神经刺激控制器
 * 基于Arduino的简化实现
 * 
 * 硬件连接：
 * - PCA9685 PWM模块（I2C）
 * - LM317恒流源模块 × 16
 * - 限流电阻 1kΩ × 16
 */

#include <Wire.h>
#include <Adafruit_PWMServoDriver.h>

// PCA9685 PWM驱动板
Adafruit_PWMServoDriver pwm = Adafruit_PWMServoDriver();

// 通道数量
#define NUM_CHANNELS 16

// 安全限制
#define MAX_CURRENT_MA 2.0    // 最大电流（毫安）
#define MIN_PWM 0
#define MAX_PWM 4095

// 电流校准参数
// LM317恒流源：I = 1.25V / R
// 假设R=1kΩ，最大电流约1.25mA
// 实际需要根据你的电路调整
#define CURRENT_PER_PWM 0.000305  // 每个PWM值对应的电流（mA）

void setup() {
  Serial.begin(115200);
  Serial.println("CatEyes 神经刺激控制器启动");
  
  // 初始化PCA9685
  pwm.begin();
  pwm.setOscillatorFrequency(27000000);
  pwm.setPWMFreq(1000);  // 1kHz PWM频率
  
  // 初始化所有通道为0
  for(int i = 0; i < NUM_CHANNELS; i++) {
    setChannelCurrent(i, 0.0);
  }
  
  Serial.println("初始化完成");
}

void loop() {
  // 检查串口命令
  if(Serial.available()) {
    String command = Serial.readStringUntil('\n');
    processCommand(command);
  }
  
  delay(10);
}

/*
 * 设置通道电流
 * channel: 通道号 (0-15)
 * current_ma: 电流值（毫安）
 */
void setChannelCurrent(int channel, float current_ma) {
  // 安全检查
  if(channel < 0 || channel >= NUM_CHANNELS) {
    Serial.println("错误：通道号超出范围");
    return;
  }
  
  if(current_ma < 0) current_ma = 0;
  if(current_ma > MAX_CURRENT_MA) {
    Serial.print("警告：电流超过限制，限制为");
    Serial.println(MAX_CURRENT_MA);
    current_ma = MAX_CURRENT_MA;
  }
  
  // 转换为PWM值
  int pwmValue = (int)(current_ma / CURRENT_PER_PWM);
  pwmValue = constrain(pwmValue, MIN_PWM, MAX_PWM);
  
  // 设置PWM
  pwm.setPWM(channel, 0, pwmValue);
  
  Serial.print("通道 ");
  Serial.print(channel);
  Serial.print(": ");
  Serial.print(current_ma);
  Serial.println(" mA");
}

/*
 * 处理串口命令
 * 格式：
 * - "SET,通道号,电流值" 例如: "SET,0,1.5"
 * - "ALL,电流值" 设置所有通道
 * - "OFF" 关闭所有通道
 */
void processCommand(String command) {
  command.trim();
  
  if(command.startsWith("SET,")) {
    // SET,通道,电流
    int firstComma = command.indexOf(',');
    int secondComma = command.indexOf(',', firstComma + 1);
    
    if(firstComma > 0 && secondComma > 0) {
      int channel = command.substring(firstComma + 1, secondComma).toInt();
      float current = command.substring(secondComma + 1).toFloat();
      setChannelCurrent(channel, current);
    }
  }
  else if(command.startsWith("ALL,")) {
    // ALL,电流
    int comma = command.indexOf(',');
    if(comma > 0) {
      float current = command.substring(comma + 1).toFloat();
      for(int i = 0; i < NUM_CHANNELS; i++) {
        setChannelCurrent(i, current);
      }
    }
  }
  else if(command == "OFF") {
    // 关闭所有通道
    for(int i = 0; i < NUM_CHANNELS; i++) {
      setChannelCurrent(i, 0.0);
    }
    Serial.println("所有通道已关闭");
  }
  else if(command == "STATUS") {
    // 显示状态
    Serial.println("=== 系统状态 ===");
    Serial.print("通道数: ");
    Serial.println(NUM_CHANNELS);
    Serial.print("最大电流: ");
    Serial.print(MAX_CURRENT_MA);
    Serial.println(" mA");
  }
  else {
    Serial.print("未知命令: ");
    Serial.println(command);
    Serial.println("可用命令: SET,通道,电流 | ALL,电流 | OFF | STATUS");
  }
}

/*
 * 测试函数：生成测试模式
 */
void testPattern() {
  Serial.println("开始测试模式...");
  
  // 逐个通道测试
  for(int i = 0; i < NUM_CHANNELS; i++) {
    setChannelCurrent(i, 0.5);  // 0.5mA测试电流
    delay(100);
    setChannelCurrent(i, 0.0);
    delay(100);
  }
  
  Serial.println("测试完成");
}

