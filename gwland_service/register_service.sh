#!/bin/bash

# ========================================================
# [설정] 서비스 이름 및 파이썬 파일명
# ========================================================
ServiceName="gwland_logger"
TargetPythonFile="data_logger.py"  # 실제 파이썬 파일명으로 수정하세요!
# ========================================================

# 현재 스크립트가 있는 폴더 (하위: service 폴더)
SERVICE_DIR="$(pwd)"

# 파이썬 파일이 있는 상위 폴더 (프로젝트 루트)
PROJECT_ROOT="$(dirname "$SERVICE_DIR")"

echo "========================================================"
echo " Service Name  : $ServiceName"
echo " Service Dir   : $SERVICE_DIR"
echo " Project Root  : $PROJECT_ROOT"
echo " Python File   : $TargetPythonFile"
echo "========================================================"

# 1. 파이썬 파일 실행 권한 부여
echo "[STEP 1] 파이썬 스크립트 권한 설정..."
if [ -f "$PROJECT_ROOT/$TargetPythonFile" ]; then
    chmod +x "$PROJECT_ROOT/$TargetPythonFile"
    echo "  -> OK: $TargetPythonFile 권한 부여 완료"
else
    echo "  -> ERROR: $PROJECT_ROOT 폴더에 $TargetPythonFile 이 없습니다!"
    echo "            파일명이 맞는지 확인해주세요."
    exit 1
fi

# 2. 실행 래퍼 스크립트(_script) 복사 및 경로 수정
echo "[STEP 2] 실행 스크립트(/etc/${ServiceName}_script) 생성..."

# 스크립트 파일이 실제로 존재하는지 확인
if [ ! -f "${SERVICE_DIR}/${ServiceName}_script" ]; then
    echo "  -> ERROR: ${ServiceName}_script 파일이 현재 폴더에 없습니다."
    exit 1
fi

# PROJECT_ROOT_PATH_PLACEHOLDER 를 실제 상위 경로($PROJECT_ROOT)로 변경해서 복사
sed "s#PROJECT_ROOT_PATH_PLACEHOLDER#$PROJECT_ROOT#" "${SERVICE_DIR}/${ServiceName}_script" > "/tmp/${ServiceName}_script_tmp"

# 파이썬 파일명도 스크립트 안에 적용 (유연성을 위해)
sed -i "s#PYTHON_FILE_PLACEHOLDER#$TargetPythonFile#" "/tmp/${ServiceName}_script_tmp"

sudo cp "/tmp/${ServiceName}_script_tmp" "/etc/${ServiceName}_script"
sudo chmod 775 /etc/${ServiceName}_script
rm "/tmp/${ServiceName}_script_tmp"
echo "  -> OK: 스크립트 복사 완료"

# 3. init.d 서비스 파일 복사
echo "[STEP 3] init.d 서비스 파일 등록..."
if [ ! -f "${SERVICE_DIR}/$ServiceName" ]; then
    echo "  -> ERROR: init.d용 $ServiceName 파일이 없습니다."
    exit 1
fi

sudo cp "${SERVICE_DIR}/$ServiceName" /etc/init.d/
sudo chmod 775 /etc/init.d/"$ServiceName"

# 4. 서비스 등록 및 재시작
echo "[STEP 4] 서비스 등록 및 시작..."
sudo update-rc.d -f $ServiceName remove > /dev/null 2>&1
sudo update-rc.d $ServiceName defaults
sudo service $ServiceName stop > /dev/null 2>&1
sudo service $ServiceName start

echo "========================================================"
echo " [SUCCESS] $ServiceName 서비스가 시작되었습니다."
echo " 로그 확인: tail -f /tmp/${ServiceName}.log"
echo "========================================================"


# #!/bin/bash

# # 서비스 이름 설정 (여기만 바꾸면 나머지는 알아서 적용됨)
# ServiceName=gwland_logger
# TargetPythonFile="data_logger.py"

# SERVICE_DIR="$(pwd)"
# PROJECT_ROOT="$(dirname "$SERVICE_DIR")"

# echo "[INFO] 프로젝트 루트: $PROJECT_ROOT"
# echo "[INFO] 서비스 스크립트 위치: $SERVICE_DIR"

# # 1. 실행 권한 부여
# echo "[STEP 1] 스크립트 실행 권한을 설정합니다..."
# chmod +x "$SERVICE_DIR/$TargetPythonFile"
# # 혹시 로봇 상태 체크 스크립트도 쓴다면 아래 주석 해제
# # chmod +x "$SERVICE_DIR/check_robot_status.py"

# # 2. 메인 서비스 스크립트(/etc/indy_logger_script)를 준비하고 복사
# echo "[STEP 2] 서비스 스크립트를 시스템에 복사합니다..."
# # 경로 치환 후 복사
# sed "s#PROJECT_ROOT_PATH_PLACEHOLDER#$SERVICE_DIR#" "${SERVICE_DIR}/${ServiceName}_script" > "/tmp/${ServiceName}_script_modified"
# sudo cp "/tmp/${ServiceName}_script_modified" "/etc/${ServiceName}_script"
# rm "/tmp/${ServiceName}_script_modified"

# # 3. init.d 서비스 파일 복사
# echo "[STEP 3] init.d 파일을 복사하고 권한을 설정합니다..."
# sudo cp "${SERVICE_DIR}/$ServiceName" /etc/init.d/
# sudo chmod 775 /etc/init.d/"$ServiceName"
# sudo chmod 775 /etc/"${ServiceName}_script"

# # 4. 서비스 등록 및 재시작
# echo "[STEP 4] 서비스를 시스템에 등록하고 시작합니다..."
# sudo update-rc.d -f $ServiceName remove
# sudo update-rc.d $ServiceName defaults
# sudo service $ServiceName stop
# sudo service $ServiceName start

# echo "[SUCCESS] $ServiceName 서비스 등록 완료!"