"""
单元测试：drug_data.py
"""

import pytest
import csv
import os
from datetime import date, timedelta

import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from src.drug_data import DrugBatch, Inventory


class TestDrugBatch:
    """测试 DrugBatch 数据类"""

    def test_total_value(self):
        """测试药品总价值计算"""
        drug = DrugBatch(
            drug_name="阿司匹林",
            spec="100mg*30片",
            batch_no="B2024001",
            expiry_date=date.today() + timedelta(days=90),
            quantity=10,
            ward="心内科",
            unit_price=15.5
        )
        assert drug.total_value == 155.0

    def test_days_until_expiry(self):
        """测试距效期天数计算"""
        drug = DrugBatch(
            drug_name="维生素C",
            spec="100mg",
            batch_no="B2024002",
            expiry_date=date.today() + timedelta(days=10),
            quantity=5,
            ward="内分泌科",
            unit_price=8.0
        )
        assert drug.days_until_expiry() == 10

    def test_is_near_expiry(self):
        """测试近效期判断"""
        drug = DrugBatch(
            drug_name="葡萄糖",
            spec="500ml",
            batch_no="B2024003",
            expiry_date=date.today() + timedelta(days=5),
            quantity=20,
            ward="急诊科",
            unit_price=3.5
        )
        assert drug.is_near_expiry(30) is True
        assert drug.is_near_expiry(3) is False  # 5天 > 3天阈值
        assert drug.is_near_expiry(5) is True   # 5天 <= 5天阈值

    def test_repr(self):
        """测试 __repr__ 方法"""
        drug = DrugBatch(
            drug_name="测试药",
            spec="10mg",
            batch_no="TEST001",
            expiry_date=date.today(),
            quantity=1,
            ward="测试病区",
            unit_price=1.0
        )
        repr_str = repr(drug)
        assert "测试药" in repr_str
        assert "TEST001" in repr_str


class TestInventory:
    """测试 Inventory 库存类"""

    @pytest.fixture
    def sample_csv(self, tmp_path):
        """创建示例CSV文件"""
        csv_path = tmp_path / "test_drugs.csv"
        data = [
            {"drug_name": "阿司匹林", "spec": "100mg", "batch_no": "A001",
             "expiry_date": (date.today() + timedelta(days=5)).isoformat(),
             "quantity": 10, "ward": "心内科", "unit_price": "15.0"},
            {"drug_name": "维生素C", "spec": "100mg", "batch_no": "B001",
             "expiry_date": (date.today() + timedelta(days=45)).isoformat(),
             "quantity": 20, "ward": "内分泌科", "unit_price": "8.0"},
            {"drug_name": "葡萄糖", "spec": "500ml", "batch_no": "C001",
             "expiry_date": (date.today() + timedelta(days=15)).isoformat(),
             "quantity": 15, "ward": "急诊科", "unit_price": "5.0"},
        ]
        with open(csv_path, 'w', encoding='utf-8', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=data[0].keys())
            writer.writeheader()
            writer.writerows(data)
        return str(csv_path)

    def test_load_csv(self, sample_csv):
        """测试CSV加载"""
        inv = Inventory()
        count = inv.load_csv(sample_csv)
        assert count == 3

    def test_filter_near_expiry(self, sample_csv):
        """测试近效期筛选"""
        inv = Inventory()
        inv.load_csv(sample_csv)

        near_30 = inv.filter_near_expiry(30)
        assert len(near_30) == 2  # 5天和15天

        near_10 = inv.filter_near_expiry(10)
        assert len(near_10) == 1  # 只有5天的

    def test_filter_by_ward(self, sample_csv):
        """测试按病区筛选"""
        inv = Inventory()
        inv.load_csv(sample_csv)

        cardiac = inv.filter_by_ward("心内科")
        assert len(cardiac) == 1
        assert cardiac[0].drug_name == "阿司匹林"

        emergency = inv.filter_by_ward("急诊科")
        assert len(emergency) == 1

    def test_get_all_wards(self, sample_csv):
        """测试获取所有病区"""
        inv = Inventory()
        inv.load_csv(sample_csv)

        wards = inv.get_all_wards()
        assert len(wards) == 3
        assert "心内科" in wards
        assert "内分泌科" in wards
        assert "急诊科" in wards

    def test_len(self, sample_csv):
        """测试 __len__ 方法"""
        inv = Inventory()
        assert len(inv) == 0
        inv.load_csv(sample_csv)
        assert len(inv) == 3