"""
单元测试：config_loader.py
"""

import pytest
import os
import tempfile

import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from src.config_loader import ConfigLoader


class TestConfigLoader:
    """测试 ConfigLoader 类"""

    def test_default_config(self):
        """测试默认配置"""
        # 创建不存在的路径，确保使用默认配置
        loader = ConfigLoader("/nonexistent/path/config.yaml")
        assert loader.get_near_expiry_days() == 30
        assert loader.get_allocation_cost_per_km() == 5.0
        assert loader.get_max_distance_km() == 10.0

    def test_load_valid_yaml(self):
        """测试加载有效YAML配置"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False, encoding='utf-8') as f:
            f.write("""
near_expiry_days: 15
allocation_cost_per_km: 3.0
max_distance_km: 8.0
output_format: html
drug_synonyms:
  阿司匹林: ["乙酰水杨酸", "ASA"]
  维生素C: ["VC", "抗坏血酸"]
""")
            f.flush()
            config_path = f.name

        try:
            loader = ConfigLoader(config_path)
            assert loader.get_near_expiry_days() == 15
            assert loader.get_allocation_cost_per_km() == 3.0
            assert loader.get_max_distance_km() == 8.0
            assert loader.get_output_format() == "html"
            synonyms = loader.get_drug_synonyms()
            assert "阿司匹林" in synonyms
        finally:
            os.unlink(config_path)

    def test_get_all(self):
        """测试获取完整配置"""
        loader = ConfigLoader()
        config = loader.get_all()
        assert isinstance(config, dict)
        assert "near_expiry_days" in config

    def test_repr(self):
        """测试 __repr__ 方法"""
        loader = ConfigLoader()
        repr_str = repr(loader)
        assert "ConfigLoader" in repr_str
        assert "near_expiry_days" in repr_str