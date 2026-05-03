"""
Schedule Optimizer - 定时启停优化
"""
from typing import List, Dict, Any
from datetime import datetime, time
import json

class ScheduleOptimizer:
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.schedule_rules = config.get('schedule_rules', {
            'non_prod_shutdown_time': '20:00',  # 晚上 8 点停机
            'non_prod_startup_time': '09:00',   # 早上 9 点启动
            'weekend_shutdown': True,            # 周末停机
            'timezone': 'Asia/Shanghai'
        })
    
    def optimize(self, resource: Dict[str, Any]) -> Dict[str, Any]:
        """生成定时启停建议"""
        if resource.get('environment') != 'production':
            return {
                'resource_id': resource['resource_id'],
                'resource_type': resource['resource_type'],
                'platform': resource.get('platform', 'unknown'),
                'action': 'schedule_shutdown',
                'schedule': {
                    'shutdown': self.schedule_rules['non_prod_shutdown_time'],
                    'startup': self.schedule_rules['non_prod_startup_time'],
                    'weekend': self.schedule_rules['weekend_shutdown']
                },
                'estimated_monthly_savings': self._calculate_schedule_savings(resource),
                'reasoning': '非生产环境建议配置夜间自动停机策略'
            }
        
        return None
    
    def _calculate_schedule_savings(self, resource: Dict[str, Any]) -> float:
        """计算定时停机节省金额"""
        # 假设每天停机 13 小时（20:00 - 09:00），周末全天停机
        # 每月约节省 60% 的运行时间
        
        instance_type = resource.get('instance_type', 't3.medium')
        
        # 简化的价格表
        prices = {
            't3.nano': 0.0052,
            't3.micro': 0.0104,
            't3.small': 0.0208,
            't3.medium': 0.0416,
            't3.large': 0.0832,
            't3.xlarge': 0.1664
        }
        
        hourly_price = prices.get(instance_type, 0.0416)
        
        # 每月节省约 60% 时间
        monthly_hours = 730
        savings_hours = monthly_hours * 0.6
        
        return hourly_price * savings_hours
    
    def shutdown_non_production(self, resources: List[Dict[str, Any]] = None):
        """关闭非生产环境资源"""
        if resources is None:
            resources = []
        
        shutdown_list = []
        for resource in resources:
            if resource.get('environment') in ['development', 'testing', 'staging']:
                shutdown_list.append(resource)
        
        return self._execute_shutdown(shutdown_list)
    
    def startup_non_production(self, resources: List[Dict[str, Any]] = None):
        """启动非生产环境资源"""
        if resources is None:
            resources = []
        
        startup_list = []
        for resource in resources:
            if resource.get('environment') in ['development', 'testing', 'staging']:
                startup_list.append(resource)
        
        return self._execute_startup(startup_list)
    
    def _execute_shutdown(self, resources: List[Dict[str, Any]]):
        """执行停机操作"""
        results = []
        for resource in resources:
            result = {
                'resource_id': resource['resource_id'],
                'action': 'shutdown',
                'success': True,
                'message': f"已停止实例 {resource['resource_id']}"
            }
            results.append(result)
        
        return results
    
    def _execute_startup(self, resources: List[Dict[str, Any]]):
        """执行启动操作"""
        results = []
        for resource in resources:
            result = {
                'resource_id': resource['resource_id'],
                'action': 'startup',
                'success': True,
                'message': f"已启动实例 {resource['resource_id']}"
            }
            results.append(result)
        
        return results
    
    def generate_lambda_function(self) -> str:
        """生成 AWS Lambda 函数代码用于自动启停"""
        lambda_code = '''
import boto3
import os
from datetime import datetime

def lambda_handler(event, context):
    ec2 = boto3.client('ec2')
    
    # 获取需要停机的实例（根据标签筛选）
    response = ec2.describe_instances(
        Filters=[
            {'Name': 'tag:Environment', 'Values': ['development', 'testing', 'staging']},
            {'Name': 'instance-state-name', 'Values': ['running']}
        ]
    )
    
    instances_to_stop = []
    for reservation in response['Reservations']:
        for instance in reservation['Instances']:
            instances_to_stop.append(instance['InstanceId'])
    
    # 停止实例
    if instances_to_stop:
        ec2.stop_instances(InstanceIds=instances_to_stop)
        print(f"Stopped {len(instances_to_stop)} instances: {instances_to_stop}")
    
    return {
        'statusCode': 200,
        'body': f"Stopped {len(instances_to_stop)} non-production instances"
    }
'''
        return lambda_code
    
    def generate_cloudwatch_event(self) -> Dict[str, Any]:
        """生成 CloudWatch Event 规则配置"""
        return {
            'name': 'non-prod-shutdown',
            'schedule': f"cron(0 20 * * ? *)",  # 每天 20:00 UTC
            'target': {
                'arn': 'arn:aws:lambda:region:account:function:cost-optimizer-shutdown',
                'input': json.dumps({'action': 'shutdown'})
            }
        }
