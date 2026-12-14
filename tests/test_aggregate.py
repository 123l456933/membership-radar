"""Aggregation rules: grouping, lowest/median, sold-out sinking."""

import unittest

from membership_radar import Offer, StockStatus, sort_offers, summarize


def offer(product, merchant, price, stock):
    return Offer(product=product, merchant=merchant, price=price, stock=stock)


class TestSummarize(unittest.TestCase):
    def setUp(self):
        self.offers = [
            offer("NovaAI Plus", "Shop A", 18.9, StockStatus.IN_STOCK),
            offer("NovaAI Plus", "Shop B", 16.5, StockStatus.IN_STOCK),
            offer("NovaAI Plus", "Shop C", 21.0, StockStatus.IN_STOCK),
            # Cheaper, but sold out / unverified: must not win the headline.
            offer("NovaAI Plus", "Shop D", 9.9, StockStatus.SOLD_OUT),
            offer("NovaAI Plus", "Shop E", 12.0, StockStatus.UNKNOWN),
            offer("PixelMind Pro", "Shop A", 45.0, StockStatus.IN_STOCK),
            offer("PixelMind Pro", "Shop B", 39.9, StockStatus.IN_STOCK),
        ]
        self.summaries = {s.product: s for s in summarize(self.offers)}

    def test_grouping_by_product(self):
        self.assertEqual(set(self.summaries), {"NovaAI Plus", "PixelMind Pro"})
        self.assertEqual(self.summaries["NovaAI Plus"].total_count, 5)
        self.assertEqual(self.summaries["PixelMind Pro"].total_count, 2)

    def test_lowest_in_stock_excludes_sold_out_and_unknown(self):
        lowest = self.summaries["NovaAI Plus"].lowest_in_stock
        self.assertIsNotNone(lowest)
        self.assertEqual(lowest.merchant, "Shop B")
        self.assertEqual(lowest.price, 16.5)

    def test_median_uses_in_stock_only(self):
        # In-stock prices: 16.5, 18.9, 21.0 -> median 18.9.
        self.assertEqual(self.summaries["NovaAI Plus"].median_in_stock_price, 18.9)
        # Even count: (39.9 + 45.0) / 2.
        self.assertAlmostEqual(
            self.summaries["PixelMind Pro"].median_in_stock_price, 42.45
        )

    def test_counts(self):
        summary = self.summaries["NovaAI Plus"]
        self.assertEqual(summary.in_stock_count, 3)
        self.assertEqual(summary.unknown_count, 1)
        self.assertEqual(summary.sold_out_count, 1)
        self.assertEqual(summary.total_count, 5)

    def test_no_in_stock_offers(self):
        summaries = summarize(
            [
                offer("EchoChat", "Shop A", 8.8, StockStatus.UNKNOWN),
                offer("EchoChat", "Shop B", 6.6, StockStatus.SOLD_OUT),
            ]
        )
        self.assertIsNone(summaries[0].lowest_in_stock)
        self.assertIsNone(summaries[0].median_in_stock_price)
        self.assertEqual(summaries[0].in_stock_count, 0)


class TestSortOffers(unittest.TestCase):
    def test_sold_out_sinks_below_unknown_and_in_stock(self):
        offers = [
            offer("P", "sold-out-cheapest", 1.0, StockStatus.SOLD_OUT),
            offer("P", "unknown-cheap", 2.0, StockStatus.UNKNOWN),
            offer("P", "in-stock-pricey", 30.0, StockStatus.IN_STOCK),
            offer("P", "in-stock-cheap", 20.0, StockStatus.IN_STOCK),
            offer("P", "sold-out-pricey", 99.0, StockStatus.SOLD_OUT),
        ]
        ordered = [o.merchant for o in sort_offers(offers)]
        self.assertEqual(
            ordered,
            [
                "in-stock-cheap",
                "in-stock-pricey",
                "unknown-cheap",
                "sold-out-cheapest",
                "sold-out-pricey",
            ],
        )

    def test_summary_offers_are_presorted(self):
        summary = summarize(
            [
                offer("P", "gone", 1.0, StockStatus.SOLD_OUT),
                offer("P", "here", 50.0, StockStatus.IN_STOCK),
            ]
        )[0]
        self.assertEqual([o.merchant for o in summary.offers], ["here", "gone"])


if __name__ == "__main__":
    unittest.main()
