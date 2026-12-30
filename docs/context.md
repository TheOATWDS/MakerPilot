# 谁能更新 UART 确认记录

## 先读源码，按需试算

在仓库根目录用 Python 3.13 运行。示例使用两个专为演示编写的源码片段，不是可烧录的固件。

~~~shell
python -B baud_report.py examples/baud/main.c examples/baud/app_main.cpp
python -B baud_report.py examples/baud/main.c examples/baud/app_main.cpp --try-stm 115200
~~~

两条命令都从第 2 行分别读到 38400 和 115200。顶层 baud_status 是 MISMATCH，退出码为 1。第二条额外显示 trial.baud_status 为 MATCH。也可以用 --try-esp 试算另一端。试算不改文件、不写入会话记录、不授予执行权限。退出码只按源码比较结果决定，匹配为 0，不匹配为 1，缺少读数或命令行参数有误为 2。hardware_status 保持 UNKNOWN。

可将位置参数换成工程副本中的 STM32 main.c 和 ESP32 app_main.cpp。仅扫描 UTF-8 文件内独占一行的 huart1.Init.BaudRate 十进制常量赋值和 LINK_BAUD 十进制宏定义。文件缺失、未找到、重复定义、识别到的条件分支或不支持的表达式会让对应端缺少读数。另一端仍可查看。仅报告文件名、行号或失败原因，未绑定文件版本。此处不执行预处理，不解析完整 C/C++，无法证明配置被使用、固件已烧录或链路正常。

宿主调用 `ctx.compare_baud()` 只比较最新工程读数。用户目标与读数不同时 conflicting_targets 列出期望值，推断和目标都不能替代缺失读数。显式传入 `ctx.compare_baud(stm_baud=115200)` 才会增加单次试算。这个接口不调用工具执行器。需要检查网表时仍使用下面的受约束入口。

## 用导出网表复验

在仓库根目录运行 `python -B -m unittest -v test_baud_report.ProjectCheckTests`。测试用临时目录模拟 STM32 的 .ioc、Core/Src/main.c 和 ESP32 的 app_main.cpp，配合嘉立创导出的 twoway.json。无需安装 EDA 或连接开发板。

| 输入变化 | check.py --duplex 预期结果 |
|---|---|
| 两端 115200，ESP32 宏带行尾注释 | PASS，退出码 0 |
| ESP32 改成 38400 | FAIL，指出两端速率，退出码 1 |
| 旧速率在块注释里，新值引用其他宏 | UNKNOWN，退出码 2 |
| 速率仅在条件编译分支中出现 | UNKNOWN，退出码 2 |

另测禁用分支里的 TX 引脚，读取时应拒绝采用该值。两个命令行入口共用 probe.py 的波特率读取规则，联合检查还要求唯一的 .ioc 和可辨认的引脚。ESP32 的 LINK_TX_GPIO、LINK_RX_GPIO 也只接受独占一行的十进制宏。所有输入文本按 UTF-8 读取，可带 BOM。实际用法及固定端子映射见 [双板 UART 接口实验](linkguard.md)。

## 经确认后执行 UART 样例检查

在仓库根目录执行 `python -B -m unittest -v test_context`，预期 6 项通过。下面的例子可以粘贴进 Python。工程读数是构造的测试数据。

```python
import json
from context import UartContext

ctx = UartContext()
args = dict(filename="twoway.json", duplex=True, stm_baud=115200, esp_baud=115200)
for field, value in args.items():
    ctx.confirm(field, value, "用户初始确认", revision=ctx.revision)

ctx.observe("stm_baud", 38400, "示例 main.c 第 12 行")
request = json.dumps(dict(name="check_uart", arguments=dict(args, stm_baud=38400)))
print(ctx.execute(request))
print(ctx.inspect("stm_baud"))
ctx.confirm("stm_baud", 38400, "用户复核源码后确认", revision=5)
print(ctx.execute(request))
```

第一次返回 `CONFLICT`，没有调用工具。inspect 可查两条来源。第二次调用成功，设计仍为 FAIL，原因是 `BAUD STM=38400 ESP=115200`。实板状态仍为 UNKNOWN。把确认版本改成 4，程序会拒绝使用新增证据之前的确认。

宿主应只向模型开放请求入口。confirm 只供可信宿主在用户授权后调用，每次限一个字段，传 None 撤回确认。observe 记录读数，suggest 保存推断，两者都无法授予权限。每类记录以最新一条为准，history 保留本次会话的历史。CONFIRMED 表示已有用户确认且没有已知读数与之冲突，允许用指定参数检查样例，不能证明已经读取固件。

当前为单进程、单会话内存原型。切换工程或文件版本时宿主须新建 UartContext。同名文件内容变化还不能自动检测。未接入真实工程读取、持久化和用户身份验证。
