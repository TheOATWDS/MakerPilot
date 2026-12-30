import json
from demo_uart import check_uart
from constraints import compare_request
from tool_rules import UART_FIELDS, CONNECTOR_FIELDS, parameters_for, validate_args
from connector_tool import run_connector, validate_connector_args

def parse_request(text):
    try:
        if not isinstance(text,str):
            return{
                "success":False,
                "error":"输入必须为一个JSON字符串"
            }

        data = json.loads(text)

        if not isinstance(data,dict):
            return{
                "success":False,
                "error":"请求必须为JSON对象"
            }
        tool_name = data["name"]
        args = data["arguments"]

        if not isinstance(tool_name,str):
            return{
                "success":False,
                "error":"name应为字符串"
            }
        if not isinstance(args,dict):
            return{
                "success":False,
                "error":"arguments应为字典"
            }

        return{
            "success":True,
            "name":tool_name,
            "arguments":args
        }
    except json.JSONDecodeError as e:
        return{
            "success":False,
            "error":str(e)
        }
    except KeyError as e:
        return{
            "success":False,
            "error":f"缺少参数 {e} "
        }

def validate_uart_args(args):
    return validate_args(args, UART_FIELDS)


TOOLS = {
    "check_uart": {
        "function": check_uart,
        "validator": validate_uart_args,
        "fields": UART_FIELDS,
        "description": "检查 UART 样例的收发连线、共地和波特率匹配情况。",
    },
    "check_connector": {
        "function": run_connector,
        "validator": validate_connector_args,
        "fields": CONNECTOR_FIELDS,
        "description": "根据针表检查 LoRa 模块与 A1 底板 J6 的直插或飞线兼容性。",
    },
}


def get_tool_schemas():
    schemas = []
    for name, tool in TOOLS.items():
        schemas.append({
            "type": "function",
            "function": {
                "name": name,
                "description": tool["description"],
                "parameters": parameters_for(tool["fields"]),
            },
        })
    return schemas


_UNBOUND = object()


def execute_tool(text, *, confirmed_uart=_UNBOUND):

    request = parse_request(text)

    if request["success"]:
        tool_name = request["name"]
    else:
        return request

    if tool_name not in TOOLS:
        return{
            "success":False,
            "error":f"{tool_name}该工具函数不存在"
        }
    else:
        tool = TOOLS[tool_name]

    args = request["arguments"]

    validate = tool["validator"](args)
    if not validate["success"]:
        return validate
    else:
        arguments = validate["arguments"]

    if confirmed_uart is not _UNBOUND:
        if tool_name != "check_uart" or not isinstance(confirmed_uart, dict):
            return {"success": False, "error": "当前会话需要有效的 UART 约束和 UART 工具"}
        differences = compare_request(confirmed_uart, arguments)
        if differences:
            return {"success": False, "error": "请求与已确认信息不符或缺少依据",
                    "differences": differences}

    try:
        result = tool["function"](**arguments)
    except FileNotFoundError as e:
        return{
            "success":False,
            "error":f"文件不存在{e}"
        }

    return{
        "success":True,
        "result":result
    }
