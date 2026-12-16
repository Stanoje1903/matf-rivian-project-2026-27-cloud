from datetime import datetime, timezone
import json
import os
import urllib.parse
import urllib.request
from decimal import Decimal

from functions.db import table
from functions.towns import town_from_address


OCM_URL = "https://api.openchargemap.io/v3/poi"


def fetch_chargers():
    params = {
        "countrycode": "RS",
        "maxresults": 10000,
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
    address = charger.get("AddressInfo") or {}

    charger_id = charger.get("ID")
    latitude = address.get("Latitude")
    longitude = address.get("Longitude")

    if charger_id is None or latitude is None or longitude is None:
        return None

    town = town_from_address(address)

    item = {
        "chargerId": str(charger_id),
        "townRaw": address.get("Town"),
        "title": address.get("Title"),
        "addressLine1": address.get("AddressLine1"),
        "postcode": address.get("Postcode"),
        "latitude": Decimal(str(latitude)),
        "longitude": Decimal(str(longitude)),
        "numberOfPoints": charger.get("NumberOfPoints"),
        "usageCost": charger.get("UsageCost"),
        "powerKW": sorted({c["PowerKW"] for c in charger.get("Connections") or []
                           if isinstance(c.get("PowerKW"), (int, Decimal))}),
        "lastVerified": charger.get("DateLastVerified"),
        "isRecentlyVerified": charger.get("IsRecentlyVerified"),
    }

    if town:
        item["town"] = town

    return item


def handler(event, context):
    chargers = fetch_chargers()
    synced_at = datetime.now(timezone.utc).isoformat()

    written = 0
    skipped = 0

    with table.batch_writer(
        overwrite_by_pkeys=["chargerId"]
    ) as batch:
        for charger in chargers:
            item = to_item(charger)

            if item is None:
                skipped += 1
                continue

            item["syncedAt"] = synced_at
            batch.put_item(Item=item)
            written += 1

    result = {
        "fetched": len(chargers),
        "written": written,
        "skipped": skipped,
    }

    print(json.dumps(result))

    return result