# import sys
# from neuromeka import IndyDCP3
# from time import sleep

# def check_robot_state():
#     """
#     로봇에 연결하여 현재 상태(op_state)를 확인합니다.
#     연결에 성공하고 op_state가 5일 경우 0을,
#     그 외의 경우에는 1을 반환합니다.
#     """
#     try:
#         indy = IndyDCP3(robot_ip='192.168.0.22', index=0)
        
#         robot_data = indy.get_robot_data()
#         state = robot_data.get('op_state')

#         if state == 5:
#             print("[INFO] 로봇 상태: 정상 (op_state=5)")
#             return 0
#         else:
#             print(f"[WARN] 로봇 상태: 비정상 (op_state={state})")
#             return 1
            
#     except Exception as e:
#         print(f"[ERROR] 로봇 연결 실패: {e}")
#         return 1

# if __name__ == "__main__":
#     exit_code = check_robot_state()
#     sys.exit(exit_code)

# -*- coding: utf-8 -*-
import sys
import os
import json
from neuromeka import IndyDCP3
from time import sleep

# ==============================================================================
# [설정 로드] 상위 폴더의 configs/configs.json에서 IP 가져오기
# ==============================================================================
# 기본값 설정
ROBOT_IP = '127.0.0.1'

# 1. 현재 파일(check_robot_status.py)의 절대 경로 구하기
current_file_path = os.path.abspath(__file__)

# 2. 현재 파일이 있는 폴더 경로 (gwland_service)
current_dir = os.path.dirname(current_file_path)

# 3. 한 단계 상위 폴더로 이동 (Project Root)
project_root = os.path.dirname(current_dir)

# 4. configs/configs.json 경로 조합
config_file_path = os.path.join(project_root, 'configs', 'configs.json')

print(f"[Init] Status Checker Config Path: {config_file_path}")

try:
    with open(config_file_path, 'r', encoding='utf-8') as f:
        config_data = json.load(f)
        ROBOT_IP = config_data.get('ROBOT_IP', ROBOT_IP)
        print(f"[Init] Loaded ROBOT_IP: {ROBOT_IP}")
except Exception as e:
    print(f"[Warn] 설정 파일을 읽을 수 없어 기본값({ROBOT_IP})을 사용합니다: {e}")


# ==============================================================================
# [로봇 상태 확인 함수]
# ==============================================================================
def check_robot_state():
    """
    로봇에 연결하여 현재 상태(op_state)를 확인합니다.
    연결에 성공하고 op_state가 5일 경우 0을,
    그 외의 경우에는 1을 반환합니다.
    """
    try:
        # 위에서 로드한 ROBOT_IP 변수 사용
        indy = IndyDCP3(robot_ip=ROBOT_IP, index=0)
        
        robot_data = indy.get_robot_data()
        state = robot_data.get('op_state')

        if state == 5:
            print(f"[INFO] 로봇({ROBOT_IP}) 상태: 정상 (op_state=5)")
            return 0
        else:
            print(f"[WARN] 로봇({ROBOT_IP}) 상태: 비정상 (op_state={state})")
            return 1
            
    except Exception as e:
        print(f"[ERROR] 로봇({ROBOT_IP}) 연결 실패: {e}")
        return 1

if __name__ == "__main__":
    exit_code = check_robot_state()
    sys.exit(exit_code)