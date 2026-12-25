"""
Cập nhật dữ liệu pháp điển từ một bản xuất mới (khi tải được pháp điển mới).

Định dạng nhận (JSON hoặc JSONL, cùng cột với bảng hiện tại):
  {"dieu":   [{mapc, ten, noidung, vbqppl?, vbqppl_link?, chuong_id?, demuc_id?, chude_id?, chimuc?, stt?}],
   "chuong": [{mapc, ten, demuc_id?, chimuc?, stt?}],      # tuỳ chọn
   "demuc":  [{id, ten, chude_id?, stt?}],                  # tuỳ chọn
   "chude":  [{id, ten, stt?}]}                             # tuỳ chọn
  hoặc chỉ một mảng các điều / mỗi dòng một điều (JSONL).

So sánh theo mapc:
  mapc mới → thêm | nội dung đổi → lưu bản cũ vào dieu_lichsu rồi cập nhật | giống → bỏ qua
  "bản đầy đủ": mapc không còn trong bản mới →
     cùng điều của cùng văn bản vẫn có dưới mã khác  → chuyển sang mã mới, mã cũ thành alias
     dòng tiêu đề (Mục, Tiểu mục) từng bị lưu thành điều → bỏ khỏi kho tra cứu (giữ trong dieu_lichsu)
     còn lại → ghi "vắng mặt, chưa xác minh hiệu lực". Vắng mặt KHÔNG phải căn cứ để nói hết hiệu lực.
  mapc có lại trong bản mới → gỡ nhãn vắng mặt và alias cũ
  điều trùng với điều đã thêm từ văn bản (VB:…) → dùng mapc pháp điển, mã VB:… thành alias
"""
from __future__ import annotations

import hashlib
import json
import re
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any

from services.lawdata import staging, store

SAMPLE = 50
_MA_PD = re.compile(r"\s*Điều\s+(\d+\.\d+\.[\w.\-]+?)\.(?:\s|$)")      # mã Pháp Điển trong tên: "Điều 34.11.LQ.1. …"


def _h(s: str) -> str:
    return hashlib.sha1(store.norm_text(s).encode()).hexdigest()


def load_dump(data: bytes) -> dict[str, list[dict]]:
    text = data.decode("utf-8-sig")
    try:
        obj = json.loads(text)
    except json.JSONDecodeError:
        obj = [json.loads(ln) for ln in text.splitlines() if ln.strip()]
    if isinstance(obj, list):
        obj = {"dieu": obj}
    dieu = obj.get("dieu") or []
    bad = [i for i, d in enumerate(dieu) if not (d.get("mapc") and d.get("ten") and d.get("noidung") is not None)]
    if not dieu:
        raise ValueError("File không có điều nào (cần khoá 'dieu' hoặc một mảng điều)")
    if bad:
        raise ValueError(f"{len(bad)} điều thiếu mapc/ten/noidung (vd. dòng {bad[:5]})")
    return {k: obj.get(k) or [] for k in ("dieu", "chuong", "demuc", "chude")}


def la_tieu_de(ten: str | None) -> bool:
    """Dòng "Mục 1", "Tiểu mục 2" của bản nạp cũ: tiêu đề, không phải điều luật."""
    return not (ten or "").strip().lower().startswith("điều")


def phan_loai_vang(vang: list[dict], dieu_moi: list[dict], da_co: set[str]) -> dict[str, Any]:
    """Chia các điều vắng mặt: {"alias": [{alias, mapc}], "heading": [mapc], "heading_moi": {mapc: mapc}, "missing": [mapc]}.
    Dòng tiêu đề thường mang nội dung của điều đầu tiên trong mục đó (lỗi tách cũ): `heading_moi` chỉ tới điều thật có cùng
    nội dung, cùng đề mục, để chuyển tệp kèm, mục liên quan và để đoạn chat cũ vẫn mở được.
    `da_co`: mapc đã có từ trước; ưu tiên ghép với điều mới xuất hiện ở bản này, rồi tới điều cùng nội dung."""
    theo_cap: dict[tuple, list[dict]] = {}
    for d in dieu_moi:
        if pair := store.source_pair(d.get("vbqppl") or ""):
            theo_cap.setdefault(pair, []).append(d)
    theo_nd: dict[tuple, list[str]] = {}
    for d in dieu_moi:
        if (d.get("noidung") or "").strip():
            theo_nd.setdefault((d.get("demuc_id") or "", _h(d["noidung"])), []).append(d["mapc"])
    out: dict[str, Any] = {"alias": [], "heading": [], "heading_moi": {}, "missing": []}
    for r in vang:
        if la_tieu_de(r["ten"]):
            out["heading"].append(r["mapc"])
            trung = theo_nd.get((r.get("demuc_id") or "", _h(r["noidung"] or "")), [])
            if len(trung) == 1:
                out["heading_moi"][r["mapc"]] = trung[0]
            continue
        ung_vien = theo_cap.get(store.source_pair(r.get("vbqppl") or "") or ("", ""), [])
        if not ung_vien:
            out["missing"].append(r["mapc"])
            continue
        h = _h(r["noidung"] or "")
        tot = min(ung_vien, key=lambda d: (d["mapc"] in da_co, _h(d["noidung"] or "") != h, d["mapc"]))
        ma = _MA_PD.match(r["ten"] or "")
        out["alias"].append({"alias": r["mapc"], "mapc": tot["mapc"], **({"ma": ma[1]} if ma else {})})
    return out


def compute(dump: dict, full: bool) -> dict:
    conn = store.connect()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT mapc, ten, noidung, vbqppl, demuc_id FROM pddieu")
            have = {r["mapc"]: r for r in cur.fetchall()}
    finally:
        conn.close()
    vb_by_pair = {store.source_pair(r["vbqppl"]): m for m, r in have.items() if m.startswith("VB:")}
    new, upd, same, alias = [], [], 0, []
    seen = set()
    for d in dump["dieu"]:
        m = d["mapc"]
        seen.add(m)
        old = have.get(m)
        if not old:
            new.append(m)
            pair = store.source_pair(d.get("vbqppl") or "")
            if pair and pair in vb_by_pair:
                alias.append({"alias": vb_by_pair[pair], "mapc": m})
        elif _h(old["noidung"]) != _h(d["noidung"]) or (d.get("vbqppl") and d["vbqppl"] != old["vbqppl"]):
            upd.append(m)
        else:
            same += 1
    vang = phan_loai_vang([have[m] for m in have if full and m not in seen and not m.startswith("VB:")],
                          dump["dieu"], set(have))
    missing, heading = vang["missing"], vang["heading"]
    alias += vang["alias"]
    ten = {d["mapc"]: d["ten"] for d in dump["dieu"]}
    return {
        "full": full,
        "counts": {"new": len(new), "update": len(upd), "same": same, "missing": len(missing), "alias": len(alias),
                   "heading": len(heading)},
        "sample": {
            "new": [{"mapc": m, "ten": ten[m]} for m in new[:SAMPLE]],
            "update": [{"mapc": m, "ten": ten[m]} for m in upd[:SAMPLE]],
            "missing": [{"mapc": m, "ten": have[m]["ten"]} for m in missing[:SAMPLE]],
            "alias": alias[:SAMPLE],
        },
        "_lists": {"new": new, "update": upd, "missing": missing, "alias": alias, "heading": heading,
                   "heading_moi": vang["heading_moi"]},
    }


def create(data: bytes, filename: str, full: bool, actor: str) -> dict:
    dump = load_dump(data)  # kiểm tra định dạng trước khi nhận
    iid = uuid.uuid4().hex
    path = staging.DATA_DIR / "phapdien" / f"{iid}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    res = compute(dump, full)
    lists = res.pop("_lists")
    (path.parent / f"{iid}.lists.json").write_text(json.dumps(lists, ensure_ascii=False), encoding="utf-8")
    staging.insert_row(iid, "phapdien", "ready", {"type": "file", "name": filename, "nguon": "phapdien"}, actor,
                       phapdien_summary=res, ten=f"Cập nhật pháp điển: {filename}")
    return {"id": iid, **res}


def apply(iid: str) -> None:
    item = staging.get_row(iid, "id, status")
    if not item or item["status"] != "publishing":
        return
    base = staging.DATA_DIR / "phapdien"
    prog = staging.Progress(iid)
    try:
        prog.step("Đọc file pháp điển")
        dump = load_dump((base / f"{iid}.json").read_bytes())
        lists = json.loads((base / f"{iid}.lists.json").read_text(encoding="utf-8"))
        changed = _apply_mysql(iid, dump, lists, prog)
    except Exception as e:
        prog.finish(f"Ghi MySQL lỗi, đã rollback: {e}", "error")
        staging._set(iid, status="publish_error", error=f"Ghi MySQL lỗi (đã rollback): {e}")
        return
    prog.log(f"Đã ghi MySQL: thêm {len(lists['new'])}, cập nhật {len(lists['update'])}, "
             f"vắng mặt, chưa xác minh {len(lists['missing'])}, chuyển mã {len(lists['alias'])}, "
             f"bỏ dòng tiêu đề {len(lists.get('heading') or [])}", "ok")
    # Đã xoá khỏi MySQL: điều đổi mã (gồm VB:…) và dòng tiêu đề → xoá khỏi mọi chỉ mục
    aliases = [a["alias"] for a in lists["alias"]] + list(lists.get("heading") or [])
    report: dict[str, Any] = {"changed": len(changed)}
    report.update(staging.reindex_all(changed, aliases, moves=[(a["alias"], a["mapc"]) for a in lists["alias"]]
                                      + list((lists.get("heading_moi") or {}).items()),
                                      embed_title_only=True, progress=prog))
    if aliases:
        try:
            from retrieve.two_stage_search import collection

            collection.delete(f'metadata["mapc"] in {json.dumps(aliases, ensure_ascii=False)}')
        except Exception as e:
            report["vector_error"] = str(e)
            report["pending_index"] = list(changed)
    if report.get("pending_index"):
        prog.finish("Đã ghi MySQL nhưng cập nhật chỉ mục lỗi — bấm 'Thử ghi lại' để làm nốt", "error")
        staging._set(iid, status="publish_error", publish_report=report,
                     error=f"Đã ghi MySQL nhưng cập nhật chỉ mục lỗi: {staging.index_error_text(report)}")
    else:
        prog.finish("Hoàn tất")
        staging._set(iid, status="published", publish_report=report, error=None)


def _apply_mysql(iid: str, dump: dict, lists: dict, prog: "staging.Progress | None" = None) -> list[str]:
    prog = prog or staging.Progress(None)
    now = datetime.now()
    by_mapc = {d["mapc"]: d for d in dump["dieu"]}
    changed: list[str] = []
    conn = store.connect()
    try:
        with conn.cursor() as cur:
            prog.step(f"Ghi chủ đề, đề mục, chương ({len(dump['chude'])} / {len(dump['demuc'])} / {len(dump['chuong'])})")
            for c in dump["chude"]:
                cur.execute("INSERT INTO pdchude (id, ten, stt) VALUES (%s,%s,%s) ON DUPLICATE KEY UPDATE ten=VALUES(ten)",
                            (c["id"], c["ten"], c.get("stt", 0)))
            for c in dump["demuc"]:
                cur.execute("INSERT INTO pddemuc (id, ten, stt, chude_id) VALUES (%s,%s,%s,%s) "
                            "ON DUPLICATE KEY UPDATE ten=VALUES(ten)", (c["id"], c["ten"], c.get("stt", 0), c.get("chude_id", "")))
            for c in dump["chuong"]:
                cur.execute("INSERT INTO pdchuong (mapc, ten, demuc_id, chimuc, stt) VALUES (%s,%s,%s,%s,%s) "
                            "ON DUPLICATE KEY UPDATE ten=VALUES(ten)",
                            (c["mapc"], c["ten"], c.get("demuc_id", ""), c.get("chimuc", ""), c.get("stt", 0)))
            prog.step("Lưu lịch sử bản cũ của các điều cập nhật", total=len(lists["update"]))
            for i, m in enumerate(lists["update"], 1):
                prog.tick(i)
                cur.execute("INSERT INTO dieu_lichsu (mapc, ten, noidung, vbqppl, vbqppl_link, ly_do, staging_id, thay_doi_luc) "
                            "SELECT mapc, ten, noidung, vbqppl, vbqppl_link, 'phapdien', %s, %s FROM pddieu WHERE mapc=%s",
                            (iid, now, m))
            prog.step("Ghi điều mới và điều cập nhật", total=len(lists["new"]) + len(lists["update"]))
            for i, m in enumerate(lists["new"] + lists["update"], 1):
                prog.tick(i)
                d = by_mapc[m]
                cur.execute(
                    "INSERT INTO pddieu (mapc, ten, demuc_id, chuong_id, chude_id, noidung, chimuc, vbqppl, vbqppl_link, stt) "
                    "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) ON DUPLICATE KEY UPDATE ten=VALUES(ten), "
                    "noidung=VALUES(noidung), vbqppl=VALUES(vbqppl), vbqppl_link=VALUES(vbqppl_link), "
                    "chuong_id=VALUES(chuong_id), demuc_id=VALUES(demuc_id), chude_id=VALUES(chude_id)",
                    (m, d["ten"], d.get("demuc_id", ""), d.get("chuong_id", ""), d.get("chude_id", ""), d["noidung"],
                     int(d.get("chimuc") or 0), d.get("vbqppl", ""), d.get("vbqppl_link"), int(d.get("stt") or 0)),
                )
                changed.append(m)
            prog.step("Gỡ nhãn của các điều có lại trong bản mới")
            cur.execute("SELECT mapc FROM dieu_hieuluc WHERE nguon='phapdien'")
            for m in [r["mapc"] for r in cur.fetchall() if r["mapc"] in by_mapc]:
                cur.execute("DELETE FROM dieu_hieuluc WHERE nguon='phapdien' AND mapc=%s", (m,))
            cur.execute("SELECT alias AS mapc FROM mapc_alias")
            for m in [r["mapc"] for r in cur.fetchall() if r["mapc"] in by_mapc]:
                cur.execute("DELETE FROM mapc_alias WHERE alias=%s", (m,))
            prog.step("Đánh dấu điều vắng mặt, chưa xác minh hiệu lực", total=len(lists["missing"]))
            for i, m in enumerate(lists["missing"], 1):
                prog.tick(i)
                cur.execute("INSERT INTO dieu_hieuluc (mapc, trang_thai, nguon, staging_id, cap_nhat_luc) "
                            "VALUES (%s,'vang_mat','phapdien',%s,%s) ON DUPLICATE KEY UPDATE "
                            "trang_thai='vang_mat', nguon='phapdien', staging_id=VALUES(staging_id), "
                            "cap_nhat_luc=VALUES(cap_nhat_luc)", (m, iid, now))
            for a in lists["alias"]:
                # Điều đã thêm từ văn bản nay có trong pháp điển, hoặc điều chỉ đổi mã → giữ lịch sử, chuyển sang mapc mới
                store.thay_ma(cur, a["alias"], a["mapc"])
                if not a["alias"].startswith("VB:"):
                    cur.execute("DELETE FROM dieu_hieuluc WHERE mapc=%s", (a["alias"],))
                cur.execute("INSERT INTO dieu_lichsu (mapc, ten, noidung, vbqppl, vbqppl_link, ly_do, staging_id, thay_doi_luc) "
                            "SELECT mapc, ten, noidung, vbqppl, vbqppl_link, 'thay_bang_phapdien', %s, %s FROM pddieu "
                            "WHERE mapc=%s", (iid, now, a["alias"]))
                cur.execute("DELETE FROM pddieu WHERE mapc=%s", (a["alias"],))
                for ma in filter(None, (a["alias"], a.get("ma"))):     # chat cũ có thể giữ mapc hoặc mã Pháp Điển cũ
                    cur.execute("INSERT INTO mapc_alias (alias, mapc, tao_luc) VALUES (%s,%s,%s) "
                                "ON DUPLICATE KEY UPDATE mapc=VALUES(mapc)", (ma, a["mapc"], now))
                cur.execute("UPDATE dieu_hieuluc SET mapc=%s WHERE mapc=%s", (a["mapc"], a["alias"]))
            for m in lists.get("heading") or []:
                cur.execute("INSERT INTO dieu_lichsu (mapc, ten, noidung, vbqppl, vbqppl_link, ly_do, staging_id, thay_doi_luc) "
                            "SELECT mapc, ten, noidung, vbqppl, vbqppl_link, 'bo_tieu_de', %s, %s FROM pddieu WHERE mapc=%s",
                            (iid, now, m))
                if moi := (lists.get("heading_moi") or {}).get(m):
                    store.thay_ma(cur, m, moi)
                    cur.execute("INSERT INTO mapc_alias (alias, mapc, tao_luc) VALUES (%s,%s,%s) "
                                "ON DUPLICATE KEY UPDATE mapc=VALUES(mapc)", (m, moi, now))
                store.bo_dong_phu(cur, m)
                cur.execute("DELETE FROM dieu_hieuluc WHERE mapc=%s", (m,))
                cur.execute("DELETE FROM pddieu WHERE mapc=%s", (m,))
        prog.step("Commit MySQL")
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
    return changed
