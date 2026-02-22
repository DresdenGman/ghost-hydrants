# ghost-hydrants

**洛杉矶一带公开消防栓数据里的"幽灵年份"：1899-12-30 与 1970-01-01 作为软件管线指纹**

> Work in progress. 本仓库正在逐步搭建，每一步都会直接提交。

## 第一个已核实的事实（2025-12-09）

Santa Monica 市公开的 `Water_Network_Public / Hydrant` 图层（1,394 条记录）中，
`instdate`（Installation Date）字段的取值分布：

| instdate | 条数 |
|---|---:|
| **1899-12-30** | **1,297（93.0%）** |
| NULL | 3 |
| 其余 72 个真实日期（1924–2018） | 94 |

`-2209161600000` 毫秒 = 1899-12-30 00:00 UTC，正是 OLE Automation / Excel 日期序列的 0 点。
原始查询返回见 [`data/raw/browser_captures/`](data/raw/browser_captures/)。

洛杉矶县消防局（LACoFD）全县消防栓图层本身**没有任何日期字段**（只有 OBJECTID 与 HYDRANT_CONFIG），
因此"县级数据里的幽灵年份"这一假设需要改到各供水机构自己的图层上去检验。

## 数据来源与抓取时间

- 来源：Santa Monica 市 `Water_Network_Public` 图层（FeatureServer/0）的公开 REST 查询；逐条计数原样保存在 `data/raw/browser_captures/`。
- 抓取时间：2025-12-09。导出文件名带日期，查询参数与响应原文都在该 JSON 里。
- `instdate` 存的是 Unix 毫秒；1899-12-30 00:00 UTC 对应 `-2209161600000`。
- 原始数据入库前不改动数值；清洗只做类型与日期分类（见 `analysis/ghostdates.py`）。
