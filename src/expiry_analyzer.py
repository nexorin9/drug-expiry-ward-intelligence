"""
效期分析器
对药品库存进行效期分析，按时间段分档统计，估算报废金额
"""

from typing import Optional
from datetime import date

from src.drug_data import DrugBatch, Inventory


class DrugExpiryAnalyzer:
    """药品效期分析器"""

    def __init__(self, thresholds: list[int] = None):
        """
        初始化分析器
        thresholds: 效期分档阈值，默认 [7, 15, 30]（天数）
        """
        if thresholds is None:
            thresholds = [7, 15, 30]
        self.thresholds = thresholds  # 如 [7, 15, 30]
        self._analysis_result: Optional[dict] = None

    @staticmethod
    def days_until_expiry(drug: DrugBatch, from_date: Optional[date] = None) -> int:
        """计算距离效期的天数"""
        if from_date is None:
            from_date = date.today()
        return (drug.expiry_date - from_date).days

    def categorize_by_expiry(self, inventory: Inventory,
                            from_date: Optional[date] = None) -> dict[str, list[DrugBatch]]:
        """
        按效期分档统计
        返回: {category: [drug_batches]}
        分类: "7天内", "15天内", "30天内", "30天以上"
        """
        if from_date is None:
            from_date = date.today()

        categories = {
            "7天内": [],
            "15天内": [],
            "30天内": [],
            "30天以上": []
        }

        for batch in inventory.batches:
            days = self.days_until_expiry(batch, from_date)
            if days < 0:
                # 已过期，归入最紧迫档
                categories["7天内"].append(batch)
            elif days <= 7:
                categories["7天内"].append(batch)
            elif days <= 15:
                categories["15天内"].append(batch)
            elif days <= 30:
                categories["30天内"].append(batch)
            else:
                categories["30天以上"].append(batch)

        return categories

    def estimate_waste_value(self, near_expiry_drugs: list[DrugBatch],
                            from_date: Optional[date] = None) -> float:
        """
        估算若不调拨的报废金额
        假设越接近效期，调拨成功率越低，报废概率越高
        这里简化为：7天内视为高报废风险（100%），15天内（50%），30天内（20%）
        """
        if from_date is None:
            from_date = date.today()

        total_waste = 0.0
        for drug in near_expiry_drugs:
            days = self.days_until_expiry(drug, from_date)
            # 报废概率：越近效期越高
            if days <= 7:
                waste_prob = 1.0
            elif days <= 15:
                waste_prob = 0.5
            elif days <= 30:
                waste_prob = 0.2
            else:
                waste_prob = 0.0

            total_waste += drug.total_value * waste_prob

        return total_waste

    def get_expiry_summary(self, inventory: Inventory,
                           from_date: Optional[date] = None) -> dict:
        """
        获取效期汇总统计
        返回包含各档品种数、总量、金额的字典
        """
        if from_date is None:
            from_date = date.today()

        categorized = self.categorize_by_expiry(inventory, from_date)

        summary = {}
        total_near_expiry_value = 0.0
        total_near_expiry_count = 0

        for category, batches in categorized.items():
            species_count = len(set(b.drug_name for b in batches))
            total_quantity = sum(b.quantity for b in batches)
            total_value = sum(b.total_value for b in batches)

            summary[category] = {
                "species_count": species_count,
                "total_quantity": total_quantity,
                "total_value": round(total_value, 2),
                "batches": batches
            }

            # 统计近效期（30天内）总量
            if category in ["7天内", "15天内", "30天内"]:
                total_near_expiry_value += total_value
                total_near_expiry_count += len(batches)

        # 计算预估报废金额
        near_expiry_all = (
            categorized["7天内"] + categorized["15天内"] + categorized["30天内"]
        )
        estimated_waste = self.estimate_waste_value(near_expiry_all, from_date)

        summary["_meta"] = {
            "from_date": from_date.isoformat(),
            "total_near_expiry_count": total_near_expiry_count,
            "total_near_expiry_value": round(total_near_expiry_value, 2),
            "estimated_waste_value": round(estimated_waste, 2)
        }

        self._analysis_result = summary
        return summary

    def __repr__(self) -> str:
        return f"DrugExpiryAnalyzer(thresholds={self.thresholds})"