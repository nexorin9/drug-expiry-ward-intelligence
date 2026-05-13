"""
调拨引擎 - 贪心匹配算法
对近效期药品生成跨病区调拨建议
"""

from dataclasses import dataclass, field
from typing import Optional
from datetime import date

from src.drug_data import DrugBatch, Inventory
from src.expiry_analyzer import DrugExpiryAnalyzer


@dataclass
class AllocationRecommendation:
    """调拨建议数据类"""
    from_ward: str           # 来源病区
    to_ward: str             # 目标病区
    drug: DrugBatch          # 药品批次
    quantity: int            # 建议调拨数量
    saving: float            # 节约金额（元）
    expiry_date: str         # 效期（字符串，便于显示）
    cost_breakdown: dict = field(default_factory=dict)  # 成本明细

    def __repr__(self) -> str:
        return (f"AllocationRecommendation({self.drug.drug_name}: "
                f"{self.from_ward} → {self.to_ward}, "
                f"qty={self.quantity}, saving=¥{self.saving:.2f})")


class AllocationEngine:
    """调拨引擎（贪心匹配）"""

    def __init__(self, cost_per_km: float = 5.0, max_distance_km: float = 10.0,
                 drug_synonyms: Optional[dict] = None,
                 ward_distances: Optional[dict[str, float]] = None,
                 cold_chain_drugs: Optional[list[str]] = None):
        """
        初始化调拨引擎
        cost_per_km: 每公里调拨成本（元）
        max_distance_km: 最大调拨距离（公里）
        drug_synonyms: 药品同义词表（名称->别名列表）
        ward_distances: 病区距离矩阵（(病区A, 病区B)->距离km）
        cold_chain_drugs: 需要冷链存储的药品名称列表
        """
        self.cost_per_km = cost_per_km
        self.max_distance_km = max_distance_km
        self.drug_synonyms = drug_synonyms or {}
        self.ward_distances = ward_distances or {}
        self.cold_chain_drugs = cold_chain_drugs or []
        self._allocations: list[AllocationRecommendation] = []
        self._allocation_map: dict[str, list[AllocationRecommendation]] = {}

    def build_drug_index(self, inventory: Inventory) -> dict[str, list[DrugBatch]]:
        """按药品名称建立索引（用于快速查找）"""
        drug_index: dict[str, list[DrugBatch]] = {}
        for batch in inventory.batches:
            name_key = batch.drug_name.lower()
            if name_key not in drug_index:
                drug_index[name_key] = []
            drug_index[name_key].append(batch)
            # 索引同义词
            for synonym in self.drug_synonyms.get(batch.drug_name, []):
                syn_key = synonym.lower()
                if syn_key not in drug_index:
                    drug_index[syn_key] = []
                drug_index[syn_key].append(batch)
        return drug_index

    def _normalize_drug_name(self, name: str) -> str:
        """标准化药品名称（去除空格、括号内容）"""
        import re
        # 去除括号内容
        name = re.sub(r'[（(].*?[）)]', '', name)
        # 去除多余空格
        name = ' '.join(name.split())
        return name.lower()

    def find_recipients(self, drug_name: str, source_ward: str,
                       drug_index: dict[str, list[DrugBatch]],
                       excluded_wards: set[str],
                       demand_map: Optional[dict[str, set[str]]] = None) -> list[tuple[DrugBatch, float]]:
        """
        查找需求该药品的目标病区
        demand_map: 需求映射 {药品名: {病区1, 病区2, ...}}
        返回: [(drug_batch, match_score), ...]
        """
        candidates = []
        name_lower = self._normalize_drug_name(drug_name)

        # 需求匹配：优先选择有需求的病区
        demand_wards = demand_map.get(drug_name, set()) if demand_map else set()

        for name_key, batches in drug_index.items():
            for batch in batches:
                if batch.ward == source_ward or batch.ward in excluded_wards:
                    continue

                # 名称匹配分数
                norm_key = self._normalize_drug_name(name_key)
                score = 0.0
                if name_lower == norm_key:
                    score = 1.0
                elif name_lower in norm_key or norm_key in name_lower:
                    score = 0.8
                elif any(word in norm_key for word in name_lower.split() if len(word) > 2):
                    score = 0.5

                # 同义词匹配
                for syn, originals in self.drug_synonyms.items():
                    if drug_name in originals or drug_name == syn:
                        if norm_key == syn.lower():
                            score = max(score, 0.9)

                if score <= 0:
                    continue

                # 需求优先加成
                if batch.ward in demand_wards:
                    score += 0.3

                # 效期充裕加成
                days_left = (batch.expiry_date - date.today()).days
                expiry_bonus = min(max(days_left - 30, 0) / 30, 0.2)
                final_score = score + expiry_bonus

                candidates.append((batch, final_score))

        candidates.sort(key=lambda x: x[1], reverse=True)
        return candidates

    def calculate_saving(self, drug: DrugBatch, to_ward: str, from_ward: str = None) -> tuple[float, dict]:
        """
        计算调拨节约金额及成本明细
        返回: (节约金额, 成本明细字典)
        """
        # 获取病区距离
        distance_km = 5.0  # 默认
        if from_ward and to_ward:
            dist_key = tuple(sorted([from_ward, to_ward]))
            distance_km = self.ward_distances.get(dist_key, 5.0)

        # 基础调拨成本
        base_cost = distance_km * self.cost_per_km

        # 冷链加成
        is_cold_chain = any(drug.drug_name.startswith(c) for c in self.cold_chain_drugs)
        cold_chain_extra = base_cost * 0.5 if is_cold_chain else 0.0

        total_cost = base_cost + cold_chain_extra
        drug_value = drug.total_value

        # 调拨后价值打9折
        adjusted_value = drug_value * 0.9
        saving = adjusted_value - total_cost

        cost_breakdown = {
            "distance_km": distance_km,
            "base_cost": base_cost,
            "cold_chain_extra": cold_chain_extra,
            "total_cost": total_cost,
            "adjusted_value": adjusted_value,
            "is_cold_chain": is_cold_chain
        }

        return max(saving, 0), cost_breakdown

    def greedy_allocate(self, inventory: Inventory,
                       demand_inventory: Optional[Inventory] = None) -> list[AllocationRecommendation]:
        """
        贪心匹配主逻辑
        1. 筛选近效期药品（30天内）
        2. 按效期由近及远排序
        3. 对每种近效期药品，找最匹配的目标病区
        4. 计算节约金额，贪心选择最优
        demand_inventory: 需求库存，用于需求匹配模式
        """
        near_expiry = inventory.filter_near_expiry(30)

        # 按距效期天数升序（越紧迫的优先处理）
        sorted_drugs = sorted(near_expiry,
                              key=lambda d: (d.expiry_date - date.today()).days)

        allocations: list[AllocationRecommendation] = []
        allocated_wards: set[str] = set()
        allocated_targets: set[str] = set()

        # 构建需求映射
        demand_map: dict[str, set[str]] = {}
        if demand_inventory:
            for batch in demand_inventory.batches:
                if batch.drug_name not in demand_map:
                    demand_map[batch.drug_name] = set()
                demand_map[batch.drug_name].add(batch.ward)

        drug_index = self.build_drug_index(inventory)

        for drug in sorted_drugs:
            already_allocated = sum(
                a.quantity for a in allocations if a.from_ward == drug.ward
            )
            if already_allocated > drug.quantity * 0.5:
                continue

            candidates = self.find_recipients(
                drug.drug_name, drug.ward, drug_index, allocated_wards, demand_map
            )

            if not candidates:
                continue

            target_batch, match_score = candidates[0]
            saving, cost_breakdown = self.calculate_saving(drug, target_batch.ward, drug.ward)

            max_qty = min(drug.quantity, target_batch.quantity)
            alloc_qty = int(max_qty * 0.8) if max_qty > 0 else drug.quantity

            if alloc_qty <= 0:
                continue

            recommendation = AllocationRecommendation(
                from_ward=drug.ward,
                to_ward=target_batch.ward,
                drug=drug,
                quantity=alloc_qty,
                saving=saving,
                expiry_date=drug.expiry_date.isoformat(),
                cost_breakdown=cost_breakdown
            )
            allocations.append(recommendation)

            allocated_wards.add(drug.ward)
            allocated_targets.add(target_batch.ward)

        allocations.sort(key=lambda a: a.saving, reverse=True)
        self._allocations = allocations
        return allocations

    def get_allocations(self) -> list[AllocationRecommendation]:
        """获取推荐调拨清单"""
        return self._allocations

    def get_allocation_summary(self) -> dict:
        """获取汇总统计"""
        if not self._allocations:
            return {
                "total_allocations": 0,
                "total_saving": 0.0,
                "total_quantity": 0,
                "unique_drugs": 0
            }

        total_saving = sum(a.saving for a in self._allocations)
        total_quantity = sum(a.quantity for a in self._allocations)
        unique_drugs = len(set(a.drug.drug_name for a in self._allocations))
        from_wards = set(a.from_ward for a in self._allocations)
        to_wards = set(a.to_ward for a in self._allocations)

        return {
            "total_allocations": len(self._allocations),
            "total_saving": round(total_saving, 2),
            "total_quantity": total_quantity,
            "unique_drugs": unique_drugs,
            "from_wards": list(from_wards),
            "to_wards": list(to_wards)
        }

    def __repr__(self) -> str:
        return f"AllocationEngine(cost_per_km={self.cost_per_km}, allocations={len(self._allocations)})"