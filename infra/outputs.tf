output "repository_url" {
  description = "Where to push the image"
  value       = aws_ecr_repository.main.repository_url
}

output "cluster" {
  value = aws_ecs_cluster.main.name
}

output "task_definition" {
  value = aws_ecs_task_definition.daily.arn
}

output "log_group" {
  value = aws_cloudwatch_log_group.daily.name
}

output "network_configuration" {
  description = "Network settings for starting the task by hand"
  value = jsonencode({
    awsvpcConfiguration = {
      subnets        = aws_subnet.public[*].id
      securityGroups = [aws_security_group.task.id]
      assignPublicIp = "ENABLED"
    }
  })
}

output "alerts_topic" {
  value = aws_sns_topic.alerts.arn
}

output "deploy_role_arn" {
  description = "Set as the variable AWS_DEPLOY_ROLE_ARN of the GitHub environment \"aws\""
  value       = aws_iam_role.deploy.arn
}

output "snapshot_url" {
  description = "Public folder of the dashboard snapshot: set as SNAPSHOT_URL on Streamlit Community Cloud."
  value       = "https://${aws_s3_bucket.snapshot.bucket_regional_domain_name}/snapshot/"
}
