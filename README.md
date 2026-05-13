# 病区近效期药品级联调拨预警系统

跨病区药品近效期协同预警+自动调拨建议系统。输入各病区药品库存和效期数据（CSV），用贪心匹配算法生成跨病区调拨推荐清单，帮助药剂科和护士长在药品过期前主动完成调拨，减少报废浪费。

## 核心功能

- **数据导入**：支持 CSV 格式的药品库存数据
- **效期分析**：按 7/15/30 天分档统计近效期药品风险
- **调拨推荐**：贪心匹配算法生成跨病区调拨建议
- **CLI 工具**：丰富的命令行交互（load/analyze/allocate/export）
- **HTML 报告**：可视化热力图 + 调拨明细表

## 技术栈

- Python 3
- rich (CLI 美化)
- Jinja2 (HTML 报告)
- PyYAML (配置)
- pytest (测试)

## 安装

```bash
pip install -r requirements.txt
```

## 使用方法

### 快速开始

```bash
# 安装依赖
pip install -r requirements.txt

# 加载示例数据
python cli.py load data/drug_inventory.csv

# 分析效期风险
python cli.py analyze

# 生成调拨建议
python cli.py allocate

# 导出HTML报告
python cli.py export --output data/report.html
```

### CLI 命令详解

#### load - 加载药品库存

```bash
python cli.py load <csv_file> [--config config.yaml]
```

参数：
- `csv_file`: CSV文件路径（必需）
- `--config`: 指定配置文件路径（可选）

#### analyze - 效期分析

```bash
python cli.py analyze [--config config.yaml]
```

输出包括：
- 各效期区间（7天内/15天内/30天内/30天以上）的品种数、总量、价值
- 近效期货批数量和总价值
- 预估报废风险金额

#### allocate - 生成调拨建议

```bash
python cli.py allocate [--config config.yaml]
```

输出包括：
- 调拨建议汇总（次数、节约金额、调拨量、涉及药种）
- 调拨明细表（来源病区→目标病区、药品、数量、效期、节约金额）
- 按节约金额降序排列

#### export - 导出HTML报告

```bash
python cli.py export [--output <output_path>] [--config config.yaml]
```

参数：
- `--output`: 输出HTML文件路径（默认: data/report.html）
- `--config`: 指定配置文件路径（可选）

HTML报告包含：风险概览、效期分布统计、调拨建议、热力图

#### interactive - 交互模式

```bash
python cli.py interactive
```

提供菜单式交互，可依次执行 load → analyze → allocate → export。

## 配置文件

`config.yaml` 配置文件格式：

```yaml
# 近效期天数阈值（默认30天）
near_expiry_days: 30

# 每公里调拨成本（元，默认5.0）
allocation_cost_per_km: 5.0

# 最大调拨距离（公里，默认10.0）
max_distance_km: 10.0

# 输出格式（cli/html，默认cli）
output_format: cli

# 药品同义词表（用于调拨匹配）
drug_synonyms:
  阿司匹林: ["乙酰水杨酸", "ASA"]
  维生素C: ["VC", "抗坏血酸"]
```

## 数据格式

### drug_inventory.csv（药品库存）

| 字段 | 类型 | 说明 | 示例 |
|------|------|------|------|
| drug_name | 字符串 | 药品名称 | 阿司匹林肠溶片 |
| spec | 字符串 | 规格 | 100mg*30片 |
| batch_no | 字符串 | 批号 | B2024001 |
| expiry_date | 日期 | 效期（YYYY-MM-DD） | 2026-05-15 |
| quantity | 整数 | 数量（盒） | 50 |
| ward | 字符串 | 病区名称 | 心内科 |
| unit_price | 浮点数 | 单价（元） | 15.50 |

### drug_demand.csv（病区需求，可选）

| 字段 | 类型 | 说明 | 示例 |
|------|------|------|------|
| drug_name | 字符串 | 药品名称 | 阿司匹林肠溶片 |
| ward | 字符串 | 病区名称 | 急诊科 |
| needed_quantity | 整数 | 需求量（盒） | 20 |

## HTML 报告说明

导出的 HTML 报告包含以下部分：

1. **风险概览**：近效期货批数量、总价值、预估报废风险
2. **效期分布统计**：按7/15/30天分档的详细数据表格
3. **调拨建议**：推荐调拨次数、节约金额、调拨明细表
4. **热力图**：按病区×效期区间的药品数量矩阵可视化

热力图颜色说明：
- 深红色：紧迫（7天内），数量≥5
- 橙黄色：警告（15天内）
- 浅色：相对安全（30天以上）

## 项目结构

```
drug-expiry-ward-intelligence/
├── src/                 # 核心模块
│   ├── drug_data.py     # 数据模型
│   ├── expiry_analyzer.py  # 效期分析
│   ├── allocation_engine.py  # 调拨引擎
│   └── config_loader.py  # 配置加载
├── cli.py              # 命令行工具
├── report.py           # HTML 报告生成
├── main.py             # 统一入口
├── data/               # 示例数据
├── templates/          # HTML 模板
└── tests/              # 单元测试
```

## 核心模块说明

### DrugBatch 和 Inventory（drug_data.py）

药品批次数据模型和库存管理器，支持 CSV 加载、按病区/效期筛选。

### DrugExpiryAnalyzer（expiry_analyzer.py）

效期分析器，按 7/15/30 天分档统计，给出报废金额估算。

### AllocationEngine（allocation_engine.py）

贪心匹配调拨引擎，按效期由近及远排序，找需求匹配病区，计算节约金额。

## 运行测试

```bash
pytest tests/ -v
```

---

## 支持作者

如果您觉得这个项目对您有帮助，欢迎打赏支持！
Wechat:gdgdmp
![Buy Me a Coffee](buyameacoffee.png)

**Buy me a coffee (crypto)**

| 币种 | 地址 |
|------|------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |