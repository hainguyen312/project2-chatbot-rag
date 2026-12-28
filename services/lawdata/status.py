"""
Gắn tình trạng hiệu lực vào kết quả tra cứu (dùng bảng phụ của công cụ dữ liệu).

- Văn bản đã hết hiệu lực → hạ điểm và ghi chú rõ văn bản thay thế/bãi bỏ. Chỉ nói "hết hiệu lực" khi có ghi chú bãi bỏ
  của Pháp Điển, hoặc sổ cái văn bản đã ghi (admin duyệt / đối chiếu nguồn chính thức).
- Điều vắng mặt ở bản Pháp Điển mới → "chưa xác minh hiệu lực", không phải hết hiệu lực.
- Văn bản đã bị sửa đổi / có văn bản hợp nhất → ghi chú để agent nói rõ cho người dùng.
Văn bản chưa có trong sổ cái → để nguyên như trước (không đoán).
Mọi lỗi (chưa có bảng phụ, MySQL lỗi) → trả nguyên kết quả.
"""
from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
from typing import Any

from services.lawdata.store import connect, so_da_duyet, source_pair

HET_HIEU_LUC_PENALTY = 0.4
VANG_MAT = "vang_mat"               # vắng mặt ở bản Pháp Điển mới nhất, chưa biết còn hiệu lực hay không
NGUON_XAC_MINH = "xac_minh"         # vanban.nguon: tình trạng đã đối chiếu nguồn chính thức (kèm nguon_url)
_TEN_TT = {
    "het_hieu_luc": "đã hết hiệu lực",
    "het_hieu_luc_mot_phan": "đã hết hiệu lực một phần",
    "chua_hieu_luc": "chưa có hiệu lực",
}


def _fmt(d: Any) -> str:
    return d.strftime("%d/%m/%Y") if isinstance(d, date) else ""


def hom_nay() -> date:
    """Ngày hiện tại theo giờ Việt Nam (máy chủ chạy giờ UTC thì mốc hiệu lực không bị lệch một ngày)."""
    return datetime.now(timezone(timedelta(hours=7))).date()


def _ngay(d: Any) -> date | None:
    if isinstance(d, datetime):
        return d.date()
    if isinstance(d, str) and d:
        return date.fromisoformat(d[:10])
    return d or None


def tinh_trang(row: dict | None, ngay: date | None = None) -> str:
    """Tình trạng của một dòng sổ cái tính tới `ngay` (mặc định hôm nay). Nhãn đã lưu chỉ đúng ở ngày ghi; ngày hiệu lực thì
    luôn đúng, nên có ngày là theo ngày. hieu_luc_den = ngày đầu tiên không còn hiệu lực."""
    if not row:
        return ""
    ngay, tt = ngay or hom_nay(), row["trang_thai"]
    tu, den = _ngay(row.get("hieu_luc_tu")), _ngay(row.get("hieu_luc_den"))
    if tt == "chua_hieu_luc" and tu and tu <= ngay:
        tt = "con_hieu_luc"
    if tt == "het_hieu_luc" and den and den > ngay:
        return "con_hieu_luc"
    if tt == "con_hieu_luc" and den and den <= ngay:
        return "het_hieu_luc"
    return tt


def luu_y_rieng(so: str, ngay: date | None = None) -> str:
    """Phần của văn bản có mốc khác cả văn bản (vd. giá đất của Luật Đất đai 31/2024/QH15), từ sổ đã duyệt. Quá ngày thì thôi."""
    r = (so_da_duyet().get(so) or {}).get("luu_y_rieng") or {}
    den = _ngay(r.get("den_het"))
    return r.get("noi_dung", "") if den and (ngay or hom_nay()) <= den else ""


def luu_y_dieu(so: str, dieu: str) -> str:
    """Phần của một điều còn giá trị dù cả văn bản đã hết hiệu lực (vd. giấy đã cấp theo Điều 29 Nghị định 01/2021), từ sổ đã duyệt."""
    return (((so_da_duyet().get(so) or {}).get("luu_y_dieu") or {}).get(dieu) or {}).get("noi_dung", "")


def bai_bo_boi(so: str, ngay: date | None = None) -> str:
    """Số hiệu văn bản chỉ bãi bỏ `so` mà không quy định thay (sổ đã duyệt). Không được coi số này là nơi có nội dung mới."""
    r = so_da_duyet().get(so) or {}
    den = _ngay(r.get("het_hieu_luc_tu"))
    return r.get("bai_bo_boi") or "" if den and den <= (ngay or hom_nay()) else ""


def ban_moi_nhat(thay_the_boi: str | None, ngay: date | None = None) -> str:
    """Dò từng văn bản thay thế tới bản đang có hiệu lực ở `ngay`, theo sổ đã duyệt. Bản cuối chuỗi bị bãi bỏ mà không có bản thay thì bỏ ra."""
    ngay, so_cai, ra = ngay or hom_nay(), so_da_duyet(), []

    def do(so: str, da_qua: tuple[str, ...]) -> None:
        r = so_cai.get(so) or {}
        den = _ngay(r.get("het_hieu_luc_tu"))
        if not den or den > ngay or so in da_qua:
            ra.append(so)
        elif not r.get("bai_bo_boi"):
            sau = _tach(r.get("thay_the_boi"))
            for s in sau:
                do(s, (*da_qua, so))
            if not sau:
                ra.append(so)

    for s in _tach(thay_the_boi):
        do(s, ())
    return ", ".join(dict.fromkeys(ra))


def _tach(ds: str | None) -> list[str]:
    return [s.strip() for s in (ds or "").split(",") if s.strip()]


def _se_het(v: dict | None, so: str) -> tuple[str, str]:
    """(ghi chú cho mô hình, nhãn cho người dùng) khi văn bản còn hiệu lực nhưng đã có ngày hết hiệu lực."""
    if not v or tinh_trang(v) != "con_hieu_luc" or not v.get("hieu_luc_den"):
        return "", ""
    ngay = _fmt(v["hieu_luc_den"])
    chi_bo = (so_da_duyet().get(so) or {}).get("bai_bo_boi")
    boi = f", bị bãi bỏ bởi {chi_bo}" if chi_bo else f", được thay thế bởi {v['thay_the_boi']}" if v.get("thay_the_boi") else ""
    return f"Văn bản {so} đang còn hiệu lực, sẽ hết hiệu lực từ {ngay}{boi}.", f"Sẽ hết hiệu lực từ {ngay}"


def _tinh_trang_dieu(d: dict | None) -> str:
    """Tình trạng ở mức điều. Lần nạp trước ghi 'het_hieu_luc' chỉ vì điều vắng mặt (nguồn phapdien, không có ngày hết
    hiệu lực): đọc là vắng mặt, kể cả khi dữ liệu chưa được sửa."""
    if not d:
        return ""
    if d["trang_thai"] == "het_hieu_luc" and d.get("nguon") == "phapdien" and not d.get("hieu_luc_den"):
        return VANG_MAT
    return tinh_trang(d)


def _ghi_vang_mat(d: dict, v: dict | None, so: str) -> dict:
    ngay = d.get("cap_nhat_luc")            # ngày nạp bản Pháp Điển mà điều này vắng mặt
    ban = f"bản Pháp Điển {ngay.day}/{ngay.month}/{ngay.year}" if isinstance(ngay, date) else "bản Pháp Điển mới nhất"
    if v and v.get("nguon") == NGUON_XAC_MINH and tinh_trang(v) == "con_hieu_luc":
        se_het, nhan_het = _se_het(v, so)
        return {"trang_thai": VANG_MAT, "con_hieu_luc": True,
                "nhan": f"Không có trong {ban}; văn bản còn hiệu lực" + (f", {nhan_het[0].lower()}{nhan_het[1:]}" if nhan_het else ""),
                "ghi_chu": f"Điều này không có trong {ban}. Văn bản {so} còn hiệu lực theo nguồn chính thức, nhưng nội dung ở "
                           "đây có thể chưa cập nhật các lần sửa đổi." + (f" {se_het}" if se_het else "")}
    return {"trang_thai": VANG_MAT, "nhan": f"Không có trong {ban}, chưa xác minh hiệu lực",
            "ghi_chu": f"Điều này không có trong {ban}, chưa xác minh hiệu lực: không được nói là còn hay đã hết hiệu lực "
                       "nếu chưa kiểm tra."}


def status_notes(hits: list[dict]) -> dict[str, dict]:
    """mapc → {trang_thai, ghi_chu (cho mô hình), nhan? (câu ngắn cho người dùng)}."""
    pairs = {h.get("mapc"): source_pair(h.get("vbqppl") or "") for h in hits if h.get("mapc")}
    so_hieus = sorted({p[1] for p in pairs.values() if p})
    mapcs = [m for m in pairs if m]
    if not so_hieus and not mapcs:
        return {}
    conn = connect()
    try:
        with conn.cursor() as cur:
            vb, rel, dieu = {}, {}, {}
            if so_hieus:
                ph = ",".join(["%s"] * len(so_hieus))
                cur.execute(f"SELECT so_hieu, trang_thai, hieu_luc_tu, hieu_luc_den, thay_the_boi, nguon FROM vanban "
                            f"WHERE so_hieu IN ({ph})", so_hieus)
                vb = {r["so_hieu"]: r for r in cur.fetchall()}
                cur.execute(f"SELECT so_hieu, loai, doi_tuong FROM vanban_quanhe WHERE doi_tuong IN ({ph}) "
                            f"AND loai IN ('sua_doi','hop_nhat')", so_hieus)
                for r in cur.fetchall():
                    rel.setdefault(r["doi_tuong"], []).append(r)
            if mapcs:
                ph = ",".join(["%s"] * len(mapcs))
                cur.execute(f"SELECT mapc, trang_thai, hieu_luc_tu, hieu_luc_den, nguon, cap_nhat_luc FROM dieu_hieuluc "
                            f"WHERE mapc IN ({ph})", mapcs)
                dieu = {r["mapc"]: r for r in cur.fetchall()}
    finally:
        conn.close()

    out: dict[str, dict] = {}
    for mapc, pair in pairs.items():
        so = pair[1] if pair else ""
        v, d = vb.get(so), dieu.get(mapc)
        trang_thai, notes, nhan = "", [], ""
        tt, tt_vb = _tinh_trang_dieu(d), tinh_trang(v)
        if tt == VANG_MAT and tt_vb != "het_hieu_luc":
            out[mapc] = _ghi_vang_mat(d, v, so)
            continue
        chi_bo = bai_bo_boi(so)
        thay = "" if chi_bo or not v else v.get("thay_the_boi") or ""
        moi_nhat = ban_moi_nhat(thay)
        src, tt_src = (d, tt) if tt and tt not in ("con_hieu_luc", VANG_MAT) else (v, tt_vb)
        if src and tt_src in _TEN_TT:
            trang_thai = tt_src
            if trang_thai == "chua_hieu_luc":
                notes.append(f"Văn bản {so} chưa có hiệu lực (có hiệu lực từ {_fmt(src.get('hieu_luc_tu'))}).")
                nhan = "Chưa có hiệu lực"
            else:
                s = f"Văn bản {so} {_TEN_TT[trang_thai]}"
                if src.get("hieu_luc_den"):
                    s += f" từ {_fmt(src['hieu_luc_den'])}"
                if chi_bo:
                    s += f", bị bãi bỏ bởi {chi_bo}, không có văn bản thay thế"
                elif thay:
                    s += f", bị bãi bỏ/thay thế bởi {thay}"
                    if moi_nhat != thay:
                        s += f"; văn bản đang có hiệu lực hiện nay là {moi_nhat}" if moi_nhat else "; văn bản đó cũng đã bị bãi bỏ, không có văn bản thay thế"
                notes.append(s + ".")
                nhan = _TEN_TT[trang_thai].capitalize() + (f" từ {_fmt(src['hieu_luc_den'])}" if src.get("hieu_luc_den") else "")
                if con := luu_y_dieu(so, pair[0] if pair else ""):
                    notes.append(f"Lưu ý: {con}")
                    nhan += f". Lưu ý: {con}"
        else:
            se_het, nhan = _se_het(v, so)
            if se_het:
                notes.append(se_het)
        if rieng := luu_y_rieng(so):
            notes.append(rieng)
        amend = sorted({r["so_hieu"] for r in rel.get(so, []) if r["loai"] == "sua_doi"})
        if amend:
            notes.append(f"Văn bản {so} đã được sửa đổi, bổ sung bởi {', '.join(amend)} — kiểm tra nội dung mới.")
        vbhn = sorted({r["so_hieu"] for r in rel.get(so, []) if r["loai"] == "hop_nhat"})
        if vbhn:
            notes.append(f"Có văn bản hợp nhất: {', '.join(vbhn)}.")
        if notes:
            out[mapc] = {"trang_thai": trang_thai or "con_hieu_luc", "ghi_chu": " ".join(notes),
                         **({"nhan": nhan} if nhan else {}),
                         **({"van_ban_het": so, "thay_the_boi": moi_nhat} if tt_vb == "het_hieu_luc" else {})}
    return out


def _vn_date(iso: str | None) -> str:
    return "/".join(reversed(iso.split("-"))) if iso else ""


def vbqppl_notes(hits: list[dict]) -> dict[str, dict]:
    """
    Tình trạng theo ghi chú của chính Pháp Điển trong vbqppl ("… bị bãi bỏ bởi Điều 2 Nghị định số X",
    "… có nội dung được sửa đổi, bổ sung bởi …") — có sẵn cho cả 66k điều gốc, không cần sổ cái admin.
    """
    from retrieve.legal_graph import parse_vbqppl

    out: dict[str, dict] = {}
    for h in hits:
        p = parse_vbqppl(h.get("vbqppl"))
        if not h.get("mapc") or not p or not p["hanh_vi"] or not p["sua_doi_boi"]:
            continue
        refs = "; ".join(
            f"Điều {', '.join(a['dieu'])} {a['loai']} số {a['so_hieu']}"
            + (f" (hiệu lực từ {_vn_date(a['hieu_luc_tu'])})" if a.get("hieu_luc_tu") else "")
            for a in p["sua_doi_boi"]
        )
        if "bai_bo" in p["hanh_vi"]:
            out[h["mapc"]] = {"trang_thai": "het_hieu_luc", "nhan": "Đã bị bãi bỏ",
                              "ghi_chu": f"Điều này đã bị bãi bỏ bởi {refs}."}
            continue
        acts = [t for k, t in (("sua_doi", "sửa đổi"), ("bo_sung", "bổ sung"), ("bai_bo_mot_phan", "bãi bỏ một phần"))
                if k in p["hanh_vi"]]
        out[h["mapc"]] = {
            "trang_thai": "het_hieu_luc_mot_phan" if "bai_bo_mot_phan" in p["hanh_vi"] else "con_hieu_luc",
            **({"nhan": "Đã bị bãi bỏ một phần"} if "bai_bo_mot_phan" in p["hanh_vi"] else {}),
            "ghi_chu": f"Điều này có nội dung được {', '.join(acts)} bởi {refs}; nội dung Pháp Điển đã cập nhật "
                       "đến lần sửa đổi này — văn bản sửa đổi mới hơn (nếu có) cần kiểm tra thêm.",
        }
    return out


def _gop(ghi_chu_pd: dict[str, dict], so_cai: dict[str, dict]) -> dict[str, dict]:
    """Sổ cái ưu tiên. Riêng văn bản còn hiệu lực mà chính điều này đã bị bãi bỏ (một phần) thì giữ nhãn của điều."""
    out = {**ghi_chu_pd, **so_cai}
    for m in ghi_chu_pd.keys() & so_cai.keys():
        p, s = ghi_chu_pd[m], so_cai[m]
        if s["trang_thai"] == "con_hieu_luc" and p["trang_thai"] != "con_hieu_luc":
            out[m] = {**p, "ghi_chu": f"{p['ghi_chu']} {s['ghi_chu']}"}
    return out


def annotate_hits(hits: list[dict]) -> list[dict]:
    """Thêm hit['hieu_luc'] (sổ cái admin ưu tiên, sau đó ghi chú vbqppl của Pháp Điển);
    hạ điểm điều đã hết hiệu lực / bị bãi bỏ rồi sắp xếp lại. Điểm trước khi hạ giữ ở hit['diem_goc']."""
    if not hits:
        return hits
    pd_hits = [h for h in hits if h.get("source", "phapdien") != "web"]
    try:
        notes = status_notes(pd_hits)
    except Exception as e:
        print(f"[Hiệu lực] Bỏ qua sổ cái hiệu lực: {e}")
        notes = {}
    notes = _gop(vbqppl_notes(pd_hits), notes)
    if not notes:
        return hits
    for h in hits:
        n = notes.get(h.get("mapc"))
        if n:
            h["hieu_luc"] = n
            # Chưa xác minh thì vẫn xếp sau điều chắc chắn còn hiệu lực; đã xác minh còn hiệu lực thì không hạ
            if n["trang_thai"] == "het_hieu_luc" or (n["trang_thai"] == VANG_MAT and not n.get("con_hieu_luc")):
                h["diem_goc"] = float(h.get("score", 0.0))
                h["score"] = h["diem_goc"] * HET_HIEU_LUC_PENALTY
    return sorted(hits, key=lambda h: -float(h.get("score", 0.0)))


def resolve_aliases(mapcs: list[str]) -> list[str]:
    """Mã cũ (mã tạm VB:…, mapc hoặc mã Pháp Điển đã đổi số) → mapc hiện hành, để đoạn chat cũ vẫn mở được."""
    vb = list(mapcs)
    if not vb:
        return mapcs
    try:
        conn = connect()
        try:
            with conn.cursor() as cur:
                ph = ",".join(["%s"] * len(vb))
                cur.execute(f"SELECT alias, mapc FROM mapc_alias WHERE alias IN ({ph})", vb)
                alias = {r["alias"]: r["mapc"] for r in cur.fetchall()}
        finally:
            conn.close()
    except Exception:
        return mapcs
    return [alias.get(m, m) for m in mapcs]
