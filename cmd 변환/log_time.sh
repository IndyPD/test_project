#!/bin/bash

LOG_FILE_BASE_NAME="/home/user/dev/runtest/Release/Heartbeat/time_log.json"

while true; do
  current_time=$(date "+%Y-%m-%d %H:%M:%S")

  current_hour=$(date "+%Y-%m-%d_%H")
  LOG_FILE="${LOG_FILE_BASE_NAME}_${current_hour}.json"

  json_data="{\"timestamp\": \"$current_time\", \"status\": \"alive\"}"

  echo "$json_data" >> "$LOG_FILE"

  sleep 1
done