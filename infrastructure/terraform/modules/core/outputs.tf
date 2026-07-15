output "document_bucket_name" { value = aws_s3_bucket.documents.id }
output "dynamodb_table_name" { value = aws_dynamodb_table.state.name }
output "ecr_repository_url" { value = aws_ecr_repository.app.repository_url }
output "ecs_cluster_name" { value = aws_ecs_cluster.app.name }
output "kendra_index_id" { value = aws_kendra_index.main.id }
output "kendra_data_source_id" { value = aws_kendra_data_source.s3.data_source_id }
output "ecs_task_role_arn" { value = aws_iam_role.ecs_task.arn }
