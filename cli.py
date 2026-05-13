"""
CLI 工具 - 药品近效期调拨预警系统命令行界面
使用 rich 库实现彩色终端输出
"""

import argparse
import sys
import os
from datetime import date

from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich import box

from src.drug_data import Inventory
from src.expiry_analyzer import DrugExpiryAnalyzer
from src.allocation_engine import AllocationEngine
from src.config_loader import ConfigLoader


console = Console()


def cmd_load(args):
    """加载药品库存数据"""
    inv = Inventory()
    try:
        count = inv.load_csv(args.csv_file)
        console.print(f"[green]✓[/green] 成功加载 {count} 条药品记录")
        console.print(f"  涉及 {len(inv.get_all_wards())} 个病区，共 {len(inv)} 批次药品")
        # 保存到全局状态供后续命令使用
        return inv
    except Exception as e:
        console.print(f"[red]✗[/red] 加载失败: {e}")
        return None


def cmd_analyze(args, inventory: Inventory):
    """分析药品效期"""
    if inventory is None:
        console.print("[yellow]请先执行 load 命令加载数据[/yellow]")
        return

    analyzer = DrugExpiryAnalyzer()

    # 分档显示
    table = Table(title="📊 效期分析结果", box=box.ROUNDED)
    table.add_column("效期区间", style="cyan")
    table.add_column("品种数", justify="right")
    table.add_column("总量(盒)", justify="right")
    table.add_column("价值(元)", justify="right")

    summary = analyzer.get_expiry_summary(inventory)

    # 按紧迫程度排序
    category_order = ["7天内", "15天内", "30天内", "30天以上"]
    color_map = {
        "7天内": "red bold",
        "15天内": "yellow",
        "30天内": "cyan",
        "30天以上": "white"
    }

    total_near_value = 0
    for cat in category_order:
        if cat in summary:
            data = summary[cat]
            style = color_map.get(cat, "white")
            table.add_row(
                f"[{style}]{cat}[/{style}]",
                str(data["species_count"]),
                str(data["total_quantity"]),
                f"¥{data['total_value']:.2f}"
            )
            if cat != "30天以上":
                total_near_value += data["total_value"]

    console.print(table)

    meta = summary["_meta"]
    console.print(Panel(
        f"[bold]近效期风险概览[/bold]\n"
        f"  近效期药品: {meta['total_near_expiry_count']} 批\n"
        f"  近效期总价值: ¥{meta['total_near_expiry_value']:.2f}\n"
        f"  预估报废风险: ¥{meta['estimated_waste_value']:.2f}",
        title="⚠️ 报废风险评估",
        border_style="yellow"
    ))


def cmd_allocate(args, inventory: Inventory):
    """生成调拨建议"""
    if inventory is None:
        console.print("[yellow]请先执行 load 命令加载数据[/yellow]")
        return

    config = ConfigLoader(args.config)
    engine = AllocationEngine(
        cost_per_km=config.get_allocation_cost_per_km(),
        max_distance_km=config.get_max_distance_km(),
        drug_synonyms=config.get_drug_synonyms(),
        ward_distances=config.get_ward_distances(),
        cold_chain_drugs=config.get_cold_chain_drugs()
    )

    # 检查是否有需求数据文件
    demand_inventory = None
    demand_csv = os.path.join(os.path.dirname(__file__), "data", "drug_demand.csv")
    if os.path.exists(demand_csv):
        from src.drug_data import Inventory
        demand_inventory = Inventory()
        demand_inventory.load_csv(demand_csv)

    allocations = engine.greedy_allocate(inventory, demand_inventory)
    summary = engine.get_allocation_summary()

    if not allocations:
        console.print("[yellow]未找到可调拨的药品[/yellow]")
        return

    # 汇总信息
    console.print(Panel(
        f"[bold]调拨建议汇总[/bold]\n"
        f"  推荐调拨次数: {summary['total_allocations']}\n"
        f"  预计节约金额: [green]¥{summary['total_saving']:.2f}[/green]\n"
        f"  调拨总量: {summary['total_quantity']} 盒\n"
        f"  涉及药品: {summary['unique_drugs']} 种\n"
        f"  来源病区: {', '.join(summary['from_wards'])}\n"
        f"  目标病区: {', '.join(summary['to_wards'])}",
        title="📦 调拨推荐",
        border_style="green"
    ))

    # 调拨明细表
    table = Table(title="🔄 调拨明细", box=box.ROUNDED)
    table.add_column("来源病区", style="red")
    table.add_column("目标病区", style="green")
    table.add_column("药品", style="cyan")
    table.add_column("数量", justify="right")
    table.add_column("效期", justify="right")
    table.add_column("节约(元)", justify="right", style="yellow")

    for a in allocations:
        # 紧迫的效期标红
        days_left = (a.drug.expiry_date - date.today()).days
        expiry_style = "red bold" if days_left <= 7 else "white"
        table.add_row(
            a.from_ward,
            a.to_ward,
            a.drug.drug_name,
            f"{a.quantity}盒",
            f"[{expiry_style}]{a.expiry_date}[/{expiry_style}]",
            f"¥{a.saving:.2f}"
        )

    console.print(table)


def cmd_export(args, inventory: Inventory):
    """导出HTML报告"""
    if inventory is None:
        console.print("[yellow]请先执行 load 命令加载数据[/yellow]")
        return

    sys.path.insert(0, os.path.dirname(__file__))
    from report import ReportGenerator
    from src.drug_data import load_history

    config = ConfigLoader(args.config)
    analyzer = DrugExpiryAnalyzer()
    engine = AllocationEngine(cost_per_km=config.get_allocation_cost_per_km())
    allocations = engine.greedy_allocate(inventory)

    # 尝试加载历史记录用于对比视图
    history = None
    history_path = os.path.join(os.path.dirname(__file__), "data", "allocation_history.csv")
    if os.path.exists(history_path):
        try:
            history = load_history(history_path)
        except Exception:
            pass

    generator = ReportGenerator()
    output_path = args.output or "data/report.html"

    try:
        generator.generate_html(inventory, analyzer, engine, allocations, output_path, history=history)
        console.print(f"[green]✓[/green] HTML报告已生成: {output_path}")
    except Exception as e:
        console.print(f"[red]✗[/red] 报告生成失败: {e}")


def cmd_export_xlsx(args, inventory: Inventory):
    """导出Excel报告"""
    if inventory is None:
        console.print("[yellow]请先执行 load 命令加载数据[/yellow]")
        return

    sys.path.insert(0, os.path.dirname(__file__))
    from report import ReportGenerator

    config = ConfigLoader(args.config)
    analyzer = DrugExpiryAnalyzer()
    engine = AllocationEngine(
        cost_per_km=config.get_allocation_cost_per_km(),
        drug_synonyms=config.get_drug_synonyms(),
        ward_distances=config.get_ward_distances(),
        cold_chain_drugs=config.get_cold_chain_drugs()
    )
    allocations = engine.greedy_allocate(inventory)

    generator = ReportGenerator()
    output_path = args.output or "data/allocation.xlsx"

    try:
        generator.export_xlsx(inventory, analyzer, engine, allocations, output_path)
        console.print(f"[green]✓[/green] Excel报告已生成: {output_path}")
    except Exception as e:
        console.print(f"[red]✗[/red] Excel导出失败: {e}")


def cmd_history(args):
    """查看调拨历史记录"""
    history_path = args.file or os.path.join(
        os.path.dirname(__file__), "data", "allocation_history.csv"
    )

    if not os.path.exists(history_path):
        console.print(f"[yellow]未找到历史记录文件: {history_path}[/yellow]")
        return

    try:
        from src.drug_data import load_history
        records = load_history(history_path)

        table = Table(title="📋 调拨历史记录", box=box.ROUNDED)
        table.add_column("日期", style="cyan")
        table.add_column("药品", style="white")
        table.add_column("来源", style="red")
        table.add_column("目标", style="green")
        table.add_column("数量", justify="right")
        table.add_column("节约", justify="right", style="yellow")
        table.add_column("状态", style="white")

        status_colors = {"confirmed": "green", "pending": "yellow", "cancelled": "red"}

        for rec in records:
            status_style = status_colors.get(rec.status, "white")
            table.add_row(
                rec.date.isoformat(),
                rec.drug_name,
                rec.from_ward,
                rec.to_ward,
                f"{rec.quantity}盒",
                f"¥{rec.saving:.2f}",
                f"[{status_style}]{rec.status}[/{status_style}]"
            )

        console.print(table)
        console.print(f"共 {len(records)} 条记录")

    except Exception as e:
        console.print(f"[red]✗[/red] 读取历史失败: {e}")


def cmd_interactive(args, inventory: Inventory):
    """交互式模式"""
    console.print(Panel(
        "[bold]药品近效期调拨预警系统 - 交互模式[/bold]\n"
        "输入命令编号执行操作:",
        title="🏠 主菜单"
    ))

    commands = [
        ("1", "加载数据", "load"),
        ("2", "效期分析", "analyze"),
        ("3", "调拨建议", "allocate"),
        ("4", "导出HTML报告", "export"),
        ("5", "导出Excel", "export_xlsx"),
        ("6", "退出", "quit")
    ]

    table = Table(box=box.SIMPLE)
    table.add_column("编号", style="cyan")
    table.add_column("功能")
    for num, name, _ in commands:
        table.add_row(num, name)
    console.print(table)

    while True:
        try:
            choice = console.input("\n[cyan]>[/cyan] ")
            if choice == "6" or choice == "quit":
                break
            elif choice == "1":
                path = console.input("请输入CSV文件路径: ")
                if os.path.exists(path):
                    inv = cmd_load(argparse.Namespace(csv_file=path, config=None))
                    if inventory is None:
                        inventory = inv
                else:
                    console.print("[red]文件不存在[/red]")
            elif choice == "2":
                cmd_analyze(argparse.Namespace(config=None), inventory)
            elif choice == "3":
                cmd_allocate(argparse.Namespace(config=None), inventory)
            elif choice == "4":
                path = console.input("输出路径 (默认: data/report.html): ") or "data/report.html"
                cmd_export(argparse.Namespace(output=path, config=None), inventory)
            elif choice == "5":
                path = console.input("输出路径 (默认: data/allocation.xlsx): ") or "data/allocation.xlsx"
                cmd_export_xlsx(argparse.Namespace(output=path, config=None), inventory)
        except KeyboardInterrupt:
            break

    console.print("[yellow]再见![/yellow]")


def main():
    parser = argparse.ArgumentParser(
        description="药品近效期调拨预警系统",
        formatter_class=argparse.RawDescriptionHelpFormatter
    )

    subparsers = parser.add_subparsers(dest="command", help="可用命令")

    # load 命令
    load_parser = subparsers.add_parser("load", help="加载药品库存CSV")
    load_parser.add_argument("csv_file", help="CSV文件路径")
    load_parser.add_argument("--config", help="配置文件路径")

    # analyze 命令
    analyze_parser = subparsers.add_parser("analyze", help="分析药品效期")
    analyze_parser.add_argument("--config", help="配置文件路径")

    # allocate 命令
    allocate_parser = subparsers.add_parser("allocate", help="生成调拨建议")
    allocate_parser.add_argument("--config", help="配置文件路径")

    # export 命令
    export_parser = subparsers.add_parser("export", help="导出HTML报告")
    export_parser.add_argument("--output", "-o", help="输出HTML文件路径")
    export_parser.add_argument("--config", help="配置文件路径")

    # interactive 命令
    interactive_parser = subparsers.add_parser("interactive", help="交互式模式")

    # history 命令
    history_parser = subparsers.add_parser("history", help="查看调拨历史")
    history_parser.add_argument("--file", "-f", help="历史记录CSV路径")

    # xlsx 命令
    xlsx_parser = subparsers.add_parser("xlsx", help="导出Excel报告")
    xlsx_parser.add_argument("--output", "-o", help="输出Excel文件路径")
    xlsx_parser.add_argument("--config", help="配置文件路径")

    args = parser.parse_args()

    # 全局库存状态（用于命令链）
    global inventory
    inventory = None

    if args.command == "load":
        result = cmd_load(args)
        if result:
            inventory = result
    elif args.command == "analyze":
        cmd_analyze(args, inventory)
    elif args.command == "allocate":
        cmd_allocate(args, inventory)
    elif args.command == "export":
        cmd_export(args, inventory)
    elif args.command == "history":
        cmd_history(args)
    elif args.command == "xlsx":
        cmd_export_xlsx(args, inventory)
    elif args.command == "interactive":
        cmd_interactive(args, inventory)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()