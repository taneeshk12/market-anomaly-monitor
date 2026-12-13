resource "aws_db_subnet_group" "main" {
  name       = var.name
  subnet_ids = aws_subnet.private[*].id
}

resource "aws_db_instance" "main" {
  identifier     = var.name
  engine         = "postgres"
  engine_version = "16"
  instance_class = "db.t4g.micro" # the smallest

  allocated_storage = 20 # GB, the minimum
  storage_type      = "gp3"
  storage_encrypted = true

  db_name  = "market"
  username = "mam"
  # AWS creates the password and keeps it in Secrets Manager, so it never appears in Terraform's files.
  manage_master_user_password = true

  db_subnet_group_name   = aws_db_subnet_group.main.name
  vpc_security_group_ids = [aws_security_group.database.id]
  publicly_accessible    = false

  # All data can be downloaded again, so `terraform destroy` may delete it without a final copy.
  backup_retention_period = 1
  skip_final_snapshot     = true
  apply_immediately       = true
}
