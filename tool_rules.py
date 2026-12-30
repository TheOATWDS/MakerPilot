"""Shared rules for the current tools. All fields are required."""
from copy import deepcopy


UART_FIELDS = {
    "filename": {
        "type": "string",
        "enum": ["oneway.json", "twoway.json", "conflict.json"],
        "description": "要检查的 UART 示例网表",
    },
    "duplex": {"type": "boolean", "description": "是否要求双向通信"},
    "stm_baud": {"type": "integer", "minimum": 1, "description": "STM32 波特率"},
    "esp_baud": {"type": "integer", "minimum": 1, "description": "ESP32 波特率"},
}

CONNECTOR_FIELDS = {
    "filename": {"type": "string", "enum": ["j6.json"], "description": "连接器针表"},
    "mode": {"type": "string", "enum": ["direct", "wire"], "description": "直插 direct 或飞线 wire"},
}


def parameters_for(fields):
    return {
        "type": "object",
        "properties": deepcopy(fields),
        "required": list(fields),
        "additionalProperties": False,
    }


def normalize_integer(value):
    # Keep legacy callers compatible without advertising strings to the model.
    if isinstance(value, str) and value.isdecimal():
        try:
            return int(value)
        except ValueError:
            return value
    if isinstance(value, float) and value.is_integer():
        return int(value)
    return value


def validate_args(args, fields):
    """Only the types and constraints used above, not a general JSON Schema engine."""
    types = {"integer": int, "string": str, "boolean": bool}
    normalized = {}
    for key in args:
        if key not in fields:
            return {"success": False, "error": f"多余参数 {key}"}
    for key, rule in fields.items():
        if key not in args:
            return {"success": False, "error": f"缺少参数 {key}"}
        value = args[key]
        kind = rule["type"]
        if kind == "integer":
            value = normalize_integer(value)
        if type(value) is not types[kind]:
            return {"success": False, "error": f"{key} 类型应为 {kind}"}
        if "enum" in rule and value not in rule["enum"]:
            return {"success": False, "error": f"{key} 只允许 {rule['enum']}"}
        if "minimum" in rule and value < rule["minimum"]:
            return {"success": False, "error": f"{key} 不能小于 {rule['minimum']}"}
        normalized[key] = value
    return {"success": True, "arguments": normalized}
