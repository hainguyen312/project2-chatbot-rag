from models.models import *
from bs4 import BeautifulSoup
from helper import *
import os
import json


# CREATE-DROP Tất cả dữ liệu
# db.drop_tables([PDMucLienQuan ,PDTable, PDFile , PDDieu, PDChuong, PDDeMuc, PDChuDe])
# db.create_tables([PDMucLienQuan ,PDTable, PDFile, PDDieu, PDChuong , PDDeMuc, PDChuDe])

# checkpoint = "d8e4a3a0-254c-4593-967c-214ae12bcb0f.html"
checkpoint = None

# Đọc Chủ đề
print("Load Chủ Đề Từ File ...")
with open("./phap-dien/chude.json", "r", encoding="utf-8") as chude_file:
    chudes = json.load(chude_file)
chude_file.close()

print("Insert tất cả chủ đề...")
try:
    with db.atomic():
        PDChuDe.bulk_create([PDChuDe(ten=chude["Text"], stt=chude["STT"], id=chude["Value"]) for chude in chudes])
    print("Inserted tất cả chủ đề pháp điển!")
except:
    pass

# Đọc Đề mục
print("Load Đề Mục Từ File ...")
with open("./phap-dien/demuc.json", "r", encoding="utf-8") as demuc_file:
    demucs = json.load(demuc_file)
demuc_file.close()

print("Insert tất cả chủ đề...")
try:
    with db.atomic():
        PDDeMuc.bulk_create(
            [PDDeMuc(ten=demuc["Text"], stt=demuc["STT"], id=demuc["Value"], chude_id=demuc["ChuDe"]) for demuc in
             demucs])   
except:
    pass
print("Inserted tất cả đề mục pháp điển!")

# treeNode.json được sinh từ jsonData.js bằng convert_phapdien.py
print("Load Tree Nodes Từ File ...")
with open("./phap-dien/treeNode.json", "r", encoding="utf-8") as tree_nodes_file:
    tree_nodes = json.load(tree_nodes_file)

nodes_by_demuc = {}
dieu_code_to_mapc = {}
for node in tree_nodes:
    nodes_by_demuc.setdefault(node["DeMucID"], []).append(node)
    code = dieu_code(node["TEN"])
    if code:
        dieu_code_to_mapc[code] = node["MAPC"]

print("Insert tất cả nodes...")
demuc_directory = os.fsencode("./phap-dien/demuc")
dieus_lienquan = []

count = 0
if checkpoint:
    isSkipping = True
else:
    isSkipping = False
for file in os.listdir(demuc_directory):
    file_name = os.fsdecode(file)
    demuc_id = file_name.split(".")[0]
    count += 1
    if file_name == checkpoint:
        isSkipping = False
    if isSkipping:
        continue
    with open("./phap-dien/demuc/" + file_name, "r", encoding="utf-8") as demuc_file:
        demuc_html = BeautifulSoup(demuc_file.read(), "html.parser")
    demuc_nodes = nodes_by_demuc.get(demuc_id, [])
    if len(demuc_nodes) == 0:
        print("Không tìm thấy node cho đề mục: " + file_name)
        continue

    # Insert chương
    demuc_chuong = [node for node in demuc_nodes if node["TEN"].startswith("Chương ")]
    for chuong in demuc_chuong:
        try:
            PDChuong.create(ten=chuong["TEN"], mapc=chuong["MAPC"], chimuc=chuong["ChiMuc"],
                            stt=convert_roman_to_num(chuong["ChiMuc"]), demuc_id=demuc_id)
        except Exception as e:
            print(f'Lỗi insert chương {chuong["MAPC"]}: {e}')

    # Chỉ lấy node "Điều"; "Phần", "Mục", "Tiểu mục" chỉ là cấu trúc, không có nội dung riêng
    demuc_dieus = [node for node in demuc_nodes if node["TEN"].startswith("Điều ")]
    print(f'Đề mục {file_name} có {len(demuc_chuong)} chương và {len(demuc_dieus)} điều')

    # Chương giả cho các điều không thuộc chương nào (pdchuong.chimuc = "0")
    dummy_chuong_mapc = "0-" + demuc_id
    if any(not dieu["ChuongMAPC"] for dieu in demuc_dieus):
        try:
            PDChuong.get_or_create(mapc=dummy_chuong_mapc,
                                   defaults={"ten": "", "chimuc": "0", "stt": 0, "demuc_id": demuc_id})
        except Exception as e:
            print(f"Lỗi insert chương giả {dummy_chuong_mapc}: {e}")

    stt = 0
    for dieu in demuc_dieus:
        mapc = dieu["MAPC"]
        section = demuc_html.find("section", id=mapc)
        if section is None:
            print(f"Không tìm thấy nội dung điều {mapc} trong {file_name}")
            continue
        data = parse_dieu_section(section)

        try:
            PDDieu.create(ten=data["ten"] or dieu["TEN"], mapc=mapc, chimuc=int(dieu["ChiMuc"]), stt=stt,
                          noidung=data["noidung"], vbqppl=data["vbqppl"], vbqppl_link=data["vbqppl_link"],
                          demuc_id=demuc_id, chuong_id=dieu["ChuongMAPC"] or dummy_chuong_mapc,
                          chude_id=dieu["ChuDeID"])
        except Exception as e:
            print(f"Lỗi insert điều {mapc}: {e}")
            continue
        for table in data["tables"]:
            PDTable.create(dieu_id=mapc, html=table)

        # Bộ tải mới không còn link file/biểu mẫu đính kèm -> không có PDFile.
        # Thay vào đó lưu mọi link (vbpl.vn: văn bản gốc, sửa đổi, liên quan, trong nội dung)
        if data["links"]:
            PDLink.insert_many([{"dieu_id": mapc, "loai": l["loai"], "link": l["link"],
                                 "text": l["text"], "stt": i} for i, l in enumerate(data["links"])]).execute()

        # Các điều có liên quan: tra mapc từ mã điều
        for code in data["lienquan_codes"]:
            mapc_lienquan = dieu_code_to_mapc.get(code)
            if mapc_lienquan and mapc_lienquan != mapc:
                dieus_lienquan.append({"dieu_id1": mapc, "dieu_id2": mapc_lienquan})

        stt += 1

print("Inserted tất cả nodes pháp điển!")

for dieu_lienquan in dieus_lienquan:
    try:
        PDMucLienQuan.create(dieu_id1=dieu_lienquan["dieu_id1"], dieu_id2=dieu_lienquan["dieu_id2"])
        print(f'Inserted liên quan {dieu_lienquan["dieu_id1"]} - {dieu_lienquan["dieu_id2"]}')
    except Exception:
        print(f'Không thể insert liên quan {dieu_lienquan["dieu_id1"]} - {dieu_lienquan["dieu_id2"]}')
