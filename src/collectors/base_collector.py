"""
Base collector interface for cloud platforms
"""
from abc import ABC, abstractmethod
from typing import List, Dict, Any
from datetime import datetime, timedelta

class BaseCollector(ABC):
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        
    @abstractmethod
    def collect(self, days: int = 30) -> List[Dict[str, Any]]:
        """收集资源使用数据"""
        pass
    
    @abstractmethod
    def get_resource_list(self) -> List[Dict[str, Any]]:
        """获取资源列表"""
        pass
    
    @abstractmethod
    def get_metrics(self, resource_id: str, metric_type: str, days: int = 30) -> List[Dict[str, Any]]:
        """获取资源指标数据"""
        pass
    
    def _get_time_range(self, days: int) -> tuple:
        """获取时间范围"""
        end_time = datetime.utcnow()
        start_time = end_time - timedelta(days=days)
        return start_time, end_time
