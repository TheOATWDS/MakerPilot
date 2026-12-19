# LinkGuard 立项验证

目标是让开发者指定单向或双向 UART 需求，核对嘉立创 EDA 网络、双方固件及实际采样。只检查明确支持的配置。空网络不能视为相连。首个验证用本机 LED 工程，不含毕设源码和私人工程。
初步验收要求为真实断线能改判，固件速率变化能定位，无采样不宣称实测通过。

#嘉立创EDA AI生态热身赛

## 2026-12-18 首次验证

本地 JLCEDA Pro 4.1.128，使用 aihw-cli-cases 临时副本。使用 lceda-pro open --headless --path 指定工程索引。等待 dmt_Schematic.getAllSchematicPagesInfo() 返回目标图页，使用 dmt_EditorControl.openDocument 打开对应 uuid。立即查询可能为空，等 5 秒也不一定够。用下列命令读取当前图页所属原理图。
    
    lceda-pro invoke --session <会话ID> --code-file pins.js
    python probe.py "<包含 .ioc 的 STM32 工程目录>" "<ESP-IDF 的 app_main.cpp>"

SCH_CASE1_LED 的 P1 通过 format validate。基线 J1.1 与 LED1.2 共 GND，J1.2 与 R1.1 共 VCC，R1.2 与 LED1.1 共 LED_A。在临时副本里删除 LED_A 导线后，最后两个引脚网络均为空，其余不变。另一份完整副本重新导出恢复六脚三网。读取 components 的 props.Designator 和 pinInfoMap，不能把两处空网络判为相连。pins.js 只读，不执行断线操作。

固件探针仅针对当前源码写法，打印 STM32 PA9/PA10、ESP32 GPIO1/2 和速率。两端均 115200，内存中单改 ESP32 为 9600 后差异检出。该脚本会执行此特定负例，不能用于任意工程。尚未验证实际烧录版本、双板网表或波形。

## 双板 UART 接口实验

Python 3.13，无第三方依赖。在此目录运行 python -B -m unittest -v 可离线复现 8 项测试。三份 JSON 均由 pins.js 在嘉立创专业版的 Schematic5 / P1 导出。原工程副本仅在本地保存。J1 表示 XIAO 的 GPIO1、GPIO2、GND，J2 表示 STM32 的 PA10、PA9、GND，顺序为 1 至 3。编号仅代表实验连接器。检查依赖这套映射和 probe.py 支持的源码格式。

    python check.py oneway.json "<STM32目录>" "<app_main.cpp路径>"
    python check.py oneway.json "<STM32目录>" "<app_main.cpp路径>" --duplex
    python check.py twoway.json "<STM32目录>" "<app_main.cpp路径>" --duplex
    python check.py conflict.json "<STM32目录>" "<app_main.cpp路径>"

在本次双方均为 115200 的固件中依次应通过、缺少回传、通过、发送端冲突且正向缺失。退出码 0 通过，1 冲突，2 输入无法判定。仅检查源码中指定引脚、速率和直连网络，未验证预处理、实际波形、协议应答或板级电气特性。冲突图仅用于软件测试。
