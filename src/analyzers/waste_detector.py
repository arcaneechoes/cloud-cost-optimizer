"""
Waste Detector - 浪费资源检测
"""
from typing import List, Dict, Any
from datetime import datetime, timedelta

class WasteDetector:
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.waste_rules = config.get('waste_rules', {
            'unused_ebs_days': 30,      # EBS 卷未挂载超过 30 天视为浪费
            'old_snapshot_days': 90,    # 快照超过 90 天视为可能浪费
            'idle_lb_days': 7,          # 负载均衡器无流量超过 7 天视为浪费
            'unused_eip': True,         # 未关联的弹性 IP 视为浪费
        })
    
    def detect(self, resources: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """检测浪费资源"""
        findings = []
        
        for resource in resources:
            # 检测未挂载的 EBS 卷
            if resource.get('resource_type') in ['ebs', 'disk']:
                if not resource.get('attached', True):
                    findings.append(self._create_unattached_volume_finding(resource))
            
            # 检测闲置的负载均衡器
            elif resource.get('resource_type') == 'elb':
                if self._is_idle_load_balancer(resource):
                    findings.append(self._create_idle_lb_finding(resource))
            
            # 检测过期的快照
            elif resource.get('resource_type') == 'snapshot':
                if self._is_old_snapshot(resource):
                    findings.append(self._create_old_snapshot_finding(resource))
        
        return findings
    
    def _create_unattached_volume_finding(self, resource: Dict[str, Any]) -> Dict[str, Any]:
        """创建未挂载卷发现项"""
        size_gb = resource.get('size_gb', 0)
        
        return {
            'resource_id': resource['resource_id'],
            'resource_type': resource['resource_type'],
            'platform': resource.get('platform', 'unknown'),
            'finding_type': 'unattached_volume',
            'severity': 'high',
            'description': f"未挂载的存储卷，大小 {size_gb} GB",
            'recommendation': '创建快照后删除，或挂载到实例使用',
            'action': 'snapshot_and_delete',
            'estimated_savings': self._calculate_storage_cost(size_gb)
        }
    
    def _create_idle_lb_finding(self, resource: Dict[str, Any]) -> Dict[str, Any]:
        """创建闲置负载均衡器发现项"""
        return {
            'resource_id': resource['resource_id'],
            'resource_type': resource['resource_type'],
            'platform': resource.get('platform', 'unknown'),
            'finding_type': 'idle_load_balancer',
            'severity': 'medium',
            'description': '负载均衡器无流量或极低流量',
            'recommendation': '评估是否需要保留，或删除以节省成本',
            'action': 'evaluate_and_delete',
            'estimated_savings': 20.0  # 假设每月 $20
        }
    
    def _create_old_snapshot_finding(self, resource: Dict[str, Any]) -> Dict[str, Any]:
        """创建过期快照发现项"""
        size_gb = resource.get('size_gb', 0)
        age_days = resource.get('age_days', 0)
        
        return {
            'resource_id': resource['resource_id'],
            'resource_type': resource['resource_type'],
            'platform': resource.get('platform', 'unknown'),
            'finding_type': 'old_snapshot',
            'severity': 'low',
            'description': f"超过 {age_days} 天的快照",
            'recommendation': '评估是否需要保留旧快照',
            'action': 'evaluate_retention',
            'estimated_savings': self._calculate_storage_cost(size_gb) * 0.5
        }
    
    def _is_idle_load_balancer(self, resource: Dict[str, Any]) -> bool:
        """检查负载均衡器是否闲置"""
        metrics = resource.get('metrics', {})
        request_count = metrics.get('request_count', 0)
        
        return request_count < 100  # 假设少于 100 请求视为闲置
    
    def _is_old_snapshot(self, resource: Dict[str, Any]) -> bool:
        """检查快照是否过期"""
        creation_time = resource.get('creation_time')
        if not creation_time:
            return False
        
        try:
            created = datetime.fromisoformat(creation_time.replace('Z', '+00:00'))
            age = datetime.now() - created
            return age.days > self.waste_rules['old_snapshot_days']
        except:
            return False
    
    def _calculate_storage_cost(self, size_gb: int, storage_type: str = 'gp3') -> float:
        """计算存储成本（简化）"""
        # AWS EBS gp3: $0.08/GB/月
        price_per_gb = {
            'gp3': 0.08,
            'gp2': 0.10,
            'io1': 0.125,
            'io2': 0.125,
            'st1': 0.045,
            'sc1': 0.025
        }
        
        return size_gb * price_per_gb.get(storage_type, 0.08)
