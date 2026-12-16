from boto3.dynamodb.conditions import Key

from functions.db import table
from functions.responses import json_response
from functions.towns import DISTRICT_KEYS, LABELS, normalize_town


def read_pages(operation, **params):
    items = []
    while True:
        page = operation(**params)
        items.extend(page.get("Items", []))
        if not page.get("LastEvaluatedKey"):
            return items
        params["ExclusiveStartKey"] = page["LastEvaluatedKey"]


def by_town(key):
    return read_pages(
        table.query,
        IndexName="TownIndex",
        KeyConditionExpression=Key("town").eq(key),
    )


def handler(event, context):
    params = event.get("queryStringParameters") or {}
    town = normalize_town(params.get("town"))

    if town:
        chargers = by_town(town)
        if town in DISTRICT_KEYS:
            chargers.extend(c for c in by_town("beograd") if c.get("district") == town)
    elif params.get("all") == "1":
        # The national map also needs stations without a town (absent from the GSI).
        chargers = read_pages(table.scan)
    else:
        return json_response(400, {"message": "Naziv grada je obavezan."})

    chargers = [c for c in chargers if not c.get("inactive")]
    for c in chargers:
        for field in ("town", "district"):
            key = c.get(field)
            if key:
                c[field + "Label"] = LABELS.get(key, key.title())

    return json_response(200, {
        "town": town,
        "count": len(chargers),
        "chargers": chargers,
    })
