"""
Cloud Cost Optimizer Agent - 核心逻辑
"""
import logging
from typing import List, Dict, Any
from dataclasses import dataclass
from datetime import datetime, timedelta

from src.collectors.aws_collector import AWSCollector
from src.collectors.aliyun_collector import AliyunCollector
from src.collectors.gcp_collector import GCPCollector
from src.analyzers.usage_analyzer import UsageAnalyzer
from src.analyzers.waste_detector import WasteDetector
from src.optimizers.right_sizing import RightSizingOptimizer
from src.optimizers.schedule_optimizer import ScheduleOptimizer
from src.executors.terraform_executor import TerraformExecutor
from src.executors.direct_executor import DirectExecutor
from src.reporters.html_reporter import HTMLReporter
from src.reporters.json_reporter import JSONReporter

logger = logging.getLogger(__name__)

@dataclass
class OptimizationResult:
    action: str
    resource_id: str
    success: bool
    message: str
    savings: float

class CostOptimizerAgent:
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.collectors = self._init_collectors()
        self.analyzer = UsageAnalyzer(config)
        self.waste_detector = WasteDetector(config)
        self.optimizers = self._init_optimizers()
        self.executors = self._init_executors()
        self.reporters = self._init_reporters()
        
    def _init_collectors(self):
        collectors = {}
        if self.config.get('aws', {}).get('enabled'):
            collectors['aws'] = AWSCollector(self.config['aws'])
        if self.config.get('aliyun', {}).get('enabled'):
            collectors['aliyun'] = AliyunCollector(self.config['aliyun'])
        if self.config.get('gcp', {}).get('enabled'):
            collectors['gcp'] = GCPCollector(self.config['gcp'])
        return collectors
    
    def _init_optimizers(self):
        return {
            'right_sizing': RightSizingOptimizer(self.config),
            'schedule': ScheduleOptimizer(self.config)
        }
    
    def _init_executors(self):
        return {
            'terraform': TerraformExecutor(self.config),
            'direct': DirectExecutor(self.config)
        }
    
    def _init_reporters(self):
        return {
            'html': HTMLReporter(self.config),
            'json': JSONReporter(self.config)
        }
    
    def collect_data(self, days: int = 30):
        """收集所有云平台的资源数据"""
        all_data = {}
        for name, collector in self.collectors.items():
            logger.info(f"正在收集 {name} 数据...")
            try:
                data = collector.collect(days=days)
                all_data[name] = data
                logger.info(f"{name} 数据收集完成: {len(data)} 条记录")
            except Exception as e:
                logger.error(f"{name} 数据收集失败: {e}")
        return all_data
    
    def analyze(self) -> List[Dict[str, Any]]:
        """分析资源使用模式，识别优化机会"""
        data = self.collect_data()
        findings = []
        
        for platform, platform_data in data.items():
            # 使用率分析
            usage_findings = self.analyzer.analyze(platform_data)
            
            # 浪费检测
            waste_findings = self.waste_detector.detect(platform_data)
            
            # 合并结果
            for finding in usage_findings + waste_findings:
                finding['platform'] = platform
                findings.append(finding)
        
        return findings
    
    def optimize(self, dry_run: bool = True) -> List[OptimizationResult]:
        """执行优化操作"""
        findings = self.analyze()
        results = []
        
        for finding in findings:
            # 根据环境选择执行器
            if finding.get('environment') == 'production':
                executor = self.executors['terraform']
            else:
                executor = self.executors['direct']
            
            # 执行优化
            try:
                result = executor.execute(finding, dry_run=dry_run)
                results.append(result)
            except Exception as e:
                logger.error(f"优化执行失败 {finding['resource_id']}: {e}")
                results.append(OptimizationResult(
                    action=finding['action'],
                    resource_id=finding['resource_id'],
                    success=False,
                    message=str(e),
                    savings=0
                ))
        
        return results
    
    def generate_report(self, output_format: str = 'html') -> str:
        """生成成本优化报告"""
        findings = self.analyze()
        
        # 计算总节省
        total_savings = sum(f.get('estimated_savings', 0) for f in findings)
        
        report_data = {
            'generated_at': datetime.now().isoformat(),
            'period': {
                'start': (datetime.now() - timedelta(days=30)).isoformat(),
                'end': datetime.now().isoformat()
            },
            'summary': {
                'total_resources_analyzed': len(findings),
                'optimization_opportunities': len([f for f in findings if f.get('action')]),
                'total_estimated_savings': total_savings
            },
            'findings': findings
        }
        
        reporter = self.reporters.get(output_format, self.reporters['html'])
        return reporter.generate(report_data)
    
    def start_scheduler(self):
        """启动定时任务调度器"""
        import schedule
        import time
        
        # 配置定时任务
        schedule_config = self.config.get('schedule', {})
        
        # 每日数据收集
        if schedule_config.get('daily_collection'):
            schedule.every().day.at("02:00").do(self.collect_data)
        
        # 每周分析
        if schedule_config.get('weekly_analysis'):
            schedule.every().monday.at("09:00").do(self.analyze)
        
        # 非生产环境夜间停机
        if schedule_config.get('night_shutdown'):
            shutdown_time = schedule_config['night_shutdown']['time']
            startup_time = schedule_config['night_shutdown']['startup_time']
            schedule.every().day.at(shutdown_time).do(self._night_shutdown)
            schedule.every().day.at(startup_time).do(self._night_startup)
        
        # 月度报告
        if schedule_config.get('monthly_report'):
            schedule.every().month.at("09:00").do(self.generate_report)
        
        logger.info("调度器已启动")
        while True:
            schedule.run_pending()
            time.sleep(60)
    
    def _night_shutdown(self):
        """夜间停机"""
        logger.info("执行夜间停机...")
        optimizer = self.optimizers['schedule']
        optimizer.shutdown_non_production()
    
    def _night_startup(self):
        """早间启动"""
        logger.info("执行早间启动...")
        optimizer = self.optimizers['schedule']
        optimizer.startup_non_production()
