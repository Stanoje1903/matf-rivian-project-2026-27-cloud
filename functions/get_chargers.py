from boto3.dynamodb.conditions import Key

from functions.db import table
from functions.responses import json_response
from functions.towns import normalize_town


def read_pages(operation, **params):
    items = []
    while True:
        page = operation(**params)
        items.extend(page.get("Items", []))
        if not page.get("LastEvaluatedKey"):
            return items
        params["ExclusiveStartKey"] = page["LastEvaluatedKey"]


def handler(event, context):
    params = event.get("queryStringParameters") or {}
    town = normalize_town(params.get("town"))

    if town:
        chargers = read_pages(
            table.query,
            IndexName="TownIndex",
            KeyConditionExpression=Key("town").eq(town),
        )
    elif params.get("all") == "1":
        # The national map also needs stations without a town (absent from the GSI).
        chargers = read_pages(table.scan)
    else:
        return json_response(400, {"message": "Naziv grada je obavezan."})

    return json_response(200, {
        "town": town,
        "count": len(chargers),
        "chargers": chargers,
    })
