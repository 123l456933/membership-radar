"""Data sources: JSON file parsing and generic JSON API field mapping."""

import json
import tempfile
import unittest
from pathlib import Path

from membership_radar import JsonApiSource, JsonFileSource, StockStatus


class TestJsonFileSource(unittest.TestCase):
    def _write(self, payload) -> Path:
        fh = tempfile.NamedTemporaryFile(
            "w", suffix=".json", delete=False, encoding="utf-8"
        )
        json.dump(payload, fh, ensure_ascii=False)
        fh.close()
        self.addCleanup(Path(fh.name).unlink, missing_ok=True)
        return Path(fh.name)

    def test_wrapped_offers_payload(self):
        path = self._write(
            {
                "offers": [
                    {
                        "product": "NovaAI Plus",
                        "merchant": "Shop A",
                        "price": 16.5,
                        "stock": "in_stock",
                        "url": "https://example.com/a",
                        "checked_at": "2026-12-14T09:30:00+08:00",
                    },
                    {
                        "product": "NovaAI Plus",
                        "merchant": "Shop B",
                        "price": 9.9,
                        "stock": "sold_out",
                    },
                ]
            }
        )
        offers = JsonFileSource(path).fetch()
        self.assertEqual(len(offers), 2)
        self.assertEqual(offers[0].merchant, "Shop A")
        self.assertEqual(offers[0].price, 16.5)
        self.assertEqual(offers[0].stock, StockStatus.IN_STOCK)
        self.assertIsNotNone(offers[0].checked_at)
        self.assertEqual(offers[1].stock, StockStatus.SOLD_OUT)
        self.assertEqual(offers[1].url, "")

    def test_bare_list_payload_and_missing_stock_is_unknown(self):
        path = self._write(
            [{"product": "P", "merchant": "Shop A", "price": 10}]
        )
        offers = JsonFileSource(path).fetch()
        self.assertEqual(offers[0].stock, StockStatus.UNKNOWN)

    def test_invalid_payload_raises(self):
        path = self._write({"unexpected": []})
        with self.assertRaises(ValueError):
            JsonFileSource(path).fetch()


class TestJsonApiSourceMapping(unittest.TestCase):
    """Field mapping is exercised offline via offers_from_payload."""

    def test_field_map_items_path_and_stock_map(self):
        source = JsonApiSource(
            "https://example.com/api/prices",
            field_map={
                "product": "title",
                "merchant": "shop.name",
                "price": "amount",
                "stock": "inventory_state",
                "url": "link",
                "checked_at": "updated_at",
            },
            items_path="data.items",
            stock_map={"on_sale": "in_stock", "gone": "sold_out"},
        )
        payload = {
            "data": {
                "items": [
                    {
                        "title": "NovaAI Plus",
                        "shop": {"name": "Shop A"},
                        "amount": "16.5",
                        "inventory_state": "on_sale",
                        "link": "https://example.com/a",
                        "updated_at": "2026-12-14T09:30:00Z",
                    },
                    {
                        "title": "NovaAI Plus",
                        "shop": {"name": "Shop B"},
                        "amount": 9.9,
                        "inventory_state": "gone",
                    },
                    {
                        "title": "NovaAI Plus",
                        "shop": {"name": "Shop C"},
                        "amount": 12.0,
                        "inventory_state": "???",
                    },
                ]
            }
        }
        offers = source.offers_from_payload(payload)
        self.assertEqual([o.merchant for o in offers], ["Shop A", "Shop B", "Shop C"])
        self.assertEqual(offers[0].price, 16.5)
        self.assertEqual(offers[0].stock, StockStatus.IN_STOCK)
        self.assertEqual(offers[1].stock, StockStatus.SOLD_OUT)
        # Unrecognised stock degrades to unknown, never to in-stock.
        self.assertEqual(offers[2].stock, StockStatus.UNKNOWN)

    def test_defaults_fill_missing_fields(self):
        source = JsonApiSource(
            "https://example.com/api/prices",
            field_map={"merchant": "shop", "price": "amount"},
            defaults={"product": "NovaAI Plus"},
        )
        offers = source.offers_from_payload([{"shop": "Shop A", "amount": 10}])
        self.assertEqual(offers[0].product, "NovaAI Plus")
        self.assertEqual(offers[0].stock, StockStatus.UNKNOWN)


if __name__ == "__main__":
    unittest.main()
