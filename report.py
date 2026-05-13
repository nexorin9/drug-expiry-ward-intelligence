"""
HTML报告生成器
使用 Jinja2 模板生成可视化的调拨建议报告
"""

import os
from datetime import date

from jinja2 import Environment, FileSystemLoader, select_autoescape

from src.drug_data import Inventory
from src.expiry_analyzer import DrugExpiryAnalyzer
from src.allocation_engine import AllocationEngine, AllocationRecommendation


class ReportGenerator:
    """HTML报告生成器"""

    def __init__(self, template_dir: str = None):
        """初始化报告生成器"""
        if template_dir is None:
            # 默认为项目根目录的 templates/
            template_dir = os.path.join(
                os.path.dirname(__file__),
                "templates"
            )

        self.env = Environment(
            loader=FileSystemLoader(template_dir),
            autoescape=select_autoescape(['html', 'xml'])
        )

    def render_summary(self, inventory: Inventory, analyzer: DrugExpiryAnalyzer) -> dict:
        """准备摘要数据"""
        summary = analyzer.get_expiry_summary(inventory)
        meta = summary.pop("_meta")

        category_order = ["7天内", "15天内", "30天内", "30天以上"]
        categories = []
        for cat in category_order:
            if cat in summary:
                categories.append({
                    "name": cat,
                    "color": {"7天内": "#dc2626", "15天内": "#f59e0b",
                              "30天内": "#06b6d4", "30天以上": "#6b7280"}.get(cat, "#6b7280"),
                    **summary[cat]
                })

        return {
            "categories": categories,
            "total_near_count": meta["total_near_expiry_count"],
            "total_near_value": meta["total_near_expiry_value"],
            "estimated_waste": meta["estimated_waste_value"],
            "total_wards": len(inventory.get_all_wards()),
            "total_batches": len(inventory)
        }

    def render_allocation_table(self, allocations: list[AllocationRecommendation]) -> list[dict]:
        """准备调拨明细表数据"""
        rows = []
        for a in allocations:
            days_left = (a.drug.expiry_date - date.today()).days
            urgency = "critical" if days_left <= 7 else "warning" if days_left <= 15 else "normal"
            rows.append({
                "from_ward": a.from_ward,
                "to_ward": a.to_ward,
                "drug_name": a.drug.drug_name,
                "spec": a.drug.spec,
                "batch_no": a.drug.batch_no,
                "quantity": a.quantity,
                "expiry_date": a.expiry_date,
                "days_left": days_left,
                "saving": a.saving,
                "urgency": urgency
            })
        return rows

    def render_heatmap(self, inventory: Inventory, analyzer: DrugExpiryAnalyzer) -> dict:
        """准备热力图数据：按病区×效期区间统计"""
        summary = analyzer.get_expiry_summary(inventory)
        wards = sorted(inventory.get_all_wards())
        categories = ["7天内", "15天内", "30天内", "30天以上"]

        # 构建矩阵
        matrix = {}
        for ward in wards:
            matrix[ward] = {}
            for cat in categories:
                matrix[ward][cat] = 0

        # 填充数据
        for cat, batches in analyzer.categorize_by_expiry(inventory).items():
            for batch in batches:
                if batch.ward in matrix:
                    matrix[batch.ward][cat] += 1

        return {
            "wards": wards,
            "categories": categories,
            "matrix": matrix,
            "max_value": max(
                sum(matrix[w][c] for c in categories)
                for w in wards
            ) or 1
        }

    def render_history_comparison(self, history: list, allocations: list) -> dict:
        """准备历史对比视图数据：与上次建议的差异"""
        # 按药品统计历史调拨
        history_by_drug = {}
        for rec in history:
            key = rec.drug_name
            if key not in history_by_drug:
                history_by_drug[key] = {"total_qty": 0, "total_saving": 0, "records": []}
            history_by_drug[key]["total_qty"] += rec.quantity
            history_by_drug[key]["total_saving"] += rec.saving
            history_by_drug[key]["records"].append(rec)

        # 当前推荐中已有历史记录的药品
        compared = []
        for alloc in allocations:
            key = alloc.drug.drug_name
            if key in history_by_drug:
                hist = history_by_drug[key]
                compared.append({
                    "drug_name": key,
                    "spec": alloc.drug.spec,
                    "current_qty": alloc.quantity,
                    "current_saving": alloc.saving,
                    "hist_total_qty": hist["total_qty"],
                    "hist_total_saving": hist["total_saving"],
                    "last_date": hist["records"][-1].date.isoformat() if hist["records"] else None,
                    "status": "repeated" if hist["records"] else "new"
                })

        return {
            "compared_items": compared,
            "total_compared": len(compared),
            "new_items": len([x for x in compared if x["status"] == "new"])
        }

    def generate_html(self, inventory: Inventory, analyzer: DrugExpiryAnalyzer,
                    engine: AllocationEngine, allocations: list[AllocationRecommendation],
                    output_path: str, history: list = None) -> None:
        """生成完整HTML报告

        Args:
            history: 可选，调拨历史记录列表，用于生成与历史建议的对比视图
        """
        template = self.env.get_template("report.html")

        summary_data = self.render_summary(inventory, analyzer)
        allocation_rows = self.render_allocation_table(allocations)
        heatmap_data = self.render_heatmap(inventory, analyzer)
        history_comparison = None

        if history:
            history_comparison = self.render_history_comparison(history, allocations)

        summary = engine.get_allocation_summary()

        html = template.render(
            title="药品近效期调拨预警报告",
            generated_date=date.today().isoformat(),
            summary=summary_data,
            allocations=allocation_rows,
            allocation_summary=summary,
            heatmap=heatmap_data,
            history_comparison=history_comparison
        )

        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(html)

    def export_xlsx(self, inventory: Inventory, analyzer: DrugExpiryAnalyzer,
                    engine: AllocationEngine, allocations: list, output_path: str) -> None:
        """导出调拨建议为 Excel 文件"""
        from openpyxl import Workbook
        from openpyxl.styles import Font, PatternFill, Alignment

        wb = Workbook()

        # Sheet 1: 摘要
        ws_summary = wb.active
        ws_summary.title = "摘要"

        summary_data = self.render_summary(inventory, analyzer)
        meta = {
            "总近效期货批": summary_data["total_near_count"],
            "近效期总价值": f"¥{summary_data['total_near_value']:.2f}",
            "预估报废风险": f"¥{summary_data['estimated_waste']:.2f}",
            "涉及病区数": summary_data["total_wards"],
            "总批次": summary_data["total_batches"]
        }

        ws_summary.append(["项目", "值"])
        for k, v in meta.items():
            ws_summary.append([k, v])

        ws_summary.column_dimensions['A'].width = 20
        ws_summary.column_dimensions['B'].width = 15

        # Sheet 2: 效期分布
        ws_expiry = wb.create_sheet("效期分布")
        ws_expiry.append(["效期区间", "品种数", "总量", "价值(元)"])
        for cat in summary_data["categories"]:
            ws_expiry.append([cat["name"], cat["species_count"],
                             cat["total_quantity"], cat["total_value"]])

        # Sheet 3: 调拨明细
        ws_alloc = wb.create_sheet("调拨明细")
        ws_alloc.append(["来源病区", "目标病区", "药品", "规格", "批号",
                        "数量", "效期", "剩余天数", "节约金额"])

        alloc_summary = engine.get_allocation_summary()
        allocation_rows = self.render_allocation_table(allocations)
        for row in allocation_rows:
            ws_alloc.append([
                row["from_ward"], row["to_ward"], row["drug_name"],
                row["spec"], row["batch_no"], row["quantity"],
                row["expiry_date"], row["days_left"], f"¥{row['saving']:.2f}"
            ])

        # Sheet 4: 热力图数据
        ws_heatmap = wb.create_sheet("热力图")
        heatmap = self.render_heatmap(inventory, analyzer)

        # 表头
        ws_heatmap.append(["病区"] + heatmap["categories"])
        for ward in heatmap["wards"]:
            row_data = [ward]
            for cat in heatmap["categories"]:
                row_data.append(heatmap["matrix"][ward][cat])
            ws_heatmap.append(row_data)

        wb.save(output_path)