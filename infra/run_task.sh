#!/bin/sh
# Start the daily task once, wait for it, show its log and exit with its exit code.
#   ./run_task.sh             normal daily run
#   ./run_task.sh --backfill  first run on an empty database
# AWS is the AWS CLI command; the Makefile replaces it to talk to the local emulator.
set -eu
cd "$(dirname "$0")"
AWS="${AWS:-aws}"
CLUSTER=$(terraform output -raw cluster)
COMMAND='"scripts/daily.sh"'
for arg in "$@"; do COMMAND="$COMMAND, \"$arg\""; done

TASK=$($AWS ecs run-task --cluster "$CLUSTER" --launch-type FARGATE \
  --task-definition "$(terraform output -raw task_definition)" \
  --network-configuration "$(terraform output -raw network_configuration)" \
  --overrides "{\"containerOverrides\": [{\"name\": \"daily\", \"command\": [$COMMAND]}]}" \
  --query 'tasks[0].taskArn' --output text)
echo "Started $TASK"

# `aws ecs wait tasks-stopped` gives up after 10 minutes; a first run can take longer.
while [ "$($AWS ecs describe-tasks --cluster "$CLUSTER" --tasks "$TASK" --query 'tasks[0].lastStatus' --output text)" != "STOPPED" ]; do
  sleep 10
done

$AWS logs get-log-events --log-group-name "$(terraform output -raw log_group)" \
  --log-stream-name "run/daily/${TASK##*/}" --start-from-head --query 'events[].message' --output text | tr '\t' '\n' || true
$AWS ecs describe-tasks --cluster "$CLUSTER" --tasks "$TASK" \
  --query 'tasks[0].{stopped: stoppedReason, exitCode: containers[0].exitCode}' --output table
CODE=$($AWS ecs describe-tasks --cluster "$CLUSTER" --tasks "$TASK" --query 'tasks[0].containers[0].exitCode' --output text)
[ "$CODE" = "0" ]
