"""Hiệu lực căn cứ theo ngày ký hợp đồng (03-thiet-ke.md mục 7, bước 8; cờ DOC_REVIEW_EFFECTIVE_DATE).

Khoảng hiệu lực của một căn cứ Pháp Điển:
- `hieu_luc_tu`: ghi chú trong chính `vbqppl` ("…, có hiệu lực thi hành kể từ ngày 01/01/2017") — có cho mọi điều;
- `hieu_luc_den`: sổ cái (`dieu_hieuluc`, rồi `vanban`), chỉ đọc; lỗi / chưa có trong sổ → không biết, không đoán;
- lần sửa đổi sau ngày ký (`… được sửa đổi bởi … có hiệu lực từ …` trong `vbqppl`): nội dung Pháp Điển là bản đã sửa,
  có thể khác bản áp dụng cho hợp đồng.

Áp vào kết quả (thuần, có test):
- căn cứ chưa có hiệu lực / đã hết hiệu lực vào ngày ký → ghi chú trên passage, không dùng để kết luận "trái luật":
  phát hiện "trái luật" (không phải của tầng luật bằng code, vốn đã tự xét hiệu lực) không còn căn cứ nào áp dụng được
  vào ngày ký → chuyển "cần xem lại" kèm lý do;
- căn cứ có hiệu lực sau ngày ký → cảnh báo chung "có thể chịu điều chỉnh của quy định cũ, cần đối chiếu";
- căn cứ được sửa đổi sau ngày ký → giữ, ghi chú trên phát hiện.
"""
from __future__ import annotations

from datetime import date
from typing import Any, Callable

# so_hieu / mapc → ngày hết hiệu lực (ISO). Mặc định đọc sổ cái MySQL; test truyền hàm giả.
Lookup = Callable[[list[str], list[str]], dict[str, str]]

CHUA = "chua_hieu_luc"
HET = "het_hieu_luc"
SUA_SAU = "sua_doi_sau_ngay_ky"
# Sổ cái ghi điều này hết hiệu lực nhưng không có ngày: thường là mục Pháp Điển bị gỡ/thay ở lần cập nhật (vd. bản
# 34.11 của Luật Thương mại được thay bằng 34.13, luật vẫn còn hiệu lực). Không đủ để nói căn cứ không áp dụng →
# chỉ ghi chú "cần đối chiếu bản hiện hành", không hạ "vi phạm".
DA_GO = "da_go_khoi_phap_dien"


def _iso(d: Any) -> str | None:
    if isinstance(d, date):
        return d.isoformat()
    return str(d)[:10] if d else None


def _vn(iso: str) -> str:
    return "/".join(reversed(iso.split("-")))


def db_lookup(mapcs: list[str], so_hieus: list[str]) -> dict[str, str]:
    """Ngày hết hiệu lực theo sổ cái (chỉ đọc). Khoá: mapc hoặc so_hieu. Lỗi → {}."""
    if not mapcs and not so_hieus:
        return {}
    try:
        from services.lawdata.store import connect
        conn = connect()
    except Exception as e:
        print(f"[HieuLuc] bỏ qua sổ cái: {type(e).__name__}")
        return {}
    out: dict[str, str] = {}
    try:
        with conn.cursor() as cur:
            if so_hieus:
                ph = ",".join(["%s"] * len(so_hieus))
                cur.execute(f"SELECT so_hieu, hieu_luc_den FROM vanban WHERE so_hieu IN ({ph}) "
                            f"AND hieu_luc_den IS NOT NULL", so_hieus)
                out.update({r["so_hieu"]: _iso(r["hieu_luc_den"]) for r in cur.fetchall()})
            if mapcs:
                ph = ",".join(["%s"] * len(mapcs))
                cur.execute(f"SELECT mapc, trang_thai, hieu_luc_den FROM dieu_hieuluc WHERE mapc IN ({ph}) "
                            f"AND (hieu_luc_den IS NOT NULL OR trang_thai IN ('het_hieu_luc', 'vang_mat'))", mapcs)
                out.update({r["mapc"]: _iso(r["hieu_luc_den"]) or DA_GO for r in cur.fetchall()})
    except Exception as e:
        print(f"[HieuLuc] bỏ qua sổ cái: {type(e).__name__}")
        return {}
    finally:
        conn.close()
    return {k: v for k, v in out.items() if v}


def khoang(passage: dict[str, Any], den: dict[str, str]) -> dict[str, Any] | None:
    """Khoảng hiệu lực của một passage Pháp Điển; None nếu không đọc được vbqppl (web, điều ngoài Pháp Điển)."""
    from retrieve.legal_graph import parse_vbqppl
    if passage.get("source") == "web":
        return None
    p = parse_vbqppl(passage.get("vbqppl"))
    if not p:
        return None
    return {
        "so_hieu": p["so_hieu"], "so_dieu": p["so_dieu"], "loai": p["loai"],
        "tu": p["hieu_luc_tu"],
        "den": den.get(passage.get("mapc") or "") or den.get(p["so_hieu"]),
        "sua_doi": [{"so_hieu": a["so_hieu"], "tu": a["hieu_luc_tu"]} for a in p["sua_doi_boi"]
                    if a.get("hieu_luc_tu")],
    }


def tinh_trang(k: dict[str, Any] | None, ngay_ky: str) -> tuple[str | None, str]:
    """(mã, ghi chú) của căn cứ so với ngày ký. None = áp dụng được (hoặc không biết)."""
    if not k:
        return None, ""
    ten = f"{k['loai']} số {k['so_hieu']}"
    if k["tu"] and k["tu"] > ngay_ky:
        return CHUA, (f"{ten} có hiệu lực từ {_vn(k['tu'])}, sau ngày ký hợp đồng ({_vn(ngay_ky)}): "
                      "hợp đồng có thể chịu điều chỉnh của quy định cũ, cần đối chiếu.")
    if k["den"] == DA_GO:
        return DA_GO, (f"Điều {k['so_dieu']} {ten} trong kết quả tra cứu là mục đã bị gỡ khỏi Pháp Điển ở lần cập nhật "
                       "gần nhất (sổ cái chưa ghi ngày hết hiệu lực): cần đối chiếu bản hiện hành trước khi dựa vào.")
    if k["den"] and k["den"] <= ngay_ky:
        return HET, f"{ten} hết hiệu lực từ {_vn(k['den'])}, trước ngày ký hợp đồng ({_vn(ngay_ky)})."
    sau = sorted({a["tu"] for a in k["sua_doi"] if a["tu"] > ngay_ky})
    if sau:
        return SUA_SAU, (f"Điều {k['so_dieu']} {ten} được sửa đổi, bổ sung có hiệu lực từ {_vn(sau[0])}, sau ngày ký "
                         f"hợp đồng ({_vn(ngay_ky)}): nội dung trích là bản đã sửa, cần đối chiếu bản trước sửa đổi.")
    return None, ""


def apply(result: dict[str, Any], ngay_ky: str | None, *, lookup: Lookup | None = None) -> dict[str, Any]:
    """Gắn hiệu lực theo ngày ký vào result (bản sao). ngay_ky ISO; None → trả nguyên."""
    if not ngay_ky:
        return result
    passages = [dict(p) for p in (result.get("passages") or [])]
    infos = []
    pd = [p for p in passages if p.get("source") != "web" and not p.get("nguon_rule")]
    from retrieve.legal_graph import parse_vbqppl
    so_hieus = sorted({x["so_hieu"] for p in pd if (x := parse_vbqppl(p.get("vbqppl")))})
    den = (lookup or db_lookup)([p["mapc"] for p in pd if p.get("mapc")], so_hieus) if pd else {}
    for p in passages:
        st, note = (None, "") if p.get("source") == "web" or p.get("nguon_rule") else tinh_trang(khoang(p, den), ngay_ky)
        infos.append(st)
        if st:
            p["hieu_luc_ngay_ky"] = {"trang_thai": st, "ghi_chu": note}

    keep, moved, sua = [], [], 0
    for f in result.get("canh_bao") or []:
        refs = [c.get("p") for c in f.get("can_cu") or [] if isinstance(c.get("p"), int) and c["p"] < len(passages)]
        sts = [infos[i] for i in refs]
        if f.get("nguon") == "rule" or not refs:
            keep.append(f)
            continue
        dung_duoc = [i for i, s in zip(refs, sts) if s not in (CHUA, HET)]
        if f.get("danh_gia") == "vi_pham" and not dung_duoc:
            notes = "; ".join(dict.fromkeys(passages[i]["hieu_luc_ngay_ky"]["ghi_chu"] for i in refs))
            moved.append({k: v for k, v in f.items() if k not in ("danh_gia", "can_cu", "giai_thich", "khuyen_nghi")}
                         | {"tai_lieu": sorted(set(f.get("tai_lieu") or []) | set(refs)),
                            "ly_do_xem_lai": "Căn cứ không áp dụng vào ngày ký hợp đồng: " + notes})
            continue
        g = [passages[i]["hieu_luc_ngay_ky"]["ghi_chu"] for i, s in zip(refs, sts) if s]
        if g:
            sua += 1
            f = {**f, "ghi_chu_hieu_luc": " ".join(dict.fromkeys(g))}
        keep.append(f)

    warnings = list(result.get("warnings") or [])
    chua = sorted({passages[i]["hieu_luc_ngay_ky"]["ghi_chu"] for f in keep for c in f.get("can_cu") or []
                   if isinstance((i := c.get("p")), int) and i < len(passages) and infos[i] == CHUA})
    for w in chua:
        if w not in warnings:
            warnings.append(w)
    if result.get("ngay_ky_nguon") == "mac_dinh_hom_nay":
        w = (f"Không tìm thấy ngày ký trong hợp đồng: hiệu lực căn cứ được xét theo ngày {_vn(ngay_ky)}. "
             "Sửa ngày ký nếu hợp đồng đã ký trước đó.")
        if w not in warnings:
            warnings.append(w)
    return {
        **result, "passages": passages, "canh_bao": keep,
        "can_xem_lai": list(result.get("can_xem_lai") or []) + moved, "warnings": warnings,
        "hieu_luc_ngay_ky": {"ngay_ky": ngay_ky, "ha_trai_luat": len(moved), "ghi_chu_phat_hien": sua,
                             "can_cu_ngoai_hieu_luc": sum(1 for s in infos if s in (CHUA, HET)),
                             "can_cu_sua_sau": sum(1 for s in infos if s == SUA_SAU),
                             "can_cu_da_go": sum(1 for s in infos if s == DA_GO)},
    }
