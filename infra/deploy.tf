# GitHub Actions deploys new images without any stored AWS key. For each run, GitHub signs a short token that says
# which repository and environment the run belongs to (OIDC); AWS checks it and hands out credentials for one hour.

resource "aws_iam_openid_connect_provider" "github" {
  url            = "https://token.actions.githubusercontent.com"
  client_id_list = ["sts.amazonaws.com"]
}

data "aws_iam_policy_document" "github_assume" {
  statement {
    actions = ["sts:AssumeRoleWithWebIdentity"]
    principals {
      type        = "Federated"
      identifiers = [aws_iam_openid_connect_provider.github.arn]
    }
    condition {
      test     = "StringEquals"
      variable = "token.actions.githubusercontent.com:aud"
      values   = ["sts.amazonaws.com"]
    }
    # Only jobs of this repository that use the GitHub environment "aws". Other repositories, forks and pull
    # requests get nothing; who may use the environment is set in the repository settings. GitHub's subject holds the
    # owner's and repository's numeric IDs, so a renamed or re-created repository with the same name gets nothing either.
    condition {
      test     = "StringEquals"
      variable = "token.actions.githubusercontent.com:sub"
      values   = ["repo:${var.github_repository}:environment:aws"]
    }
  }
}

resource "aws_iam_role" "deploy" {
  name                 = "${var.name}-deploy"
  assume_role_policy   = data.aws_iam_policy_document.github_assume.json
  max_session_duration = 3600
}

# Push images to our one repository. It cannot change the infrastructure, read the database or its password.
data "aws_iam_policy_document" "push_image" {
  statement {
    actions   = ["ecr:GetAuthorizationToken"] # AWS allows no narrower resource for this one
    resources = ["*"]
  }
  statement {
    actions = [
      "ecr:BatchCheckLayerAvailability",
      "ecr:BatchGetImage",
      "ecr:CompleteLayerUpload",
      "ecr:GetDownloadUrlForLayer",
      "ecr:InitiateLayerUpload",
      "ecr:PutImage",
      "ecr:UploadLayerPart",
    ]
    resources = [aws_ecr_repository.main.arn]
  }
}

resource "aws_iam_role_policy" "push_image" {
  name   = "push-image"
  role   = aws_iam_role.deploy.id
  policy = data.aws_iam_policy_document.push_image.json
}
