import json
import os
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import Mock, patch

import boto3
import yaml
from moto import mock_aws

from functions.towns import location_fields, normalize_town


def station(number, name, code=None):
    return {
        "ID": number,
        "AddressInfo": {
            "Latitude": 44.82, "Longitude": 20.41,
            "Town": name, "Postcode": code,
        },
    }


class VoltMapTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        env = patch.dict(os.environ, {
            "AWS_DEFAULT_REGION": "us-east-1", "TABLE_NAME": "chargers-test",
            "AWS_ACCESS_KEY_ID": "test", "AWS_SECRET_ACCESS_KEY": "test",
        }, clear=True)
        env.start()
        cls.addClassCleanup(env.stop)
        aws = mock_aws()
        aws.start()
        cls.addClassCleanup(aws.stop)
        from functions import get_chargers, sync_chargers
        cls.get = get_chargers
        cls.sync = sync_chargers

        template = yaml.load(Path("serverless.yml").read_text(), Loader=yaml.BaseLoader)
        config = template["resources"]["Resources"]["ChargersTable"]["Properties"]
        config["TableName"] = os.environ["TABLE_NAME"]
        cls.table = boto3.resource("dynamodb").create_table(**config)

    def setUp(self):
        for item in self.table.scan()["Items"]:
            self.table.delete_item(Key={"chargerId": item["chargerId"]})

    def write(self, records):
        with patch.object(self.sync, "fetch_chargers", return_value=records):
            return self.sync.handler({}, None)

    def search(self, **params):
        result = self.get.handler({"queryStringParameters": params}, None)
        self.assertEqual(result["statusCode"], 200)
        return json.loads(result["body"])

    def test_normalization(self):
        for value, expected in [
            ("  БЕОГРАД ", "beograd"), ("Belgrade", "beograd"),
            ("Novi    Sad Municipality", "novi sad"), ("Чачак", "cacak"),
            ("Đakovica", "djakovica"), ("Панчево", "pancevo"), (None, ""),
        ]:
            self.assertEqual(normalize_town(value), expected)

    def test_fallback(self):
        self.assertEqual(location_fields({"Title": "Stop Shop Šabac"}), {"town": "sabac"})
        self.assertEqual(location_fields({"Postcode": "11000"}), {"town": "beograd"})
        self.assertEqual(location_fields({"Title": "Put za Niš"}), {})

    def test_query_and_district(self):
        self.write([station(1, "Belgrade"), station(2, "ZEMUN", "11080"),
                    station(3, "Palilula", "18000"), station(4, None)])
        self.assertEqual(self.search(all="1")["count"], 4)
        self.assertEqual(self.search(town=" Београд ")["count"], 2)
        self.assertEqual(self.search(town="Zemun")["chargers"][0]["chargerId"], "2")
        self.assertEqual(self.search(town="Palilula")["count"], 1)
        self.assertEqual(self.search(town="Nema")["count"], 0)

    def test_missing_town(self):
        for params in [None, {}, {"town": " "}]:
            self.assertEqual(self.get.handler({"queryStringParameters": params}, None)["statusCode"], 400)

    def test_repeated_sync(self):
        self.write([station(1, "Beograd")])
        self.write([station(1, "Novi Sad")])
        self.assertEqual(self.search(all="1")["count"], 1)
        self.assertEqual(self.search(town="Beograd")["count"], 0)
        self.assertEqual(self.search(town="нови сад")["count"], 1)

    def test_invalid_coordinates(self):
        for value in [None, "", "NaN", 95, "abc"]:
            row = station(1, "Niš")
            row["AddressInfo"]["Latitude"] = value
            self.assertIsNone(self.sync.to_item(row))

    def test_empty_batch_keeps_table(self):
        self.write([station(1, "Čačak")])
        with self.assertRaises(ValueError):
            self.write([{}])
        self.assertEqual(self.search(all="1")["count"], 1)

    def test_pagination(self):
        key = {"chargerId": "3"}
        operation = Mock(side_effect=[{"Items": [], "LastEvaluatedKey": key},
                                      {"Items": [{"chargerId": "4"}]}])
        self.assertEqual(self.get.read_pages(operation), [{"chargerId": "4"}])
        operation.assert_called_with(ExclusiveStartKey=key)

    def test_large_drop(self):
        self.write([station(i, "Niš") for i in range(10)])
        self.write([station(1, "Niš")])
        self.assertFalse(any("missingSince" in r for r in self.table.scan()["Items"]))

    def test_delayed_hiding_and_return(self):
        rows = [station(i, "Niš") for i in range(10)]
        self.write(rows)
        self.write(rows[1:])
        self.assertEqual(self.search(town="nis")["count"], 10)
        old = datetime.now(timezone.utc) - timedelta(hours=25)
        item = self.table.get_item(Key={"chargerId": "0"})["Item"]
        self.table.put_item(Item={**item, "missingSince": old.isoformat()})
        self.write(rows[1:])
        self.assertEqual(self.search(all="1")["count"], 9)
        self.assertEqual(self.search(town="nis")["count"], 9)
        self.write(rows)
        self.assertEqual(self.search(town="nis")["count"], 10)
