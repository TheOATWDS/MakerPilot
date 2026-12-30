# 为什么 UART 检查通过，改板仍会失败？

在仓库根目录运行下面两条命令。第一条拿原设计对照自身，第二条模拟 AI 同步交换 ESP 的 TX、RX 和两条信号线。

```powershell
python -B constraints.py examples/locks/policy.json examples/locks/original.json examples/locks/original.json
python -B constraints.py examples/locks/policy.json examples/locks/original.json examples/locks/swapped.json
```

第二条预期退出码为 1。候选的 ESP_TX 使用 GPIO2，经 J1.2 连到 J2.1，仍能到达 STM_RX。回程同样成立，所以 uart_status 为 PASS。但用户锁定了 ESP_TX 为 GPIO1、ESP_RX 为 GPIO2，两项都发生了变化，design_status 为 FAIL。violations 标出具体角色，connection_changes 列出端子原先和现在的对端。只改网络名或行顺序不会改变对端集合。

| 退出码 | design_status | 含义 |
|---|---|---|
| 0 | PASS | 已声明的 UART 规则和 GPIO 锁通过 |
| 1 | FAIL | 已确认有 UART 错误或违反锁定项 |
| 2 | UNKNOWN | 证据不完整、原设计不符合约束或无法解析 |

hardware_status 始终为 UNKNOWN。原设计的 rows 来自 [twoway.json](../twoway.json)，pins 是手工整理的固件角色。候选为构造样例。只支持 [六端子映射](linkguard.md)。两份快照共用策略给出的速率和方向，尚未从候选固件提取速率。策略中的 filename 用于执行器核对请求名，命令行按传入路径读取快照，不验证文件版本。宿主负责选定可信原件和策略，候选文件不能提供覆盖项。

## 调用前保护用户已确认的设置

在仓库目录运行 python，输入以下代码。

```python
import json
from pathlib import Path
from tool_executor import execute_tool

facts = json.loads(Path("examples/locks/policy.json").read_text(encoding="utf8"))["uart"]
args = facts.copy()
args["duplex"] = False
request = json.dumps({"name": "check_uart", "arguments": args})
print(execute_tool(request, confirmed_uart=facts))
```

查看 differences 中的 duplex。把 False 改为 True 后再运行，再试试在构造请求后设置 facts["esp_baud"] = None。缺证据时返回调用失败，不生成设计结论。两端速率如果由用户明确指定为不同值，应正常执行，由 UART 算法报告不匹配。

宿主必须通过独立的 confirmed_uart 参数传入确认记录。显式传入 None 或空字典会拒绝执行。为兼容原有离线演示，省略该参数仍仅校验工具参数。当前受约束会话只允许 check_uart。只在用户确认后更新记录，不要从模型请求反向建立基线。

运行 python -B -m unittest -v test_constraints 可复查上述行为。
