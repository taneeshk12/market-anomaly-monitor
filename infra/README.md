# Infrastructure

Terraform files for running the daily job on AWS: a small network, PostgreSQL (RDS), an image registry (ECR) and an
ECS Fargate task with its log.

**Status:** tested only against [Floci](https://github.com/floci-io/floci), a local AWS emulator. Not deployed to real
AWS yet. The daily schedule and the failure alarm are not built yet.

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

## Decisions

- **No NAT gateway.** It would cost more than everything else together. The task has a public address instead, and
  its security group allows no incoming connections.
- **The database cannot be reached from the internet.** Only the task's security group may connect.
- **The password is created by AWS** and kept in Secrets Manager. It is not in the code, the image or the Terraform
  state.
- **`terraform destroy` really removes everything**, including images and the database without a final copy. All data
  can be downloaded again.
