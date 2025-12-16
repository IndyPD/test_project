import json

# JSON 파일 경로
file_path = "aging_indy7v3.indy7v2.json" #실행한 파일 이름.

# 파일 열기 및 불러오기
with open(file_path, "r", encoding="utf-8") as file:
    data = json.load(file)
cmd_counter = 3
def add_cmd_index(obj):
    global cmd_counter
    if isinstance(obj, dict):
        if "cmd" in obj:
            if(obj["cmd"] == "CollisionConfig" or obj["cmd"] == "VisionConfig" or obj["cmd"] == "VariableConfig" or obj["cmd"] == "CRIConfig" or obj["cmd"] == "Event"):
                return
            obj["cmd_index"] = cmd_counter
            cmd_counter += 1
        for v in obj.values():
            if(v == "Compound"):
                return
            add_cmd_index(v)
    elif isinstance(obj, list):
        for item in obj:
            add_cmd_index(item)

add_cmd_index(data)

# 불러온 데이터 출력
with open("data.json", "w", encoding="utf-8") as f:
    json.dump(data, f, ensure_ascii=False, indent=4)