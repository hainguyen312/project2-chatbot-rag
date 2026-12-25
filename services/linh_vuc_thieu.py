"""
Lĩnh vực Pháp Điển (bản 4/12/2026) không có điều nào: bước viết lại câu hỏi chọn thêm một lĩnh vực trong danh sách này, không thêm lời gọi mô hình.
Cờ LINH_VUC_THIEU, mặc định tắt: tắt thì lời nhắc viết lại giữ nguyên từng chữ.

Danh sách lấy từ law-crawler/de_muc_thieu_20261204.json (`linh_vuc_thieu_that`), gộp các đề mục trùng nhau. Phần trong ngoặc là phạm vi của luật, viết
từ tên đề mục, không viết theo câu thử. Nạp xong luật của lĩnh vực nào thì lĩnh vực đó tự rời danh sách (da_co), gỡ luật hoặc luật hết hiệu lực thì
tự vào lại. Số thứ tự của các lĩnh vực còn lại không đổi.
"""
from __future__ import annotations

import os
import re
import time

from services import ten_van_ban

# (tên ngắn dùng trong lý do, phạm vi cho mô hình, các đề mục tương ứng)
LINH_VUC: tuple[tuple[str, str, tuple[str, ...]], ...] = (
    ("Đất đai", "quyền sử dụng đất, sổ đỏ, chuyển nhượng đất, tranh chấp và ranh giới đất, thu hồi đất", ("Đất đai",)),
    ("Nhà ở", "sở hữu và mua bán nhà ở, nhà chung cư, nhà ở xã hội", ("Nhà ở",)),
    ("Kinh doanh bất động sản", "dự án, nhà hình thành trong tương lai, môi giới", ("Kinh doanh bất động sản",)),
    ("Xây dựng", "giấy phép xây dựng, trật tự xây dựng, công trình", ("Xây dựng",)),
    ("Quy hoạch", "quy hoạch đô thị, quy hoạch chung", ("Quy hoạch", "Quy hoạch đô thị", "Lập, phê duyệt và quản lý quy hoạch tổng thể phát triển kinh tế - xã hội")),
    ("Bảo hiểm xã hội", "đóng và hưởng bảo hiểm xã hội, lương hưu, thai sản, ốm đau, tử tuất", ("Bảo hiểm xã hội",)),
    ("Giao thông đường bộ", "quy tắc giao thông, xử phạt giao thông, giấy phép lái xe, đăng ký xe", ("Giao thông đường bộ", "Trật tự an toàn, giao thông đường bộ")),
    ("Đường sắt", "", ("Đường sắt",)),
    ("Công chứng", "tổ chức hành nghề và thủ tục công chứng", ("Công chứng",)),
    ("Sở hữu trí tuệ", "quyền tác giả, nhãn hiệu, sáng chế", ("Sở hữu trí tuệ",)),
    ("Bảo vệ môi trường", "ô nhiễm, chất thải", ("Bảo vệ môi trường",)),
    ("Khám bệnh, chữa bệnh", "bệnh viện, bác sĩ, sai sót y khoa", (
        "Khám bệnh, chữa bệnh", "Cơ chế hoạt động, cơ chế tài chính đối với các đơn vị sự nghiệp y tế công lập và giá dịch vụ khám bệnh, chữa bệnh của các cơ sở khám bệnh, "
        "chữa bệnh công lập")),
    ("Các tổ chức tín dụng", "hoạt động của ngân hàng, công ty tài chính", ("Các tổ chức tín dụng",)),
    ("Phòng cháy, chữa cháy", "cứu nạn, cứu hộ", ("Phòng cháy, chữa cháy và cứu nạn, cứu hộ",)),
    ("Thuế giá trị gia tăng", "", ("Thuế giá trị gia tăng",)),
    ("Thuế thu nhập doanh nghiệp", "", ("Thuế thu nhập doanh nghiệp",)),
    ("Giao dịch điện tử", "chữ ký số, hợp đồng điện tử", ("Giao dịch điện tử",)),
    ("Dữ liệu", "", ("Dữ liệu",)),
    ("Viễn thông", "dịch vụ điện thoại, internet, thuê bao", ("Viễn thông",)),
    ("Điện lực", "mua bán điện, giá điện", ("Điện lực",)),
    ("Đấu thầu", "", ("Đấu thầu",)),
    ("Đầu tư", "dự án đầu tư, đầu tư công, vốn ODA, vốn nhà nước tại doanh nghiệp", (
        "Đầu tư", "Đầu tư công", "Quản lý và sử dụng nguồn hỗ trợ phát triển chính thức (ODA) và nguồn vốn vay ưu đãi của các nhà tài trợ",
        "Quản lý, sử dụng vốn nhà nước đầu tư vào sản xuất, kinh doanh tại doanh nghiệp")),
    ("Khu công nghiệp, khu chế xuất, khu kinh tế", "", ("Khu công nghiệp, khu chế xuất và khu kinh tế",)),
    ("Phá sản", "", ("Phá sản",)),
    ("Tổ hợp tác", "", ("Tổ hợp tác",)),
    ("Hỗ trợ pháp lý cho doanh nghiệp", "", ("Hỗ trợ pháp lý cho doanh nghiệp",)),
    ("Cán bộ, công chức", "", ("Cán bộ, công chức",)),
    ("Công đoàn", "", ("Công đoàn",)),
    ("Thanh niên", "", ("Thanh niên",)),
    ("Tư pháp người chưa thành niên", "xử lý người chưa thành niên phạm tội", ("Tư pháp người chưa thành niên",)),
    ("Phòng, chống mua bán người", "", ("Phòng, chống mua bán người",)),
    ("Vũ khí, vật liệu nổ, công cụ hỗ trợ", "súng, dao găm, pháo nổ", ("Quản lý, sử dụng vũ khí, vật liệu nổ và công cụ hỗ trợ",)),
    ("Chi phí tố tụng", "án phí, lệ phí tòa án", ("Chi phí tố tụng",)),
    ("Giáo dục nghề nghiệp", "", ("Giáo dục nghề nghiệp",)),
    ("Giáo dục đại học", "", ("Giáo dục đại học",)),
    ("Khoa học và công nghệ", "", ("Khoa học và công nghệ",)),
    ("Năng lượng nguyên tử", "", ("Năng lượng nguyên tử",)),
    ("Hóa chất", "", ("Hóa chất",)),
    ("Phân bón, thức ăn chăn nuôi", "", ("Quản lý phân bón", "Quản lý thức ăn chăn nuôi")),
    ("Địa chất và khoáng sản", "", ("Địa chất và Khoáng sản",)),
    ("Khuyến công", "", ("Khuyến công",)),
    ("Giá", "quản lý giá, bình ổn giá", ("Giá",)),
    ("Ngân sách nhà nước", "", ("Ngân sách nhà nước",)),
    ("Di sản văn hóa", "", ("Di sản văn hóa", "Quản lý, bảo vệ Khu Di tích Lăng Chủ tịch Hồ Chí Minh")),
    ("Hoạt động in", "", ("Hoạt động in",)),
    ("Báo chí nước ngoài tại Việt Nam", "", (
        "Hoạt động thông tin, báo chí của báo chí nước ngoài, cơ quan đại diện nước ngoài, tổ chức nước ngoài tại Việt Nam",)),
    ("Quỹ xã hội, quỹ từ thiện", "", ("Tổ chức, hoạt động của quỹ xã hội, quỹ từ thiện",)),
    ("Thi đua, khen thưởng", "", ("Thi đua, khen thưởng",)),
    ("Thanh tra", "", ("Thanh tra",)),
    ("Lưu trữ", "", ("Lưu trữ",)),
    ("Bảo vệ bí mật nhà nước", "", ("Bảo vệ bí mật nhà nước",)),
    ("Phòng thủ dân sự, phòng không nhân dân", "", ("Phòng thủ dân sự", "Luật Phòng thủ dân sự", "Phòng không nhân dân")),
    ("Công trình quốc phòng, công nghiệp quốc phòng", "", (
        "Quản lý, bảo vệ công trình quốc phòng và khu quân sự", "Công nghiệp quốc phòng, an ninh và động viên công nghiệp")),
    ("Công an xã", "", ("Công an xã",)),
    ("Lãnh sự, lễ tân ngoại giao, đoàn ra đoàn vào", "", (
        "Công tác lãnh sự", "Lễ tân ngoại giao", "Quy chế các đoàn của ta ra nước ngoài và các đoàn nước ngoài vào nước ta")),
    ("Ban hành và kiểm tra văn bản pháp luật", "", (
        "Ban hành văn bản quy phạm pháp luật", "Kiểm tra và xử lý văn bản quy phạm pháp luật", "Theo dõi tình hình thi hành pháp luật",
        "Quản lý hợp tác quốc tế về pháp luật và cải cách tư pháp")),
    ("Tổ chức Chính phủ, Tòa án, Viện kiểm sát", "thẩm phán, hội thẩm, kiểm sát viên", (
        "Tổ chức Chính phủ", "Tổ chức Tòa án nhân dân", "Thẩm phán và Hội thẩm Tòa án nhân dân", "Kiểm sát viên Viện kiểm sát nhân dân")),
    ("Giám sát của Quốc hội và Hội đồng nhân dân", "", ("Hoạt động giám sát của Quốc hội và Hội đồng nhân dân",)),
    ("Dân chủ trong cơ quan nhà nước", "", (
        "Thực hiện dân chủ trong hoạt động của cơ quan hành chính nhà nước và đơn vị sự nghiệp công lập",)),
    ("Thủ đô", "", ("Thủ đô",)),
)
TEN = tuple(ten for ten, _, _ in LINH_VUC)

HE_THONG = """

            VIỆC THỨ HAI, viết ở dòng thứ hai ngay sau dòng truy vấn (dòng truy vấn vẫn theo đúng mọi quy tắc ở trên):
            - Nếu luật chính để trả lời câu hỏi thuộc một lĩnh vực trong danh sách dưới đây thì ghi SỐ của lĩnh vực đó. Không thuộc thì ghi 0.
            - Ghi 0 khi luật chính là luật khác (dân sự, hợp đồng, thừa kế, hôn nhân, lao động, hình sự, tố tụng, doanh nghiệp, thương mại...), kể cả khi
            câu hỏi có nhắc tới nhà, đất, xe, ngân hàng. Không chắc thì ghi 0.
            - Dòng thứ hai chỉ có một con số.

            Danh sách:
"""
NHAC = """
            - Dòng thứ hai: chỉ một con số lĩnh vực theo danh sách, hoặc 0
            """


class CauVietLai(str):
    """Câu viết lại, kèm lĩnh vực thiếu mà mô hình chọn (None: không có). Là str nên nơi gọi cũ dùng như trước."""
    linh_vuc: str | None = None


def bat() -> bool:
    return os.getenv("LINH_VUC_THIEU", "0").strip().lower() in ("1", "true", "yes")


def _chuan(ten: str) -> str:
    return " ".join(ten_van_ban._bo_loai(ten_van_ban._chu(ten_van_ban.bo_dau(ten).lower())))


def linh_vuc_da_co(ten_luat: list[str]) -> frozenset[str]:
    """Lĩnh vực đã có luật chính, so tên luật nạp thêm ("Luật Đất đai") với tên đề mục ("Đất đai")."""
    co = {_chuan(t) for t in ten_luat}
    return frozenset(ten for ten, _, muc in LINH_VUC if any(_chuan(m) in co for m in muc))


_nho: tuple[float, frozenset[str]] = (float("-inf"), frozenset())


def da_co() -> frozenset[str]:
    """Đọc MySQL, nhớ 5 phút. Chỉ tính luật, bộ luật nạp thêm (mã VB:) đang còn hiệu lực. Lỗi thì coi như chưa nạp gì."""
    global _nho
    if time.monotonic() - _nho[0] < 300:
        return _nho[1]
    try:
        from services.lawdata import status, store

        conn = store.connect()
        try:
            with conn.cursor() as cur:
                cur.execute("SELECT v.loai, v.trich_yeu, v.trang_thai, v.hieu_luc_tu, v.hieu_luc_den FROM vanban v WHERE v.loai IN ('Luật', 'Bộ luật') "
                            "AND EXISTS (SELECT 1 FROM pddieu d WHERE d.mapc LIKE CONCAT('VB:', v.so_hieu, ':D%'))")
                rows = cur.fetchall()
        finally:
            conn.close()
        ra = linh_vuc_da_co([r["trich_yeu"] or "" for r in rows if status.tinh_trang(r) == "con_hieu_luc"])
    except Exception as e:
        print(f"[Lĩnh vực thiếu] Không đọc được luật đã nạp: {e}")
        ra = frozenset()
    _nho = (time.monotonic(), ra)
    return ra


def he_thong(bo: frozenset[str] = frozenset()) -> str:
    return HE_THONG + "\n".join(f"            {i} {ten}" + (f": {pham_vi}" if pham_vi else "") for i, (ten, pham_vi, _) in enumerate(LINH_VUC, 1) if ten not in bo)


def tach(tra_loi: str | None, bo: frozenset[str] = frozenset()) -> CauVietLai:
    """Dòng 1 là câu viết lại, dòng cuối là số. Sai khuôn thì coi như không có lĩnh vực nào, câu viết lại vẫn dùng được."""
    dong = [d.strip() for d in (tra_loi or "").splitlines() if d.strip()]
    so = re.fullmatch(r"\d{1,3}", dong[-1]) if len(dong) > 1 else None
    ra = CauVietLai(dong[0] if dong else "")
    if so and 1 <= int(so.group()) <= len(TEN) and TEN[int(so.group()) - 1] not in bo:
        ra.linh_vuc = TEN[int(so.group()) - 1]
    return ra
