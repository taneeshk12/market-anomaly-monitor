#!/bin/sh
# The AWS CLI, talking to Floci only. Runs in a container, so it needs no installation and no real keys.
exec docker run --rm --network mam-floci -e AWS_ENDPOINT_URL=http://floci:4566 \
  -e AWS_ACCESS_KEY_ID=test -e AWS_SECRET_ACCESS_KEY=test -e AWS_REGION=eu-central-1 \
  amazon/aws-cli "$@"
