"""
单元测试：allocation_engine.py
"""

import pytest
import os
from datetime import date, timedelta

import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from src.drug_data import DrugBatch, Inventory
from src.allocation_engine import AllocationEngine, AllocationRecommendation


@pytest.fixture
def sample_inventory():
    """创建示例库存"""
    inv = Inventory()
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
    today = date.today()
    inv.batches = [
        DrugBatch("阿司匹林", "100mg", "B1", today + timedelta(days=5), 50, "心内科", 15.0),
        DrugBatch("阿司匹林", "100mg", "B2", today + timedelta(days=60), 30, "急诊科", 15.0),
        DrugBatch("维生素C", "100mg", "B3", today + timedelta(days=3), 20, "内分泌科", 8.0),
        DrugBatch("维生素C", "100mg", "B4", today + timedelta(days=45), 40, "骨科", 8.0),
    ]
    return inv


class TestAllocationEngine:
    """测试 AllocationEngine 类"""

    def test_greedy_allocate_produces_recommendations(self, mini_inventory):
        """测试贪心匹配产生推荐"""
        engine = AllocationEngine(cost_per_km=5.0)
        allocations = engine.greedy_allocate(mini_inventory)

        assert len(allocations) > 0
        for a in allocations:
            assert isinstance(a, AllocationRecommendation)
            assert a.from_ward != a.to_ward  # 不在同病区调拨
            assert a.saving >= 0  # 节约金额非负
            assert a.quantity > 0

    def test_allocations_sorted_by_saving(self, mini_inventory):
        """测试调拨推荐按节约金额降序"""
        engine = AllocationEngine(cost_per_km=5.0)
        allocations = engine.greedy_allocate(mini_inventory)

        # 验证降序排列
        for i in range(len(allocations) - 1):
            assert allocations[i].saving >= allocations[i + 1].saving

    def test_allocation_summary(self, mini_inventory):
        """测试汇总统计"""
        engine = AllocationEngine(cost_per_km=5.0)
        engine.greedy_allocate(mini_inventory)
        summary = engine.get_allocation_summary()

        assert "total_allocations" in summary
        assert "total_saving" in summary
        assert summary["total_allocations"] >= 0
        assert summary["total_saving"] >= 0

    def test_no_self_allocation(self, sample_inventory):
        """测试不发生同病区调拨"""
        engine = AllocationEngine(cost_per_km=5.0)
        allocations = engine.greedy_allocate(sample_inventory)

        for a in allocations:
            assert a.from_ward != a.to_ward

    def test_with_real_data(self, sample_inventory):
        """使用真实数据分析"""
        engine = AllocationEngine(cost_per_km=5.0)
        allocations = engine.greedy_allocate(sample_inventory)
        summary = engine.get_allocation_summary()

        assert summary["total_allocations"] >= 0
        assert summary["total_saving"] >= 0
        print(f"Real data: {summary['total_allocations']} allocations, saving ¥{summary['total_saving']}")

    def test_build_drug_index(self, mini_inventory):
        """测试药品索引构建"""
        engine = AllocationEngine()
        index = engine.build_drug_index(mini_inventory)

        assert "阿司匹林" in index or "阿司匹林".lower() in index
        assert "维生素c" in index
        # 每种药有多个批次
        assert len(index["阿司匹林".lower()]) >= 2

    def test_calculate_saving(self, mini_inventory):
        """测试节约金额计算"""
        engine = AllocationEngine(cost_per_km=5.0)
        drug = mini_inventory.batches[0]  # 阿司匹林

        saving, cost_breakdown = engine.calculate_saving(drug, "目标病区", "心内科")
        # 现在返回 (saving, cost_breakdown) 元组
        assert isinstance(saving, float)
        assert isinstance(cost_breakdown, dict)
        assert "distance_km" in cost_breakdown
        assert "base_cost" in cost_breakdown
        assert saving >= 0