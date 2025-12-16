# -*- coding: utf-8 -*-
import time
import csv
import os
import shutil
import json  # [필수] JSON 처리를 위해 추가
from datetime import datetime, timedelta

# ==============================================================================
# [라이브러리 Import]
# ==============================================================================
from pymodbus.client.sync import ModbusTcpClient
from neuromeka import IndyDCP3

# ==============================================================================
# [1. 설정 (Configuration) - JSON 파일 로드]
# ==============================================================================
# 기본값 설정 (파일 읽기 실패 시 사용)
ROBOT_IP = '127.0.0.1'
MODBUS_IP = '127.0.0.1'

# 현재 파일(data_logger.py)의 위치를 기준으로 configs 폴더 경로 찾기
current_dir = os.path.dirname(os.path.abspath(__file__))
config_file_path = os.path.join(current_dir, 'configs', 'configs.json')

print(f"[Init] Loading config from: {config_file_path}")

try:
    with open(config_file_path, 'r', encoding='utf-8') as f:
        config_data = json.load(f)
        # JSON에서 값 가져오기 (없으면 기본값 유지)
        ROBOT_IP = config_data.get('ROBOT_IP', ROBOT_IP)
        MODBUS_IP = config_data.get('MODBUS_IP', MODBUS_IP)
        print(f"[Init] Config Loaded -> ROBOT_IP: {ROBOT_IP}, MODBUS_IP: {MODBUS_IP}")
except FileNotFoundError:
    print(f"[Error] Config file not found at {config_file_path}. Using default IPs.")
except json.JSONDecodeError:
    print(f"[Error] JSON format error in {config_file_path}. Using default IPs.")
except Exception as e:
    print(f"[Error] Failed to load config: {e}")

# 나머지 설정
MODBUS_PORT = 502
LOG_DIR = './logs'
SAMPLE_INTERVAL = 1.0    # 1초 주기
RETENTION_DAYS = 7       # 7일 보관

# ==============================================================================
# [2. Modbus 최적화: 블록 읽기 정의]
# ==============================================================================
modbus_read_blocks = [
    (100, 6),   # 100~105
    (500, 6),   # 500~505
    (1011, 2),  # 1011, 1012
    (1084, 1),  # 1084
    (1101, 4),  # 1101~1104
    (3000, 16), # 3000~3015
    (3100, 16)  # 3100~3115
]

# CSV 헤더 순서를 맞추기 위한 타겟 주소 리스트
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
    cutoff_str = (datetime.now() - timedelta(days=days)).strftime("%Y%m%d")
    
    print(f"[System] Cleaning up logs older than {cutoff_str}...")
    
    for folder_name in os.listdir(base_dir):
        folder_path = os.path.join(base_dir, folder_name)
        if os.path.isdir(folder_path) and folder_name.isdigit() and len(folder_name) == 8:
            try:
                if folder_name < cutoff_str:
                    shutil.rmtree(folder_path)
                    print(f"[Cleanup] Deleted folder: {folder_name}")
            except Exception as e:
                print(f"[Cleanup] Error: {e}")

# ==============================================================================
# [4. 초기화 및 헤더 생성]
# ==============================================================================
header = ['CurrentTime'] + [f'M{addr}' for addr in target_modbus_addrs] + \
         ['cmd_id'] + [f'di_{i}' for i in range(16)] + [f'do_{i}' for i in range(16)] + ['int_0']

# 설정 파일에서 읽어온 IP로 연결 객체 생성
indy = IndyDCP3(robot_ip=ROBOT_IP, index=0)
modbus_client = ModbusTcpClient(MODBUS_IP, port=MODBUS_PORT)

if not os.path.exists(LOG_DIR): os.makedirs(LOG_DIR)
cleanup_old_folders(LOG_DIR, RETENTION_DAYS)

print(f"Logging Loop Started. Interval: {SAMPLE_INTERVAL}s")

f_handle = None
writer = None
last_fname = ""

try:
    # 미리 연결 시도 (Modbus)
    if not modbus_client.connect():
        print("[Warn] Initial Modbus connection failed.")

    while True:
        loop_start = time.time()
        now = datetime.now()

        # ---------------------------------------------------------
        # [Step 1] 파일 및 폴더 관리
        # ---------------------------------------------------------
        date_s, hour_s = now.strftime("%Y%m%d"), now.strftime("%H")
        fname = f"{date_s}_{hour_s}00_{hour_s}59.csv"
        
        if fname != last_fname:
            if f_handle: 
                f_handle.close()
                print(f"Closed: {last_fname}")
            
            d_path = os.path.join(LOG_DIR, date_s)
            if not os.path.exists(d_path):
                os.makedirs(d_path)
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
        
        # --- (A) Modbus Block Reading ---
        mb_cache = {} 
        conn_ok = True

        try:
            if not modbus_client.is_socket_open():
                if not modbus_client.connect():
                    conn_ok = False
            
            if conn_ok:
                for start, count in modbus_read_blocks:
                    rr = modbus_client.read_holding_registers(address=start, count=count, unit=1)
                    if not rr.isError():
                        for i, val in enumerate(rr.registers):
                            mb_cache[start + i] = val
                    else:
                        pass 
            else:
                pass 

        except Exception:
            modbus_client.close()
            conn_ok = False

        for addr in target_modbus_addrs:
            if conn_ok:
                row.append(mb_cache.get(addr, "Read Err"))
            else:
                row.append("Conn Lost")

        # --- (B) Indy Data ---
        try:
            p = indy.get_program_data()
            row.append(p.get('cmd_id', -1))

            di = indy.get_di()
            di_list = [0]*16
            if 'signals' in di:
                for s in di['signals']:
                    if 0<=s['address']<16: di_list[s['address']] = s['state']
            row.extend(di_list)

            do = indy.get_do()
            do_list = [0]*16
            if 'signals' in do:
                for s in do['signals']:
                    if 0<=s['address']<16: do_list[s['address']] = s['state']
            row.extend(do_list)

            iv = indy.get_int_variable()
            ival = 'None'
            if 'variables' in iv:
                for v in iv['variables']:
                    if v['addr'] == 0: ival = v['value']; break
            row.append(ival)

        except Exception:
            remain = len(header) - len(row)
            row.extend(["IndyDCP Err"] * remain)

        # ---------------------------------------------------------
        # [Step 3] 저장
        # ---------------------------------------------------------
        if writer:
            writer.writerow(row)
            f_handle.flush()

        # ---------------------------------------------------------
        # [Step 4] 주기 보정
        # ---------------------------------------------------------
        elapsed = time.time() - loop_start
        sleep_t = SAMPLE_INTERVAL - elapsed
        if sleep_t > 0:
            time.sleep(sleep_t)

except KeyboardInterrupt:
    print("\nStopped by User.")
    if f_handle: f_handle.close()
    modbus_client.close()