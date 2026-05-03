"""
AWS Resource Data Collector
"""
import boto3
from typing import List, Dict, Any
from src.collectors.base_collector import BaseCollector

class AWSCollector(BaseCollector):
    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.session = boto3.Session(
            aws_access_key_id=config.get('access_key_id'),
            aws_secret_access_key=config.get('secret_access_key'),
            region_name=config.get('region', 'us-east-1')
        )
        self.ec2 = self.session.client('ec2')
        self.cloudwatch = self.session.client('cloudwatch')
        self.ce = self.session.client('ce')  # Cost Explorer
        
    def collect(self, days: int = 30) -> List[Dict[str, Any]]:
        """收集 AWS 资源数据"""
        resources = []
        
        # 收集 EC2 实例
        ec2_instances = self._collect_ec2_instances()
        resources.extend(ec2_instances)
        
        # 收集 EBS 卷
        ebs_volumes = self._collect_ebs_volumes()
        resources.extend(ebs_volumes)
        
        # 收集 RDS 实例
        rds_instances = self._collect_rds_instances()
        resources.extend(rds_instances)
        
        # 收集 ELB
        elbs = self._collect_elbs()
        resources.extend(elbs)
        
        return resources
    
    def _collect_ec2_instances(self) -> List[Dict[str, Any]]:
        """收集 EC2 实例数据"""
        instances = []
        response = self.ec2.describe_instances()
        
        for reservation in response['Reservations']:
            for instance in reservation['Instances']:
                if instance['State']['Name'] == 'running':
                    instance_data = {
                        'resource_id': instance['InstanceId'],
                        'resource_type': 'ec2',
                        'instance_type': instance['InstanceType'],
                        'platform': 'aws',
                        'launch_time': instance['LaunchTime'].isoformat(),
                        'tags': {tag['Key']: tag['Value'] for tag in instance.get('Tags', [])},
                        'environment': self._get_environment(instance.get('Tags', [])),
                        'metrics': self._get_ec2_metrics(instance['InstanceId'])
                    }
                    instances.append(instance_data)
        
        return instances
    
    def _collect_ebs_volumes(self) -> List[Dict[str, Any]]:
        """收集 EBS 卷数据"""
        volumes = []
        response = self.ec2.describe_volumes()
        
        for volume in response['Volumes']:
            volume_data = {
                'resource_id': volume['VolumeId'],
                'resource_type': 'ebs',
                'size_gb': volume['Size'],
                'volume_type': volume['VolumeType'],
                'platform': 'aws',
                'state': volume['State'],
                'attached': len(volume.get('Attachments', [])) > 0,
                'tags': {tag['Key']: tag['Value'] for tag in volume.get('Tags', [])},
                'environment': self._get_environment(volume.get('Tags', []))
            }
            volumes.append(volume_data)
        
        return volumes
    
    def _collect_rds_instances(self) -> List[Dict[str, Any]]:
        """收集 RDS 实例数据"""
        rds = self.session.client('rds')
        instances = []
        
        response = rds.describe_db_instances()
        for db in response['DBInstances']:
            db_data = {
                'resource_id': db['DBInstanceIdentifier'],
                'resource_type': 'rds',
                'instance_class': db['DBInstanceClass'],
                'engine': db['Engine'],
                'platform': 'aws',
                'allocated_storage': db['AllocatedStorage'],
                'tags': {tag['Key']: tag['Value'] for tag in db.get('TagList', [])},
                'environment': self._get_environment(db.get('TagList', []))
            }
            instances.append(db_data)
        
        return instances
    
    def _collect_elbs(self) -> List[Dict[str, Any]]:
        """收集负载均衡器数据"""
        elbv2 = self.session.client('elbv2')
        elbs = []
        
        response = elbv2.describe_load_balancers()
        for lb in response['LoadBalancers']:
            lb_data = {
                'resource_id': lb['LoadBalancerArn'],
                'resource_type': 'elb',
                'type': lb['Type'],
                'platform': 'aws',
                'scheme': lb['Scheme'],
                'tags': {}  # 需要额外调用 describe_tags
            }
            elbs.append(lb_data)
        
        return elbs
    
    def _get_ec2_metrics(self, instance_id: str) -> Dict[str, Any]:
        """获取 EC2 指标数据"""
        metrics = {}
        
        # CPU 使用率
        cpu_response = self.cloudwatch.get_metric_statistics(
            Namespace='AWS/EC2',
            MetricName='CPUUtilization',
            Dimensions=[{'Name': 'InstanceId', 'Value': instance_id}],
            StartTime=self._get_time_range(30)[0],
            EndTime=self._get_time_range(30)[1],
            Period=3600,
            Statistics=['Average', 'Maximum']
        )
        
        if cpu_response['Datapoints']:
            cpu_values = [dp['Average'] for dp in cpu_response['Datapoints']]
            metrics['cpu'] = {
                'average': sum(cpu_values) / len(cpu_values),
                'maximum': max(cpu_values),
                'minimum': min(cpu_values)
            }
        
        return metrics
    
    def _get_environment(self, tags: List[Dict]) -> str:
        """从标签获取环境类型"""
        tag_dict = {tag['Key']: tag['Value'] for tag in tags}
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
        # 实现指标获取逻辑
        pass
