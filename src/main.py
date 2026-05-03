#!/usr/bin/env python3
"""
Cloud Cost Optimizer Agent - 主入口
"""
import click
from rich.console import Console
from rich.table import Table
from src.core.agent import CostOptimizerAgent
from src.config.loader import ConfigLoader

console = Console()

@click.group()
@click.option('--config', '-c', default='config/config.yaml', help='配置文件路径')
@click.pass_context
def cli(ctx, config):
    """云成本优化 Agent"""
    ctx.ensure_object(dict)
    ctx.obj['config'] = ConfigLoader.load(config)

@cli.command()
@click.pass_context
def collect(ctx):
    """收集云资源数据"""
    agent = CostOptimizerAgent(ctx.obj['config'])
    agent.collect_data()
    console.print("[green]数据收集完成[/green]")

@cli.command()
@click.pass_context
def analyze(ctx):
    """分析资源使用模式"""
    agent = CostOptimizerAgent(ctx.obj['config'])
    findings = agent.analyze()
    
    table = Table(title="资源优化建议")
    table.add_column("资源ID", style="cyan")
    table.add_column("类型", style="magenta")
    table.add_column("当前规格", style="yellow")
    table.add_column("建议规格", style="green")
    table.add_column("预估节省", style="red")
    
    for finding in findings:
        table.add_row(
            finding.resource_id,
            finding.resource_type,
            finding.current_spec,
            finding.recommended_spec,
            f"${finding.estimated_savings:.2f}/月"
        )
    
    console.print(table)

@cli.command()
@click.option('--dry-run', is_flag=True, help='模拟执行，不实际变更')
@click.pass_context
def optimize(ctx, dry_run):
    """执行优化操作"""
    agent = CostOptimizerAgent(ctx.obj['config'])
    results = agent.optimize(dry_run=dry_run)
    
    for result in results:
        status = "[green]成功[/green]" if result.success else "[red]失败[/red]"
        console.print(f"{result.action}: {status} - {result.message}")

@cli.command()
@click.pass_context
def report(ctx):
    """生成成本报告"""
    agent = CostOptimizerAgent(ctx.obj['config'])
    report_path = agent.generate_report()
    console.print(f"[green]报告已生成: {report_path}[/green]")

@cli.command()
@click.pass_context
def schedule(ctx):
    """启动定时任务调度器"""
    agent = CostOptimizerAgent(ctx.obj['config'])
    agent.start_scheduler()
    console.print("[green]调度器已启动[/green]")

if __name__ == '__main__':
    cli()
