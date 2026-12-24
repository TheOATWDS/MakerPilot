# MakerPilot 实验 01 · 按键加灯，保留串口发包

离线教学实验。目标板为 XIAO ESP32-S3。运行任一复现流程后，打开本地生成的 report.html 查看图形，详细时间线在 results.json。各案例的 out 子目录包含编译日志、构建摘要和事件记录。

## 实验方法

- 新建基线每秒用串口 1 写 PING，第一次在 t=0，LED 初始关闭。新要求是低电平按键稳定 20 ms 后翻转灯，长按只触发一次。串口 RX=2、TX=1、115200 8N1，LED=4，按键=5。固定映射为实验假设，未从实际板图提取。B 是冲突样例，不要烧录。
- 每个 .ino 分别用 Arduino CLI 及 MinGW g++ 编译。前者实际生成板端二进制，后者把相同源码放入模拟 Arduino 接口，运行 setup 和 loop。build.json 中的摘要供实验核对，源码或目标二进制与记录不符时不能通过。
- 主机模拟每 1 ms 调度一次，delay 直接推进时间。每组输入用全新的进程，模拟区间 [0,21000) ms。idle 不按键。press 包含按下和释放抖动、长按、7 ms 干扰和短按，预期在 135、995、4310 ms 翻转。wrap 从 UINT32_MAX-499 附近开始，预期相对 505、1015 ms 翻转。精确毫秒只适用于模拟调度。
- 记录 UART 初始化、GPIO 模式、输出和发包。检查器用独立的预期事件判定，判完再对照故障标签。模拟端不模拟引脚复用的电气后果，B 的 21 次发送只说明调用了 println，不能说明真实引脚有输出。
- 这批人为植入的故障只用于验证方法。未测试真实串口波形、应答、任意 C++、ESP32 系统调度、EDA 自动改图、模型成功率。主机程序直接执行本地代码，仅运行可信样例。

## 仅验证主机行为

在 regression 目录执行以下命令。需要 Python 3.13 和 g++，可用环境变量 CXX 指定编译器路径。仅对可信草图运行。

    python -B test.py --host-only
    python -B report.py

此模式忽略已有的 ESP32 构建文件，令 target_build 为 UNKNOWN。base 与 A 应为 REVIEW，B 至 E 应为 BLOCK。只有每个场景都与独立预期相符时，测试套件才返回 0。两种模式共用 results.json 和 report.html，后一次运行会更新报告。

## 同时核对 ESP32 编译产物

在本目录运行。环境为 Arduino CLI、esp32:esp32:XIAO_ESP32S3 板包、Python 3、MinGW g++。可用 CXX 指定编译器路径。无需重新生成 cases。generate.py 只用于恢复初始六份案例，会覆盖同名文件。

    python -B build.py
    python -B test.py
    python -B report.py

首次编译后若源码未变可跳过 build.py。test.py 是测试检测器的回归套件，预期错误被正确抓到时套件退出码为 0。单项结论看 results.json 的 decision。PASS 限于当前约束和场景，BLOCK 表示触发检查，REVIEW 表示缺构建证据。out 中包含本机路径及二进制，公开前只选取必要文件。
