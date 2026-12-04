"""
Chuyển jsonData.js của bộ Pháp điển (định dạng mới, `window.boPhapDienData = [...]`)
thành chude.json, demuc.json, treeNode.json mà main.py đọc.

Chạy trong thư mục law-crawler:  python convert_phapdien.py
"""
import json
import re

SRC = "./phap-dien/jsonData.js"
OUT_DIR = "./phap-dien"

DIEU_CODE_RE = re.compile(r"^Điều\s+(\S+?)\.?(?:\s|$)")


def load_tree(path):
    with open(path, "r", encoding="utf-8") as f:
        s = f.read()
    return json.loads(s[s.index("["): s.rindex("]") + 1])


def chimuc_of(label, fallback):
    """Chương: 'Chương IV ...' -> 'IV'. Điều: 'Điều 1.1.TT.1.2. ...' -> '2'."""
    parts = label.split()
    if label.startswith("Chương ") and len(parts) > 1:
        return parts[1].rstrip(".:,")  # "Chương I. ..." -> "I"
    m = DIEU_CODE_RE.match(label)
    if m:
        last = m.group(1).split(".")[-1]
        digits = re.sub(r"\D", "", last)
        if digits:
            return digits
    return str(fallback)


def main():
    tree = load_tree(SRC)
    chudes, demucs, nodes = [], [], []

    for chude in tree:
        chudes.append({"Value": chude["id"], "Text": chude["label"], "STT": str(chude.get("orderIndex", ""))})
        for demuc in chude.get("children", []):
            demucs.append({"Value": demuc["id"], "Text": demuc["label"], "ChuDe": chude["id"],
                           "STT": str(demuc.get("orderIndex", "")), "CodePD": demuc.get("codePd")})

            def walk(node, chuong_mapc, idx):
                label = node["label"]
                if label.startswith("Chương "):
                    chuong_mapc = node["mapc"]
                nodes.append({
                    "ID": node["id"],
                    "ChiMuc": chimuc_of(label, idx),
                    "MAPC": node["mapc"],
                    "TEN": label,
                    "ChuDeID": chude["id"],
                    "DeMucID": demuc["id"],
                    # Chương gần nhất chứa node (theo cây), None nếu đề mục không chia chương
                    "ChuongMAPC": chuong_mapc if not label.startswith("Chương ") else None,
                })
                for i, child in enumerate(node.get("children", []), 1):
                    walk(child, chuong_mapc, i)

            for i, child in enumerate(demuc.get("children", []), 1):
                walk(child, None, i)

    for name, data in (("chude", chudes), ("demuc", demucs), ("treeNode", nodes)):
        with open(f"{OUT_DIR}/{name}.json", "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False)
    n_dieu = sum(1 for n in nodes if n["TEN"].startswith("Điều "))
    n_chuong = sum(1 for n in nodes if n["TEN"].startswith("Chương "))
    print(f"{len(chudes)} chủ đề, {len(demucs)} đề mục, {n_chuong} chương, {n_dieu} điều, {len(nodes)} nodes")


if __name__ == "__main__":
    main()
