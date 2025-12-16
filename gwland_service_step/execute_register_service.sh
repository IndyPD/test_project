# #!/bin/bash

# # 현재 스크립트가 위치한 경로를 절대 경로로 구합니다.
# SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"

# echo "=========== Registering Service ==========="
# echo "[INFO] 작업 디렉토리 이동: $SCRIPT_DIR"

# # 디렉토리 이동 (실패 시 종료)
# cd "$SCRIPT_DIR" || { echo "[FATAL] 디렉토리 이동 실패: $SCRIPT_DIR"; exit 1; }

# echo "[INFO] 실행 권한 부여 중..."
# # 현재 폴더의 모든 파일에 실행 권한(+x) 추가 (777 대신 +x 사용 권장)
# sudo chmod +x *

# # register_service.sh 파일이 있는지 확인 후 실행
# if [ -f "./register_service.sh" ]; then
#     echo "[INFO] ./register_service.sh 실행..."
#     sudo ./register_service.sh
# else
#     echo "[ERROR] 현재 위치에 'register_service.sh' 파일이 없습니다!"
#     exit 1
# fi

#!/bin/bash

# 현재 스크립트가 위치한 경로를 절대 경로로 구합니다.
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"

echo "=========== Registering Service ==========="
echo "[INFO] 작업 디렉토리 이동: $SCRIPT_DIR"

# 디렉토리 이동 (실패 시 종료)
cd "$SCRIPT_DIR" || { echo "[FATAL] 디렉토리 이동 실패: $SCRIPT_DIR"; exit 1; }

echo "[INFO] 현재 폴더 실행 권한 부여 중..."
# 현재 폴더의 모든 파일에 실행 권한(+x) 추가
sudo chmod +x *

echo "[INFO] 상위 폴더 스크립트 실행 권한 부여 중..."
# 상위 폴더로 이동하여 특정 스크립트들에 실행 권한 부여
sudo chmod +x ../run.sh ../update_ips.sh ../killTasks.sh

# register_service.sh 파일이 있는지 확인 후 실행
if [ -f "./register_service.sh" ]; then
    echo "[INFO] ./register_service.sh 실행..."
    sudo ./register_service.sh
else
    echo "[ERROR] 현재 위치에 'register_service.sh' 파일이 없습니다!"
    exit 1
fi