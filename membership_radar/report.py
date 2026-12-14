"""Render product summaries as a Markdown report or JSON."""

from __future__ import annotations

import json
from datetime import datetime, timezone

from .aggregate import ProductSummary
from .models import Offer, StockStatus

_STOCK_LABEL = {
    StockStatus.IN_STOCK: "✅ 有货",
    StockStatus.UNKNOWN: "❓ 库存未核实",
    StockStatus.SOLD_OUT: "❌ 售罄",
}


def _fmt_price(price: float | None) -> str:
    return "—" if price is None else f"¥{price:.2f}"


def _fmt_checked_at(offer: Offer) -> str:
    if offer.checked_at is None:
        return "—"
    return offer.checked_at.strftime("%Y-%m-%d %H:%M %Z").strip()


def _merchant_cell(offer: Offer) -> str:
    if offer.url:
        return f"[{offer.merchant}]({offer.url})"
    return offer.merchant


def render_markdown(
    summaries: list[ProductSummary],
    *,
    title: str = "低价会员价格雷达",
    generated_at: datetime | None = None,
) -> str:
    """Render a human-readable Markdown report.

    The headline lowest price is always the lowest *verified in-stock*
    price; sold-out offers sink to the bottom of each table and
    unverified offers are labelled and excluded from the stats.
    """
    generated_at = generated_at or datetime.now(timezone.utc)
    lines: list[str] = [
        f"# {title}",
        "",
        f"> 生成时间：{generated_at.strftime('%Y-%m-%d %H:%M %Z').strip()}　"
        "最低价只统计**已核实有货**的商家；售罄自动沉底，库存未核实单独标注、不计入最低价。",
        "",
        "## 总览",
        "",
        "| 商品 | 有货最低价 | 最低价商家 | 有货中位数 | 有货商家 |",
        "| --- | ---: | --- | ---: | ---: |",
    ]
    for summary in summaries:
        lowest = summary.lowest_in_stock
        lines.append(
            "| {product} | {price} | {merchant} | {median} | {in_stock}/{total} |".format(
                product=summary.product,
                price=_fmt_price(lowest.price if lowest else None),
                merchant=_merchant_cell(lowest) if lowest else "—（暂无有货）",
                median=_fmt_price(summary.median_in_stock_price),
                in_stock=summary.in_stock_count,
                total=summary.total_count,
            )
        )
    lines.append("")

    for summary in summaries:
        lines += [
            f"## {summary.product}",
            "",
            f"有货 {summary.in_stock_count}/{summary.total_count} 家"
            + (f"，库存未核实 {summary.unknown_count} 家" if summary.unknown_count else "")
            + (f"，售罄 {summary.sold_out_count} 家" if summary.sold_out_count else "")
            + "。",
            "",
            "| 商家 | 价格 | 库存 | 核查时间 |",
            "| --- | ---: | --- | --- |",
        ]
        for offer in summary.offers:
            lines.append(
                f"| {_merchant_cell(offer)} | {_fmt_price(offer.price)} "
                f"| {_STOCK_LABEL[offer.stock]} | {_fmt_checked_at(offer)} |"
            )
        lines.append("")

    return "\n".join(lines).rstrip() + "\n"


def render_json(
    summaries: list[ProductSummary],
    *,
    generated_at: datetime | None = None,
) -> str:
    """Render summaries as a JSON string (machine-readable counterpart)."""
    generated_at = generated_at or datetime.now(timezone.utc)
    payload = {
        "generated_at": generated_at.isoformat(),
        "products": [summary.to_dict() for summary in summaries],
    }
    return json.dumps(payload, ensure_ascii=False, indent=2) + "\n"
