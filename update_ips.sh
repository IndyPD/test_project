#!/bin/bash

echo "=========================================="
echo " [IP 주소 자동 업데이트 스크립트]"
echo "=========================================="

# 1. 192.168.0.x 대역의 현재 IP 찾기 (사용자 환경에 맞춰진 명령어)
CURRENT_IP=$(ip -4 addr | grep 'inet' | grep '192.168.0.' | awk '{print $2}' | cut -d'/' -f1 | head -n 1)

if [ -z "$CURRENT_IP" ]; then
    echo "[오류] '192.168.0.x' 대역의 IP를 찾을 수 없습니다."
    exit 1
fi

echo "[감지됨] 현재 시스템 IP: $CURRENT_IP"

# 2. 타겟 설정 파일 경로 (같은 폴더 내의 configs 폴더)
TARGET_CONFIG="configs/configs.json"

# configs 폴더가 혹시 없으면 생성
mkdir -p configs

# 3. JSON 업데이트 함수 (빈 파일일 때 에러 안나게 수정됨)
update_json_key() {
    local file_path=$1
    local key_name=$2
    local new_value=$3

    python3 -c "
import json
import os
import sys

file_path = '$file_path'
key_name = '$key_name'
new_value = '$new_value'
data = {}

# [핵심 수정] 파일이 존재하고 크기가 0보다 클 때만 읽기 시도
if os.path.exists(file_path) and os.path.getsize(file_path) > 0:
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
    except Exception:
        # 읽다가 에러나면(내용이 깨졌거나 비었으면) 그냥 빈 딕셔너리로 초기화
        data = {}
else:
    # 파일이 없거나 비어있으면 빈 딕셔너리 사용
    data = {}

# 값 업데이트
old_val = data.get(key_name, 'NEW')
data[key_name] = new_value

try:
    # 파일 쓰기 (무조건 새로 씀)
    with open(file_path, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=4, ensure_ascii=False)
    print(f\"[성공] {key_name}: {old_val} -> {new_value}\")
except Exception as e:
    print(f\"[치명적 에러] 파일 쓰기 실패: {e}\")
"
}

# 4. 실제 업데이트 실행
echo "------------------------------------------"
echo " 설정 파일 업데이트 중..."
echo " 타겟 파일: $TARGET_CONFIG"
echo "------------------------------------------"

update_json_key "$TARGET_CONFIG" "ROBOT_IP" "$CURRENT_IP"
update_json_key "$TARGET_CONFIG" "MODBUS_IP" "$CURRENT_IP"

# 5. 결과 확인
echo "------------------------------------------"
echo " [결과 확인] configs/configs.json 내용:"
if [ -f "$TARGET_CONFIG" ]; then
    cat "$TARGET_CONFIG"
fi
echo
echo "=========================================="