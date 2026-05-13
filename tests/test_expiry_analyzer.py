"""
单元测试：expiry_analyzer.py
"""

import pytest
import os
from datetime import date, timedelta

import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from src.drug_data import Inventory
from src.expiry_analyzer import DrugExpiryAnalyzer


@pytest.fixture
def sample_inventory():
    """创建示例库存"""
    inv = Inventory()
    # 使用真实数据文件
    csv_path = os.path.join(
        os.path.dirname(os.path.dirname(__file__)),
        "data", "drug_inventory.csv"
    )
    if os.path.exists(csv_path):
        inv.load_csv(csv_path)
    return inv


@pytest.fixture
def mini_inventory():
    """创建最小测试数据"""
    inv = Inventory()
    from src.drug_data import DrugBatch

    today = date.today()
    inv.batches = [
        DrugBatch("药A", "10mg", "B1", today + timedelta(days=3), 10, "病区1", 10.0),
        DrugBatch("药B", "20mg", "B2", today + timedelta(days=10), 20, "病区1", 20.0),
        DrugBatch("药C", "30mg", "B3", today + timedelta(days=20), 30, "病区2", 30.0),
        DrugBatch("药D", "40mg", "B4", today + timedelta(days=45), 40, "病区2", 40.0),
    ]
    return inv


class TestDrugExpiryAnalyzer:
    """测试 DrugExpiryAnalyzer 类"""

    def test_categorize_by_expiry(self, mini_inventory):
        """测试分档统计"""
        analyzer = DrugExpiryAnalyzer()
        categories = analyzer.categorize_by_expiry(mini_inventory)

        assert "7天内" in categories
        assert "15天内" in categories
        assert "30天内" in categories
        assert "30天以上" in categories

        # 药A: 3天 → 7天内
        assert len(categories["7天内"]) == 1
        # 药B: 10天 → 15天内
        assert len(categories["15天内"]) == 1
        # 药C: 20天 → 30天内
        assert len(categories["30天内"]) == 1
        # 药D: 45天 → 30天以上
        assert len(categories["30天以上"]) == 1

    def test_estimate_waste_value(self, mini_inventory):
        """测试报废金额估算"""
        analyzer = DrugExpiryAnalyzer()

        # 7天内的药品，报废概率100%
        near_7 = mini_inventory.filter_near_expiry(7)
        waste_7 = analyzer.estimate_waste_value(near_7)
        # 药A: 3天 ≤ 7，报废概率100%，价值 = 10 * 10 = 100
        assert waste_7 == 100.0

    def test_get_expiry_summary(self, mini_inventory):
        """测试获取汇总"""
        analyzer = DrugExpiryAnalyzer()
        summary = analyzer.get_expiry_summary(mini_inventory)

        assert "_meta" in summary
        assert summary["_meta"]["total_near_expiry_count"] == 3  # 7天内、15天内、30天内
        assert summary["_meta"]["total_near_expiry_value"] > 0

        # 各档统计
        assert "7天内" in summary
        assert summary["7天内"]["species_count"] == 1
        assert summary["7天内"]["total_quantity"] == 10

    def test_days_until_expiry(self):
        """测试天数计算"""
        from src.drug_data import DrugBatch

        drug = DrugBatch(
            "测试药", "10mg", "T1",
            date.today() + timedelta(days=15),
            1, "测试病区", 1.0
        )

        analyzer = DrugExpiryAnalyzer()
        days = analyzer.days_until_expiry(drug)
        assert days == 15

    def test_with_real_data(self, sample_inventory):
        """使用真实数据分析"""
        analyzer = DrugExpiryAnalyzer()
        summary = analyzer.get_expiry_summary(sample_inventory)

        assert summary["_meta"]["total_near_expiry_count"] > 0
        assert summary["_meta"]["estimated_waste_value"] > 0