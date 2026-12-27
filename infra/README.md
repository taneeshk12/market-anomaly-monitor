# Infrastructure

Terraform files for running the daily job on AWS: a small network, PostgreSQL (RDS), an image registry (ECR), an
ECS Fargate task with its log, a daily schedule, failure alerts and a public S3 snapshot for the dashboard.

**Status:** running on real AWS since 2026-12-16, in eu-north-1 (Stockholm), on a Free plan account. Before that it
was tested in [Floci](https://github.com/floci-io/floci), a local AWS emulator.

## First real run (2026-12-16)

| What | Result |
|---|---|
| `terraform apply` | 36 resources created; later 6 more for the public snapshot |
| Image deploy from GitHub (OIDC) | Worked after one fix (below); image 122 MB in ECR |
| First run with full history (`./run_task.sh --backfill`) | About 3.5 minutes, exit code 0: 12,488 ECB rates, Binance 2020 to 2026, 40 of 40 dbt models and tests, 754 alerts |
| Normal daily run | Exit code 0, snapshot uploaded; public files readable, bucket listing and writing refused (403) |
| Schedule | The 18:00 schedule started a task by itself. It failed to start because the image had not been pushed yet |
| Failure alert | The event rule caught that failed start and published one message to SNS (no email subscribed yet) |
| Cost (2026-12-27) | $4.97 usage in 11 days, all from credits ($120 → $115.03); RDS is $4.80 of it; $0 billed |
| Scheduled runs (2026-12-17 to 2026-12-26) | 9 of 10 finished with `== done` and a new snapshot. On 2026-12-22 the ECB API timed out 5 times, the job exited with an error, the failure rule fired once and the alarm went to ALARM (23:29); the next day's run re-loaded the missed ECB days (10-day overlap) and the alarm returned to OK (2026-12-23 19:29) |
| Not seen yet | Email delivery (no address subscribed) |

What real AWS showed that the emulator could not:

- **One region on the Free plan.** A Free plan account can use only the region AWS assigned to it; every call
  elsewhere is refused by an AWS-managed service control policy, even for an administrator. This account's region is
  eu-north-1, set in the git-ignored `terraform.tfvars` (`region = "eu-north-1"`); the default stays eu-central-1.
- **GitHub's OIDC subject now contains IDs:** `repo:owner@owner-id/name@repo-id:environment:aws`. The deploy role
  first expected the old `repo:owner/name:...` form and refused the sign-in. Find the exact prefix with
  `gh api repos/OWNER/REPO/actions/oidc/customization/sub`.
- **A failed start is a real alert case:** a schedule that fires before any image exists produces
  `CannotPullContainerError` and `stopCode` `TaskFailedToStart`, which the rule in `alerts.tf` catches.

## Public snapshot

After detection, the task writes `alerts.csv`, `prices.csv` and `meta.json` to `s3://<bucket>/snapshot/`
([snapshot.tf](snapshot.tf), [app/snapshot.py](../app/snapshot.py)). Anyone can read those three objects; nothing
can be listed or written from outside. The task's own role may only write there. The public dashboard on Streamlit
Community Cloud reads them through `SNAPSHOT_URL` (`terraform output -raw snapshot_url`), set as an app secret.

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

1. Variable `AWS_DEPLOY_ROLE_ARN` = `terraform output -raw deploy_role_arn`, variable `AWS_REGION` = the region
   Terraform deployed to (`eu-north-1` for this account; `eu-central-1` if you keep the default).
2. Deployment branches: only `main`.

Until then the workflow runs and skips with a notice. Changes to the infrastructure itself are still applied by hand
with `terraform apply`.

Not tested: the emulator does not check tokens or IAM permissions, so the login and the push need real AWS.

## Decisions

- **No NAT gateway.** It would cost more than everything else together. The task has a public address instead, and
  its security group allows no incoming connections.
- **The database cannot be reached from the internet.** Only the task's security group may connect. The public
  dashboard reads a daily snapshot instead.
- **The password is created by AWS** and kept in Secrets Manager. It is not in the code, the image or the Terraform
  state.
- **`terraform destroy` really removes everything**, including images and the database without a final copy. All data
  can be downloaded again.
