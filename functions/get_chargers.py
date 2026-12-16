from boto3.dynamodb.conditions import Key

from functions.db import table
from functions.responses import json_response
from functions.towns import normalize_town


def handler(event, context):
    params = event.get("queryStringParameters") or {}
    town = normalize_town(params.get("town"))

    if not town:
        return json_response(400, {
            "message": "Naziv grada je obavezan."
        })

    query_params = {
        "IndexName": "TownIndex",
        "KeyConditionExpression": Key("town").eq(town),
    }

    chargers = []

    while True:
        response = table.query(**query_params)
        chargers.extend(response.get("Items", []))

        if "LastEvaluatedKey" not in response:
            break

        query_params["ExclusiveStartKey"] = response["LastEvaluatedKey"]

    return json_response(200, {
        "town": town,
        "count": len(chargers),
        "chargers": chargers,
    })