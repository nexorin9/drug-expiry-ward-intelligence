"""
药品数据模型
定义 DrugBatch 和 Inventory 类，用于管理病区药品库存数据
"""

from dataclasses import dataclass
from datetime import date, timedelta
from typing import Optional


@dataclass
class DrugBatch:
    """药品批次数据类"""
    drug_name: str           # 药品名称
    spec: str                # 规格
    batch_no: str             # 批号
    expiry_date: date         # 效期
    quantity: int            # 数量
    ward: str                # 病区
    unit_price: float        # 单价（元）

    @property
    def total_value(self) -> float:
        """计算药品总价值"""
        return self.quantity * self.unit_price

    def days_until_expiry(self, from_date: Optional[date] = None) -> int:
        """计算距离效期的天数"""
        if from_date is None:
            from_date = date.today()
        delta = self.expiry_date - from_date
        return delta.days

    def is_near_expiry(self, days: int = 30, from_date: Optional[date] = None) -> bool:
        """判断是否近效期（默认30天内）"""
        return self.days_until_expiry(from_date) <= days

    def __repr__(self) -> str:
        return (f"DrugBatch(name={self.drug_name}, spec={self.spec}, "
                f"batch={self.batch_no}, expiry={self.expiry_date}, "
                f"qty={self.quantity}, ward={self.ward}, price={self.unit_price})")


class Inventory:
    """药品库存管理类"""

    def __init__(self):
        self.batches: list[DrugBatch] = []

    def load_csv(self, path: str) -> int:
        """
        从CSV文件加载药品库存数据
        CSV格式：drug_name,spec,batch_no,expiry_date,quantity,ward,unit_price
        返回加载的批次数量
        """
        import csv

        count = 0
        with open(path, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                # 解析日期（支持 YYYY-MM-DD 格式）
                expiry = date.fromisoformat(row['expiry_date'].strip())
                batch = DrugBatch(
                    drug_name=row['drug_name'].strip(),
                    spec=row['spec'].strip(),
                    batch_no=row['batch_no'].strip(),
                    expiry_date=expiry,
                    quantity=int(row['quantity']),
                    ward=row['ward'].strip(),
                    unit_price=float(row['unit_price'])
                )
                self.batches.append(batch)
                count += 1
        return count

    def filter_near_expiry(self, days: int = 30, from_date: Optional[date] = None) -> list[DrugBatch]:
        """筛选近效期药品（默认30天内）"""
        if from_date is None:
            from_date = date.today()
        return [b for b in self.batches if b.is_near_expiry(days, from_date)]

    def filter_by_ward(self, ward: str) -> list[DrugBatch]:
        """按病区筛选药品"""
        return [b for b in self.batches if b.ward == ward]

    def get_all_wards(self) -> list[str]:
        """获取所有病区列表（去重）"""
        return list(set(b.ward for b in self.batches))

    def get_drugs_by_name(self, drug_name: str) -> list[DrugBatch]:
        """按药品名称筛选（模糊匹配）"""
        drug_name_lower = drug_name.lower()
        return [b for b in self.batches if drug_name_lower in b.drug_name.lower()]

    def __len__(self) -> int:
        return len(self.batches)

    def __repr__(self) -> str:
        return f"Inventory(batches={len(self.batches)}, wards={len(self.get_all_wards())})"


@dataclass
class HistoryRecord:
    """调拨历史记录"""
    date: date
    drug_name: str
    from_ward: str
    to_ward: str
    quantity: int
    saving: float
    status: str  # pending / confirmed / cancelled

    def __repr__(self) -> str:
        return (f"HistoryRecord({self.drug_name}: {self.from_ward}→{self.to_ward}, "
                f"qty={self.quantity}, saving=¥{self.saving:.2f}, status={self.status})")


def load_history(csv_path: str) -> list[HistoryRecord]:
    """从CSV加载调拨历史记录"""
    import csv
    records = []
    with open(csv_path, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            record = HistoryRecord(
                date=date.fromisoformat(row['date'].strip()),
                drug_name=row['drug_name'].strip(),
                from_ward=row['from_ward'].strip(),
                to_ward=row['to_ward'].strip(),
                quantity=int(row['quantity']),
                saving=float(row['saving']),
                status=row['status'].strip()
            )
            records.append(record)
    return records