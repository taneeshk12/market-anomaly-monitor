#!/bin/bash
# Practise the deployment on this machine: practice.sh up | run [--backfill] | check | down
# Uses the same Terraform files as real AWS, with dummy keys, a local address and a separate state ("floci").
set -euo pipefail
cd "$(dirname "$0")/.."

export AWS_ENDPOINT_URL=http://localhost:4566 AWS_ACCESS_KEY_ID=test AWS_SECRET_ACCESS_KEY=test
export AWS_REGION=eu-central-1 AWS="$PWD/floci/aws.sh"
unset AWS_PROFILE AWS_SESSION_TOKEN
COMPOSE=(docker compose -f floci/docker-compose.yml)
export TF_VAR_start_date="${PRACTICE_START_DATE:-2026-06-01}" # a short history keeps practice runs quick

select_state() {
  terraform init -input=false >/dev/null
  terraform workspace select -or-create floci >/dev/null
}

case "${1:-}" in
up)
  docker image inspect market-anomaly-monitor >/dev/null || { echo "Run 'make image' first"; exit 1; }
  "${COMPOSE[@]}" up -d --wait
  select_state
  terraform apply -input=false -auto-approve
  REPO=$(terraform output -raw repository_url)
  "$AWS" ecr get-login-password | docker login --username AWS --password-stdin "${REPO%%/*}"
  docker tag market-anomaly-monitor "${REPO}:latest"
  docker push --quiet "${REPO}:latest"
  ;;
run)
  shift
  select_state
  ./run_task.sh "$@"
  ;;
check) # after `up`, the plan should want no changes
  select_state
  terraform plan -input=false -detailed-exitcode
  ;;
down)
  select_state
  REPO=$(terraform output -raw repository_url 2>/dev/null || true)
  terraform destroy -input=false -auto-approve
  docker rm --force floci-aws-ui >/dev/null 2>&1 || true # the web console, which Floci starts itself
  "${COMPOSE[@]}" down --volumes
  if [ -n "$REPO" ]; then
    docker logout "${REPO%%/*}" >/dev/null
    docker image rm "${REPO}:latest" >/dev/null || true
  fi
  ;;
*)
  sed -n 2p "$0"
  exit 2
  ;;
esac
