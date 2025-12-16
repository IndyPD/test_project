# -*- coding: utf-8 -*-
# ↑ 리눅스/임베디드 환경에서 한글 주석 사용 시 인코딩 에러 방지를 위해 필수입니다.

import time
import csv
import os
import shutil  # 폴더를 통째로 삭제하기 위한 라이브러리 (파일 정리용)
from datetime import datetime, timedelta

# ==============================================================================
# [라이브러리 Import]
# pymodbus 버전에 따라 불러오는 경로가 다릅니다.
# 현재 2.5.3 버전을 사용 중이시므로 2.x 버전용 경로를 사용합니다.
# ==============================================================================
from pymodbus.client.sync import ModbusTcpClient
from neuromeka import IndyDCP3

# ==============================================================================
# [1. 설정 (Configuration)] - 환경에 맞춰서 수정하는 구역
# ==============================================================================
# 로봇 및 Modbus 장치 IP 설정 (서로 같은 IP라면 동일하게 입력)
ROBOT_IP = '192.168.0.22'
MODBUS_IP = '192.168.0.22'
MODBUS_PORT = 502

# 로그 저장 관련 설정
LOG_DIR = './logs'      # 로그가 저장될 최상위 폴더 이름
SAMPLE_INTERVAL = 0.01   # 데이터 수집 주기 (초 단위, 0.1초 = 10Hz)
RETENTION_DAYS = 7      # 며칠 지난 데이터를 삭제할지 설정 (폴더 기준)

# ==============================================================================
# [2. Modbus 주소 매핑] - 읽어올 주소들을 리스트로 정리
# ==============================================================================
# 연속된 주소는 range()를 쓰면 편합니다. (끝 번호는 포함 안 되므로 +1 해야 함)
m_addr_group1 = list(range(100, 106))   # M100 ~ M105
m_addr_group2 = list(range(500, 506))   # M500 ~ M505
m_addr_group3 = [1011, 1012, 1084, 1101, 1103, 1104] # 불규칙한 주소들
m_addr_group4 = list(range(3000, 3016)) # M3000 ~ M3015
m_addr_group5 = list(range(3100, 3116)) # M3100 ~ M3115

# 위 리스트들을 하나로 합쳐서, 실제로 루프 돌며 읽을 전체 리스트를 만듭니다.
target_modbus_addrs = m_addr_group1 + m_addr_group2 + m_addr_group3 + m_addr_group4 + m_addr_group5

# ==============================================================================
# [3. 유틸리티 함수] - 오래된 로그 폴더 자동 삭제
# ==============================================================================
def cleanup_old_folders(base_dir, days):
    """
    설명: logs 폴더 안에 있는 날짜 형식(YYYYMMDD)의 폴더들을 검사해서,
          보관 기간(days)이 지난 폴더를 내부 파일까지 통째로 삭제합니다.
    """
    if not os.path.exists(base_dir):
        return # 로그 폴더 자체가 없으면 할 게 없으니 종료

    # 기준 날짜 계산: 현재 시간에서 days만큼 뺍니다.
    # 예: 오늘이 12월 10일이고 days가 7이면, cutoff는 12월 3일이 됨.
    cutoff_date = datetime.now() - timedelta(days=days)
    cutoff_str = cutoff_date.strftime("%Y%m%d") # 문자열로 변환 ("20251203")

    print(f"[Cleanup] {cutoff_str} 이전의 오래된 폴더를 정리합니다...")

    # base_dir 안의 모든 폴더/파일 이름을 가져와서 하나씩 검사
    for folder_name in os.listdir(base_dir):
        folder_path = os.path.join(base_dir, folder_name)
        
        # 1. 디렉토리(폴더)인지 확인
        # 2. 이름이 숫자로만 되어있는지 확인 (시스템 파일 삭제 방지)
        # 3. 이름 길이가 8자리인지 확인 (YYYYMMDD 형식 맞는지)
        if os.path.isdir(folder_path) and folder_name.isdigit() and len(folder_name) == 8:
            try:
                # 문자열 비교 (예: "20251101" < "20251203")
                if folder_name < cutoff_str:
                    shutil.rmtree(folder_path) # 폴더 안의 내용물까지 강제 삭제
                    print(f"[Cleanup] 삭제 완료: {folder_name} 폴더")
            except Exception as e:
                print(f"[Cleanup] 삭제 실패 ({folder_name}): {e}")

# ==============================================================================
# [4. CSV 헤더(제목줄) 생성]
# ==============================================================================
header = ['CurrentTime'] # 첫 번째 컬럼은 시간

# Modbus 주소들을 헤더에 추가 (예: M100, M101...)
for addr in target_modbus_addrs:
    header.append(f'M{addr}')

# Indy 로봇 데이터 헤더 추가
header.append('cmd_id')
for i in range(16): header.append(f'di_{i}') # di_0 ~ di_15
for i in range(16): header.append(f'do_{i}') # do_0 ~ do_15
header.append('int_0')

# ==============================================================================
# [5. 장치 연결 및 초기화]
# ==============================================================================
indy = IndyDCP3(robot_ip=ROBOT_IP, index=0)
modbus_client = ModbusTcpClient(MODBUS_IP, port=MODBUS_PORT)

# 로그 폴더가 없으면 생성
if not os.path.exists(LOG_DIR):
    os.makedirs(LOG_DIR)

print(f"Logging started. Target IP: {ROBOT_IP}")
print(f"Auto Cleanup: {RETENTION_DAYS} days older folders")

# 프로그램 켜질 때, 혹시 예전 로그들이 남아있다면 한번 정리하고 시작
cleanup_old_folders(LOG_DIR, RETENTION_DAYS)

# 파일 핸들과 라이터 변수 초기화 (루프 밖에서 선언)
current_file_handle = None
current_csv_writer = None
last_filename = "" # 파일명이 바뀌었는지 체크하기 위한 변수

# ==============================================================================
# [6. 메인 무한 루프]
# ==============================================================================
try:
    while True:
        # 루프 시작 시간 기록 (나중에 주기 보정을 위해 사용)
        start_time = time.time()
        now = datetime.now()
        
        # ------------------------------------------------------------------
        # [Step 1] 파일명 및 폴더 관리 (시간 변경 감지)
        # ------------------------------------------------------------------
        date_str = now.strftime("%Y%m%d")      # 예: 20251210
        hour_str = now.strftime("%H")          # 예: 14
        
        # 1. 일별 폴더 경로 생성 (./logs/20251210)
        daily_folder_path = os.path.join(LOG_DIR, date_str)
        
        # 2. 파일명 생성 (20251210_1400_1459.csv)
        new_filename = f"{date_str}_{hour_str}00_{hour_str}59.csv"
        full_file_path = os.path.join(daily_folder_path, new_filename)

        # 3. 파일명이 바뀌어야 하는 상황인지 체크 (시간이 바뀜)
        if new_filename != last_filename:
            
            # 기존에 열려있던 파일이 있으면 닫아줌 (안전하게 저장 종료)
            if current_file_handle:
                current_file_handle.close()
                print(f"Closed file: {last_filename}")
                
                # 날짜가 바뀌었을 수도 있으니, 폴더 청소 로직 한번 실행
                # (매번 실행하면 느리니까 파일 바뀔 때만 실행)
                if last_filename != "":
                    cleanup_old_folders(LOG_DIR, RETENTION_DAYS)

            # 일별 폴더가 없으면 새로 만듦
            if not os.path.exists(daily_folder_path):
                os.makedirs(daily_folder_path)
                print(f"Created folder: {daily_folder_path}")

            # 파일이 아예 새로 생기는 건지 확인 (헤더를 쓸지 말지 결정용)
            is_new_file = not os.path.exists(full_file_path)
            
            # 파일을 'a'(append) 모드로 엶. (프로그램 껐다 켜도 내용 이어쓰기됨)
            current_file_handle = open(full_file_path, mode='a', newline='', encoding='utf-8')
            current_csv_writer = csv.writer(current_file_handle)
            
            # 새 파일이면 맨 윗줄에 헤더(제목) 작성
            if is_new_file:
                current_csv_writer.writerow(header)
                print(f"Opened new log file: {new_filename}")
            
            # 현재 파일명을 기억해둠
            last_filename = new_filename

        # ------------------------------------------------------------------
        # [Step 2] 데이터 수집 (한 줄 데이터 만들기)
        # ------------------------------------------------------------------
        row_data = [now.strftime("%Y-%m-%d %H:%M:%S.%f")] # 첫 칸은 시간

        # --- (A) Modbus 데이터 읽기 ---
        try:
            # 연결 상태 확인 및 재연결
            if not modbus_client.connect():
                raise Exception("Connection Failed")
            
            # 설정해둔 주소 리스트를 하나씩 돌면서 값 읽기
            for addr in target_modbus_addrs:
                # unit=1은 Modbus 장치 ID (보통 1번). pymodbus 2.x에서는 'unit' 파라미터 사용
                rr = modbus_client.read_holding_registers(address=addr, count=1, unit=1)
                
                if rr.isError():
                    row_data.append("Read Err") # 읽기 실패 시 기록
                else:
                    row_data.append(rr.registers[0]) # 성공 시 값 기록
                    
        except Exception:
            # Modbus 통신 자체가 실패했을 때 (랜선 뽑힘 등)
            modbus_client.close() # 소켓 초기화
            # 나머지 Modbus 칸들을 전부 "Connection Lost"로 채워서 CSV 줄 밀림 방지
            row_data.extend(["Connection Lost"] * len(target_modbus_addrs))

        # --- (B) Indy 로봇 데이터 읽기 ---
        try:
            # 1. 프로그램 상태 (cmd_id)
            prog = indy.get_program_data()
            row_data.append(prog.get('cmd_id', -1)) # 없으면 -1 저장

            # 2. DI (Digital Input) 0~15번
            di_data = indy.get_di()
            di_vals = [0]*16 # 일단 0으로 꽉 찬 리스트 생성
            if 'signals' in di_data:
                for s in di_data['signals']:
                    # 주소가 0~15 사이인 것만 찾아서 값을 업데이트
                    if 0 <= s['address'] <= 15: 
                        di_vals[s['address']] = s['state']
            row_data.extend(di_vals) # 리스트 펼쳐서 추가

            # 3. DO (Digital Output) 0~15번 (DI와 로직 동일)
            do_data = indy.get_do()
            do_vals = [0]*16
            if 'signals' in do_data:
                for s in do_data['signals']:
                    if 0 <= s['address'] <= 15: 
                        do_vals[s['address']] = s['state']
            row_data.extend(do_vals)

            # 4. Int Variable (0번지 값만 추출)
            ivar = indy.get_int_variable()
            ival = 'None'
            if 'variables' in ivar:
                for v in ivar['variables']:
                    if v['addr'] == 0: 
                        ival = v['value']
                        break
            row_data.append(ival)

        except Exception:
            # Indy 통신 에러 시, 남은 CSV 칸을 계산해서 채워넣음 (매우 중요!)
            # 현재까지 채워진 개수(len(row_data))와 전체 헤더 개수(len(header))의 차이를 계산
            remain = len(header) - len(row_data)
            row_data.extend(["Indy Error"] * remain)

        # ------------------------------------------------------------------
        # [Step 3] 파일 저장 (Flush)
        # ------------------------------------------------------------------
        if current_csv_writer:
            current_csv_writer.writerow(row_data) # 버퍼에 쓰기
            current_file_handle.flush() # [중요] 즉시 디스크에 기록 (강제 저장)
            # flush를 해야 프로그램이 비정상 종료되어도 마지막 데이터가 보존됨

        # ------------------------------------------------------------------
        # [Step 4] 주기 보정 (정확한 간격 유지)
        # ------------------------------------------------------------------
        # 로직 수행에 걸린 시간 계산
        elapsed = time.time() - start_time
        # 목표 주기(0.1초)에서 걸린 시간을 뺀 만큼만 쉽니다.
        sleep_time = SAMPLE_INTERVAL - elapsed
        
        if sleep_time > 0:
            time.sleep(sleep_time)

except KeyboardInterrupt:
    # Ctrl+C 눌렀을 때 안전하게 종료
    print("\nStopping logging process...")
    if current_file_handle:
        current_file_handle.close()
    modbus_client.close()