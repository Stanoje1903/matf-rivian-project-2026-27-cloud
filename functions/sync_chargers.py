from datetime import datetime, timedelta, timezone
import json
import os
import urllib.parse
import urllib.request
from decimal import Decimal, InvalidOperation

from functions.db import table
from functions.towns import location_fields


MAX_RESULTS = 10000
OCM_URL = "https://api.openchargemap.io/v3/poi"


def fetch_chargers():
    params = {
        "countrycode": "RS",
        "maxresults": MAX_RESULTS,
        "compact": "true",
        "verbose": "false",
    }

    url = OCM_URL + "?" + urllib.parse.urlencode(params)

    request = urllib.request.Request(
        url,
        headers={
            "X-API-Key": os.environ["OCM_API_KEY"],
            "User-Agent": "ev-chargers-matf/1.0",
            "Accept": "application/json",
        },
    )

    with urllib.request.urlopen(request, timeout=30) as response:
        chargers = json.load(response, parse_float=Decimal)

    if not isinstance(chargers, list) or not chargers:
        raise ValueError("Invalid or empty response from Open Charge Map")

    return chargers


def to_item(charger):
    if not isinstance(charger, dict) or not isinstance(charger.get("AddressInfo"), dict):
        return None
    address = charger["AddressInfo"]

    charger_id = charger.get("ID")
    latitude = address.get("Latitude")
    longitude = address.get("Longitude")

    if charger_id is None or not str(charger_id).strip():
        return None
    try:
        latitude, longitude = Decimal(str(latitude)), Decimal(str(longitude))
    except InvalidOperation:
        return None
    if not latitude.is_finite() or not longitude.is_finite():
        return None
    if abs(latitude) > 90 or abs(longitude) > 180:
        return None

    item = {
        "chargerId": str(charger_id),
        "townRaw": address.get("Town"),
        "title": address.get("Title"),
        "addressLine1": address.get("AddressLine1"),
        "postcode": address.get("Postcode"),
        "latitude": latitude,
        "longitude": longitude,
        "numberOfPoints": charger.get("NumberOfPoints"),
        "usageCost": charger.get("UsageCost"),
        "powerKW": sorted({c["PowerKW"] for c in charger.get("Connections") or []
                           if isinstance(c, dict) and isinstance(c.get("PowerKW"), (int, Decimal))}),
        "lastVerified": charger.get("DateLastVerified"),
        "isRecentlyVerified": charger.get("IsRecentlyVerified"),
    }

    item.update(location_fields(address))

    return item


def missing_updates(previous, current_ids, now):
    previous = [row for row in previous if not row.get("inactive")]
    missing = [row for row in previous if row["chargerId"] not in current_ids]
    # Reject unusually large drops. Never physically delete records.
    if len(missing) > len(previous) * 0.1:
        print("Large drop in source coverage. Keeping previous locations.")
        return []
    updates = []
    for row in missing:
        since = row.get("missingSince")
        if not since:
            updates.append({**row, "missingSince": now.isoformat()})
        elif now - datetime.fromisoformat(since) >= timedelta(hours=24):
            updates.append({**row, "inactive": True})
    return updates


def handler(event, context):
    chargers = fetch_chargers()
    now = datetime.now(timezone.utc)
    items = {}
    for charger in chargers:
        item = to_item(charger)
        if item:
            item["syncedAt"] = now.isoformat()
            items[item["chargerId"]] = item

    if not items:
        raise ValueError("No valid charging locations. Check the OCM response.")

    updates = []
    if len(items) == len(chargers) < MAX_RESULTS:
        page = table.scan(ConsistentRead=True)
        previous = page["Items"]
        while page.get("LastEvaluatedKey"):
            page = table.scan(ConsistentRead=True, ExclusiveStartKey=page["LastEvaluatedKey"])
            previous.extend(page["Items"])
        updates = missing_updates(previous, items.keys(), now)

    with table.batch_writer(overwrite_by_pkeys=["chargerId"]) as batch:
        for item in items.values():
            batch.put_item(Item=item)
        for item in updates:
            batch.put_item(Item=item)

    result = {
        "fetched": len(chargers),
        "written": len(items),
        "skipped": len(chargers) - len(items),
        "newlyHidden": sum(bool(row.get("inactive")) for row in updates),
    }
    print(json.dumps(result))
    return result
