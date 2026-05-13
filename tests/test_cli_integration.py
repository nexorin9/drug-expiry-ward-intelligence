"""
集成测试：CLI 完整流程
"""

import pytest
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from src.drug_data import Inventory
from src.expiry_analyzer import DrugExpiryAnalyzer
from src.allocation_engine import AllocationEngine
from report import ReportGenerator


@pytest.fixture
def inventory():
    """加载示例数据"""
    inv = Inventory()
    csv_path = os.path.join(
        os.path.dirname(os.path.dirname(__file__)),
        "data", "drug_inventory.csv"
    )
    inv.load_csv(csv_path)
    return inv


def test_load_csv(inventory):
    """测试CSV加载"""
    assert len(inventory) > 0
    assert len(inventory.get_all_wards()) > 0


def test_analyze_workflow(inventory):
    """测试分析流程"""
    analyzer = DrugExpiryAnalyzer()
    summary = analyzer.get_expiry_summary(inventory)

    assert "_meta" in summary
    assert summary["_meta"]["total_near_expiry_count"] > 0


def test_allocate_workflow(inventory):
    """测试调拨流程"""
    engine = AllocationEngine(cost_per_km=5.0)
    allocations = engine.greedy_allocate(inventory)
    summary = engine.get_allocation_summary()

    assert summary["total_allocations"] >= 0
    assert summary["total_saving"] >= 0


def test_export_html(inventory, tmp_path):
    """测试HTML报告生成"""
    analyzer = DrugExpiryAnalyzer()
    engine = AllocationEngine(cost_per_km=5.0)
    allocations = engine.greedy_allocate(inventory)

    generator = ReportGenerator()
    output_path = tmp_path / "test_report.html"
    generator.generate_html(inventory, analyzer, engine, allocations, str(output_path))

    assert output_path.exists()
    # 验证HTML内容
    with open(output_path, 'r', encoding='utf-8') as f:
        content = f.read()
        assert "药品近效期" in content
        assert "调拨建议" in content


def test_full_pipeline():
    """测试完整流程：加载→分析→调拨→导出"""
    # 加载
    inv = Inventory()
    csv_path = os.path.join(
        os.path.dirname(os.path.dirname(__file__)),
        "data", "drug_inventory.csv"
    )
    count = inv.load_csv(csv_path)
    assert count > 0

    # 分析
    analyzer = DrugExpiryAnalyzer()
    summary = analyzer.get_expiry_summary(inv)
    assert summary["_meta"]["total_near_expiry_count"] > 0

    # 调拨
    engine = AllocationEngine(cost_per_km=5.0)
    allocations = engine.greedy_allocate(inv)
    alloc_summary = engine.get_allocation_summary()

    # 导出
    generator = ReportGenerator()
    output_path = os.path.join(
        os.path.dirname(os.path.dirname(__file__)),
        "data", "test_integration_report.html"
    )
    generator.generate_html(inv, analyzer, engine, allocations, output_path)

    assert os.path.exists(output_path)

    # 清理测试文件
    if os.path.exists(output_path):
        os.unlink(output_path)