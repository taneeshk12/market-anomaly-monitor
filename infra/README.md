# Infrastructure

Terraform files for running the daily job on AWS: a small network, PostgreSQL (RDS), an image registry (ECR), an
ECS Fargate task with its log, a daily schedule and failure alerts.

**Status:** tested only against [Floci](https://github.com/floci-io/floci), a local AWS emulator. Not deployed to real
AWS yet.

## Practise locally

Needs Docker and Terraform. No AWS account, no real keys, no cost.

```bash
make practice-up     # create everything in the emulator and push the image
make practice-run    # run the daily task on an empty database, history since June 2026
make practice-down   # remove everything
```

The Terraform files are the same for the emulator and for AWS. Only the address, the keys and the state differ
([floci/practice.sh](floci/practice.sh)).

The emulator does **not** show whether the security groups, the IAM permissions and the public address for the task
work, how long things take or what they cost. These need a real deployment.

Floci gets access to the Docker socket, because it starts real containers for the database, registry and task. That
means full control over Docker on the machine, so the version is pinned and its port is open only locally.

## Schedule and alerts

The task starts every day at 18:00 Frankfurt time, after the ECB rates (around 16:00) and the Binance files. A missed
day needs no repair: every run reloads the last 10 days. On a new database, run `./run_task.sh --backfill` once first.

| Problem | How it is noticed |
|---|---|
| The run stops with an error, or its container cannot start | ECS event, message at once |
| No run finishes for 26 hours, for whatever reason | CloudWatch alarm on the log line `== done` |

To get the messages by email, run `export TF_VAR_alert_email=...` before `terraform apply` and click the confirmation
link AWS sends. A new deployment starts with the second alarm on, until the first run has finished.

Tested in the emulator: the schedule started the task by itself, a failing run sent one message and a successful run
sent none. Not shown by the emulator:

- A real failed start. Floci leaves out the field `stopCode`, so this was tested with an imitated event.
- The alarm returning to OK after a run. The finished run was counted, but the alarm state did not change within the
  few minutes of the test. Its messages were tested by setting the state by hand.
- Email delivery.

## Deploying new images from GitHub

[.github/workflows/deploy.yml](../.github/workflows/deploy.yml) builds the image on an ARM runner after CI passed on
`main`, checks that it starts, and pushes it to ECR under the commit hash and as `latest`. The next daily run uses it.

GitHub stores **no AWS key**. For each run GitHub signs a short-lived token naming the repository and environment
(OpenID Connect), and AWS exchanges it for one hour of credentials for the role in [deploy.tf](deploy.tf). That role:

- is only for jobs of this repository that use the GitHub environment `aws`, so forks and pull requests get nothing;
- can only push images to this one ECR repository: no changes to the infrastructure, no database, no password.

Set up after `terraform apply` on real AWS (Settings → Environments → New environment `aws`):

1. Variable `AWS_DEPLOY_ROLE_ARN` = `terraform output -raw deploy_role_arn`, variable `AWS_REGION` = `eu-central-1`.
2. Deployment branches: only `main`.

Until then the workflow runs and skips with a notice. Changes to the infrastructure itself are still applied by hand
with `terraform apply`.

Not tested: the emulator does not check tokens or IAM permissions, so the login and the push need real AWS.

## Decisions

- **No NAT gateway.** It would cost more than everything else together. The task has a public address instead, and
  its security group allows no incoming connections.
- **The database cannot be reached from the internet.** Only the task's security group may connect.
- **The password is created by AWS** and kept in Secrets Manager. It is not in the code, the image or the Terraform
  state.
- **`terraform destroy` really removes everything**, including images and the database without a final copy. All data
  can be downloaded again.
