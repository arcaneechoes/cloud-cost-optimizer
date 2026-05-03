"""
Resource Usage Analyzer - 资源使用模式分析
"""
import numpy as np
from typing import List, Dict, Any
from dataclasses import dataclass

@dataclass
class UsagePattern:
    resource_id: str
    resource_type: str
    pattern_type: str  # 'idle', 'underutilized', 'normal', 'overutilized'
    confidence: float
    metrics: Dict[str, Any]
    recommendation: str

class UsageAnalyzer:
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.thresholds = config.get('thresholds', {
            'cpu_idle': 5.0,          # CPU 平均使用率低于 5% 视为闲置
            'cpu_underutilized': 20.0, # CPU 平均使用率低于 20% 视为低利用率
            'cpu_overutilized': 80.0,  # CPU 平均使用率高于 80% 视为高利用率
            'memory_idle': 10.0,
            'memory_underutilized': 30.0
        })
    
    def analyze(self, resources: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """分析资源使用模式"""
        findings = []
        
        for resource in resources:
            if resource.get('resource_type') in ['ec2', 'ecs', 'vm']:
                pattern = self._analyze_compute_resource(resource)
                if pattern:
                    findings.append(self._pattern_to_finding(pattern))
            
            elif resource.get('resource_type') in ['ebs', 'disk']:
                pattern = self._analyze_storage_resource(resource)
                if pattern:
                    findings.append(self._pattern_to_finding(pattern))
        
        return findings
    
    def _analyze_compute_resource(self, resource: Dict[str, Any]) -> UsagePattern:
        """分析计算资源使用模式"""
        metrics = resource.get('metrics', {})
        cpu_metrics = metrics.get('cpu', {})
        
        if not cpu_metrics:
            return None
        
        avg_cpu = cpu_metrics.get('average', 0)
        max_cpu = cpu_metrics.get('maximum', 0)
        
        # 判断使用模式
        if avg_cpu < self.thresholds['cpu_idle']:
            pattern_type = 'idle'
            confidence = min(1.0, (self.thresholds['cpu_idle'] - avg_cpu) / self.thresholds['cpu_idle'])
            recommendation = self._get_idle_recommendation(resource)
        
        elif avg_cpu < self.thresholds['cpu_underutilized']:
            pattern_type = 'underutilized'
            confidence = min(1.0, (self.thresholds['cpu_underutilized'] - avg_cpu) / self.thresholds['cpu_underutilized'])
            recommendation = self._get_underutilized_recommendation(resource)
        
        elif max_cpu > self.thresholds['cpu_overutilized']:
            pattern_type = 'overutilized'
            confidence = min(1.0, (max_cpu - self.thresholds['cpu_overutilized']) / 20.0)
            recommendation = self._get_overutilized_recommendation(resource)
        
        else:
            pattern_type = 'normal'
            confidence = 1.0
            recommendation = None
        
        if recommendation:
            return UsagePattern(
                resource_id=resource['resource_id'],
                resource_type=resource['resource_type'],
                pattern_type=pattern_type,
                confidence=confidence,
                metrics=metrics,
                recommendation=recommendation
            )
        
        return None
    
    def _analyze_storage_resource(self, resource: Dict[str, Any]) -> UsagePattern:
        """分析存储资源使用模式"""
        if not resource.get('attached', True):
            # 未挂载的磁盘
            return UsagePattern(
                resource_id=resource['resource_id'],
                resource_type=resource['resource_type'],
                pattern_type='idle',
                confidence=1.0,
                metrics={'attached': False},
                recommendation=self._get_unattached_disk_recommendation(resource)
            )
        
        return None
    
    def _get_idle_recommendation(self, resource: Dict[str, Any]) -> str:
        """获取闲置资源建议"""
        instance_type = resource.get('instance_type', 'unknown')
        
        # 建议降级或停止
        if resource.get('environment') == 'production':
            return f"建议评估是否可降级或迁移至更小规格实例"
        else:
            return f"建议停止实例或配置自动停机策略"
    
    def _get_underutilized_recommendation(self, resource: Dict[str, Any]) -> str:
        """获取低利用率资源建议"""
        instance_type = resource.get('instance_type', 'unknown')
        
        # 计算建议规格
        current_spec = self._parse_instance_spec(instance_type)
        recommended_spec = self._calculate_right_size(current_spec, resource)
        
        return f"建议从 {instance_type} 降级至 {recommended_spec}"
    
    def _get_overutilized_recommendation(self, resource: Dict[str, Any]) -> str:
        """获取高利用率资源建议"""
        return f"建议升级实例规格或启用自动扩展"
    
    def _get_unattached_disk_recommendation(self, resource: Dict[str, Any]) -> str:
        """获取未挂载磁盘建议"""
        return f"建议删除未挂载的磁盘或创建快照后删除"
    
    def _parse_instance_spec(self, instance_type: str) -> Dict[str, int]:
        """解析实例规格"""
        # AWS 实例类型解析
        if instance_type.startswith('t'):
            # t2/t3/t4g 系列
            parts = instance_type.split('.')
            if len(parts) == 2:
                size = parts[1]
                if size == 'nano':
                    return {'cpu': 2, 'memory': 0.5}
                elif size == 'micro':
                    return {'cpu': 2, 'memory': 1}
                elif size == 'small':
                    return {'cpu': 2, 'memory': 2}
                elif size == 'medium':
                    return {'cpu': 2, 'memory': 4}
                elif size == 'large':
                    return {'cpu': 2, 'memory': 8}
                elif size == 'xlarge':
                    return {'cpu': 4, 'memory': 16}
                elif size == '2xlarge':
                    return {'cpu': 8, 'memory': 32}
        
        # 阿里云实例类型解析
        elif instance_type.startswith('ecs.'):
            parts = instance_type.split('.')
            if len(parts) >= 3:
                spec = parts[-1]
                if 'large' in spec:
                    return {'cpu': 2, 'memory': 4}
                elif 'xlarge' in spec:
                    return {'cpu': 4, 'memory': 8}
        
        return {'cpu': 2, 'memory': 4}  # 默认值
    
    def _calculate_right_size(self, current_spec: Dict[str, int], resource: Dict[str, Any]) -> str:
        """计算合适的实例规格"""
        metrics = resource.get('metrics', {})
        cpu_metrics = metrics.get('cpu', {})
        avg_cpu = cpu_metrics.get('average', 50)
        
        # 根据 CPU 使用率计算建议规格
        if avg_cpu < 5:
            return 't3.nano'  # 最小规格
        elif avg_cpu < 10:
            return 't3.micro'
        elif avg_cpu < 20:
            return 't3.small'
        elif avg_cpu < 40:
            return 't3.medium'
        else:
            return resource.get('instance_type', 'unknown')
    
    def _pattern_to_finding(self, pattern: UsagePattern) -> Dict[str, Any]:
        """将使用模式转换为发现项"""
        return {
            'resource_id': pattern.resource_id,
            'resource_type': pattern.resource_type,
            'platform': 'unknown',
            'finding_type': pattern.pattern_type,
            'confidence': pattern.confidence,
            'current_spec': pattern.resource_type,
            'recommended_spec': pattern.recommendation,
            'metrics': pattern.metrics,
            'action': self._get_action_for_pattern(pattern),
            'estimated_savings': self._estimate_savings(pattern)
        }
    
    def _get_action_for_pattern(self, pattern: UsagePattern) -> str:
        """根据模式获取操作类型"""
        if pattern.pattern_type == 'idle':
            return 'stop_or_terminate'
        elif pattern.pattern_type == 'underutilized':
            return 'right_size'
        elif pattern.pattern_type == 'overutilized':
            return 'scale_up'
        else:
            return 'monitor'
    
    def _estimate_savings(self, pattern: UsagePattern) -> float:
        """预估节省金额（简化计算）"""
        # 这里应该根据实际价格计算
        if pattern.pattern_type == 'idle':
            return 100.0  # 假设每月节省 $100
        elif pattern.pattern_type == 'underutilized':
            return 50.0   # 假设每月节省 $50
        else:
            return 0.0
