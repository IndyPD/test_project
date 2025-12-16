# -*- coding: utf-8 -*-
import time
import csv
import os
import shutil
from datetime import datetime, timedelta

# ==============================================================================
# [라이브러리 Import]
# Pymodbus 2.x (2.5.3) 버전용 경로
# ==============================================================================
from pymodbus.client.sync import ModbusTcpClient
from neuromeka import IndyDCP3

# ==============================================================================
# [1. 설정 (Configuration)]
# ==============================================================================
ROBOT_IP = '192.168.0.22'
MODBUS_IP = '192.168.0.22'
MODBUS_PORT = 502

LOG_DIR = './logs'
SAMPLE_INTERVAL = 1.0    # 1초 주기 (매우 안정적)
RETENTION_DAYS = 7       # 7일 보관 후 자동 삭제

# ==============================================================================
# [2. Modbus 최적화: 블록 읽기 정의]
# 설명: 1초 주기라도 블록으로 읽는 것이 통신 안정성에 훨씬 좋습니다.
# ==============================================================================
# 읽어올 블록 정의: (시작주소, 개수)
modbus_read_blocks = [
    (100, 6),   # 100~105
    (500, 6),   # 500~505
    (1011, 2),  # 1011, 1012
    (1084, 1),  # 1084
    (1101, 4),  # 1101~1104 (1102 포함해서 읽고 나중에 버림)
    (3000, 16), # 3000~3015
    (3100, 16)  # 3100~3115
]

# CSV 헤더 순서를 맞추기 위한 타겟 주소 리스트 펼치기
target_modbus_addrs = (
    list(range(100, 106)) + 
    list(range(500, 506)) + 
    [1011, 1012, 1084, 1101, 1103, 1104] + 
    list(range(3000, 3016)) + 
    list(range(3100, 3116))
)

# ==============================================================================
# [3. 유틸리티 함수: 폴더 정리]
# ==============================================================================
def cleanup_old_folders(base_dir, days):
    if not os.path.exists(base_dir): return
    # days일 전 날짜 구하기
    cutoff_str = (datetime.now() - timedelta(days=days)).strftime("%Y%m%d")
    
    print(f"[System] Cleaning up logs older than {cutoff_str}...")
    
    for folder_name in os.listdir(base_dir):
        folder_path = os.path.join(base_dir, folder_name)
        # "20251201" 처럼 8자리 숫자로 된 폴더만 대상
        if os.path.isdir(folder_path) and folder_name.isdigit() and len(folder_name) == 8:
            try:
                if folder_name < cutoff_str:
                    shutil.rmtree(folder_path) # 폴더 내부 파일까지 싹 삭제
                    print(f"[Cleanup] Deleted folder: {folder_name}")
            except Exception as e:
                print(f"[Cleanup] Error: {e}")

# ==============================================================================
# [4. 초기화 및 헤더 생성]
# ==============================================================================
header = ['CurrentTime'] + [f'M{addr}' for addr in target_modbus_addrs] + \
         ['cmd_id'] + [f'di_{i}' for i in range(16)] + [f'do_{i}' for i in range(16)] + ['int_0']

indy = IndyDCP3(robot_ip=ROBOT_IP, index=0)
modbus_client = ModbusTcpClient(MODBUS_IP, port=MODBUS_PORT)

if not os.path.exists(LOG_DIR): os.makedirs(LOG_DIR)

# 시작할 때 한번 청소
cleanup_old_folders(LOG_DIR, RETENTION_DAYS)

print(f"Logging Started. IP: {ROBOT_IP}, Interval: {SAMPLE_INTERVAL}s")

f_handle = None
writer = None
last_fname = ""

try:
    # 미리 연결 시도
    modbus_client.connect()

    while True:
        loop_start = time.time()
        now = datetime.now()

        # ---------------------------------------------------------
        # [Step 1] 파일 및 폴더 관리 (시간 변경 감지)
        # ---------------------------------------------------------
        date_s, hour_s = now.strftime("%Y%m%d"), now.strftime("%H")
        
        # 파일명: 20251210_1400_1459.csv
        fname = f"{date_s}_{hour_s}00_{hour_s}59.csv"
        
        if fname != last_fname:
            if f_handle: 
                f_handle.close()
                print(f"Closed: {last_fname}")
            
            # 날짜 폴더 생성 (./logs/20251210)
            d_path = os.path.join(LOG_DIR, date_s)
            if not os.path.exists(d_path):
                os.makedirs(d_path)
                # 날짜 바뀔 때 오래된 폴더 정리
                cleanup_old_folders(LOG_DIR, RETENTION_DAYS)
            
            f_path = os.path.join(d_path, fname)
            is_new = not os.path.exists(f_path)
            
            f_handle = open(f_path, 'a', newline='', encoding='utf-8')
            writer = csv.writer(f_handle)
            
            if is_new: 
                writer.writerow(header)
                print(f"New File Created: {fname}")
            
            last_fname = fname

        # ---------------------------------------------------------
        # [Step 2] 데이터 수집
        # ---------------------------------------------------------
        row = [now.strftime("%Y-%m-%d %H:%M:%S.%f")]
        
        # --- (A) Modbus Block Reading (최적화 적용) ---
        mb_cache = {} 
        conn_ok = True

        try:
            # 연결 확인
            if not modbus_client.is_socket_open():
                if not modbus_client.connect():
                    conn_ok = False
            
            if conn_ok:
                # 덩어리로 읽어서 딕셔너리에 저장 (속도/안정성 UP)
                for start, count in modbus_read_blocks:
                    rr = modbus_client.read_holding_registers(address=start, count=count, unit=1)
                    if not rr.isError():
                        for i, val in enumerate(rr.registers):
                            mb_cache[start + i] = val
                    else:
                        pass # 읽기 실패한 블록은 건너뜀
            else:
                pass # 연결 실패

        except Exception:
            modbus_client.close()
            conn_ok = False

        # CSV 순서대로 값 채우기
        for addr in target_modbus_addrs:
            if conn_ok:
                row.append(mb_cache.get(addr, "Read Err"))
            else:
                row.append("Conn Lost")

        # --- (B) Indy Data ---
        try:
            p = indy.get_program_data()
            row.append(p.get('cmd_id', -1))

            # DI
            di = indy.get_di()
            di_list = [0]*16
            if 'signals' in di:
                for s in di['signals']:
                    if 0<=s['address']<16: di_list[s['address']] = s['state']
            row.extend(di_list)

            # DO
            do = indy.get_do()
            do_list = [0]*16
            if 'signals' in do:
                for s in do['signals']:
                    if 0<=s['address']<16: do_list[s['address']] = s['state']
            row.extend(do_list)

            # Int Variable
            iv = indy.get_int_variable()
            ival = 'None'
            if 'variables' in iv:
                for v in iv['variables']:
                    if v['addr'] == 0: ival = v['value']; break
            row.append(ival)

        except Exception:
            remain = len(header) - len(row)
            row.extend(["Indy Err"] * remain)

        # ---------------------------------------------------------
        # [Step 3] 저장 (1초 주기이므로 매번 flush해도 부담 없음)
        # ---------------------------------------------------------
        if writer:
            writer.writerow(row)
            f_handle.flush() # 데이터 유실 방지

        # ---------------------------------------------------------
        # [Step 4] 주기 보정 (정확히 1초 간격 유지)
        # ---------------------------------------------------------
        elapsed = time.time() - loop_start
        sleep_t = SAMPLE_INTERVAL - elapsed
        if sleep_t > 0:
            time.sleep(sleep_t)

except KeyboardInterrupt:
    print("\nStopped by User.")
    if f_handle: f_handle.close()
    modbus_client.close()