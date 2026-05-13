"""
统一入口模块
封装核心逻辑，供 CLI 和其他模块调用
"""

from src.drug_data import Inventory, DrugBatch
from src.expiry_analyzer import DrugExpiryAnalyzer
from src.allocation_engine import AllocationEngine, AllocationRecommendation
from src.config_loader import ConfigLoader


class DrugExpirySystem:
    """药品效期预警系统主类"""

    def __init__(self, config_path: str = None):
        """初始化系统，加载配置"""
        self.config = ConfigLoader(config_path)
        self.inventory = Inventory()
        self.analyzer = DrugExpiryAnalyzer()
        self.engine = AllocationEngine(
            cost_per_km=self.config.get_allocation_cost_per_km(),
            max_distance_km=self.config.get_max_distance_km()
        )
        self._allocations: list[AllocationRecommendation] = []

    def load_inventory(self, csv_path: str) -> int:
        """加载药品库存"""
        count = self.inventory.load_csv(csv_path)
        return count

    def analyze(self) -> dict:
        """执行效期分析，返回汇总"""
        return self.analyzer.get_expiry_summary(self.inventory)

    def allocate(self) -> list[AllocationRecommendation]:
        """执行调拨建议"""
        self._allocations = self.engine.greedy_allocate(self.inventory)
        return self._allocations

    def get_allocation_summary(self) -> dict:
        """获取调拨汇总"""
        return self.engine.get_allocation_summary()

    def export_html(self, output_path: str) -> None:
        """导出HTML报告"""
        from report import ReportGenerator
        generator = ReportGenerator()
        generator.generate_html(
            self.inventory, self.analyzer, self.engine,
            self._allocations, output_path
        )


def create_system(config_path: str = None) -> DrugExpirySystem:
    """创建系统实例的工厂函数"""
    return DrugExpirySystem(config_path)