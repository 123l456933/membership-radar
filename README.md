# membership-radar · 低价会员价格雷达

> **中文**：一个只报「有货最低价」的低价会员价格监控框架——售罄自动沉底，库存未核实单独标注，拒绝被售罄引流价误导。
>
> **English**: An honest low-price membership monitor — the headline price only ever comes from verified in-stock offers; sold-out listings sink to the bottom and unverified stock is labelled separately.

- 纯 Python 标准库，零第三方依赖，Python 3.10+
- 可插拔数据源：本地 JSON 文件、通用 JSON API，或你自己的适配器
- 输出 Markdown 报告（给人看）和 JSON（给程序用）
- MIT 协议开源

## 这是什么？（大白话版）

`membership-radar` 是一个帮你整理「低价会员价格」的工具。你把几家店的价格和库存情况喂给它（一个 JSON 文件，或者一个现成的价格接口），它会生成一份清清楚楚的报告，告诉你：每个会员现在**真正能买到的最低价**是多少、在哪家买、有几家在卖。它最特别的地方是「不骗人」：那些早就卖光了、只挂着低价吸引你点进去的价格，它不会算进最低价，而是单独标出来沉到表底。它适合经常买低价会员、想货比三家又怕被售罄价耍的人，也适合想每天自动盯一遍价格的人。

适合你，如果你：

- 经常在不同店铺之间比价买会员，厌倦了点开「最低价」却发现没货；
- 手里有一份自己维护的价格表（或能拿到一个价格接口），想把它变成一眼能看懂的报告；
- 想把比价做成定时任务，每天早上自动生成一份价格报告。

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

## 典型使用场景

**场景一：买会员前先扫一眼，只看能买到的最低价。** 你关注的会员有五家店在卖，页面上最低的标价是 ¥9.90，但那家其实早就售罄了，另一家 ¥12.00 的库存也没核实。报告不会拿这两个数糊弄你——它给出的头条最低价是真正有货的 ¥16.50，并注明有 3 家有货。你点开就能买，不用一家家试错。

**场景二：每天定时跑一遍，早上看报告。** 你把价格数据维护成一个 JSON 文件（或接上一个价格接口），再用 cron 每天早上自动生成一份 Markdown 报告（下文有示例）。起床扫一眼总览表，就知道今天哪个会员降价了、哪家最便宜、还有没有货，不用手动打开一堆店铺页面。

**场景三：给朋友/群友分享一份诚实的价格表。** 你想把自己整理的低价渠道分享出去，又怕别人点进售罄链接骂你。把报告发过去即可：有货、未核实、售罄分得清清楚楚，每条还带核查时间，别人一眼就知道哪些能买、数据是什么时候看的。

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

## 从零走通一个完整例子

下面用你自己的数据完整走一遍：准备文件 → 跑命令 → 看懂报告。（商家为虚构示例。）

### 第 1 步：准备一份价格 JSON

新建文件 `my-prices.json`，把你核实过的价格填进去。每条报价写清商品、商家、价格、库存状态；只有你确认过有货的才写 `in_stock`，卖光了写 `sold_out`，没核实的写 `unknown`（或干脆不写 `stock`，默认就是 `unknown`）：

```json
{
  "offers": [
    {"product": "ExampleAI Plus 会员（1个月）", "merchant": "甲店（虚构）", "price": 25.0, "stock": "in_stock", "url": "https://example.com/a", "checked_at": "2026-12-14T09:00:00+08:00"},
    {"product": "ExampleAI Plus 会员（1个月）", "merchant": "乙店（虚构）", "price": 19.9, "stock": "sold_out", "url": "https://example.com/b", "checked_at": "2026-12-14T09:01:00+08:00"},
    {"product": "ExampleAI Plus 会员（1个月）", "merchant": "丙店（虚构）", "price": 22.0, "stock": "unknown", "url": "https://example.com/c", "checked_at": "2026-12-14T09:02:00+08:00"},
    {"product": "ExampleAI Plus 会员（1个月）", "merchant": "丁店（虚构）", "price": 28.0, "stock": "in_stock", "url": "https://example.com/d", "checked_at": "2026-12-14T09:03:00+08:00"}
  ]
}
```

### 第 2 步：跑命令生成报告

```bash
python -m membership_radar --source my-prices.json --format markdown
```

### 第 3 步：看懂报告

报告分两部分。先是**总览表**，每个商品一行：

| 列 | 意思 |
| --- | --- |
| 商品 | 商品名（同名报价会被归到一组） |
| 有货最低价 | 只在已核实有货的商家中取的最低价；上面例子里是甲店的 ¥25.00，而不是售罄的 ¥19.90 |
| 最低价商家 | 卖这个最低价的商家，带链接，点开就能去买 |
| 有货中位数 | 有货商家价格的中间值，反映「正常能买到的典型价」；例子里有货价是 25 和 28，中位数 ¥26.50 |
| 有货商家 | `有货家数/总家数`，例子里是 2/4，说明四家只有两家真有货 |

然后是**每个商品的明细表**，逐家列出商家、价格、库存状态和核查时间：

- ✅ 有货的排在最前（价格从低到高），这是你真正能下单的；
- ❓ 库存未核实的排在中间，价格可能更低，但要你自己去确认有没有货，它不参与最低价计算；
- ❌ 售罄的沉在表底，留着只是让你知道「这家曾经卖过这个价」，不会误导你点进去；
- 核查时间告诉你这条价格是什么时候看的，太旧的数据要打个问号。

如果某个商品一家有货都没有，总览里会如实显示「暂无有货」，而不是拿售罄价充数。

### 定时运行（每天自动出报告）

把生成报告挂到 cron 上，每天早上 9 点自动跑（路径换成你自己的）：

```cron
0 9 * * * cd /path/to/membership-radar && python3 -m membership_radar --source my-prices.json --format markdown -o report.md
```

注意：工具负责的是「汇总和出报告」，价格数据本身要靠你更新——手动维护 JSON、由你自己的脚本定期生成 JSON，或接入下文的 JSON API 数据源都可以。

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

## 常见问题（FAQ）

**Q：价格数据从哪来？工具会自动去各家店铺抓吗？**
A：不会。本项目是汇总与报告框架，不内置任何平台的抓取逻辑。数据由你提供：手动维护一份 JSON 文件、让自己的脚本定期生成 JSON，或接入一个现成的 JSON 价格接口（见「内置数据源」）。这样做的好处是口径和来源完全由你掌控，也不会替你去碰各平台的访问规则。

**Q：为什么报告里的最低价不是全网最低？**
A：因为全网最低的那个价格常常买不到——要么已经售罄，要么库存没人核实过。报告的头条最低价只从已核实有货的商家中取，保证你点开就能买；售罄和未核实的低价不会消失，它们在明细表里单独标注、排在后面，你想碰运气也可以去看。

**Q：库存状态谁负责核实？标错了怎么办？**
A：由数据提供方负责，也就是你或你的数据源。框架只保证口径诚实：你标 `in_stock` 的才算有货，识别不了的库存值一律降级为 `unknown`，绝不默认当有货。经验是宁可标 `unknown` 也不要猜 `in_stock`——把未核实的价格标成有货，等于亲手拆掉这个工具的价值。

**Q：能监控会员以外的商品吗？**
A：能。框架对商品类型没有限制，`product` 字段写什么就监控什么——游戏点卡、软件授权、课程、实体商品的价格表都可以套用同样的「只报有货最低价」口径。注意同一份报告内保持同一币种即可。

**Q：报告能给程序用吗？**
A：能。`--format json` 输出结构化 JSON（字段见「输出格式」），可以接自己的脚本做降价提醒、入库或二次加工；`--format markdown` 则适合直接阅读和分享。

## 说明与边界

- 本项目是**价格汇总与报告框架**，不内置任何平台的抓取逻辑，也不包含任何真实账号、Cookie 或个人信息；示例数据全部虚构。
- 接入真实数据源时，请遵守目标平台的服务条款与访问频率要求，并自行核实库存状态——框架只保证口径诚实，不保证数据源本身真实。
- 价格币种由数据源约定，同一份报告内请保持一致。

## License

[MIT](LICENSE) © membership-radar contributors
