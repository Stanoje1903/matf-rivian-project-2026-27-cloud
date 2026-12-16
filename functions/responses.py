import json
from decimal import Decimal


def to_number(value):
    """DynamoDB numbers come back as Decimal, which json.dumps can't write: 2 -> 2, 44.81 -> 44.81."""
    if isinstance(value, Decimal):
        return int(value) if value % 1 == 0 else float(value)
    raise TypeError(f"Can't turn {type(value).__name__} into JSON")


def json_response(status_code, body):
    return {
        "statusCode": status_code,
        "headers": {"Content-Type": "application/json; charset=utf-8"},
        "body": json.dumps(body, default=to_number, ensure_ascii=False),
    }
