"""Máy phục vụ mô hình cho phép đo sửa bằng lời (docs/specs/drafting-v1/05-eval.md mục 6). Không chạy trực tiếp: `npm run do:sua` với CO_MO_HINH=1
khởi động nó. GỌI LLM THẬT, dừng gọi khi vượt trần tiền. Chỉ in và trả số tổng hợp, không in câu nào.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.dirname(HERE), HERE]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--env-file", required=True)
    ap.add_argument("--model", default="gpt-4o-mini", help="OPENAI_MODEL của production")
    ap.add_argument("--max-usd", type=float, default=0.4)
    a = ap.parse_args()
    os.environ.update({"OPENAI_MODEL": a.model, "LLM_PROVIDER": "openai", "LLM_GATEWAY_FALLBACK": "0"})      # đúng model đã nói, không lặng lẽ sang model khác
    import eval_drafting_intent as E
    from services.drafting import sua_llm

    do, dem = E.mo_llm(a.env_file, a.max_usd), {"hoi": 0, "bo": 0, "qua_tran": 0}

    class May(BaseHTTPRequestHandler):
        def _tra(self, d: dict) -> None:
            b = json.dumps(d, ensure_ascii=False).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(b)))
            self.end_headers()
            self.wfile.write(b)

        def do_GET(self) -> None:
            self._tra({**do.tong(dem["hoi"]), "bo_ket_qua": dem["bo"], "qua_tran": dem["qua_tran"], "khoa_sai": do.khoa_sai})

        def do_POST(self) -> None:
            d = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            if do.usd > do.max_usd:
                dem["qua_tran"] += 1
                return self._tra({"viec": None, "doi": []})
            dem["hoi"] += 1
            kq = sua_llm.hoi(do, d["loai"], d["cau"])
            dem["bo"] += kq is None
            self._tra(kq or {"viec": None, "doi": []})

        def log_message(self, *_: object) -> None:
            pass

    ThreadingHTTPServer.request_queue_size = 64
    may = ThreadingHTTPServer(("127.0.0.1", 0), May)
    print(f"CONG {may.server_port}", flush=True)
    may.serve_forever()


if __name__ == "__main__":
    main()
