import time
import csv
import os
from datetime import datetime, timedelta

# ==========================================
# [중요] Pymodbus 2.x 버전용 Import 경로 수정됨
# ==========================================
from pymodbus.client.sync import ModbusTcpClient
from neuromeka import IndyDCP3

# ==========================================
# 설정 (Configuration)
# ==========================================
ROBOT_IP = '192.168.0.2'
MODBUS_IP = '192.168.0.2'
MODBUS_PORT = 502
LOG_DIR = './logs'
SAMPLE_INTERVAL = 0.1
RETENTION_DAYS = 7  # 7일 지난 파일은 삭제

# ==========================================
# Modbus 주소 목록 정의
# ==========================================
m_addr_group1 = list(range(100, 106))
m_addr_group2 = list(range(500, 506))
m_addr_group3 = [1011, 1012, 1084, 1101, 1103, 1104]
m_addr_group4 = list(range(3000, 3016))
m_addr_group5 = list(range(3100, 3116))

target_modbus_addrs = m_addr_group1 + m_addr_group2 + m_addr_group3 + m_addr_group4 + m_addr_group5

# ==========================================
# 오래된 파일 삭제 함수
# ==========================================
def cleanup_old_logs(directory, days):
    """
    directory 내의 파일 중 수정된 지 days일이 지난 csv 파일을 삭제합니다.
    """
    now = time.time()
    cutoff_time = now - (days * 86400) # 86400초 = 1일

    if not os.path.exists(directory):
        return

    for filename in os.listdir(directory):
        file_path = os.path.join(directory, filename)
        
        if os.path.isfile(file_path) and filename.endswith('.csv'):
            try:
                file_mtime = os.path.getmtime(file_path)
                if file_mtime < cutoff_time:
                    os.remove(file_path)
                    print(f"[Cleanup] Deleted old file: {filename}")
            except Exception as e:
                print(f"[Cleanup] Error deleting {filename}: {e}")

# ==========================================
# 헤더 생성
# ==========================================
header = ['CurrentTime']
for addr in target_modbus_addrs: header.append(f'M{addr}')
header.append('cmd_id')
for i in range(16): header.append(f'di_{i}')
for i in range(16): header.append(f'do_{i}')
header.append('int_0')

# ==========================================
# 초기화
# ==========================================
indy = IndyDCP3(robot_ip=ROBOT_IP, index=0)
modbus_client = ModbusTcpClient(MODBUS_IP, port=MODBUS_PORT)

if not os.path.exists(LOG_DIR):
    os.makedirs(LOG_DIR)

print(f"Logging started. IP: {ROBOT_IP}")
print(f"Log retention: {RETENTION_DAYS} days")

# 프로그램 시작 시 한번 청소 수행
cleanup_old_logs(LOG_DIR, RETENTION_DAYS)

current_file_handle = None
current_csv_writer = None
last_filename = ""

try:
    while True:
        start_time = time.time()
        now = datetime.now()
        
        # --------------------------------------
        # 1. 파일명 관리 및 자동 삭제 트리거
        # --------------------------------------
        date_str = now.strftime("%Y%m%d")
        hour_str = now.strftime("%H")
        new_filename = f"{date_str}_{hour_str}00_{hour_str}59.csv"
        file_path = os.path.join(LOG_DIR, new_filename)

        if new_filename != last_filename:
            if current_file_handle:
                current_file_handle.close()
                print(f"Closed file: {last_filename}")
            
            # 파일 로테이션 시 청소 수행
            if last_filename != "": 
                cleanup_old_logs(LOG_DIR, RETENTION_DAYS)

            is_new_file = not os.path.exists(file_path)
            current_file_handle = open(file_path, mode='a', newline='', encoding='utf-8')
            current_csv_writer = csv.writer(current_file_handle)
            
            if is_new_file:
                current_csv_writer.writerow(header)
                print(f"Created/Opened log file: {new_filename}")
            
            last_filename = new_filename

        # --------------------------------------
        # 2. 데이터 수집
        # --------------------------------------
        row_data = [now.strftime("%Y-%m-%d %H:%M:%S.%f")]

        # (Modbus)
        try:
            if not modbus_client.connect():
                raise Exception("Conn Fail")
            
            for addr in target_modbus_addrs:
                # read_holding_registers 사용
                rr = modbus_client.read_holding_registers(address=addr, count=1, unit=1) # slave=1 대신 unit=1 (pymodbus 2.x 일부 버전 호환)
                
                if rr.isError():
                    row_data.append("Read Err")
                else:
                    row_data.append(rr.registers[0])
        except Exception:
            modbus_client.close()
            row_data.extend(["Connection Lost"] * len(target_modbus_addrs))

        # (Indy)
        try:
            prog = indy.get_program_data()
            row_data.append(prog.get('cmd_id', -1))

            di_data = indy.get_di()
            di_vals = [0]*16
            if 'signals' in di_data:
                for s in di_data['signals']:
                    if 0 <= s['address'] <= 15: di_vals[s['address']] = s['state']
            row_data.extend(di_vals)

            do_data = indy.get_do()
            do_vals = [0]*16
            if 'signals' in do_data:
                for s in do_data['signals']:
                    if 0 <= s['address'] <= 15: do_vals[s['address']] = s['state']
            row_data.extend(do_vals)

            ivar = indy.get_int_variable()
            ival = 'None'
            if 'variables' in ivar:
                for v in ivar['variables']:
                    if v['addr'] == 0: 
                        ival = v['value']
                        break
            row_data.append(ival)

        except Exception:
            remain = len(header) - len(row_data)
            row_data.extend(["Indy Error"] * remain)

        # --------------------------------------
        # 3. 저장 및 Flush
        # --------------------------------------
        if current_csv_writer:
            current_csv_writer.writerow(row_data)
            current_file_handle.flush()

        # --------------------------------------
        # 4. 주기 보정
        # --------------------------------------
        elapsed = time.time() - start_time
        sleep_time = SAMPLE_INTERVAL - elapsed
        if sleep_time > 0:
            time.sleep(sleep_time)

except KeyboardInterrupt:
    print("\nStopping...")
    if current_file_handle:
        current_file_handle.close()
    modbus_client.close()