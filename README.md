# MakerPilot · 造物领航

**给 ESP32 加一个按键，原来的串口还会每秒发送一次 PING 吗？**

在 [E 版程序](regression/cases/E/E.ino)中，串口按时发送了 21 次，按键却只让灯翻转了 1 次，预期是 3 次。原因是发送后的 `delay(1000)` 阻塞了按键扫描。[对照 A 版](regression/cases/A/A.ino)使用非阻塞计时，保留了两项功能。

MakerPilot 帮助开发者检查 AI 修改硬件项目后，原来的接线和功能是否仍符合要求。目前可离线核对嘉立创 EDA 导出的 UART 网表、比较连接器针表、检查引脚锁定项，并在电脑上模拟 Arduino 程序。只读工具可通过 Python 调用，AI 宿主和自动修改仍待集成。

[引脚锁定实验](docs/constraints.md) · [验收表与路线图](docs/roadmap.md) · [网表来源和映射](docs/linkguard.md) · [复现按键实验](regression/README.md)

## 快速体验 · 只需 Python

以下命令已用 Python 3.13 测试。示例数据随仓库提供，无需开发板、EDA 客户端、第三方 Python 包或模型密钥。

~~~shell
git clone https://github.com/TheOATWDS/MakerPilot.git
cd MakerPilot
python -B demo_uart.py oneway.json
python -B demo_uart.py oneway.json --duplex
~~~

第二条检查只多了 `--duplex`。同一张单向图可以把数据从 ESP32 发往 STM32，但无法满足回传要求，因此会报告 `RETURN_OPEN J2.2 -> J1.2`。

| 在仓库根目录运行 | 预期设计结论 |
|---|---|
| `python -B demo_uart.py oneway.json` | PASS |
| `python -B demo_uart.py oneway.json --duplex` | FAIL · 缺少回传 |
| `python -B demo_uart.py twoway.json --duplex` | PASS |
| `python -B demo_uart.py twoway.json --esp-baud 9600` | FAIL · 双方速率不同 |
| `python -B demo_uart.py conflict.json --duplex` | FAIL · 两个发送端相连，正反方向都缺线 |

演示命令的 JSON 中，`design_status` 只判断六个已映射端子和指定波特率，`hardware_status` 始终为 `UNKNOWN`。故障样例仅供软件测试。用 `python -B -m unittest -v` 一次核对规则和上述命令的输出。

## 从源码读取波特率并试算

运行 `python -B baud_report.py examples/baud/main.c examples/baud/app_main.cpp --try-stm 115200`。两份演示源码的速率不同，预期退出码为 1。试算结果显示改动后速率会匹配，原文件保持不变。[查看输入格式、证据和授权边界](docs/context.md)。

## 检查接口和改板风险

在仓库根目录运行以下命令，沿用上面的 Python 环境。

~~~shell
python -B connector.py j6.json
python -B connector.py j6.json --mode wire
python -B demo_locks.py
~~~

前两条按 [针表](j6.json) 检查 SY-SX1278 转接板和 A1 的 J6，预期均返回 FAIL，退出码为 1。直插时阵列和接头性别不匹配，改用飞线后仍缺 3V3。J6 的七个针位没有电源引出，模块针距和安装方向待核实。

第三条打印六组对照。看 `swap_esp_only` 一行，程序与网表同步换脚，UART 仍为 PASS，但违反两项引脚锁，设计为 FAIL。[查看变更详情与 Python 调用](docs/constraints.md)。

## 在电脑上发现功能退化

需要支持 C++11 的 g++。在仓库根目录运行以下命令，查看 [模拟器](regression/host.cpp) 在每组 21 秒虚拟时间内记录的行为。

~~~shell
python -B regression/test.py --host-only
python -B regression/report.py
~~~

打开本机生成的 `regression/report.html`。下表为含抖动、长按和干扰的输入场景，另外两组覆盖无人操作和计时器回绕。

| 版本 | PING 调用次数 | 灯翻转次数 | 观察结果 |
|---|---:|---:|---|
| [A](regression/cases/A/A.ino) | 21 | 3 | 符合预期 |
| [B](regression/cases/B/B.ino) | 21 | 0 | 按键占用 TX，调用次数不能证明引脚已发送 |
| [C](regression/cases/C/C.ino) | 0 | 3 | 旧发送逻辑丢失 |
| [D](regression/cases/D/D.ino) | 3 | 3 | 周期从 1 秒变为 10 秒 |
| [E](regression/cases/E/E.ino) | 21 | 1 | 阻塞导致按键漏响应 |

主机模式只检查模拟行为。符合预期的版本显示 `REVIEW`，还需要目标板编译证据。故障样例应显示 `BLOCK`。测试套件通过代表检测结果符合预期。实物信号、系统调度和外设电气特性需要另行验证。

## 项目记录

LinkGuard 是早期串口验证模块。公开副本将最初三条提交中的个人邮箱替换为 GitHub 隐私邮箱，保留文件树、日期及说明。仓库不包含个人毕设工程。

#嘉立创EDA AI生态热身赛
