# membership-radar · 低价会员价格雷达

> **中文**：一个只报「有货最低价」的低价会员价格监控框架——售罄自动沉底，库存未核实单独标注，拒绝被售罄引流价误导。
>
> **English**: An honest low-price membership monitor — the headline price only ever comes from verified in-stock offers; sold-out listings sink to the bottom and unverified stock is labelled separately.

- 纯 Python 标准库，零第三方依赖，Python 3.10+
- 可插拔数据源：本地 JSON 文件、通用 JSON API，或你自己的适配器
- 输出 Markdown 报告（给人看）和 JSON（给程序用）
- MIT 协议开源

## 为什么做这个：低价陷阱多是售罄引流价

低价会员市场里，最便宜的那个价格往往买不到：要么早就售罄、挂着低价引流，要么库存根本没核实过。如果监控工具把「全网最低价」直接报给你，你点进去十次有八次是空气。

所以 membership-radar 的口径从一开始就定死：

| 规则 | 说明 |
| --- | --- |
| **只报有货最低价** | 头条最低价只从已核实 `in_stock` 的商家里取，售罄价再低也不算 |
| **售罄自动沉底** | `sold_out` 的商家在每个商品的列表里永远排最后 |
| **未核实单独标注** | `unknown`（库存未核实）单独打标、排在有货之后，不计入最低价和中位数 |
| **中位数只算有货** | 有货中位数反映「真实能买到的典型价格」，不被一堆售罄低价拖偏 |
| **有货商家数透明** | 每个商品都标 `有货商家/总商家`，一眼看出这个价格有多少家在卖 |

排序顺序固定为：有货（价格升序）→ 库存未核实（价格升序）→ 售罄（价格升序）。

## 快速开始

无需安装任何依赖，克隆后直接跑内置示例数据（商家与商品均为虚构）：

```bash
python -m membership_radar --source data/sample.json --format markdown
```

输出（节选自真实运行结果，总览部分）：

```markdown
## 总览

| 商品 | 有货最低价 | 最低价商家 | 有货中位数 | 有货商家 |
| --- | ---: | --- | ---: | ---: |
| EchoChat Premium 会员（1个月） | — | —（暂无有货） | — | 0/2 |
| NovaAI Plus 会员（1个月） | ¥16.50 | [星尘数码（虚构）](https://example.com/shops/stardust/novaai-plus) | ¥18.90 | 3/5 |
| PixelMind Pro 会员（3个月） | ¥39.90 | [极光集市（虚构）](https://example.com/shops/aurora/pixelmind-pro) | ¥46.50 | 4/5 |
```

注意 NovaAI Plus：示例数据里其实有 ¥9.90（售罄）和 ¥12.00（库存未核实）两个更低的价格，但报告头条是真正能买到的 **¥16.50**。EchoChat 则一家有货都没有，报告如实显示「暂无有货」，而不是拿售罄价充数。完整报告还会按商品逐个列出每家商家的价格、库存状态（✅ 有货 / ❓ 库存未核实 / ❌ 售罄）和核查时间，售罄商家沉在表底。

输出 JSON 或写到文件：

```bash
python -m membership_radar --source data/sample.json --format json
python -m membership_radar --source data/sample.json --format markdown -o report.md
```

也可以用 pip 安装后使用 `membership-radar` 命令（`pip install .`），参数完全相同。

## 数据格式

每条报价（Offer）包含六个字段：

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| `product` | string | 商品名，如 `NovaAI Plus 会员（1个月）` |
| `merchant` | string | 商家名 |
| `price` | number | 价格（同一份报告内保持同一币种） |
| `stock` | string | `in_stock`（有货）/ `sold_out`（售罄）/ `unknown`（未核实，缺省值） |
| `url` | string | 商品链接，可为空 |
| `checked_at` | string | 核查时间，ISO 8601 格式，可为空 |

本地 JSON 文件数据源接受两种形状：裸数组，或 `{"offers": [...]}` 包裹。见 [data/sample.json](data/sample.json)。

## 内置数据源

### 1. 本地 JSON 文件

```bash
python -m membership_radar --source data/sample.json
```

适合手动维护价格表、或由你自己的脚本定期生成 JSON 后再出报告。

### 2. 通用 JSON API

给一个 URL 加字段映射配置，即可把任意 JSON 价格接口映射成 Offer，无需写代码。字段映射的值支持点号路径（如 `shop.name`）走嵌套对象：

```bash
python -m membership_radar \
  --source https://example.com/api/prices \
  --items-path data.items \
  --field-map '{"product": "title", "merchant": "shop.name", "price": "amount", "stock": "inventory_state", "url": "link", "checked_at": "updated_at"}' \
  --stock-map '{"on_sale": "in_stock", "gone": "sold_out"}'
```

- `--items-path`：响应中报价列表所在的点号路径，列表就在顶层时可省略
- `--field-map`：Offer 字段 → 接口字段的映射，未写的字段按同名字段取
- `--stock-map`：接口的库存取值 → `in_stock` / `sold_out` / `unknown` 的映射；**识别不了的库存值一律降级为 `unknown`，绝不默认当有货**
- `--defaults`：接口缺失字段的缺省值，如 `'{"product": "NovaAI Plus 会员（1个月）"}'`

在代码里使用：

```python
from membership_radar import JsonApiSource, summarize, render_markdown

source = JsonApiSource(
    "https://example.com/api/prices",
    field_map={"product": "title", "merchant": "shop.name", "price": "amount"},
    items_path="data.items",
    stock_map={"on_sale": "in_stock", "gone": "sold_out"},
)
print(render_markdown(summarize(source.fetch())))
```

## 写你自己的数据源适配器

接口只有一个方法：`fetch() -> list[Offer]`。继承 `DataSource`，把你的来源（某个平台的接口、表格、你自己的采集脚本……）转成 `Offer` 列表即可，汇总与报告层不用改：

```python
from membership_radar import DataSource, Offer, StockStatus, summarize, render_markdown


class MyShopSource(DataSource):
    name = "my-shop"

    def fetch(self) -> list[Offer]:
        rows = [...]  # 从你的来源拿到原始数据
        return [
            Offer(
                product=row["title"],
                merchant=row["shop"],
                price=float(row["price"]),
                # 只有真正核实过库存时才标 IN_STOCK；拿不准就用 UNKNOWN
                stock=StockStatus.IN_STOCK if row["available"] else StockStatus.UNKNOWN,
                url=row.get("link", ""),
            )
            for row in rows
        ]


print(render_markdown(summarize(MyShopSource().fetch())))
```

一条经验：**库存状态宁可标 `unknown`，不要猜 `in_stock`**。这个框架的全部价值就是「报出来的最低价真的能买到」，适配器把未核实的价格标成有货，等于亲手拆掉它。

## 输出格式

### Markdown（`--format markdown`，默认）

- 总览表：每个商品的有货最低价、最低价商家（带链接）、有货中位数、有货商家数/总商家数
- 每商品明细表：商家、价格、库存状态、核查时间；有货在前、未核实居中、售罄沉底
- 没有有货商家的商品，最低价与中位数显示 `—` 并标注「暂无有货」

### JSON（`--format json`）

```json
{
  "generated_at": "2026-12-14T07:38:40+00:00",
  "products": [
    {
      "product": "NovaAI Plus 会员（1个月）",
      "lowest_in_stock": {"merchant": "星尘数码（虚构）", "price": 16.5, "url": "https://example.com/shops/stardust/novaai-plus"},
      "median_in_stock_price": 18.9,
      "in_stock_count": 3,
      "unknown_count": 1,
      "sold_out_count": 1,
      "total_count": 5,
      "offers": ["...按 有货→未核实→售罄 排序的全部报价..."]
    }
  ]
}
```

`lowest_in_stock` 与 `median_in_stock_price` 在没有有货商家时为 `null`。

## 项目结构

```
membership-radar/
├── membership_radar/
│   ├── models.py          # Offer 数据结构与 StockStatus
│   ├── aggregate.py       # 分组汇总：有货最低价 / 中位数 / 售罄沉底排序
│   ├── report.py          # Markdown / JSON 报告渲染
│   ├── cli.py             # 命令行入口
│   └── sources/
│       ├── base.py        # DataSource 适配器接口
│       ├── json_file.py   # 本地 JSON 文件数据源
│       └── json_api.py    # 通用 JSON API 数据源（urllib + 字段映射）
├── data/sample.json       # 示例数据（虚构商家，含三种库存状态）
└── tests/                 # unittest 单元测试
```

## 运行测试

```bash
python -m unittest discover -s tests -v
```

测试覆盖：按商品分组汇总、有货最低价排除售罄与未核实、售罄沉底排序、有货中位数、Markdown/JSON 输出、JSON 文件数据源解析、JSON API 字段映射、CLI 入口。

## 说明与边界

- 本项目是**价格汇总与报告框架**，不内置任何平台的抓取逻辑，也不包含任何真实账号、Cookie 或个人信息；示例数据全部虚构。
- 接入真实数据源时，请遵守目标平台的服务条款与访问频率要求，并自行核实库存状态——框架只保证口径诚实，不保证数据源本身真实。
- 价格币种由数据源约定，同一份报告内请保持一致。

## License

[MIT](LICENSE) © membership-radar contributors
