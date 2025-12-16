#!/bin/bash
ServiceName="gwland_logger"

echo "[INFO] $ServiceName 서비스 제거를 시작합니다."

sudo service $ServiceName stop
sudo update-rc.d -f $ServiceName remove

# 설치된 파일 삭제
if [ -f "/etc/${ServiceName}_script" ]; then
    sudo rm "/etc/${ServiceName}_script"
    echo "  -> /etc/${ServiceName}_script 삭제됨"
fi

if [ -f "/etc/init.d/$ServiceName" ]; then
    sudo rm "/etc/init.d/$ServiceName"
    echo "  -> /etc/init.d/$ServiceName 삭제됨"
fi

echo "[SUCCESS] 서비스가 완전히 제거되었습니다."