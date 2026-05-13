# Drug Expiry Ward Intelligence - Cross-Ward Near-Expiry Drug Cascade Transfer Warning System

A cross-ward collaborative warning and automatic transfer recommendation system for near-expiry drugs. Input drug inventory and expiry data from multiple wards (CSV), use a greedy matching algorithm to generate cross-ward transfer recommendation lists, helping pharmacy and head nurses proactively complete transfers before drugs expire, reducing waste.

## Core Features

- **Data Import**: Supports CSV format drug inventory data
- **Expiry Analysis**: Categorizes near-expiry drug risks by 7/15/30 day thresholds
- **Transfer Recommendations**: Greedy matching algorithm generates cross-ward transfer suggestions
- **CLI Tool**: Rich command-line interactions (load/analyze/allocate/export)
- **HTML Report**: Visualization heatmap + transfer detail tables

## Tech Stack

- Python 3
- rich (CLI beautification)
- Jinja2 (HTML report generation)
- PyYAML (configuration)
- pytest (testing)

## Installation

```bash
pip install -r requirements.txt
```

## Usage

### Quick Start

```bash
# Install dependencies
pip install -r requirements.txt

# Load sample data
python cli.py load data/drug_inventory.csv

# Analyze expiry risk
python cli.py analyze

# Generate transfer recommendations
python cli.py allocate

# Export HTML report
python cli.py export --output data/report.html
```

### CLI Command Details

#### load - Load Drug Inventory

```bash
python cli.py load <csv_file> [--config config.yaml]
```

Parameters:
- `csv_file`: CSV file path (required)
- `--config`: Specify config file path (optional)

#### analyze - Expiry Analysis

```bash
python cli.py analyze [--config config.yaml]
```

Output includes:
- Number of varieties, total quantity, and value for each expiry range (within 7 days / within 15 days / within 30 days / over 30 days)
- Near-expiry batch count and total value
- Estimated write-off risk amount

#### allocate - Generate Transfer Recommendations

```bash
python cli.py allocate [--config config.yaml]
```

Output includes:
- Transfer recommendation summary (count, savings amount, transfer quantity, drug types involved)
- Transfer detail table (source ward → target ward, drug, quantity, expiry date, savings amount)
- Sorted by savings amount in descending order

#### export - Export HTML Report

```bash
python cli.py export [--output <output_path>] [--config config.yaml]
```

Parameters:
- `--output`: Output HTML file path (default: data/report.html)
- `--config`: Specify config file path (optional)

HTML report contains: risk overview, expiry distribution statistics, transfer recommendations, heatmap

#### interactive - Interactive Mode

```bash
python cli.py interactive
```

Provides menu-driven interaction, executing load → analyze → allocate → export in sequence.

## Configuration File

`config.yaml` format:

```yaml
# Near-expiry day threshold (default 30 days)
near_expiry_days: 30

# Transfer cost per km (CNY, default 5.0)
allocation_cost_per_km: 5.0

# Maximum transfer distance (km, default 10.0)
max_distance_km: 10.0

# Output format (cli/html, default cli)
output_format: cli

# Drug synonym table (for transfer matching)
drug_synonyms:
  Aspirin: ["Acetylsalicylic acid", "ASA"]
  Vitamin C: ["VC", "Ascorbic acid"]
```

## Data Format

### drug_inventory.csv (Drug Inventory)

| Field | Type | Description | Example |
|------|------|------|------|
| drug_name | string | Drug name | Aspirin Enteric-coated Tablets |
| spec | string | Specification | 100mg*30 tablets |
| batch_no | string | Batch number | B2024001 |
| expiry_date | date | Expiry date (YYYY-MM-DD) | 2026-05-15 |
| quantity | integer | Quantity (boxes) | 50 |
| ward | string | Ward name | Cardiology |
| unit_price | float | Unit price (CNY) | 15.50 |

### drug_demand.csv (Ward Demand, optional)

| Field | Type | Description | Example |
|------|------|------|------|
| drug_name | string | Drug name | Aspirin Enteric-coated Tablets |
| ward | string | Ward name | Emergency |
| needed_quantity | integer | Required quantity (boxes) | 20 |

## HTML Report Description

The exported HTML report contains the following sections:

1. **Risk Overview**: Near-expiry batch count, total value, estimated write-off risk
2. **Expiry Distribution Statistics**: Detailed data tables by 7/15/30 day categories
3. **Transfer Recommendations**: Recommended transfer count, savings amount, transfer detail table
4. **Heatmap**: Drug quantity matrix visualization by ward × expiry range

Heatmap color legend:
- Dark red: Urgent (within 7 days), quantity ≥ 5
- Orange/yellow: Warning (within 15 days)
- Light color: Relatively safe (over 30 days)

## Project Structure

```
drug-expiry-ward-intelligence/
├── src/                 # Core modules
│   ├── drug_data.py     # Data models
│   ├── expiry_analyzer.py  # Expiry analysis
│   ├── allocation_engine.py  # Transfer engine
│   └── config_loader.py  # Config loader
├── cli.py              # Command-line tool
├── report.py           # HTML report generation
├── main.py             # Unified entry point
├── data/               # Sample data
├── templates/          # HTML templates
└── tests/              # Unit tests
```

## Core Module Description

### DrugBatch and Inventory (drug_data.py)

Drug batch data model and inventory manager, supports CSV loading, filtering by ward/expiry date.

### DrugExpiryAnalyzer (expiry_analyzer.py)

Expiry analyzer, categorizes by 7/15/30 day thresholds, provides write-off amount estimation.

### AllocationEngine (allocation_engine.py)

Greedy matching transfer engine, sorts by expiry date nearest first, finds demand-matching wards, calculates savings amount.

## Running Tests

```bash
pytest tests/ -v
```