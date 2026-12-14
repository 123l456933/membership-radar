"""Command-line entry point.

Examples::

    python -m membership_radar --source data/sample.json --format markdown
    python -m membership_radar --source data/sample.json --format json -o report.json
    python -m membership_radar --source https://example.com/api/prices \\
        --field-map '{"product": "title", "merchant": "shop", "price": "amount"}'
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .aggregate import summarize
from .report import render_json, render_markdown
from .sources import DataSource, JsonApiSource, JsonFileSource


def _parse_json_arg(raw: str | None, flag: str) -> dict | None:
    if raw is None:
        return None
    try:
        value = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise SystemExit(f"{flag} is not valid JSON: {exc}") from exc
    if not isinstance(value, dict):
        raise SystemExit(f"{flag} must be a JSON object")
    return value


def build_source(args: argparse.Namespace) -> DataSource:
    source_type = args.source_type
    if source_type == "auto":
        source_type = "api" if args.source.startswith(("http://", "https://")) else "file"
    if source_type == "file":
        return JsonFileSource(args.source)
    return JsonApiSource(
        args.source,
        field_map=_parse_json_arg(args.field_map, "--field-map"),
        items_path=args.items_path,
        stock_map=_parse_json_arg(args.stock_map, "--stock-map"),
        defaults=_parse_json_arg(args.defaults, "--defaults"),
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="membership-radar",
        description="低价会员价格监控：只报有货最低价，售罄沉底，未核实单独标注。",
    )
    parser.add_argument(
        "--source",
        required=True,
        help="数据源：本地 JSON 文件路径，或 JSON API 的 URL",
    )
    parser.add_argument(
        "--source-type",
        choices=["auto", "file", "api"],
        default="auto",
        help="数据源类型（默认 auto：http(s):// 开头视为 API，其余视为文件）",
    )
    parser.add_argument(
        "--format",
        choices=["markdown", "json"],
        default="markdown",
        help="输出格式（默认 markdown）",
    )
    parser.add_argument("--output", "-o", help="输出文件路径（默认打印到 stdout）")
    parser.add_argument("--title", default="低价会员价格雷达", help="Markdown 报告标题")
    parser.add_argument(
        "--field-map",
        help='API 字段映射 JSON，如 \'{"product": "title", "price": "amount"}\'',
    )
    parser.add_argument("--items-path", help="API 响应中列表所在的点号路径，如 data.items")
    parser.add_argument(
        "--stock-map",
        help='API 库存值映射 JSON，如 \'{"on_sale": "in_stock", "gone": "sold_out"}\'',
    )
    parser.add_argument(
        "--defaults",
        help='API 缺省字段 JSON，如 \'{"product": "Example AI Plus (1 month)"}\'',
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    source = build_source(args)
    summaries = summarize(source.fetch())
    if args.format == "json":
        text = render_json(summaries)
    else:
        text = render_markdown(summaries, title=args.title)
    if args.output:
        Path(args.output).write_text(text, encoding="utf-8")
    else:
        sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
