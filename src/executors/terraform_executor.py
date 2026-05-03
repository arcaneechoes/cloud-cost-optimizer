"""
Terraform Executor - 生产环境变更执行器
生成 Terraform 计划并提交 PR
"""
import os
import subprocess
from typing import Dict, Any, List
from datetime import datetime

class TerraformExecutor:
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.terraform_config = config.get('terraform', {
            'repo_path': './terraform',
            'backend_type': 's3',
            'approval_required': True
        })
    
    def execute(self, finding: Dict[str, Any], dry_run: bool = True) -> Dict[str, Any]:
        """执行 Terraform 变更"""
        try:
            # 生成 Terraform 代码
            terraform_code = self._generate_terraform(finding)
            
            # 写入文件
            file_path = self._write_terraform_file(finding, terraform_code)
            
            if dry_run:
                return {
                    'action': 'terraform_plan',
                    'resource_id': finding['resource_id'],
                    'success': True,
                    'message': f'已生成 Terraform 计划: {file_path}',
                    'file_path': file_path,
                    'terraform_code': terraform_code
                }
            
            # 实际执行需要审批流程
            if self.terraform_config['approval_required']:
                pr_url = self._create_pull_request(finding, file_path)
                return {
                    'action': 'terraform_pr',
                    'resource_id': finding['resource_id'],
                    'success': True,
                    'message': f'已创建 PR 等待审批: {pr_url}',
                    'pr_url': pr_url
                }
            
            # 直接执行
            result = self._run_terraform_apply(file_path)
            return {
                'action': 'terraform_apply',
                'resource_id': finding['resource_id'],
                'success': result['success'],
                'message': result['message']
            }
            
        except Exception as e:
            return {
                'action': 'terraform_plan',
                'resource_id': finding['resource_id'],
                'success': False,
                'message': str(e)
            }
    
    def _generate_terraform(self, finding: Dict[str, Any]) -> str:
        """生成 Terraform 代码"""
        resource_type = finding.get('resource_type')
        
        if resource_type in ['ec2', 'ecs', 'vm']:
            return self._generate_instance_terraform(finding)
        elif resource_type in ['ebs', 'disk']:
            return self._generate_volume_terraform(finding)
        else:
            return self._generate_generic_terraform(finding)
    
    def _generate_instance_terraform(self, finding: Dict[str, Any]) -> str:
        """生成实例变更 Terraform"""
        resource_id = finding['resource_id']
        recommended_spec = finding.get('recommended_spec', '')
        
        terraform = f"""# 成本优化变更: {resource_id}
# 生成时间: {datetime.now().isoformat()}

locals {{
  optimization_note = "自动生成的成本优化变更"
}}

# 实例规格变更
resource "aws_instance" "{resource_id.replace('-', '_')}" {{
  # 变更: 实例规格优化
  instance_type = "{recommended_spec}"
  
  tags = {{
    Name                 = "{resource_id}"
    OptimizedBy          = "cloud-cost-optimizer"
    OptimizationDate     = "{datetime.now().strftime('%Y-%m-%d')}"
    OriginalInstanceType = "{finding.get('current_spec', 'unknown')}"
    EstimatedSavings     = "${finding.get('estimated_savings', 0):.2f}/月"
  }}
}}
"""
        return terraform
    
    def _generate_volume_terraform(self, finding: Dict[str, Any]) -> str:
        """生成存储变更 Terraform"""
        resource_id = finding['resource_id']
        
        terraform = f"""# 成本优化变更: {resource_id}
# 生成时间: {datetime.now().isoformat()}

# 删除未挂载的 EBS 卷
# 注意: 执行前请确保已创建快照
resource "null_resource" "delete_volume_{resource_id.replace('-', '_')}" {{
  triggers = {{
    volume_id = "{resource_id}"
  }}
  
  provisioner "local-exec" {{
    command = <<-EOT
      # 创建快照
      aws ec2 create-snapshot --volume-id {resource_id} --description "Pre-deletion snapshot"
      
      # 等待快照完成
      sleep 60
      
      # 删除卷
      aws ec2 delete-volume --volume-id {resource_id}
    EOT
  }}
}}
"""
        return terraform
    
    def _generate_generic_terraform(self, finding: Dict[str, Any]) -> str:
        """生成通用 Terraform"""
        return f"""# 成本优化变更: {finding['resource_id']}
# 类型: {finding.get('finding_type', 'unknown')}
# 建议: {finding.get('recommendation', '无')}
"""
    
    def _write_terraform_file(self, finding: Dict[str, Any], terraform_code: str) -> str:
        """写入 Terraform 文件"""
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"cost_optimization_{finding['resource_id']}_{timestamp}.tf"
        
        repo_path = self.terraform_config['repo_path']
        file_path = os.path.join(repo_path, 'cost_optimizations', filename)
        
        # 确保目录存在
        os.makedirs(os.path.dirname(file_path), exist_ok=True)
        
        with open(file_path, 'w') as f:
            f.write(terraform_code)
        
        return file_path
    
    def _create_pull_request(self, finding: Dict[str, Any], file_path: str) -> str:
        """创建 Pull Request"""
        # 这里应该集成 GitHub/GitLab API
        # 简化实现
        return f"https://github.com/org/repo/pull/123"
    
    def _run_terraform_apply(self, file_path: str) -> Dict[str, Any]:
        """执行 Terraform Apply"""
        try:
            # 初始化
            subprocess.run(['terraform', 'init'], cwd=os.path.dirname(file_path), check=True)
            
            # 计划
            plan_result = subprocess.run(
                ['terraform', 'plan', '-out=tfplan'],
                cwd=os.path.dirname(file_path),
                capture_output=True,
                text=True
            )
            
            # 应用
            apply_result = subprocess.run(
                ['terraform', 'apply', 'tfplan'],
                cwd=os.path.dirname(file_path),
                capture_output=True,
                text=True
            )
            
            return {
                'success': apply_result.returncode == 0,
                'message': apply_result.stdout if apply_result.returncode == 0 else apply_result.stderr
            }
            
        except Exception as e:
            return {
                'success': False,
                'message': str(e)
            }
    
    def generate_module(self, findings: List[Dict[str, Any]]) -> str:
        """生成 Terraform 模块"""
        module_code = """# Cloud Cost Optimizer - Terraform Module
# 自动生成的成本优化配置

terraform {
  required_version = ">= 1.0"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }
}

locals {
  optimizations = {
"""
        
        for finding in findings:
            module_code += f"""    {finding['resource_id'].replace('-', '_')} = {{
      resource_id   = "{finding['resource_id']}"
      action        = "{finding.get('action', 'unknown')}"
      savings       = {finding.get('estimated_savings', 0)}
    }}
"""
        
        module_code += """  }
}

# 输出优化摘要
output "optimization_summary" {
  value = {
    total_resources = length(local.optimizations)
    total_savings   = sum([for k, v in local.optimizations : v.savings])
  }
}
"""
        
        return module_code
