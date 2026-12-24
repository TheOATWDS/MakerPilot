# MakerPilot · 造物领航

**给 ESP32 加一个按键，原来的串口还会每秒发送一次 PING 吗？**

MakerPilot 为 AI 辅助改板提供软硬件协同检查和功能回归验证。当前原型有两个独立实验。LinkGuard 核对嘉立创 EDA 导出的 UART 网表，回归实验用同一份 Arduino 源码分别进行目标板编译和主机行为测试。

#嘉立创EDA AI生态热身赛

## 先在本地跑起来

在仓库根目录运行。已用 Python 3.13 测试，无第三方 Python 依赖，无需开发板、账号或模型密钥。

~~~shell
python -B -m unittest -v
python -B demo_uart.py oneway.json
python -B demo_uart.py oneway.json --duplex
python -B demo_uart.py twoway.json --duplex
python -B demo_uart.py twoway.json --esp-baud 9600
~~~

| 输入 | 预期结果 |
|---|---|
| 单向图，单向要求 | PASS |
| 同一张图，要求双向 | FAIL，RETURN_OPEN，缺少回传连接 |
| 双向图，要求双向 | PASS |
| 双向图，两端速率不同 | FAIL，BAUD |

演示使用固定的六脚映射和指定速率。design_status 表示这些规则的检查结果，hardware_status 保持 UNKNOWN。示例错误接线只在软件中检查。未验证的实物连接、波形和业务应答均不在通过范围内。

## 项目目标与验收进度

| 目标 | 验证方式 | 状态 |
|---|---|---|
| 读取嘉立创 EDA 图纸并核对串口 | [LinkGuard 实验与引脚映射](docs/linkguard.md)，8 项单元测试 | 限定样例已验证 |
| 检测旧功能丢失、周期改变和按键漏响应 | [回归实验](regression/README.md)，六份草图、三组输入 | 已在本地主机模拟，未烧录 |
| 支持受控改版 | 比较候选网表和固件，锁定旧引脚，复验后才允许应用 | 待集成 |
| 接入 AI 开发工具并评估模型 | 相同任务复测，记录模型版本、调用命令和检查结果 | 待验证 |

LinkGuard 是项目早期验证模块。公开副本将最初三条提交中的个人邮箱替换为 GitHub 隐私邮箱，保留文件树、日期和提交说明。仓库不含个人毕设工程。
