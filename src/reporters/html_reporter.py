"""
HTML Reporter - 生成 HTML 格式的成本优化报告
"""
import json
from typing import Dict, Any, List
from datetime import datetime
from jinja2 import Template

class HTMLReporter:
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.template = self._get_default_template()
    
    def generate(self, data: Dict[str, Any]) -> str:
        """生成 HTML 报告"""
        report_html = self.template.render(
            title="云成本优化报告",
            generated_at=data['generated_at'],
            period=data['period'],
            summary=data['summary'],
            findings=data['findings']
        )
        
        # 保存文件
        output_path = f"reports/cost_optimization_report_{datetime.now().strftime('%Y%m%d')}.html"
        import os
        os.makedirs('reports', exist_ok=True)
        
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(report_html)
        
        return output_path
    
    def _get_default_template(self) -> Template:
        """获取默认 HTML 模板"""
        template_str = """
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{{ title }}</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            background: #f5f7fa;
            color: #333;
            line-height: 1.6;
        }
        .container {
            max-width: 1200px;
            margin: 0 auto;
            padding: 40px 20px;
        }
        .header {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 40px;
            border-radius: 16px;
            margin-bottom: 30px;
            box-shadow: 0 10px 40px rgba(0,0,0,0.1);
        }
        .header h1 {
            font-size: 2.5em;
            margin-bottom: 10px;
        }
        .header .meta {
            opacity: 0.9;
            font-size: 0.95em;
        }
        .summary-cards {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
            gap: 20px;
            margin-bottom: 30px;
        }
        .card {
            background: white;
            padding: 30px;
            border-radius: 12px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.05);
            transition: transform 0.2s;
        }
        .card:hover {
            transform: translateY(-2px);
        }
        .card .label {
            color: #666;
            font-size: 0.9em;
            text-transform: uppercase;
            letter-spacing: 1px;
            margin-bottom: 10px;
        }
        .card .value {
            font-size: 2.5em;
            font-weight: bold;
            color: #667eea;
        }
        .card .unit {
            font-size: 0.5em;
            color: #999;
            margin-left: 5px;
        }
        .findings-section {
            background: white;
            padding: 30px;
            border-radius: 12px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.05);
        }
        .findings-section h2 {
            margin-bottom: 20px;
            color: #333;
        }
        table {
            width: 100%;
            border-collapse: collapse;
        }
        th, td {
            padding: 15px;
            text-align: left;
            border-bottom: 1px solid #eee;
        }
        th {
            background: #f8f9fa;
            font-weight: 600;
            color: #555;
            font-size: 0.85em;
            text-transform: uppercase;
            letter-spacing: 0.5px;
        }
        tr:hover {
            background: #f8f9fa;
        }
        .badge {
            display: inline-block;
            padding: 4px 12px;
            border-radius: 20px;
            font-size: 0.85em;
            font-weight: 500;
        }
        .badge-high { background: #fee; color: #c33; }
        .badge-medium { background: #ffeaa7; color: #856404; }
        .badge-low { background: #d4edda; color: #155724; }
        .savings {
            color: #28a745;
            font-weight: bold;
        }
        .footer {
            text-align: center;
            padding: 40px;
            color: #999;
            font-size: 0.9em;
        }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>☁️ 云成本优化报告</h1>
            <div class="meta">
                生成时间: {{ generated_at }} | 
                统计周期: {{ period.start }} 至 {{ period.end }}
            </div>
        </div>
        
        <div class="summary-cards">
            <div class="card">
                <div class="label">分析资源总数</div>
                <div class="value">{{ summary.total_resources_analyzed }}</div>
            </div>
            <div class="card">
                <div class="label">优化机会</div>
                <div class="value">{{ summary.optimization_opportunities }}</div>
            </div>
            <div class="card">
                <div class="label">预估月度节省</div>
                <div class="value">${{ "%.2f"|format(summary.total_estimated_savings) }}<span class="unit">/月</span></div>
            </div>
            <div class="card">
                <div class="label">预估年度节省</div>
                <div class="value">${{ "%.2f"|format(summary.total_estimated_savings * 12) }}<span class="unit">/年</span></div>
            </div>
        </div>
        
        <div class="findings-section">
            <h2>📊 详细优化建议</h2>
            <table>
                <thead>
                    <tr>
                        <th>资源 ID</th>
                        <th>类型</th>
                        <th>平台</th>
                        <th>发现问题</th>
                        <th>严重等级</th>
                        <th>建议操作</th>
                        <th>预估节省</th>
                    </tr>
                </thead>
                <tbody>
                    {% for finding in findings %}
                    <tr>
                        <td><code>{{ finding.resource_id }}</code></td>
                        <td>{{ finding.resource_type }}</td>
                        <td>{{ finding.platform }}</td>
                        <td>{{ finding.finding_type }}</td>
                        <td>
                            <span class="badge badge-{{ finding.severity }}">
                                {{ finding.severity }}
                            </span>
                        </td>
                        <td>{{ finding.action }}</td>
                        <td class="savings">${{ "%.2f"|format(finding.estimated_savings) }}/月</td>
                    </tr>
                    {% endfor %}
                </tbody>
            </table>
        </div>
        
        <div class="footer">
            <p>由 Cloud Cost Optimizer Agent 自动生成</p>
            <p>建议定期审查并执行优化操作以持续降低成本</p>
        </div>
    </div>
</body>
</html>
"""
        return Template(template_str)
