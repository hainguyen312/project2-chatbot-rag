"""
Nạp thật rag_api với mọi kết nối ngoài là bản giả, để lỗi nạp module nào cũng làm CI đỏ (job docker trong ci.yml).

    docker run --rm --network none -e PYTHONPATH=/app -v "$PWD/scripts/ci:/ci:ro" chatbot-backend:ci python /ci/nap_rag_api.py

Giả ở mức thư viện (pymysql, pymilvus, neo4j, pymongo, firebase_admin, transformers); mã của repo giữ nguyên. Khoá OpenAI
và Tavily là chuỗi giả, hai client này không gọi mạng khi khởi tạo. Có lời gọi mạng nào lọt qua thì báo lỗi.
"""
from __future__ import annotations

import json
import os
import socket
import sys
import tempfile
from collections import defaultdict
from unittest.mock import MagicMock

GOI_MANG: list[str] = []


def _chan_mang() -> None:
    def chan(*a, **k):
        GOI_MANG.append(repr(a[-1] if a and isinstance(a[0], socket.socket) else a[:2]))
        raise OSError("CI: không được gọi mạng khi nạp module")

    socket.socket.connect = chan
    socket.socket.connect_ex = chan
    socket.getaddrinfo = chan


def _moi_truong(tam: str) -> None:
    import dotenv

    dotenv.load_dotenv = lambda *a, **k: False       # chạy ở máy phát triển cũng không đọc khoá thật trong .env
    khoa = os.path.join(tam, "firebase.json")
    with open(khoa, "w", encoding="utf-8") as f:
        json.dump({"project_id": "gia"}, f)
    os.environ.update(
        OPENAI_API_KEY="sk-gia", TAVILY_API_KEY="tvly-gia", FIREBASE_CRED_PATH=khoa, MONGODB_URI="mongodb://gia",
        MYSQL_PASSWORD="gia", NEO4J_PASSWORD="gia", BACKEND_SHARED_SECRET="gia", MEMORY_ENABLED="1", USAGE_METER="0",
        HF_HUB_OFFLINE="1", BM25_CACHE_DIR=tam, LAWDATA_DIR=tam, EVAL_DATA_DIR=tam,
    )
    os.environ.pop("LLM_GATEWAY_API_KEY", None)


def _thay_ket_noi() -> None:
    import firebase_admin
    import neo4j
    import pymilvus
    import pymongo
    import pymysql
    import transformers
    from firebase_admin import credentials

    con_tro = MagicMock(name="cursor")
    con_tro.__enter__.return_value = con_tro
    con_tro.fetchall.return_value = []
    con_tro.fetchone.return_value = defaultdict(int)  # COUNT(*) = 0, đọc được theo số thứ tự lẫn tên cột
    con_tro.__iter__.side_effect = lambda: iter([])
    mysql = MagicMock(name="mysql")
    mysql.__enter__.return_value = mysql
    mysql.cursor.return_value = con_tro
    pymysql.connect = MagicMock(name="pymysql.connect", return_value=mysql)

    pymilvus.connections.connect = MagicMock(name="milvus.connect")
    pymilvus.Collection = MagicMock(name="milvus.Collection")
    neo4j.GraphDatabase.driver = MagicMock(name="neo4j.driver")
    pymongo.MongoClient = MagicMock(name="MongoClient")
    credentials.Certificate = MagicMock(name="Certificate")
    firebase_admin.initialize_app = MagicMock(name="initialize_app")
    for lop in (transformers.AutoTokenizer, transformers.AutoModelForSequenceClassification):
        lop.from_pretrained = MagicMock(name=f"{lop.__name__}.from_pretrained")


def nap():
    tam = tempfile.mkdtemp(prefix="nap-rag-api-")
    _moi_truong(tam)
    _thay_ket_noi()
    _chan_mang()
    import rag_api                                   # lỗi nạp module → traceback, mã thoát 1

    return rag_api


def main() -> None:
    m = nap()
    m.get_bm25()                                     # chờ luồng nền dựng BM25 (kho giả rỗng) xong
    so_duong_dan = len(m.app.openapi()["paths"])     # dựng lược đồ mọi endpoint
    # Các lỗi mà rag_api nuốt lúc khởi động (chỉ in ra rồi tắt tính năng)
    assert m.collection is not None, "Milvus: không nạp được collection"
    assert m.memory_manager is not None and m.memory_manager._ready(), "MemoryManager không khởi tạo được"
    assert not GOI_MANG, f"Có lời gọi mạng khi nạp module: {GOI_MANG}"
    print(f"OK: nạp được rag_api, {so_duong_dan} đường dẫn API")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
