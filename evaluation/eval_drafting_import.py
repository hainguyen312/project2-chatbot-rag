"""Đo phần đọc file để soạn thảo (docs/specs/drafting-v1/10-sua-file-tai-len.md) trên bộ file giả evaluation/drafting_import.

    python -m evaluation.eval_drafting_import --phan chinh --ly-tuong      không gọi mạng: chỉ đo phần kiểm của code
    python -m evaluation.eval_drafting_import --phan do --uoc              chỉ đếm lượt gọi và ước tính chi phí
    python -m evaluation.eval_drafting_import --phan do --that             TỐN PHÍ, gọi mô hình thật

Đi đúng đường của production: `nhap_tep.tu_file`, và với bản scan thì qua bước xác nhận chữ viết tay. Sau đó áp các bước kiểm mà trình duyệt
làm (ghép giá trị thật, kiểm dạng số). Ô đúng / trống / SAI tính trên giá trị người dùng nhìn thấy.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from types import SimpleNamespace as N
from typing import Any

from evaluation.drafting_import import bo_file as B

from services.contract_review import handwriting as H, ocr_regions as R, pii, v2
from services.contract_review.drafts import MemoryDrafts
from services.drafting import nhap_tep as T

CO = {"DRAFTING": "1", "DRAFTING_USERS": "*", "DRAFTING_TYPES": "vay,xac_nhan_no,uy_quyen_don_gian,thue_nha,dat_coc,mua_ban,ban_xe,dich_vu", "DRAFTING_ALLOW_NHAP": "1",
      "DRAFTING_IMPORT": "1", "DOC_REVIEW_V2": "1", "DOC_REVIEW_HANDWRITING": "1", "DOC_REVIEW_TYPE_GATE": "1"}
GIA = (0.15, 0.60)                     # USD cho 1 triệu token vào, ra của gpt-4o-mini


class GhiLai:
    """Bọc client: giữ lại chữ đã gửi để xem bộ che bỏ sót gì, và số token."""

    def __init__(self, that: Any = None, tra: Any = None):
        self.that, self.tra, self.gui, self.dap, self.vao, self.ra = that, tra, [], [], 0, 0
        self.chat = self.completions = self

    def create(self, **k: Any) -> Any:
        self.gui.append(k["messages"][1]["content"])
        if self.that is None:
            chu = json.dumps(self.tra(k), ensure_ascii=False)
            self.vao += sum(len(m["content"]) for m in k["messages"])
            self.ra += len(chu)
            return N(usage=None, choices=[N(message=N(content=chu))])
        r = self.that.chat.completions.create(**k)
        self.vao += r.usage.prompt_tokens
        self.ra += r.usage.completion_tokens
        self.dap.append(r.choices[0].message.content)
        return r


def _che_dap_an(t: B.Tep, k: dict[str, Any]) -> dict[str, Any]:
    """Câu trả lời lý tưởng, viết lại theo nhãn trong bản đã che mà mô hình nhìn thấy."""
    chu = "\n".join(k["messages"][1]["content"].split("\n")[1:-1])
    goc, _, m = v2._mask(t.chu, T.ten_them)

    def che(s: str) -> str:
        i = goc.find(s)
        if i < 0:
            return s
        j = i + len(s)
        a, b = m.to_masked(i), next((me for o, e, _, me, _ in m.spans if o < j <= e), None)
        return m.text[a:b if b is not None else m.to_masked(j)]
    d = B.tra_loi_ly_tuong(t)
    for x in [*d["o"], *(y for b in d["ben"] for y in b.values())]:
        x["trich"], x["v"] = che(x["trich"]), che(x["v"])
    d["muc_co"] = [int(n) for n, dong in re.findall(r"⟦(\d+)⟧ ([^⟦]*)", chu) if not any(che(x)[:40] in dong for x in t.ngoai)]
    return d


def _trinh_duyet(o: str, v: str, anh_xa: dict[str, str]) -> str:
    """Như `ghepTuFile` ở frontend/src/lib/nhap-tep.ts: ghép giá trị thật rồi kiểm dạng; sai dạng thì để trống."""
    v = pii.unmask(v, anh_xa)
    if o.endswith("can_cuoc"):
        v = re.sub(r"[\s.]", "", v)
        return v if re.fullmatch(r"\d{12}", v) else ""
    if o.endswith("dien_thoai"):
        v = re.sub(r"[\s.]", "", v)
        return v if re.fullmatch(r"0\d{9}", v) else ""
    if o == "so_tai_khoan":
        v = re.sub(r"[\s.]", "", v)
        return v if re.fullmatch(r"\d{4,24}", v) else ""
    if o.endswith("ho_ten") and re.match(r"thị(?!\w)|văn \w+$", v, re.I):
        return ""
    return v


def _giong(o: str, co: str, dung: str) -> bool:
    """Ô chữ mô tả: đúng khi hai bên chứa nhau và phần chung không quá ngắn. Ô khác phải bằng nhau."""
    a, b = (" ".join(re.sub(r"[^\w%]+", " ", x.lower()).split()) for x in (co, dung))
    if a == b:
        return True
    nn = min(len(a), len(b))
    return o in MO_TA and nn >= 5 and (a in b or b in a) and nn >= 0.35 * max(len(a), len(b))


MO_TA = {t["id"] for d in T.LOAI.values() for t in d.khai_bao["truong"] if t["kieu"] == "chu" and not t["id"].endswith("ho_ten")}


def chay(t: B.Tep, that: Any) -> dict[str, Any]:
    store, kho = MemoryDrafts(), H.KhoVung()
    cl = GhiLai(that, lambda k: _che_dap_an(t, k) if "Các ô:" in k["messages"][0]["content"] else {"loai": "khac", "trich": ""})
    ket: dict[str, Any] = {"ma": t.ma, "loai": t.loai, "dang": t.dang, "hoi_loai": False}
    data = B.du_lieu(t)
    try:
        if t.dang == "scan":
            data, dong = B.anh_scan(t)
            tl = H.doc_tai_lieu(data, "a.pdf", "application/pdf", ocr=B.ocr_gia(dong), giu_trang=True)
            hw = {"viec": T.KIND, "text": tl.text, "vung": tl.vung, "anh": tl.anh, "khung": tl.khung_vietocr, "trang_thai": {}, "source": {}, "warnings": [], "trang": tl.trang, "tu": tl.tu}
            p = v2.nhap_soan(hw, store=store, owner="u", kho=kho)
            if tl.vung:
                # người dùng gõ đúng chữ viết tay ở vùng muốn giữ, bỏ qua vùng còn lại; vùng tìm nhầm trên chữ in thì xác nhận chữ máy đọc
                k = R.RONG_ANH / 1654
                bo, muc = {w for x in t.bo for w in x.split()}, []
                for v in tl.vung:
                    x0, y0, x1, y1 = v.box
                    tu = [(w, tay) for d in dong for w, b, tay in d if x0 < (b[0] + b[2]) / 2 * k < x1 and y0 - 12 < (b[1] + b[3]) / 2 * k < y1 + 12]
                    bo_qua = not tu or any(tay and w in bo for w, tay in tu)
                    muc.append({"id": v.id, "trang_thai": "bo_qua"} if bo_qua else {"id": v.id, "trang_thai": "sua", "chu": " ".join(w for w, _ in tu)})
                p = v2.xac_nhan_vung(cl, store=store, owner="u", draft_id=p["draft_id"], items=muc, kho=kho)
                assert not cl.gui, "gọi mô hình trước khi che xong"
            kq = {**T.tu_nhap(cl, p["draft_id"], "", store=store, owner="u", kho=kho), "anh_xa": p["anh_xa"]}
        else:
            kq = T.tu_file(cl, data, t.ten_file, "", store=store, owner="u", kho=kho)
        # file ngoài phạm vi mà hệ thống hỏi loại thì người dùng không chọn; file đúng phạm vi thì họ chọn đúng loại
        ket["hoi_loai"] = kq["buoc"] == "chon_loai"
        if ket["hoi_loai"] and t.loai:
            kq = {**T.tu_nhap(cl, kq["draft_id"], t.loai, store=store, owner="u", kho=kho), "anh_xa": kq["anh_xa"]}
    except Exception as e:                                  # một file lỗi không được làm mất kết quả đã trả tiền của các file khác
        return {**ket, "loi": str(e) if isinstance(e, T.Loi) else f"{type(e).__name__}: {e}", "dap": cl.dap, "buoc": "loi", "sot": [], "dung": [], "trong": list(t.dung), "sai": {}, "goi": len(cl.gui), "vao": cl.vao, "ra": cl.ra}
    gui = "\n".join(cl.gui)
    ket.update(buoc=kq["buoc"], nhan=kq.get("loai"), ten=kq.get("ten"), goi=len(cl.gui), vao=cl.vao, ra=cl.ra, dap=cl.dap, sot=pii.leaked(gui, B.ca_nhan(t)) if gui else [], hoi_vai=bool(kq.get("ben")))
    co: dict[str, str] = {}
    if kq["buoc"] == "xong":
        co = {o: v for o, x in kq["o"].items() if (v := _trinh_duyet(o, x["v"], kq["anh_xa"]))}
        for b in kq["ben"]:                                # người dùng trả lời đúng ai là ai
            ten = _trinh_duyet("ho_ten", b["o"]["ho_ten"]["v"], kq["anh_xa"])
            p = next((o[:-6] for o, v in t.dung.items() if o.endswith("ho_ten") and _giong(o, ten, v)), None)
            co.update({(p or "?") + k: v for k, x in b["o"].items() if (v := _trinh_duyet(k, x["v"], kq["anh_xa"]))})
        ngoai = " ".join(pii.unmask(x["chu"], kq["anh_xa"]) for x in kq["dieu_khoan"])
        ket["ngoai_thieu"] = [x for x in t.ngoai if x[:60] not in ngoai]
        ket["chua_xac_nhan"] = kq["chua_xac_nhan"]
    ket["dung"] = [o for o, v in co.items() if o in t.dung and _giong(o, v, t.dung[o])]
    ket["sai"] = {o: [v, t.dung.get(o, "(file không nói)")] for o, v in co.items() if o not in ket["dung"]}
    ket["trong"] = [o for o in t.dung if o not in co]
    ket["trich"] = {o: kq["o"][o]["trich"] for o in ket["sai"] if o in kq.get("o", {})}
    return ket


def bang(ds: list[dict[str, Any]], ten: str) -> str:
    ra = [f"\n### {ten}", "| Loại | File | Nhận đúng loại | Phải hỏi loại | Ô đúng | Ô để trống | Ô SAI |", "|---|---|---|---|---|---|---|"]
    tong = [0] * 6
    for ma in [*T.LOAI]:
        x = [k for k in ds if k["loai"] == ma]
        if not x:
            continue
        so = [len(x), sum(k.get("nhan") == ma and not k["hoi_loai"] for k in x), sum(k["hoi_loai"] for k in x), *(sum(len(k[c]) for k in x) for c in ("dung", "trong", "sai"))]
        tong = [a + b for a, b in zip(tong, so)]
        o = sum(so[3:]) or 1
        ra.append(f"| {T.LOAI[ma].ten} | {so[0]} | {so[1]} | {so[2]} | " + " | ".join(f"{n} ({n / o:.0%})" for n in so[3:]) + " |")
    o = sum(tong[3:]) or 1
    ra.append(f"| **Cộng** | {tong[0]} | {tong[1]} | {tong[2]} | " + " | ".join(f"{n} ({n / o:.1%})" for n in tong[3:]) + " |")
    return "\n".join(ra)


def main() -> None:
    a = argparse.ArgumentParser()
    a.add_argument("--phan", default="chinh")
    a.add_argument("--that", action="store_true")
    a.add_argument("--uoc", action="store_true")
    a.add_argument("--ly-tuong", action="store_true")
    a.add_argument("--chi", default="")
    a.add_argument("--ghi", default="")
    x = a.parse_args()
    os.environ.update(CO)
    assert x.that + x.uoc + x.ly_tuong == 1, "chọn đúng một trong --that, --uoc, --ly-tuong"
    ds = [t for p in x.phan.split(",") for t in B.doc(p) if t.ma.startswith(x.chi)]
    that = None
    if x.that:
        from openai import OpenAI

        that = OpenAI(max_retries=1)
    t0 = time.monotonic()
    with ThreadPoolExecutor(6) as ex:
        kq = list(ex.map(lambda t: chay(t, that), ds))
    goi, vao, ra = (sum(k[c] for k in kq) for c in ("goi", "vao", "ra"))
    if x.ghi:
        with open(x.ghi, "w", encoding="utf-8") as f:
            json.dump({"mo_hinh": T.MODEL, "phan": x.phan, "luot_goi": goi, "token_vao": vao, "token_ra": ra, "file": kq}, f, ensure_ascii=False, indent=1)
    if not x.that:
        vao, ra = vao // 2, ra // 2                        # ước lượng dư: tiếng Việt khoảng 2,5-3 ký tự một token
    print(f"Mô hình: {T.MODEL if x.that else T.MODEL + ' (chưa gọi)'} · phần {x.phan} · {len(ds)} file · {goi} lượt gọi · {vao:,} token vào · {ra:,} token ra · ${vao / 1e6 * GIA[0] + ra / 1e6 * GIA[1]:.4f} · {time.monotonic() - t0:.0f}s")
    if x.uoc:
        return
    for ten, loc in (("Word, PDF có chữ, TXT", lambda k: k["dang"] != "scan"), ("Bản scan", lambda k: k["dang"] == "scan")):
        co = [k for k in kq if loc(k) and k["loai"]]
        if co:
            print(bang(co, ten))
    ngoai = [k for k in kq if not k["loai"]]
    nham = [k["ma"] for k in ngoai if k["buoc"] == "xong"]
    print(f"\nNgoài phạm vi: {len(ngoai)} file, nhận nhầm {len(nham)} {nham}, phải hỏi loại {sum(k['buoc'] == 'chon_loai' for k in ngoai)}")
    sot = {k["ma"]: k["sot"] for k in kq if k["sot"]}
    print(f"Bộ che bỏ sót: {sum(map(len, sot.values()))} giá trị {sot}")
    for k in kq:
        if k["loai"] and (k["sai"] or k["trong"] or k.get("loi") or k.get("ngoai_thieu") or k.get("nhan") != k["loai"]):
            print(f"- {k['ma']}: {k['buoc']} {k.get('ten') if k['buoc'] != 'xong' else ''} {k.get('loi', '')} trống {k['trong']} SAI {k['sai']} {k.get('trich') or ''} điều khoản chưa nêu {k.get('ngoai_thieu')}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
