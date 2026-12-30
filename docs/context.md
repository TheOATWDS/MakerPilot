# 谁能更新 UART 确认记录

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
