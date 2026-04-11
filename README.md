# ghost-hydrants

**洛杉矶一带公开消防栓数据里的"幽灵年份"：占位日期是软件管线留下的指纹，不是消防栓的年龄**

> **English abstract.** In 2012 a reader of LA County's GIS blog noticed that the county's hydrant
> download held "lots of entries from the years 1899 and 1970". That file is gone and was never
> archived, so we rebuilt the question from 19 public ArcGIS layers covering Los Angeles County,
> downloaded on 2026-02-21 with SHA-256 checksums. Today the countywide Fire and LADWP layers carry
> no dates at all. In the nine layers that do, **1899-12-30, the zero of the OLE/Excel date system,
> appears 2,128 times** (Santa Monica install dates, 93%; Monrovia maintenance dates; Alhambra check
> dates), while **true Unix-zero 1970-01-01 appears only 7 times**. Other placeholder families,
> 2999-01-01, year 9999 and blank install dates, behave the same way: each lives in one agency's layer
> (Cramér's V = 0.63 by layer) and clusters in space within it (join-count tests, all p ≤ 0.005).
> Two lines of in-database evidence show the placeholder dates are not ages: Pasadena replaced 813 of its
> 2999-01-01 dates with real ones (median 1950) in May 2024, and 988 of Santa Monica's 1899 hydrants
> carry a separate "YR" year between 1958 and 2015. **No field work has been done yet**: a reproducible
> sample of 15 hydrants and a photo protocol are ready, and the field CSV is empty.

---

## 一句话结论

在今天能下载到的洛杉矶县消防栓数据里，**1899-12-30 真实存在而且成片出现**，它就是 Excel/OLE 日期系统的"0"；
**1970-01-01 几乎不存在了**（全部数据只有 7 条）。占位日期跟着"哪个机构、哪一批录入"走，在空间上成片聚集；
它不能告诉你消防栓有多老。

![图 1 精确日期直方图](figures/fig1_exact_date_spikes.png)

![图 2 占位日期地图](figures/fig2_map_placeholders.png)

![图 3 圣莫尼卡 1899 消防栓的另一个年份](figures/fig3_santa_monica_serial_years.png)

---

## 1. 问题从哪里来

- 2012 年 11 月 2 日，洛杉矶县 eGIS 博客发布县级消防栓下载文件的帖子下，有读者留言问：数据里为什么有
  "lots of entries from the years 1899 and 1970"。县里没有在帖子里回答。2019 年另一条留言说，下载文件只剩两个字段了。
- 这篇帖子在 Internet Archive 有 25 个存档（`data/raw/wayback/`），但**当年的 zip 文件一次都没被存档**
  （`data/raw/wayback/cdx_zips.json`：`hydrants_lacofire.zip`、`FIRE_HYDRANTS.zip` 均为 0 次），GitHub 上也搜不到副本。
  **所以 2012 年那份县级数据无法复现。** 本仓库回答的是：今天公开的同类数据里，这些"幽灵年份"还在不在、在哪、为什么。
- 现场指南 *Hidden Patterns You Can Find Yourself* 第 11 条提出一个假设：1899 和 1970 按辖区聚集，是数据管线的指纹。
  本仓库把它当作待检验的假设，结论见 4.5 节。

## 2. 数据

全部数据由本仓库的 GitHub Actions 工作流 [`fetch-data`](.github/workflows/fetch-data.yml) 从 ArcGIS REST 接口下载，
时间 **2026-02-21**。每个图层存成确定性 gzip JSON；原始 JSON 的 SHA-256、图层 URL、查询条件、
要素数、图层最后编辑时间都在 [`data/raw/MANIFEST.json`](data/raw/MANIFEST.json)。下表只列 SHA-256 前 16 位。

| slug | 发布方（按 ArcGIS 账户和条目判断） | 记录数 | 有日期字段 | SHA-256（前 16 位） |
|---|---|---:|:-:|---|
| `santa_monica` | Santa Monica 市，Water Network Public / Hydrant | 1,394 | ✓ | `582311d4055614a3` |
| `pasadena_whydrant` | Pasadena 市，WHydrant（编辑至 2024-09-17） | 3,464 | ✓ | `5d06393e9cfbdf54` |
| `pasadena_firegis` | Pasadena 市，FireGIS（旧副本，编辑止于 2015-04-16） | 3,308 | ✓ | `544c32ba024550a4` |
| `monrovia` | Monrovia 市，HydrantMap | 1,192 | ✓ | `0a0e9029a83ada04` |
| `alhambra` | Alhambra 市公共工程，Public view | 957 | ✓ | `864c2a6a1d29d9d2` |
| `west_covina_mark43` | West Covina 的消防栓，**第三方账户**发布的副本 | 2,914 | ✓ | `b85c0a698b161b8c` |
| `sgvwc_fuscoe` | San Gabriel Valley Water Co. 的消防栓，**第三方（顾问公司）**发布的副本 | 322 | ✓ | `fe3044d299d6d92a` |
| `malibu_wesesa` | Malibu 一带消防栓，**第三方**发布的副本 | 1,057 | ✓ | `d5419ae1020d44dc` |
| `lacdpw_sma_hydrants` | 洛杉矶县公共工程局（DPW） | 2,001 | ✓ | `9982045f2accc3d7` |
| `lacdpw_water_hydrant_public` | 洛杉矶县 DPW，Water Fire Hydrant（Public View） | 24,676 | – | `99b4da91e5546fb8` |
| `lacofd_countywide` | 洛杉矶县消防局，LACoFD_Fire_Hydrants | 102,169 | – | `e1667a9786e9e04e` |
| `ladwp_lahub` | 洛杉矶市 LA Hub，Fire Hydrants (DWP) | 60,372 | – | `14b57f6917a37f71` |
| `glendale_verdugo` | Glendale 市 GIS，Verdugo Wall Map | 99,856 | 仅巡检日期，全空 | `bd67ddd44cc5d46d` |
| `smgov_hydrants_app` | Santa Monica 账户下的多机构巡检应用 | 52,955 | 年份字段 | `bda8d22dbf761711` |
| `bnd_cities` | 洛杉矶县城市边界（截至 2022-08-31） | 365 | – | `4b9b4795afc58fac` |
| `bnd_cities_dpw` | 洛杉矶县 DPW 辖区定位图层 | 281 | – | `ac5a379cde8f8b87` |
| `bnd_water_systems` | 加州供水系统服务区边界（裁到洛杉矶县范围） | 283 | – | `80459996ee5e8a6f` |
| ~~`suburban_water`~~ | 已排除：坐标落在宾夕法尼亚州，不是本地数据 | 1,911 | | `45eca2b1ac3a9dd0` |
| ~~`accela_2024`~~ | 已排除：Brea / La Habra，属橙县 | 2,122 | | `866224f62f6302e2` |

说明：

- 这些图层**有重叠**（同一个消防栓可能同时出现在县图层、市图层和巡检应用里），记录数不能相加当作消防栓总数。
- Santa Monica 另存了门户导出的 CSV（837,544 字节），里面同样写着 `1899/12/30 00:00:00+00` 共 1,297 次：
  这个占位值会一路带进普通用户下载的表格。
- 标"第三方"的三个图层是公司或顾问账户发布的副本，不是机构官方发布。分析里保留它们，但实地抽样只用官方图层。

## 3. 方法

脚本按顺序运行（`./run_analysis.sh`）：

1. **日期指纹扫描**（[`analysis/fingerprint.py`](analysis/fingerprint.py)、[`analysis/ghostdates.py`](analysis/ghostdates.py)）。
   读取每个图层的全部日期字段和年份字段，按精确值归类：OLE 零点 1899-12-30、Unix 零点 1970-01-01、1900-01-01、
   SQL Server 1753-01-01、Windows FILETIME 1601-01-01、.NET 0001-01-01（各容许 ±14 小时时区偏移），
   2100 年以后的"远未来"值（如 2999-01-01）、年份 9999、某年 1 月 1 日、整十年 1 月 1 日、精确日期、空值。
   字段按名字分成"安装"、"维护"、"系统"（创建/编辑时间戳）三类；系统字段单独统计，用来识别批量导入日期。
2. **来源追溯**（[`analysis/lineage.py`](analysis/lineage.py)）。Pasadena 两个副本按唯一 FACILITYID 对接；巡检应用与市图层按设施编号对接。
3. **空间与列联检验**（[`analysis/spatial.py`](analysis/spatial.py)）。
   - 列联表 + 卡方检验 + Cramér's V：占位类别 × 图层、× 城市边界、× 供水系统边界（空间连接）。
   - 图层内部检验：同一机构的数据里，占位值是否跟供水系统、压力分区、制造商等变量有关。
   - Join count 检验（esda）：EPSG:3310 投影，k = 8 最近邻，9,999 次置换，随机种子 12345；报告"标记-标记"相邻对的观测值与置换均值之比。
4. **圣莫尼卡隐藏年份**（[`analysis/hidden_years.py`](analysis/hidden_years.py)）。从 `serial__` 字段提取 `YR ####`。
5. **作图**（[`analysis/figures.py`](analysis/figures.py)）。蓝 = 1899-12-30，橙 = 1970-01-01，青绿 = 2999/9999，
   深灰 = 有日期但无占位值，浅灰 = 没有日期字段的图层；配色做过色盲安全检查，类别同时有文字标注。
6. **实地抽样**（[`analysis/sample_field.py`](analysis/sample_field.py)），见第 6 节。

## 4. 结果

### 4.1 占位日期有多少、在哪

| 占位值 | 记录数 | 所在图层 / 字段 |
|---|---:|---|
| **1899-12-30**（OLE 零点） | **2,128** | Santa Monica `instdate` 1,297（93.0%）；Monrovia `LastExercised`/`LastPainted` 677；Alhambra `CHECKED` 154 |
| **1970-01-01 00:00**（Unix 零点） | **7** | Pasadena 新副本 1 条；West Covina 副本 `INSTALLDATE_RHWD` 6 条 |
| 1900-01-01、1753、1601、0001 | 0 | – |
| 2999-01-01 | 861 | Pasadena 旧副本 858，新副本 3 |
| 年份 9999 | 399 | SGVWC 副本 271（共 322）；Monrovia `InstallYear` 52；巡检应用 76 |
| 安装日期为空 | 1,248 | West Covina 副本 798；县 DPW 331；Malibu 副本 88；SGVWC 副本 28；Santa Monica 3 |

- 县消防局（102,169 条）和 LADWP（60,372 条）的现行图层**根本没有日期字段**，县 DPW 的 24,676 条公开图层也没有。
  2012 年读者看到的县级日期字段已经从公开数据里消失。
- **今天的"1970"基本是真实年份，不是占位值。** Monrovia 的裸年份 1970 有 16 条，相邻的 1969 年 7 条、1971 年 21 条，没有尖峰；
  这 16 条在空间上紧挨在一起（join count 比 16.6），更像一片 1970 年建成的街区。图 1 第三行把它画成灰色并加了注。
- 系统时间戳暴露了批量导入日期：Santa Monica 全部 1,394 条的创建/修改时间都是 2025-08-25 18:12（门户重新加载）；
  Pasadena 两个副本的创建日期都是 2007-04-24（2,862 / 2,946 条）；West Covina 副本是 2010-11-30 至 12-01；县 DPW 是 2015-04-29 至 05-05。
- 县 DPW 图层另有文字字段写着 "Estimated based on watermain installation date"（1,432 条），其安装日期大量落在 1 月 1 日
  （917 条年份级、109 条整十年）：这是另一种"软"占位，日期是按水管推算的。

### 4.2 占位值跟着机构走

主分析集是 7 个有日期的图层（Santa Monica、Pasadena 新副本、Monrovia、Alhambra、West Covina 副本、县 DPW、SGVWC 副本），12,238 条有坐标的记录：

| 分组 | χ² | 自由度 | Cramér's V |
|---|---:|---:|---:|
| 图层 | 19,607 | 24 | 0.633 |
| 城市边界 | 20,475 | 40 | 0.647 |
| 供水系统边界 | 27,699 | 80 | 0.754 |

这三个数字**近乎同义反复**：每个图层基本就是一个城市或一个供水商的数据，按城市分组和按图层分组几乎是一回事。
真正有信息量的是**同一图层内部**的检验（[`results/within_layer_tests.json`](results/within_layer_tests.json)）：

- **West Covina 副本，安装日期是否为空 × 供水系统**：χ² = 2,431，V = 0.914。Suburban Water 区内 2,191 条只有 88 条为空；
  Azusa（281/281）、Covina（41/41）、Rowland（31/31）、Walnut Valley（104/104）几乎全空。同一个城市、同一个文件，空不空由供水商决定。
  这是"按供水商留下指纹"最直接的证据。按城市分组无法检验（全部在 West Covina 境内）。
- **Monrovia，维护日期 1899-12-30 × 压力分区**：χ² = 429，V = 0.602。Ridg_Oak 分区 219 条全是 1899，Mountain 分区 329 条里只有 68 条。
- **Alhambra，`CHECKED` = 1899-12-30**：154 条全部是空壳记录（口径为 0、城市为空；全图层共 156 条空壳），V = 0.988。这里的 1899 标的是空记录。
- **Santa Monica，1899 × 制造商**：V = 0.229。JONES 859 条中 827 条是 1899，CLOW 231 条中 191 条，空白制造商 81 条中 66 条。

### 4.3 空间聚集（join count，k = 8，9,999 次置换）

| 图层 | 被标记的类别 | 记录 | 标记数 | 观测 / 置换均值 | p |
|---|---|---:|---:|---:|---:|
| Santa Monica | 真实安装日期（非 1899） | 1,394 | 97 | 1.72 | 0.0002 |
| Pasadena 旧副本 | 2999-01-01 | 3,308 | 858 | 2.01 | 0.0001 |
| Monrovia | 维护日期 1899-12-30 | 1,192 | 677 | 1.67 | 0.0001 |
| Monrovia | 年份 9999 | 1,192 | 52 | 6.23 | 0.0001 |
| Monrovia | 年份 1970（真实年份，作对照） | 1,192 | 16 | 16.6 | 0.0001 |
| Alhambra | `CHECKED` 1899-12-30 | 952 | 150 | 1.44 | 0.0001 |
| SGVWC 副本 | 年份 9999 | 322 | 271 | 1.02 | 0.0049 |
| West Covina 副本 | 安装日期为空 | 2,913 | 797 | 3.19 | 0.0001 |
| 县 DPW | 安装日期为空 | 2,001 | 331 | 3.43 | 0.0001 |

所有类别都显著聚集。聚集可能只是"按街区批量录入"的结果：它说明占位值来自录入批次，不说明这些消防栓本身有什么共同点。

### 4.4 占位值能被追溯，也能被补救

- **Pasadena**：2015 年旧副本有 858 个 2999-01-01，2024 年新副本只剩 3 个。按 FACILITYID 对上的 813 个旧占位消防栓，
  新副本里都有了真实日期（754 个精确日期、53 个年份级、6 个整十年），其中 697 个的最后修改日期是 **2024-05-09**
  （整个图层有 3,208 条在这一天被修改）。补上的年份四分位数为 1914 / 1932 / **1950** / 1989 / 2023。
  其余消防栓两份副本日期一致的比例是 93.2%。也就是说，2999 表示"未知"，城市在 2024 年做了一次清理。
- **巡检应用**：Pasadena 部门的 402 个空白年份全部是旧副本里的 2999 消防栓；有年份的部分与 2024 新副本一致率 99.4%。
  Monrovia 部门：市图层是 9999 的 25 个，应用里也全是 9999；另有 6 个应用里是 9999、市图层却有真实年份。占位值会顺着管线复制到下游。
- **Santa Monica 的另一个年份**（[`results/hidden_years.json`](results/hidden_years.json)、图 3）：`serial__` 字段多数写成 `YR 1984` 这种形式。
  1,297 个 1899 消防栓里有 **988 个**带这样的年份（另有写成 1345、1612、1689 的 3 个明显错误值已剔除）：
  最早 1958，中位数 **1985**，最晚 2015，**没有一个早于 1950**。在同时有真实安装日期和 YR 年份的 46 个消防栓里，
  安装年份不早于 YR 年份的占 95.7%，中位差 10.5 年。图层没有说明这个年份是什么；它通常不晚于安装年份，像是铸造或出厂年份，但这是推断。
  无论哪种解释，这批"1899"消防栓大多是 1970–90 年代的。

### 4.5 对照现场指南第 11 条的假设

| 指南的说法 | 今天的数据怎么说 |
|---|---|
| 1899-12-30 是软件零点，按辖区聚集 | **支持。** 只出现在 3 个机构的图层里，在每个图层内部成片出现。但所在字段各不相同：Santa Monica 是安装日期，Monrovia 是维护日期，Alhambra 是检查日期。 |
| 1970-01-01 同样是零点指纹 | **今天的数据里几乎找不到**（7 条）。2012 年县级数据里的 1970 无法复查。 |
| 两种零点对应两条不同的软件管线 | 无法直接验证：数据能显示"哪个机构、哪一批导入"，显示不了用的是什么软件。批次日期见 4.1。 |
| 占位日期不代表真实年龄 | **支持。** Pasadena 2024 年补上的年份和 Santa Monica 的 YR 年份都与占位值无关。 |

## 5. 局限

1. 2012 年的县级原始数据没有存档，原始观察无法复现；本仓库检验的是今天的同类数据。
2. 三个图层是第三方账户发布的副本，可能与机构内部数据不同。
3. 按城市、按图层的列联检验近乎同义反复；有意义的是图层内部检验。
4. 空间聚集可能完全来自录入批次，不能解释成消防栓的物理差异。
5. Santa Monica 的 1899 是什么时候写进去的，数据里看不出来（系统时间戳只记录了 2025 年门户重载）；Pasadena 的迁移日（2007-04-24）和清理日（2024-05-09）可以确定。
6. Santa Monica `serial__` 里 YR 年份的含义是推断，图层没有字段说明。
7. **没有做任何实地核查。** 所有"真实年份"都来自数据库本身，不是来自铸件。

## 6. 实地核查：已准备，尚未进行

- 协议：[`docs/field_protocol.md`](docs/field_protocol.md)，写明拍什么、怎么读铸造年份、怎么记录。
- 抽样池：官方图层中带占位安装值且有坐标的 2,211 个消防栓（Santa Monica 1,297、Pasadena 旧副本 858 + 新副本 4、Monrovia 52）。
  用种子 20261215 随机排列，前 15 个是 [`data/field/sample_15.csv`](data/field/sample_15.csv)（Santa Monica 9、Pasadena 5、Monrovia 1），
  后 10 个是备用的 [`data/field/sample_reserve.csv`](data/field/sample_reserve.csv)。
- 每个点附带数据库给出的可对照年份：Pasadena 2024 新副本补上的日期，Santa Monica 的 YR 年份。到现场先独立读铸件，再对照。
- [`data/field/ground_truth.csv`](data/field/ground_truth.csv) **目前只有表头**，只填实地读到的结果。

## 7. 复现

```bash
# 1) 重新下载（在 GitHub 上运行；新数据会提交到 data/raw）
gh workflow run fetch-data -f step=fetch

# 2) 本地分析（不需要网络）
python3 -m pip install -r requirements.txt
./run_analysis.sh
```

图层地址和查询条件在 [`data/catalog/registry.json`](data/catalog/registry.json)。重新下载后，记录数和 SHA-256 会随源数据更新而变，旧版本在 git 历史里。

## 8. 目录

```
pipeline/        下载代码（ArcGIS REST 分页、长查询改用 POST、Wayback 查询）
data/catalog/    图层清单
data/raw/        原始下载（gzip JSON）、MANIFEST.json、Wayback 存档
analysis/        分析脚本
results/         全部表格和检验结果（csv / json / parquet）
figures/         图 1–3
docs/            实地核查协议
data/field/      抽样点和空白记录表
```
