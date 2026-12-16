# Public snapshot for the dashboard on Streamlit Community Cloud (app/snapshot.py).
# Only the objects under snapshot/ can be read by anyone; nothing can be listed or written from outside.
# The database stays private: the public dashboard reads these files, not the database.

resource "aws_s3_bucket" "snapshot" {
  bucket        = "${var.name}-snapshot-${data.aws_caller_identity.current.account_id}"
  force_destroy = true # `terraform destroy` also deletes the files
}

resource "aws_s3_bucket_public_access_block" "snapshot" {
  bucket                  = aws_s3_bucket.snapshot.id
  block_public_acls       = true
  ignore_public_acls      = true
  block_public_policy     = false # the read policy below is public on purpose
  restrict_public_buckets = false
}

data "aws_iam_policy_document" "snapshot_public_read" {
  statement {
    sid       = "PublicReadSnapshotOnly"
    actions   = ["s3:GetObject"]
    resources = ["${aws_s3_bucket.snapshot.arn}/snapshot/*"]
    principals {
      type        = "*"
      identifiers = ["*"]
    }
  }
}

resource "aws_s3_bucket_policy" "snapshot" {
  bucket     = aws_s3_bucket.snapshot.id
  policy     = data.aws_iam_policy_document.snapshot_public_read.json
  depends_on = [aws_s3_bucket_public_access_block.snapshot]
}

# The role of the running code. Its only permission: write the snapshot files.

resource "aws_iam_role" "task" {
  name               = "${var.name}-task"
  assume_role_policy = data.aws_iam_policy_document.ecs_assume.json
}

data "aws_iam_policy_document" "write_snapshot" {
  statement {
    actions   = ["s3:PutObject"]
    resources = ["${aws_s3_bucket.snapshot.arn}/snapshot/*"]
  }
}

resource "aws_iam_role_policy" "write_snapshot" {
  name   = "write-snapshot"
  role   = aws_iam_role.task.id
  policy = data.aws_iam_policy_document.write_snapshot.json
}
