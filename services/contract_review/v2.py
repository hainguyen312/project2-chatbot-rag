"""
Luồng v2 bước 4 (03-thiet-ke.md mục 1, 3, 11, 12), sau cờ DOC_REVIEW_V2:

- `prepare`: chuẩn hoá → che dữ liệu cá nhân → bóc loại HĐ, các bên, ngày ký (fields.py) → lưu draft (chỉ bản đã
  che) → trả cho trình duyệt: draft_id, gợi ý, bảng ánh xạ nhãn (trình duyệt giữ, backend không lưu).
- `analyze_events`: nhận draft_id + bên người dùng chọn + loại/ngày ký (sửa được) → chạy phân tích v1 trên bản đã
  che (loại chủ thể các bên lấy từ prepare) → result v2 tối thiểu. Kết quả trả về vẫn ĐÃ CHE; trình duyệt thay nhãn
  bằng bảng ánh xạ của nó. Lịch sử lưu bản đã che.

Bước 4 chưa đổi cách phân tích: bên và loại người dùng chọn được ghi vào kết quả cho các bước sau (rule bước 5, tầng
bất lợi theo bên bước 7).
"""
from __future__ import annotations

import re
import time
import unicodedata
from datetime import date
from typing import Any, Callable, Iterator, Optional

from services.contract_review import contract_types as T
from services.contract_review import fields as F
from services.contract_review import party as P
from services.contract_review import pii

DRAFT_EXPIRED = "Bản nháp rà soát đã hết hạn hoặc không tồn tại. Vui lòng gửi lại văn bản."
GENERIC_ERROR = "Có lỗi khi phân tích văn bản, vui lòng thử lại sau."
CAN_XAC_NHAN_LOAI = "Hệ thống chưa chắc về loại hợp đồng. Hãy xác nhận loại hợp đồng trước khi rà soát."


class V2Error(Exception):
    pass


def _nfc(text: str) -> str:
    return unicodedata.normalize("NFC", text or "").replace("\xa0", " ").replace("\r\n", "\n")


def prepare(client: Any, raw_text: str, *, store: Any, owner: str, source: dict[str, Any],
            warnings: Optional[list[str]] = None) -> dict[str, Any]:
    text, truncated, masked = _mask(raw_text)
    so_nhan = masked.summary()
    print(f"[ReviewV2] prepare: che {so_nhan}")                      # chỉ số đếm
    return _prepare_masked(client, masked.text, store=store, owner=owner, source=source, warnings=warnings,
                           so_nhan=so_nhan, truncated=truncated, mapping=masked.mapping, chars=len(text))


def _prepare_masked(client: Any, masked_text: str, *, store: Any, owner: str, source: dict[str, Any],
                    warnings: Optional[list[str]], so_nhan: dict[str, int], truncated: bool,
                    mapping: dict[str, str], chars: int, loai_chon: tuple[str, str | None] | None = None,
                    vung: Optional[list[dict[str, Any]]] = None) -> dict[str, Any]:
    from services import doc_review as dr

    f = F.extract(client, masked_text)
    if vung:                               # bước 4b: ngày ký chạm vùng viết tay chưa xác nhận → coi như không có
        from services.contract_review import handwriting as H
        f["ngay_ky"] = H.ngay_ky_hop_le(f.get("ngay_ky"), masked_text, H.khoang_chua(vung))
    if loai_chon:                          # loại người dùng đã chọn ở thẻ trong chat (bước 4d): thắng loại hệ thống đoán
        ma, goi_y = loai_chon
        f["loai_hop_dong"] = {**f["loai_hop_dong"], "ma": ma, "phu": [], "do_tin_cay": "cao", "nguon": "nguoi_dung",
                              "ten_goi_y": goi_y, "ten": T.ten(ma, goi_y), "muc_ho_tro": T.muc_ho_tro(ma)}
        f["cac_ben"] = P.gan_vai_tro(f["cac_ben"], ma)
        f["ben_goi_y"] = P.ben_goi_y(f["cac_ben"], ma)
    warnings = list(warnings or [])
    if truncated:
        warnings.append(f"Văn bản dài, chỉ phân tích {dr.MAX_DOC_CHARS:,} ký tự đầu".replace(",", ".")
                        + " — các điều khoản phía sau có thể chưa được rà soát.")
    did = store.put(owner, {"masked_text": masked_text, "fields": f, "source": source, "warnings": warnings,
                            "so_nhan": so_nhan, "truncated": truncated, **({"vung": vung} if vung else {})})
    vai_tro_chuan = [{"ma": r.ma, "ten": r.ten} for r in (T.get(f["loai_hop_dong"]["ma"]).vai_tro
                                                          if T.get(f["loai_hop_dong"]["ma"]) else ())]
    out = {
        "draft_id": did,
        "het_han_sau_giay": getattr(store, "ttl_s", 1800),
        "loai_hop_dong": f["loai_hop_dong"],
        "cac_loai": [{"ma": t.loai, "ten": t.ten} for t in T.all_types()] + [{"ma": T.KHAC, "ten": "Loại khác"}],
        "cac_ben": [{k: b.get(k) for k in ("ma", "ten", "vai_tro_text", "bi_danh", "nhan", "loai_chu_the",
                                            "trich_dan")} for b in f["cac_ben"]],
        "vai_tro_chuan": vai_tro_chuan,
        "ben_goi_y": f["ben_goi_y"],
        "ngay_ky": f["ngay_ky"],
        "anh_xa": mapping,                 # chỉ cho trình duyệt: không lưu, không log
        "so_nhan": so_nhan,
        "warnings": warnings,
        "document": {**source, "chars": chars, "truncated": truncated},
    }
    from services.contract_review import flags as _flags
    if _flags.on(_flags.TYPE_GATE):         # bước 4e (mục 11, 12): loại nào được rà soát, loại đoán chưa chắc thì hỏi lại
        out["loai_hop_dong"] = {**out["loai_hop_dong"], "ho_tro": T.ho_tro(out["loai_hop_dong"]["ma"])}
        out["cac_loai"] = [{**c, "ho_tro": T.ho_tro(c["ma"])} for c in out["cac_loai"]]
        out["xac_nhan_loai"] = out["loai_hop_dong"].get("do_tin_cay") != "cao"
    if _flags.on(_flags.REMEDIES):          # bước 9 (mục 15): giao diện hỏi tình trạng hợp đồng cùng lúc chọn bên
        from services.contract_review import remedies as _rm
        out["hoi_tinh_trang"] = True
        out["cac_tinh_trang"] = [{"ma": k, "ten": v} for k, v in _rm.TEN_TINH_TRANG.items()]
    return out


def _mask(raw_text: str, ten_them: Optional[Callable[[str], Any]] = None) -> tuple[str, bool, Any]:
    from services import doc_review as dr

    text, truncated = dr.prepare_text(_nfc(raw_text))
    try:
        return text, truncated, pii.mask(text, ten_them(text)) if ten_them else pii.mask(text)
    except Exception as e:                  # không để lỗi che làm lộ bản gốc
        print(f"[ReviewV2] che dữ liệu cá nhân lỗi: {type(e).__name__}")
        raise V2Error(GENERIC_ERROR)


def _cac_loai() -> list[dict[str, Any]]:
    from services.contract_review import intake as I
    return [{"ma": t.loai, "ten": t.ten, "ho_tro": I.ho_tro(t.loai)} for t in T.all_types()] + \
        [{"ma": T.KHAC, "ten": "Loại khác", "ho_tro": I.ho_tro(T.KHAC)}]


def intake(client: Any, raw_text: str, *, store: Any, owner: str, source: dict[str, Any],
           warnings: Optional[list[str]] = None, cau_hoi: str = "") -> dict[str, Any]:
    """
    Bước 4d (03-thiet-ke.md mục 14): tài liệu gửi vào ô chat → che → nhận diện (code; LLM trên bản đã che chỉ khi
    chua_chac) → hành động cho ô chat. Lưu bản nháp đã che 30 phút (`intake_id`) cho [Rà soát] (prepare từ bản nháp,
    không gửi lại file) hoặc làm ngữ cảnh một lượt chat. Không gọi gì khác trước khi người dùng bấm.
    """
    from services import doc_review as dr
    from services.contract_review import intake as I

    if source.get("type") == "text" and len(" ".join((raw_text or "").split())) < I.NGUONG_CHU:
        return {"hanh_dong": "tin_nhan", "intake_id": None}          # chữ ngắn: tin nhắn thường, không lưu gì
    text, truncated, masked = _mask(raw_text)
    if source.get("type") == "text" and not cau_hoi:
        cau_hoi = I.cau_kem_chu_dan(masked.text, I.tieu_de(masked.text))
    r = I.xu_ly(client, masked.text, cau_hoi=cau_hoi)
    so_nhan = masked.summary()
    print(f"[ReviewV2] intake: {r['ket_qua']} {r['hanh_dong']} llm={r['goi_llm']} che {so_nhan}")   # không nội dung
    warnings = list(warnings or [])          # bản nháp không giữ câu báo cắt chữ: prepare tự thêm câu đầy đủ
    did = store.put(owner, {"kind": "intake", "masked_text": masked.text, "source": source, "warnings": warnings,
                            "so_nhan": so_nhan, "truncated": truncated, "chars": len(text),
                            "intake": {"ket_qua": r["ket_qua"], "loai": r["loai"]}})
    return {
        "intake_id": did,
        "het_han_sau_giay": getattr(store, "ttl_s", 1800),
        "ket_qua": r["ket_qua"],
        "loai_hop_dong": r["loai"],
        "hanh_dong": r["hanh_dong"],
        "muon_ra_soat": r["muon_ra_soat"],
        "cac_loai": _cac_loai(),
        "anh_xa": masked.mapping,          # chỉ cho trình duyệt: không lưu, không log
        "so_nhan": so_nhan,
        "warnings": warnings + ([f"Văn bản dài, chỉ đọc {dr.MAX_DOC_CHARS:,} ký tự đầu".replace(",", ".")]
                                if truncated else []),
        "document": {**source, "chars": len(text), "truncated": truncated},
    }


def intake_scan(client: Any, tl: Any, *, store: Any, owner: str, source: dict[str, Any], cau_hoi: str = "",
                kho: Any = None) -> dict[str, Any]:
    """Bước 4b qua ô chat: bản scan → nhận diện như `intake` trên văn bản mà mọi vùng viết tay còn để trống (chưa xác
    nhận, không tin chữ OCR); dữ liệu vùng (ảnh cắt, chữ thô) giữ trong bộ nhớ tiến trình theo `intake_id` để [Rà soát]
    hiện màn xác nhận vùng như /review."""
    from services.contract_review import handwriting as H

    hw = {"text": tl.text, "vung": tl.vung, "anh": tl.anh, "khung": tl.khung_vietocr, "trang_thai": {},
          "source": source, "warnings": list(tl.warnings)}
    merged, _ = H.ghep(hw["text"], hw["vung"], {})
    out = intake(client, merged, store=store, owner=owner, source=source, warnings=hw["warnings"], cau_hoi=cau_hoi)
    if out.get("intake_id"):
        (kho or H.KHO).put(out["intake_id"], owner, hw)
        out["vung_viet_tay"] = len(tl.vung)
    return out


def intake_doc(store: Any, owner: str, intake_id: str) -> dict[str, Any] | None:
    """Bản nháp intake của chính người dùng, còn hạn; không có → None (cùng một kết quả cho mã của người khác)."""
    if not intake_id or not re.fullmatch(r"[0-9a-f]{32}", intake_id):
        return None
    d = store.get(owner, intake_id)
    return d if d and d.get("kind") == "intake" else None


def prepare_from_intake(client: Any, *, store: Any, owner: str, intake_id: str, contract_type: str = "",
                        ten_loai: str = "", kho: Any = None) -> dict[str, Any]:
    """[Rà soát] trong chat: như `prepare` nhưng lấy bản đã che từ bản nháp intake (người dùng đã bấm nên được gọi LLM
    bóc trường). Không trả `anh_xa`: trình duyệt đã giữ từ bước intake. Loại người dùng chọn ở thẻ → nguồn người dùng."""
    d = intake_doc(store, owner, intake_id)
    if d is None:
        raise V2Error(DRAFT_EXPIRED)
    chon = None
    if contract_type and (contract_type in T.codes() or contract_type == T.KHAC):
        chon = (contract_type, (" ".join(ten_loai.split())[:80] or None) if contract_type == T.KHAC else None)
    from services.contract_review import handwriting as H

    kho = kho or H.KHO
    hw = kho.get(intake_id, owner)
    if hw is not None:                     # bản scan (bước 4b): vùng viết tay cần xác nhận, như /review
        return _prepare_vung(client, {**hw, "loai_chon": chon}, store=store, owner=owner, kho=kho)
    return _prepare_masked(client, d["masked_text"], store=store, owner=owner, source=d["source"],
                           warnings=d.get("warnings"), so_nhan=d.get("so_nhan") or {},
                           truncated=bool(d.get("truncated")), mapping={},
                           chars=int(d.get("chars") or len(d["masked_text"])), loai_chon=chon)


def _parse_iso(s: str | None) -> date | None:
    try:
        return date.fromisoformat((s or "").strip()) if s else None
    except ValueError:
        return None


def build_meta(draft: dict[str, Any], *, party: str, contract_type: str | None, ten_loai: str | None,
               signed_on: str | None, today: date | None = None) -> dict[str, Any]:
    """Khuôn v2 tối thiểu: lựa chọn của người dùng thắng gợi ý của hệ thống."""
    f = draft["fields"]
    goi_y = f["loai_hop_dong"]
    if contract_type and contract_type not in T.codes() + [T.KHAC]:
        raise V2Error("Loại hợp đồng không hợp lệ")
    if contract_type and contract_type != goi_y["ma"]:
        ma, nguon = contract_type, "nguoi_dung"
        ten_g = (ten_loai or "").strip()[:80] or None
    else:
        ma, nguon = goi_y["ma"], goi_y["nguon"]
        ten_g = goi_y.get("ten_goi_y")
        if ma == T.KHAC and (ten_loai or "").strip():
            ten_g, nguon = ten_loai.strip()[:80], "nguoi_dung"
    cac_ben = P.gan_vai_tro([{k: v for k, v in b.items() if k not in ("ma", "ten")} for b in f["cac_ben"]], ma)
    lhd = T.get(ma)
    if party.startswith("["):              # trình duyệt gửi nhãn che của bên: ổn định khi người dùng đổi loại HĐ
        party = next((b["ma"] for b in cac_ben if b["nhan"] == party), party)
    hop_le ={b["ma"] for b in cac_ben} | {r.ma for r in (lhd.vai_tro if lhd else ())} | {"trung_lap"}
    if party not in hop_le:
        raise V2Error("Bên đã chọn không có trong hợp đồng")
    ngay = _parse_iso(signed_on)
    if ngay:
        ngay_ky, ngay_nguon = ngay.isoformat(), ("hop_dong" if f.get("ngay_ky") and
                                                 f["ngay_ky"]["gia_tri"] == ngay.isoformat() else "nguoi_dung")
    elif f.get("ngay_ky"):
        ngay_ky, ngay_nguon = f["ngay_ky"]["gia_tri"], "hop_dong"
    else:
        ngay_ky, ngay_nguon = (today or date.today()).isoformat(), "mac_dinh_hom_nay"
    ten_ben = next((b["ten"] for b in cac_ben if b["ma"] == party),
                   next((r.ten for r in (lhd.vai_tro if lhd else ()) if r.ma == party), "Trung lập"))
    pham_vi = [] if lhd else [T.CHUA_CO_BO_RIENG]
    return {
        "version": 2,
        "ben_nguoi_dung": party,
        "ben_nguoi_dung_ten": ten_ben,
        "loai_hop_dong": {"ma": ma, "ten": T.ten(ma, ten_g), "phu": goi_y.get("phu") if ma == goi_y["ma"] else [],
                          "muc_ho_tro": T.muc_ho_tro(ma), "nguon": nguon},
        "ngay_ky": ngay_ky,
        "ngay_ky_nguon": ngay_nguon,
        "cac_ben_v2": [{k: b.get(k) for k in ("ma", "ten", "nhan", "loai_chu_the")} for b in cac_ben],
        "pham_vi": pham_vi,
        "chu_the": P.chu_the(cac_ben),
        "ben_goi": ten_goi_ben(cac_ben, party, ten_ben),
    }


def ten_goi_ben(cac_ben: list[dict[str, Any]], party: str, ten_ben: str) -> dict[str, list[str]] | None:
    """Tên gọi (trên bản đã che) của bên người dùng và các bên kia, để code nhận bên chịu thiệt mà LLM ghi (bước 7):
    vai trò ("Bên thuê"), bí danh ("Bên B"), nhãn che ("[CA_NHAN_2]"). "trung_lap" → None (không lọc theo bên)."""
    if party == "trung_lap":
        return None

    def goi(b: dict[str, Any]) -> list[str]:
        return list(dict.fromkeys(x for x in (b.get("ten"), b.get("vai_tro_text"), b.get("bi_danh"), b.get("nhan")) if x))

    toi = [b for b in cac_ben if b.get("ma") == party]
    kia = [b for b in cac_ben if b.get("ma") != party]
    nguoi_dung = goi(toi[0]) if toi else [ten_ben]
    ben_kia = [x for b in kia for x in goi(b) if x not in nguoi_dung]
    return {"nguoi_dung": nguoi_dung, "ben_kia": ben_kia}


def analyze_events(inner: Callable[..., Iterator[dict[str, Any]]], client: Any, search: Any, *, store: Any,
                   owner: str, draft_id: str, party: str, contract_type: str | None = None,
                   ten_loai: str | None = None, signed_on: str | None = None,
                   on_result: Any = None, web_search: Any = None,
                   stats: Any = None, tinh_trang: str | None = None) -> Iterator[dict[str, Any]]:
    """`inner` là `doc_review.review_events`. Lỗi đầu vào → một sự kiện error, không gọi LLM.
    Cờ DOC_REVIEW_TYPE_GATE (bước 4e): loại chưa hỗ trợ → một result `trang_thai: chua_ho_tro`, không gọi LLM rà
    soát, không tra cứu, không lưu lịch sử; `stats` (unsupported_stats) đếm tên loại.
    Cờ DOC_REVIEW_REMEDIES (bước 9): `tinh_trang` của hợp đồng → `huong_xu_ly` cho từng phát hiện (code chọn) và câu
    sửa gợi ý khi chưa ký (một lời gọi LLM, code kiểm)."""
    draft = store.get(owner, draft_id) if draft_id else None
    if not draft:
        yield {"type": "error", "message": DRAFT_EXPIRED}
        return
    try:
        meta = build_meta(draft, party=party, contract_type=contract_type, ten_loai=ten_loai, signed_on=signed_on)
    except V2Error as e:
        yield {"type": "error", "message": str(e)}
        return
    chu_the = meta.pop("chu_the")
    ben_goi = meta.pop("ben_goi")
    tl = None
    from services.contract_review import flags as _flags
    if _flags.on(_flags.TYPE_GATE):
        goi_y = draft["fields"]["loai_hop_dong"]
        if goi_y.get("do_tin_cay") != "cao" and not contract_type:
            yield {"type": "error", "message": CAN_XAC_NHAN_LOAI}
            return
        meta["loai_hop_dong"]["ho_tro"] = T.ho_tro(meta["loai_hop_dong"]["ma"])
        if not meta["loai_hop_dong"]["ho_tro"]:
            if stats is not None:
                try:
                    stats.record(meta["loai_hop_dong"]["ten"])
                except Exception as e:      # thống kê lỗi không làm hỏng lượt của người dùng
                    print(f"[ReviewV2] đếm loại chưa hỗ trợ lỗi: {type(e).__name__}")
            print("[ReviewV2] loại chưa hỗ trợ: không rà soát")
            yield chua_ho_tro_result(meta, draft)
            return
    vung = list(draft.get("vung") or [])       # bước 4b: vùng viết tay (offset trên bản đã che, không có chữ)
    if vung:
        from services.contract_review import handwriting as H
    ks = H.khoang_chua(vung) if vung else []
    if _flags.on(_flags.RULES):
        from services.contract_review.rules import apply as rules_apply
        yield {"type": "status", "stage": "rules", "text": "Đang kiểm các mức luật định bằng phép tính…"}
        tl = rules_apply.run(client, draft["masked_text"], meta)
        if ks:
            tl = H.chan_rule(tl, ks)
        print(f"[DocReview] tầng luật: {rules_apply.dumps_stats(tl)}")     # chỉ số lượng

    dm = None
    if _flags.on(_flags.CHECKLIST):
        from services.contract_review import checklist as _cl
        yield {"type": "status", "stage": "checklist", "text": "Đang kiểm danh mục điều khoản cần có…"}
        dm = _cl.run(client, draft["masked_text"], meta, vung_chua_xac_nhan=ks or None)
        print(f"[DocReview] tầng danh mục: {dm['trang_thai']} {dm['thong_ke']}")     # chỉ số đếm

    sua_cache: dict[str, Any] = {}
    remedies_on = _flags.on(_flags.REMEDIES)
    if remedies_on:
        from services.contract_review import remedies as _rm
        tt = _rm.tinh_trang(tinh_trang)
        ben_ten = "" if meta["ben_nguoi_dung"] == "trung_lap" else meta["ben_nguoi_dung_ten"]

    sc_stats = None
    if _flags.on(_flags.SCOPED_SEARCH):
        from services import doc_review as _dr
        from services.contract_review import scope as _scope
        sc_stats = _scope.Stats()
        search = _scope.search_fn(search, meta["loai_hop_dong"]["ma"], meta["cac_ben_v2"],
                                  top_k=_dr.ARTICLES_PER_RISK, stats=sc_stats)

    def full(result: dict[str, Any], doc_text: str) -> dict[str, Any]:
        out = _merge(result, meta, draft)
        if sc_stats is not None:
            from services.contract_review import scope as _scope
            vbs, thieu = _scope.pham_vi(meta["loai_hop_dong"]["ma"])
            out["tra_cuu_pham_vi"] = {**sc_stats.as_dict(), "thieu_trong_kho": list(thieu),
                                      "van_ban": list(dict.fromkeys(v.ten for v in vbs if v.ten))}
        if tl is not None:
            from services.contract_review.rules import apply as rules_apply
            out = rules_apply.merge(out, tl, doc_text)
        if _flags.on(_flags.EFFECTIVE_DATE):
            from services.contract_review import effective
            out = effective.apply(out, meta["ngay_ky"])
        if dm is not None:
            from services.contract_review import checklist as _cl
            out = _cl.merge(out, dm)
        if vung:
            out = H.danh_dau(out, vung, doc_text)
        if remedies_on:
            out = _rm.apply(out, tt)
            if tt in _rm.CAN_SUA:
                sua, dem = _rm.cau_sua(client, out["canh_bao"], draft["masked_text"], ben_ten=ben_ten,
                                       cache=sua_cache)
                if dem:
                    print(f"[ReviewV2] câu sửa bỏ: {dem}")       # chỉ số đếm
                out = _rm.gan_cau_sua(out, sua)
        return out

    def hook(result: dict[str, Any], doc_text: str) -> dict[str, Any]:
        merged = full(result, doc_text)
        return on_result(merged, doc_text) if on_result else {}

    for ev in inner(client, search, draft["masked_text"], source=dict(draft.get("source") or {}),
                    warnings=list(draft.get("warnings") or []), on_result=hook if on_result else None,
                    web_search=web_search, chu_the=chu_the,
                    **({"ben_nguoi_dung": ben_goi} if ben_goi and _flags.on(_flags.PARTY_RISK) else {})):
        if ev.get("type") == "result":
            # Bước 10: bản đã che đi kèm kết quả cho trình duyệt tô sáng câu trích (offset trên bản này). Chỉ trong sự
            # kiện gửi trình duyệt; kết quả lưu lịch sử (hook ở trên) không có, lịch sử đã lưu `text` riêng.
            ev = {**full(ev, draft["masked_text"]), "van_ban": draft["masked_text"]}
        yield ev


def chua_ho_tro_result(meta: dict[str, Any], draft: dict[str, Any]) -> dict[str, Any]:
    """Result của loại chưa hỗ trợ (mục 12): không có kết luận rà soát nào, chỉ thông báo + thông tin đã nhận."""
    from services import doc_review as dr

    src = dict(draft.get("source") or {})
    ten_loai = meta["loai_hop_dong"]["ten"]
    base = {
        "type": "result",
        "trang_thai": "chua_ho_tro",
        "thong_bao": T.thong_bao_chua_ho_tro(ten_loai),
        "document": {**src, "chars": len(draft.get("masked_text") or ""), "truncated": bool(draft.get("truncated"))},
        "loai_van_ban": ten_loai, "tieu_de": "", "tom_tat": "", "cac_ben": [], "y_chinh": [], "rui_ro": [],
        "thieu_sot": [], "canh_bao": [], "can_xem_lai": [], "passages": [],
        "warnings": list(draft.get("warnings") or []),
        "disclaimer": dr.DISCLAIMER,
    }
    out = _merge(base, {**meta, "pham_vi": []}, draft)
    return out


def _merge(result: dict[str, Any], meta: dict[str, Any], draft: dict[str, Any]) -> dict[str, Any]:
    out = {**result, **meta}
    out["warnings"] = list(result.get("warnings") or []) + [w for w in meta["pham_vi"]
                                                           if w not in (result.get("warnings") or [])]
    out["che_du_lieu"] = {"so_nhan": draft.get("so_nhan") or {}, "vi_tri_tren": "ban_da_che",
                          "thay_nhan": "trinh_duyet"}
    return out


def extract_input(data: bytes | None, filename: str, content_type: str, url: str,
                  text: str) -> tuple[str, list[str], dict[str, Any]]:
    """Lấy chữ từ file / link / chữ dán như `/review/analyze` v1 → (chữ, cảnh báo, nguồn). Lỗi → ReviewError."""
    from urllib.parse import urlparse

    from services import doc_review as dr

    if data is not None:
        if len(data) > dr.MAX_UPLOAD_BYTES:
            raise dr.ReviewError("File lớn hơn 15MB")
        raw, warnings = dr.text_from_bytes(data, filename, content_type)
        return raw, warnings, {"type": "file", "name": filename}
    if url:
        body, ct, final_url = dr.fetch_link(url)
        raw, warnings = dr.text_from_bytes(body, urlparse(final_url).path, ct)
        return raw, warnings, {"type": "url", "url": url}
    if text:
        return text, [], {"type": "text"}
    raise dr.ReviewError("Hãy chọn file, dán link hoặc dán nội dung văn bản")


# ── Bước 4b: bản scan / ảnh, vùng viết tay cần xác nhận (03-thiet-ke.md mục 9) ──────────────────────────────────
ANH_CHUA_DOC = ("Máy chủ chưa đọc được ảnh (chưa có bộ nhận dạng chữ). Hãy gửi bản PDF có lớp chữ, file Word, "
                "hoặc dán nội dung văn bản.")
HET_HAN_SCAN = "Bản nháp đã hết hạn lưu tạm (30 phút). Bạn gửi lại file nhé."
ANH_MO = ("Ảnh chụp chưa đủ rõ để đọc chữ. Bạn chụp lại thẳng, đủ sáng, thấy trọn trang giấy, hoặc gửi file Word.")


def doc_scan(data: Optional[bytes], filename: str, content_type: str, *, giu_trang: bool = False) -> Any:
    """Cờ DOC_REVIEW_HANDWRITING (+ V2): file là PDF có trang scan hoặc ảnh (cờ IMAGES) → TaiLieu; còn lại → None (đi
    đường cũ). Ảnh mà máy chủ chưa OCR được → ReviewError rõ ràng; PDF scan khi chưa có Tesseract → None (đường cũ báo
    trang scan như trước)."""
    from services import doc_review as dr
    from services.contract_review import flags as _flags
    from services.contract_review import handwriting as H
    from services.contract_review import ocr_regions as R

    if data is None or not (_flags.on(_flags.HANDWRITING) and _flags.on(_flags.V2)):
        return None
    if len(data) > dr.MAX_UPLOAD_BYTES:
        raise dr.ReviewError("File lớn hơn 15MB")
    anh = H.la_anh(data, filename, content_type) and not H.la_pdf(data, filename, content_type)
    try:
        t0 = time.monotonic()
        tl = H.doc_tai_lieu(data, filename, content_type, **({"giu_trang": True} if giu_trang else {}))
        if tl is not None:
            print(f"[ReviewV2] OCR {tl.trang_ocr} trang, {len(tl.vung)} vùng, {tl.thong_ke}, "
                  f"{time.monotonic() - t0:.1f}s")      # chỉ số đếm
            if len(dr._normalize(tl.text.replace(R.CHO_TRONG, " "))) < dr.MIN_DOC_CHARS:
                raise dr.ReviewError(ANH_MO)
        return tl
    except R.OCRKhongSanSang as e:
        print(f"[ReviewV2] OCR không sẵn sàng: {e}")
        if anh:
            raise dr.ReviewError(ANH_CHUA_DOC)
        return None
    except dr.ReviewError:
        raise
    except Exception as e:                  # file hỏng: báo chung, không log nội dung
        print(f"[ReviewV2] đọc bản scan lỗi: {type(e).__name__}")
        raise dr.ReviewError("Không đọc được bản scan/ảnh này.")


def doc_dau_vao(data: Optional[bytes], filename: str, content_type: str, url: str,
                text: str) -> tuple[Any, str, list[str], dict[str, Any]]:
    """File / link / chữ dán → (TaiLieu nếu là bản scan, chữ, cảnh báo, nguồn). Link tải MỘT lần rồi đi cùng đường với
    file (bước 4b: link trỏ tới PDF scan cũng có vùng viết tay cần xác nhận). Không phải scan → như `extract_input`."""
    from urllib.parse import urlparse

    from services import doc_review as dr

    if data is None and url:
        body, ct, final_url = dr.fetch_link(url)
        source = {"type": "url", "url": url}
        tl = doc_scan(body, urlparse(final_url).path, ct)
        if tl is not None:
            return tl, "", [], source
        raw, warnings = dr.text_from_bytes(body, urlparse(final_url).path, ct)
        return None, raw, warnings, source
    tl = doc_scan(data, filename, content_type)
    if tl is not None:
        return tl, "", [], {"type": "file", "name": filename}
    raw, warnings, source = extract_input(data, filename, content_type, url, text)
    return None, raw, warnings, source


def _prepare_vung(client: Any, hw: dict[str, Any], *, store: Any, owner: str, kho: Any) -> dict[str, Any]:
    """Ghép trạng thái vùng → che → bóc trường (như prepare) → draft mới; dữ liệu thô sang draft mới ở `kho`."""
    from services.contract_review import flags as _flags
    from services.contract_review import handwriting as H
    from services.contract_review.ocr_regions import CHO_TRONG as R_CHO

    if hw.get("viec") == "soan":            # file gửi để soạn thảo (drafting-v1/10): không bóc trường, không gọi LLM ở bước này
        return nhap_soan(hw, store=store, owner=owner, kho=kho)
    merged, ds = H.ghep(hw["text"], hw["vung"], hw["trang_thai"])
    text, truncated, masked = _mask(merged)
    if not merged.startswith(text):         # offset vùng dựa trên văn bản đã chuẩn hoá sẵn: lệch là lỗi lập trình
        print("[ReviewV2] chuẩn hoá làm lệch offset vùng viết tay")
        raise V2Error(GENERIC_ERROR)
    ds_m = H.doi_offset(ds, masked, len(masked.text))
    so_nhan = masked.summary()
    print(f"[ReviewV2] prepare (scan): che {so_nhan}, vùng {len(ds_m)}")      # chỉ số đếm
    out = _prepare_masked(client, masked.text, store=store, owner=owner, source=hw["source"],
                          warnings=hw["warnings"], so_nhan=so_nhan, truncated=truncated, mapping=masked.mapping,
                          chars=len(text), vung=H.cong_khai(ds_m) or None, loai_chon=hw.get("loai_chon"))
    kho.put(out["draft_id"], owner, {**hw, "vung_ghep": ds})
    out["vung_can_xac_nhan"] = _vung_hien(hw, ds_m)
    out["goi_y_chu"] = _flags.on(_flags.HANDWRITING_OCR)
    return out


def _vung_hien(hw: dict[str, Any], ds_m: list[dict[str, Any]]) -> list[dict[str, Any]]:
    from services.contract_review import handwriting as H
    from services.contract_review.ocr_regions import CHO_TRONG as R_CHO

    chu = {v.id: H.chuan_chu(v.chu_ocr).strip(H._DAU) for v in hw["vung"]}
    nhan = {v.id: getattr(v, "nhan", "") for v in hw["vung"]}      # nhãn in cùng dòng ("Mã số thuế"), để làm tiêu đề ô
    # Chữ Tesseract đọc ở vùng: chỉ trả cho trình duyệt của chính người dùng để đối chiếu với ảnh (không điền sẵn,
    # không vào bản nháp/lịch sử/log). Mực chưa đọc → "".
    return [{**v, "chu_ocr": "" if R_CHO in chu.get(v["id"], "") else chu.get(v["id"], ""),
             "nhan": nhan.get(v["id"], ""),
             **({"chu": hw["trang_thai"][v["id"]][1]} if v["trang_thai"] in ("sua", "xac_nhan")
                and (hw["trang_thai"].get(v["id"]) or ("", None))[1] else {})}
            for v in H.cong_khai(ds_m, hw["vung"])]


def nhap_soan(hw: dict[str, Any], *, store: Any, owner: str, kho: Any) -> dict[str, Any]:
    """Bản scan gửi để soạn thảo: ghép trạng thái vùng → che → bản nháp đã che, cùng dạng trả về mà màn xác nhận vùng cần. Không gọi LLM."""
    from services.contract_review import flags as _flags
    from services.contract_review import handwriting as H

    from services.drafting.nhap_tep import noi_dong, ten_them

    merged, ds = H.ghep(hw["text"], hw["vung"], hw["trang_thai"])
    merged = noi_dong(merged)               # cùng độ dài: offset vùng không đổi
    text, truncated, masked = _mask(merged, ten_them)
    if not merged.startswith(text):
        print("[ReviewV2] chuẩn hoá làm lệch offset vùng viết tay")
        raise V2Error(GENERIC_ERROR)
    ds_m = H.doi_offset(ds, masked, len(masked.text))
    did = store.put(owner, {"kind": "soan", "masked_text": masked.text, "source": {"type": "file"}, "warnings": hw["warnings"], "so_nhan": masked.summary(),
                            "truncated": truncated, "scan": True, "spans": [list(s) for s in masked.spans], "vung": H.cong_khai(ds_m)})
    kho.put(did, owner, {**hw, "vung_ghep": ds})
    print(f"[SoanThao] bản scan: che {masked.summary()}, vùng {len(ds_m)}")       # chỉ số đếm
    return {"draft_id": did, "het_han_sau_giay": getattr(store, "ttl_s", 1800), "anh_xa": masked.mapping, "warnings": hw["warnings"],
            "vung_can_xac_nhan": _vung_hien(hw, ds_m), "goi_y_chu": _flags.on(_flags.HANDWRITING_OCR)}


def prepare_scan(client: Any, tl: Any, *, store: Any, owner: str, source: dict[str, Any],
                 warnings: Optional[list[str]] = None, kho: Any = None) -> dict[str, Any]:
    """`prepare` cho bản scan/ảnh: mọi vùng viết tay bắt đầu `chua_xac_nhan` (chỗ trống trong văn bản gửi LLM)."""
    from services.contract_review import handwriting as H

    hw = {"text": tl.text, "vung": tl.vung, "anh": tl.anh, "khung": tl.khung_vietocr, "trang_thai": {},
          "source": source, "warnings": list(warnings or []) + list(tl.warnings)}
    return _prepare_vung(client, hw, store=store, owner=owner, kho=kho or H.KHO)


def xac_nhan_vung(client: Any, *, store: Any, owner: str, draft_id: str, items: Any,
                  kho: Any = None) -> dict[str, Any]:
    """`POST /review/drafts/{id}/regions`: trạng thái từng vùng (xac_nhan / sua + chữ / bo_qua) → văn bản ghép mới, chạy
    lại bóc trường như prepare → draft mới (draft cũ hết dùng). Trả kèm `anh_xa` mới cho trình duyệt."""
    from services.contract_review import handwriting as H

    kho = kho or H.KHO
    hw = kho.get(draft_id, owner) if draft_id and store.get(owner, draft_id) else None
    if hw is None:
        raise V2Error(HET_HAN_SCAN)
    moi = H.doc_trang_thai(items, {v.id for v in hw["vung"]})
    hw = {**hw, "trang_thai": {**hw["trang_thai"], **moi}}
    out = _prepare_vung(client, hw, store=store, owner=owner, kho=kho)
    kho.pop(draft_id, owner)
    print(f"[ReviewV2] xác nhận vùng: {len(moi)} mục")                     # chỉ số đếm
    return out


def anh_vung(owner: str, draft_id: str, rid: int, kho: Any = None) -> Optional[bytes]:
    """JPEG ảnh cắt một vùng; chỉ chủ draft, hết hạn cùng draft. Không có → None."""
    from services.contract_review import handwriting as H

    hw = (kho or H.KHO).get(draft_id, owner) if draft_id else None
    return (hw or {}).get("anh", {}).get(rid)


def goi_y_vung(owner: str, draft_id: str, kho: Any = None) -> dict[str, Any]:
    """Cờ DOC_REVIEW_HANDWRITING_OCR: gợi ý chữ (VietOCR local) cho vùng chưa xác nhận. Không lưu, không log chữ."""
    from services.contract_review import handwriting as H

    hw = (kho or H.KHO).get(draft_id, owner) if draft_id else None
    if hw is None:
        raise V2Error(HET_HAN_SCAN)
    g = H.goi_y(hw)
    return {"goi_y": {str(k): v for k, v in g.items()}}
