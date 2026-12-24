"""Máy phục vụ mô hình cho phép đo sửa bằng lời (docs/specs/drafting-v1/05-eval.md mục 6). Không chạy trực tiếp: `npm run do:sua` với CO_MO_HINH=1
khởi động nó. GỌI LLM THẬT, dừng gọi khi vượt trần tiền. Chỉ in và trả số tổng hợp, không in câu nào.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.dirname(HERE), HERE]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--env-file", required=True)
    ap.add_argument("--model", default="gpt-4o-mini", help="OPENAI_MODEL của production")
    ap.add_argument("--max-usd", type=float, default=0.4)
    ap.add_argument("--loi-dan", default=None, help="bản lời dặn trong sua_llm.LOI_DAN, mặc định bản production")
    ap.add_argument("--uoc", action="store_true", help="không gọi mô hình: chỉ ước chi phí của từng câu nhận được")
    a = ap.parse_args()
    os.environ.update({"OPENAI_MODEL": a.model, "LLM_PROVIDER": "openai", "LLM_GATEWAY_FALLBACK": "0"})      # đúng model đã nói, không lặng lẽ sang model khác
    import eval_drafting_intent as E
    from services.drafting import sua_llm

    from services import usage_meter

    loi_dan = a.loi_dan or sua_llm.LOI_DAN_DUNG
    if loi_dan not in sua_llm.LOI_DAN:
        sys.exit(f"Không có bản lời dặn {loi_dan}. Có: {', '.join(sua_llm.LOI_DAN)}")
    if a.uoc:
        import threading

        import tiktoken
        khoa = threading.Lock()
        ma = tiktoken.get_encoding("o200k_base")

        class Uoc:                                         # đếm token như một lời gọi thật, không gọi đi đâu
            usd, max_usd, khoa_sai = 0.0, float("inf"), False

            def __init__(self) -> None:
                self.chat = self.completions = self

            def create(self, **k):
                usd = usage_meter.price_usd(a.model, sum(len(ma.encode(m["content"])) + 4 for m in k["messages"]), 0, 60) or 0.0
                with khoa:
                    self.usd += usd
                raise RuntimeError("chỉ ước")

            def tong(self, n):
                return {"so_lan": n, "co_tra_loi": 0, "model": [a.model], "usd": round(self.usd, 4), "ms_trung_vi": None, "ms_cao_nhat": None}
        do = Uoc()
    else:
        do = E.mo_llm(a.env_file, a.max_usd)
    dem = {"hoi": 0, "bo": 0, "qua_tran": 0}
    cho: list[int] = []                                    # người dùng phải chờ bao lâu mỗi câu, kể cả câu bị cắt vì quá giờ

    class May(BaseHTTPRequestHandler):
        def _tra(self, d: dict) -> None:
            b = json.dumps(d, ensure_ascii=False).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(b)))
            self.end_headers()
            self.wfile.write(b)

        def do_GET(self) -> None:
            ms = sorted(cho)
            self._tra({**do.tong(dem["hoi"]), "cho_trung_vi": ms[len(ms) // 2] if ms else None, "cho_95": ms[int(len(ms) * 0.95)] if ms else None,
                      "bi_cat": sum(x >= 1000 * sua_llm.HET_GIO_S for x in ms), "bo_ket_qua": dem["bo"], "qua_tran": dem["qua_tran"], "khoa_sai": do.khoa_sai})

        def do_POST(self) -> None:
            d = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            if do.usd >= do.max_usd:
                dem["qua_tran"] += 1
                return self._tra({"viec": None, "doi": []})
            dem["hoi"] += 1
            t0 = time.monotonic()
            kq = sua_llm.hoi(do, d["loai"], d["cau"], loi_dan=loi_dan)
            ms = round(1000 * (time.monotonic() - t0))
            cho.append(ms)
            dem["bo"] += kq is None
            self._tra({**(kq or {"viec": None, "doi": []}), "ms": ms})

        def log_message(self, *_: object) -> None:
            pass

    ThreadingHTTPServer.request_queue_size = 64
    may = ThreadingHTTPServer(("127.0.0.1", 0), May)
    print(f"CONG {may.server_port}", flush=True)
    may.serve_forever()


if __name__ == "__main__":
    main()
