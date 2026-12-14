# Two ways to notice a problem, both sent to the same topic:
#   1. A run stopped with an error, or its container could not start: message within moments.
#   2. No run finished for 26 hours, for whatever reason (schedule off, task hanging, ...): alarm.

resource "aws_sns_topic" "alerts" {
  name = "${var.name}-alerts"
}

resource "aws_sns_topic_subscription" "email" {
  count     = var.alert_email == null ? 0 : 1
  topic_arn = aws_sns_topic.alerts.arn
  protocol  = "email" # AWS sends a confirmation link first; nothing arrives until it is clicked
  endpoint  = var.alert_email
}

data "aws_iam_policy_document" "publish_alerts" {
  statement {
    actions   = ["sns:Publish"]
    resources = [aws_sns_topic.alerts.arn]
    principals {
      type        = "Service"
      identifiers = ["events.amazonaws.com", "cloudwatch.amazonaws.com"]
    }
    condition {
      test     = "StringEquals"
      variable = "aws:SourceAccount"
      values   = [data.aws_caller_identity.current.account_id]
    }
  }
}

resource "aws_sns_topic_policy" "alerts" {
  arn    = aws_sns_topic.alerts.arn
  policy = data.aws_iam_policy_document.publish_alerts.json
}

# 1. The run failed

resource "aws_cloudwatch_event_rule" "failed" {
  name        = "${var.name}-failed"
  description = "The daily task stopped without success"
  event_pattern = jsonencode({
    source      = ["aws.ecs"]
    detail-type = ["ECS Task State Change"]
    detail = {
      clusterArn = [aws_ecs_cluster.main.arn]
      lastStatus = ["STOPPED"]
      "$or" = [
        { containers = { exitCode = [{ anything-but = [0] }] } },
        { stopCode = ["TaskFailedToStart"] }, # then there is no exit code at all
      ]
    }
  })
}

resource "aws_cloudwatch_event_target" "failed" {
  rule = aws_cloudwatch_event_rule.failed.name
  arn  = aws_sns_topic.alerts.arn

  input_transformer {
    input_paths = {
      code = "$.detail.stopCode" # not stoppedReason: it can contain quotes, which EventBridge does not escape
      task = "$.detail.taskArn"
      time = "$.time"
    }
    input_template = "\"The daily run failed at <time>. Stop code: <code>. Log group: ${aws_cloudwatch_log_group.daily.name}. Task: <task>\""
  }
}

# 2. No run finished

resource "aws_cloudwatch_log_metric_filter" "finished" {
  name           = "${var.name}-finished"
  log_group_name = aws_cloudwatch_log_group.daily.name
  pattern        = "\"== done\"" # the last line of scripts/daily.sh, printed only after every step succeeded

  metric_transformation {
    namespace = var.name
    name      = "FinishedRuns"
    value     = "1"
  }
}

resource "aws_cloudwatch_metric_alarm" "no_finished_run" {
  alarm_name          = "${var.name}-no-finished-run"
  alarm_description   = "No daily run finished in the last 26 hours"
  namespace           = var.name
  metric_name         = "FinishedRuns"
  statistic           = "Sum"
  comparison_operator = "LessThanThreshold"
  threshold           = 1
  period              = 3600
  evaluation_periods  = 26 # a day plus some slack, because runs do not take exactly the same time
  datapoints_to_alarm = 26
  treat_missing_data  = "breaching" # silence is the problem we are looking for
  alarm_actions       = [aws_sns_topic.alerts.arn]
  ok_actions          = [aws_sns_topic.alerts.arn]
}
