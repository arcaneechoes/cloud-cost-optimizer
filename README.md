# Cloud Cost Optimizer Agent

智能云成本优化与资源治理 Agent，支持 AWS、阿里云、GCP 多云平台。

## 核心功能

- **实时监控**: 连接云厂商 Billing API 和监控 API，收集资源使用数据
- **异常检测**: AI 驱动的模式识别，发现闲置资源和过度配置
- **智能建议**: 自动计算降配方案，预估节省金额
- **自动化执行**: 非生产环境自动启停，生产环境生成 Terraform PR
- **成本报告**: 月度成本优化报告，展示节省金额和操作记录

## 支持的云平台

- AWS (CloudWatch, Cost Explorer)
- 阿里云 (CloudMonitor, 费用中心)
- GCP (Cloud Monitoring, Billing API)

## 快速开始

```bash
# 安装依赖
pip install -r requirements.txt

# 配置云凭据
cp config/config.example.yaml config/config.yaml
# 编辑 config/config.yaml 添加你的云凭据

# 运行 Agent
python src/main.py
```

## 项目结构

```
cloud-cost-optimizer/
├── src/                    # 核心代码
│   ├── collectors/         # 数据收集器
│   ├── analyzers/          # 分析引擎
│   ├── optimizers/         # 优化策略
│   ├── executors/          # 执行器
│   └── reporters/          # 报告生成
├── config/                 # 配置文件
├── tests/                  # 单元测试
├── docs/                   # 文档
└── .github/workflows/      # CI/CD
```

## License

MIT
