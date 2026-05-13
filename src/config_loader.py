"""
配置加载器
从 config.yaml 加载系统配置
"""

from typing import Optional
import os


class ConfigLoader:
    """配置加载器"""

    DEFAULT_CONFIG = {
        "near_expiry_days": 30,
        "allocation_cost_per_km": 5.0,
        "max_distance_km": 10.0,
        "output_format": "cli",
        "drug_synonyms": {}
    }

    def __init__(self, config_path: Optional[str] = None):
        """
        初始化配置加载器
        config_path: 配置文件路径，默认为 ../config.yaml（相对于项目根目录）
        """
        self._config: dict = self.DEFAULT_CONFIG.copy()

        if config_path is None:
            # 默认从项目根目录的 config.yaml 加载
            config_path = os.path.join(
                os.path.dirname(os.path.dirname(__file__)),
                "config.yaml"
            )

        self.load_config(config_path)

    def load_config(self, config_path: str) -> None:
        """从 YAML 文件加载配置"""
        import yaml

        if not os.path.exists(config_path):
            # 配置不存在时使用默认配置，不报错
            return

        try:
            with open(config_path, 'r', encoding='utf-8') as f:
                loaded = yaml.safe_load(f) or {}
            # 合并默认配置和加载的配置
            self._config = {**self.DEFAULT_CONFIG, **loaded}
        except Exception as e:
            # YAML 解析失败时使用默认配置
            print(f"Warning: Failed to load config from {config_path}: {e}")
            self._config = self.DEFAULT_CONFIG.copy()

    def get_near_expiry_days(self) -> int:
        """获取近效期天数阈值"""
        return self._config.get("near_expiry_days", 30)

    def get_allocation_cost_per_km(self) -> float:
        """获取每公里调拨成本"""
        return self._config.get("allocation_cost_per_km", 5.0)

    def get_max_distance_km(self) -> float:
        """获取最大调拨距离"""
        return self._config.get("max_distance_km", 10.0)

    def get_output_format(self) -> str:
        """获取输出格式"""
        return self._config.get("output_format", "cli")

    def get_drug_synonyms(self) -> dict:
        """获取药品名同义词表"""
        return self._config.get("drug_synonyms", {})

    def get_cold_chain_drugs(self) -> list:
        """获取冷链药品列表"""
        return self._config.get("cold_chain_drugs", [])

    def get_ward_distances(self) -> dict:
        """获取病区距离矩阵"""
        return self._config.get("ward_distances", {})

    def get_all(self) -> dict:
        """获取完整配置字典"""
        return self._config.copy()

    def __repr__(self) -> str:
        return f"ConfigLoader(near_expiry_days={self.get_near_expiry_days()})"