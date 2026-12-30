"""Read the local J6 fixture. Callers cannot replace its pin table."""
import json
from pathlib import Path

from connector import check_connector
from tool_rules import CONNECTOR_FIELDS, validate_args


def validate_connector_args(args):
    return validate_args(args, CONNECTOR_FIELDS)


def run_connector(filename, mode):
    path = Path(__file__).with_name(filename)
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    board = data["board"]
    result = check_connector(data["module"], board, mode)
    result["board_evidence"] = {
        "filename": filename,
        "source": board["source"],
        "rows": board["rows"],
    }
    return result
