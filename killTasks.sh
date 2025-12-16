#!/bin/bash

echo "Terminating the data_logger process..."

# 1. 프로세스 ID(PID) 찾기
# 'data_logger.py'가 포함된 프로세스를 찾고, grep 명령어 자체는 제외합니다.
PID=$(ps -ef | grep "data_logger.py" | grep -v grep | awk '{print $2}')

# 2. PID가 존재하는지 확인
if [ -z "$PID" ]; then
  echo "The process 'data_logger.py' is not running."
else
  # 3. 프로세스 강제 종료
  # PID가 여러 개일 경우를 대비해 xargs를 사용하여 안전하게 종료합니다.
  echo "$PID" | xargs kill -9
  echo "Process with PID $PID has been terminated."
fi