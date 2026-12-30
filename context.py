"""In-memory UART session. Only the trusted host records evidence and consent."""
from dataclasses import dataclass

from tool_executor import execute_tool
from tool_rules import UART_FIELDS, validate_args


@dataclass(frozen=True)
class Record:
    field: str
    kind: str
    value: str | int | bool | None
    source: str


class UartContext:
    def __init__(self):
        self._history = []

    @property
    def history(self):
        return tuple(self._history)

    @property
    def revision(self):
        return len(self._history)

    def _record(self, field, kind, value, source):
        if field not in UART_FIELDS or not isinstance(source, str) or not source.strip():
            raise ValueError("需要有效字段与证据来源")
        if field == "filename" and kind != "inference":
            for record in self._history:
                if (record.field == field and record.kind == kind
                        and record.value is not None and record.value != value):
                    raise ValueError("切换网表请新建会话并重新确认")
        if value is not None:
            checked = validate_args({field: value}, {field: UART_FIELDS[field]})
            if not checked["success"]:
                raise ValueError(checked["error"])
            value = checked["arguments"][field]
        self._history.append(Record(field, kind, value, source))

    def confirm(self, field, value, source, *, revision):
        """Host approval applies to one field at the reviewed revision."""
        if type(revision) is not int or revision != self.revision:
            raise ValueError("确认版本已过期")
        self._record(field, "intent", value, source)

    def observe(self, field, value, source):
        self._record(field, "project", value, source)

    def suggest(self, field, value, source):
        self._record(field, "inference", value, source)

    def inspect(self, field):
        latest = {r.kind: r for r in self._history if r.field == field}
        intent = latest.get("intent")
        project = latest.get("project")
        if intent is None or intent.value is None:
            status = "UNKNOWN"
        elif project and project.value is not None and project.value != intent.value:
            status = "CONFLICT"
        else:
            status = "CONFIRMED"
        return status, latest

    def execute(self, text):
        facts, issues = {}, {}
        for field in UART_FIELDS:
            status, records = self.inspect(field)
            if status == "CONFIRMED":
                facts[field] = records["intent"].value
            else:
                issues[field] = status
        if issues:
            return {"success": False, "error": "UART 确认记录不完整或有冲突",
                    "issues": issues, "revision": self.revision}
        reply = execute_tool(text, confirmed_uart=facts)
        return dict(reply, revision=self.revision)
