"""
阿里云 Resource Data Collector
"""
from typing import List, Dict, Any
from aliyunsdkcore.client import AcsClient
from aliyunsdkecs.request.v20140526.DescribeInstancesRequest import DescribeInstancesRequest
from aliyunsdkecs.request.v20140526.DescribeDisksRequest import DescribeDisksRequest
from aliyunsdkcms.request.v20170301.DescribeMetricListRequest import DescribeMetricListRequest
import json

from src.collectors.base_collector import BaseCollector

class AliyunCollector(BaseCollector):
    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.client = AcsClient(
            config.get('access_key_id'),
            config.get('access_key_secret'),
            config.get('region', 'cn-hangzhou')
        )
        
    def collect(self, days: int = 30) -> List[Dict[str, Any]]:
        """收集阿里云资源数据"""
        resources = []
        
        # 收集 ECS 实例
        ecs_instances = self._collect_ecs_instances()
        resources.extend(ecs_instances)
        
        # 收集磁盘
        disks = self._collect_disks()
        resources.extend(disks)
        
        return resources
    
    def _collect_ecs_instances(self) -> List[Dict[str, Any]]:
        """收集 ECS 实例数据"""
        instances = []
        
        request = DescribeInstancesRequest()
        request.set_PageSize(100)
        
        response = self.client.do_action_with_exception(request)
        data = json.loads(response)
        
        for instance in data.get('Instances', {}).get('Instance', []):
            if instance['Status'] == 'Running':
                instance_data = {
                    'resource_id': instance['InstanceId'],
                    'resource_type': 'ecs',
                    'instance_type': instance['InstanceType'],
                    'platform': 'aliyun',
                    'cpu': instance['Cpu'],
                    'memory': instance['Memory'],
                    'creation_time': instance['CreationTime'],
                    'tags': {tag['TagKey']: tag['TagValue'] for tag in instance.get('Tags', {}).get('Tag', [])},
                    'environment': self._get_environment(instance.get('Tags', {}).get('Tag', [])),
                    'metrics': self._get_ecs_metrics(instance['InstanceId'])
                }
                instances.append(instance_data)
        
        return instances
    
    def _collect_disks(self) -> List[Dict[str, Any]]:
        """收集磁盘数据"""
        disks = []
        
        request = DescribeDisksRequest()
        request.set_PageSize(100)
        
        response = self.client.do_action_with_exception(request)
        data = json.loads(response)
        
        for disk in data.get('Disks', {}).get('Disk', []):
            disk_data = {
                'resource_id': disk['DiskId'],
                'resource_type': 'disk',
                'size_gb': disk['Size'],
                'category': disk['Category'],
                'platform': 'aliyun',
                'type': disk['Type'],
                'attached': disk['Status'] == 'In_use',
                'tags': {tag['TagKey']: tag['TagValue'] for tag in disk.get('Tags', {}).get('Tag', [])}
            }
            disks.append(disk_data)
        
        return disks
    
    def _get_ecs_metrics(self, instance_id: str) -> Dict[str, Any]:
        """获取 ECS 指标数据"""
        metrics = {}
        
        # CPU 使用率
        request = DescribeMetricListRequest()
        request.set_Namespace('acs_ecs_dashboard')
        request.set_MetricName('CPUUtilization')
        request.set_Dimensions(f"[{{'instanceId':'{instance_id}'}}]")
        request.set_StartTime(self._get_time_range(30)[0].isoformat())
        request.set_EndTime(self._get_time_range(30)[1].isoformat())
        
        try:
            response = self.client.do_action_with_exception(request)
            data = json.loads(response)
            
            if data.get('Datapoints'):
                datapoints = json.loads(data['Datapoints'])
                cpu_values = [dp['Average'] for dp in datapoints]
                metrics['cpu'] = {
                    'average': sum(cpu_values) / len(cpu_values),
                    'maximum': max(cpu_values),
                    'minimum': min(cpu_values)
                }
        except Exception as e:
            print(f"获取指标失败: {e}")
        
        return metrics
    
    def _get_environment(self, tags: List[Dict]) -> str:
        """从标签获取环境类型"""
        tag_dict = {tag['TagKey']: tag['TagValue'] for tag in tags}
        env = tag_dict.get('Environment', '').lower()
        
        if env in ['prod', 'production']:
            return 'production'
        elif env in ['dev', 'development']:
            return 'development'
        elif env in ['test', 'testing', 'staging']:
            return 'testing'
        else:
            return 'unknown'
    
    def get_resource_list(self) -> List[Dict[str, Any]]:
        return self.collect()
    
    def get_metrics(self, resource_id: str, metric_type: str, days: int = 30) -> List[Dict[str, Any]]:
        pass
