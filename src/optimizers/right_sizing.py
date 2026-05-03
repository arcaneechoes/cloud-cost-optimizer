"""
Right Sizing Optimizer - 实例规格优化
"""
from typing import List, Dict, Any
import json

class RightSizingOptimizer:
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.sizing_rules = config.get('sizing_rules', {
            'cpu_threshold': 0.4,  # CPU 使用率低于 40% 建议降级
            'memory_threshold': 0.5,  # 内存使用率低于 50% 建议降级
            'min_cpu': 1,
            'min_memory': 1
        })
    
    def optimize(self, resource: Dict[str, Any]) -> Dict[str, Any]:
        """生成规格优化建议"""
        current_spec = resource.get('instance_type', '')
        metrics = resource.get('metrics', {})
        
        # 分析当前使用率
        cpu_avg = metrics.get('cpu', {}).get('average', 0)
        memory_avg = metrics.get('memory', {}).get('average', 0)
        
        # 计算建议规格
        recommended_spec = self._calculate_optimal_spec(
            current_spec, cpu_avg, memory_avg
        )
        
        # 计算节省金额
        savings = self._calculate_savings(current_spec, recommended_spec)
        
        return {
            'resource_id': resource['resource_id'],
            'resource_type': resource['resource_type'],
            'platform': resource.get('platform', 'unknown'),
            'current_spec': current_spec,
            'recommended_spec': recommended_spec,
            'cpu_average': cpu_avg,
            'memory_average': memory_avg,
            'estimated_monthly_savings': savings,
            'confidence': self._calculate_confidence(cpu_avg, memory_avg),
            'reasoning': self._generate_reasoning(cpu_avg, memory_avg, current_spec, recommended_spec)
        }
    
    def _calculate_optimal_spec(self, current_spec: str, cpu_avg: float, memory_avg: float) -> str:
        """计算最优实例规格"""
        # AWS 实例规格映射
        aws_specs = {
            't3.nano': {'cpu': 2, 'memory': 0.5, 'price': 0.0052},
            't3.micro': {'cpu': 2, 'memory': 1, 'price': 0.0104},
            't3.small': {'cpu': 2, 'memory': 2, 'price': 0.0208},
            't3.medium': {'cpu': 2, 'memory': 4, 'price': 0.0416},
            't3.large': {'cpu': 2, 'memory': 8, 'price': 0.0832},
            't3.xlarge': {'cpu': 4, 'memory': 16, 'price': 0.1664},
            't3.2xlarge': {'cpu': 8, 'memory': 32, 'price': 0.3328},
            'm5.large': {'cpu': 2, 'memory': 8, 'price': 0.096},
            'm5.xlarge': {'cpu': 4, 'memory': 16, 'price': 0.192},
            'm5.2xlarge': {'cpu': 8, 'memory': 32, 'price': 0.384},
            'm5.4xlarge': {'cpu': 16, 'memory': 64, 'price': 0.768},
            'm5.8xlarge': {'cpu': 32, 'memory': 128, 'price': 1.536},
            'm5.16xlarge': {'cpu': 64, 'memory': 256, 'price': 3.072}
        }
        
        # 根据 CPU 和内存使用率选择合适规格
        if cpu_avg < 5 and memory_avg < 10:
            return 't3.nano'
        elif cpu_avg < 10 and memory_avg < 20:
            return 't3.micro'
        elif cpu_avg < 20 and memory_avg < 40:
            return 't3.small'
        elif cpu_avg < 40 and memory_avg < 60:
            return 't3.medium'
        elif cpu_avg < 60 and memory_avg < 80:
            return 't3.large'
        else:
            return current_spec  # 保持当前规格
    
    def _calculate_savings(self, current_spec: str, recommended_spec: str) -> float:
        """计算节省金额"""
        # 简化的价格表（每小时价格）
        prices = {
            't3.nano': 0.0052,
            't3.micro': 0.0104,
            't3.small': 0.0208,
            't3.medium': 0.0416,
            't3.large': 0.0832,
            't3.xlarge': 0.1664,
            't3.2xlarge': 0.3328,
            'm5.large': 0.096,
            'm5.xlarge': 0.192,
            'm5.2xlarge': 0.384,
            'm5.4xlarge': 0.768
        }
        
        current_price = prices.get(current_spec, 0.1)
        recommended_price = prices.get(recommended_spec, 0.1)
        
        # 计算月度节省（730 小时/月）
        hourly_savings = current_price - recommended_price
        monthly_savings = hourly_savings * 730
        
        return max(0, monthly_savings)
    
    def _calculate_confidence(self, cpu_avg: float, memory_avg: float) -> float:
        """计算建议的可信度"""
        # 基于数据充足程度计算
        if cpu_avg == 0 and memory_avg == 0:
            return 0.0
        
        # 使用率越低，降级建议越可信
        confidence = min(1.0, (100 - cpu_avg) / 100)
        return confidence
    
    def _generate_reasoning(self, cpu_avg: float, memory_avg: float, 
                           current_spec: str, recommended_spec: str) -> str:
        """生成优化理由"""
        if recommended_spec == current_spec:
            return "当前规格已是最优选择"
        
        reasons = []
        if cpu_avg < 20:
            reasons.append(f"CPU 平均使用率仅 {cpu_avg:.1f}%，远低于阈值")
        if memory_avg < 30:
            reasons.append(f"内存平均使用率仅 {memory_avg:.1f}%，有大量余量")
        
        return "; ".join(reasons) if reasons else "基于历史使用模式分析建议降级"
    
    def generate_terraform_plan(self, optimization: Dict[str, Any]) -> str:
        """生成 Terraform 变更计划"""
        resource_id = optimization['resource_id']
        recommended_spec = optimization['recommended_spec']
        
        terraform_code = f"""
# 实例规格优化: {resource_id}
resource "aws_instance" "optimized" {{
  ami           = data.aws_ami.ubuntu.id
  instance_type = "{recommended_spec}"
  
  tags = {{
    Name        = "{resource_id}"
    OptimizedBy = "cloud-cost-optimizer"
    OriginalSpec = "{optimization['current_spec']}"
  }}
}}
"""
        return terraform_code
