"""
Che dữ liệu cá nhân trước mọi lời gọi ra ngoài: LLM, embedding, Tavily (03-thiet-ke.md mục 5, bước 3).

Chỉ dùng quy tắc, không gọi mạng. `mask(text)` trả `Masked`:
- `text`: văn bản đã che, mỗi giá trị thay bằng nhãn `[LOAI_n]`; cùng giá trị → cùng nhãn trong một văn bản.
- `spans`: (o_start, o_end, m_start, m_end, nhan) theo thứ tự, để đổi offset hai chiều.
- `mapping`: nhãn → giá trị thật. **Không lưu DB, không ghi log**; chỉ dùng để thay ngược khi trả kết quả.

Che: họ tên người, tên tổ chức của các bên, CCCD/CMND/hộ chiếu, số điện thoại, email, số tài khoản, mã số thuế/mã số
doanh nghiệp, số đăng ký hộ kinh doanh, biển số xe, địa chỉ có số nhà (phần "số … đường/phố/ngõ…"; phường, quận, tỉnh
giữ lại), địa chỉ không có số nhà (phần "thôn/ấp/xóm/tổ dân phố/khu phố …"; xã, huyện, tỉnh giữ lại), căn hộ/phòng/toà nhà/chung cư sau
chữ "Địa chỉ". Nhãn có sẵn trong văn bản (trình duyệt đã thay) giữ nguyên, nhãn mới đánh số tiếp. Giữ nguyên: số tiền, %, ngày, thời hạn, số Điều — tầng luật cần những con số này.

Nhãn tên giữ loại chủ thể: CA_NHAN (sau nhãn chỉ người: "Ông/Bà/em/con trai là", "Đại diện:", "Tôi là", "Người nhận:", "Bên A:", dưới "(Ký, ghi
rõ họ tên)", cột tên trong bảng…), HO_KINH_DOANH, DOANH_NGHIEP (Công ty, Doanh nghiệp tư nhân), TO_CHUC (Hợp tác xã, …), BEN (tên đứng sau
"BÊN A:" mà không rõ loại). Tên đã nhận ra ở một chỗ thì che ở mọi chỗ. Quy tắc không nhận ra hết mọi tên: xem evaluation/che_ten.
"""
from __future__ import annotations

import copy
import re
import unicodedata
from dataclasses import dataclass, field
from typing import Any, Iterable

# ── Nhãn ──────────────────────────────────────────────────────────────────────
LOAI_TEN = ("CA_NHAN", "HO_KINH_DOANH", "DOANH_NGHIEP", "TO_CHUC", "BEN")
LOAI_SO = ("CCCD", "CMND", "HO_CHIEU", "SDT", "EMAIL", "STK", "MST", "DKKD", "BIEN_SO", "DIA_CHI")
# Chỉ trình duyệt đặt (văn bản do ứng dụng soạn, biết chắc ô nào là gì); quy tắc ở đây không tự nhận ra các loại này.
LOAI_TRINH_DUYET = ("NAM_SINH", "NGAN_HANG", "NOI_KY")
LOAI = LOAI_TEN + LOAI_SO + LOAI_TRINH_DUYET
# Nhãn trong chữ do LLM viết lại: chấp nhận cả khi LLM bỏ ngoặc vuông.
_LABEL_RE = re.compile(r"\[?\b(" + "|".join(LOAI) + r")_(\d{1,3})\b\]?")
# Nhãn đã có sẵn trong văn bản gửi lên (trình duyệt thay trước): giữ nguyên, nhãn mới đánh số tiếp theo.
_NHAN_CO_SAN = re.compile(r"\[(" + "|".join(LOAI) + r")_(\d{1,3})\]")

# ── Số ────────────────────────────────────────────────────────────────────────
_EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
# Dãy số dài (≥ 9 chữ số), có thể tách bằng dấu cách/dấu chấm: CCCD, CMND, SĐT, STK, MST.
_LONG_NUM = re.compile(r"(?<![\w./,-])\+?\d(?:[ .]?\d){8,18}(?![\w/])")
_MONEY_GROUPS = re.compile(r"[1-9]\d{0,2}(?:\.\d{3})+")
_MONEY_AFTER = re.compile(r"\s*(?:đồng|đ\b|vnđ|vnd|usd|triệu|tỷ|%)", re.IGNORECASE)
_PASSPORT = re.compile(r"(?<![\w])[A-Z]\d{7,8}(?![\w])")
_BIEN_SO = re.compile(r"(?<![\w.-])\d{2}[A-ZĐ]{1,2}\d?[- ]?\d{3}(?:\.\d{2}|\d{1,2})(?![\w])")
_DKKD = re.compile(r"(?:đăng ký (?:hộ )?kinh doanh|ĐKKD|mã số hộ kinh doanh)[^\n\d]{0,12}?\b([0-9][0-9A-Z]{7,14})\b",
                   re.IGNORECASE)
# Từ khoá đứng trước số trong cùng dòng → loại; lấy từ khoá gần số nhất.
_SO_KEYWORDS: tuple[tuple[str, str], ...] = (
    ("CCCD", r"cccd|căn cước"),
    ("CMND", r"cmnd|chứng minh"),
    ("HO_CHIEU", r"hộ chiếu|passport"),
    ("STK", r"tài khoản|stk"),
    ("MST", r"mã số thuế|mst|mã số doanh nghiệp|msdn|mã số đơn vị"),
    ("SDT", r"điện thoại|đt|sđt|di động|zalo|hotline|liên hệ"),
)
_KW_RE = re.compile("|".join(f"(?P<{k}>(?<!\\w)(?:{p})(?!\\w))" for k, p in _SO_KEYWORDS), re.IGNORECASE)

# ── Địa chỉ có số nhà ─────────────────────────────────────────────────────────
_STREET = r"(?:đường|phố|đại lộ|quốc lộ|tỉnh lộ|ngõ|ngách|hẻm|kiệt|tổ|khu phố|thôn|ấp|xóm)"
# "số 7 ngách 12/5 đường Mẫu Đơn": phần số nhà + ngõ/ngách bằng regex, tên đường là các từ viết hoa (hoặc số) liền sau.
_DIA_CHI = re.compile(
    r"(?<!\w)số\s+\d+[A-Za-z]?(?:/\d+[A-Za-z]?)*"
    r"(?:\s+(?:ngõ|ngách|hẻm|kiệt)\s+[\d/]+[A-Za-z]?)*"
    r"\s+" + _STREET + r"(?=\s)",
    re.IGNORECASE,
)

# ── Địa chỉ không có số nhà ───────────────────────────────────────────────────
# Chỉ che phần nhỏ nhất ("thôn Đoài"), và chỉ khi có dấu hiệu là địa chỉ: có đơn vị hành chính đứng sau dấu phẩy ("…, xã Yên
# Bình") hoặc có chữ dẫn trước nó trên cùng dòng ("địa chỉ", "thường trú"). Tên cơ quan ("Nhà văn hoá thôn Đoài") giữ nguyên.
_DON_VI = r"(?:tổ dân phố|khu phố|khu tập thể|tổ|thôn|xóm|ấp|khóm|buôn|bản|làng|phum|sóc|TDP|KP)"
_HANH_CHINH = r"(?:xã|phường|thị trấn|đặc khu|quận|huyện|thị xã|thành phố|tỉnh|TP\.?|P\.|Q\.|H\.|X\.)"
_SO_THON = r"(?:số\s+)?\d+[A-Za-z]?(?![\w/%.])"
_THON = re.compile(r"(?<![\w])" + _DON_VI + r"\s+(?=\S)", re.IGNORECASE)
_SO_THON_RE = re.compile(_SO_THON, re.IGNORECASE)
_SAU_THON = re.compile(r"\s*(?:,|-|–|\s)\s*(?:" + _DON_VI + r"\s+[^,;:\n]{1,30}\s*[,–-]\s*)*" + r"(?P<hc>" + _HANH_CHINH + r")\s+(?!hội\b)(?P<ten>\w)", re.IGNORECASE)
_DAN_DIA_CHI = re.compile(r"(?<![\w])(?:địa chỉ|nơi ở|chỗ ở|nơi cư trú|cư trú|thường trú|tạm trú|hộ khẩu|trú tại|ngụ tại|quê quán)(?![\w])[^;\n]*$",
                          re.IGNORECASE)
_NHAN_DIA_CHI = re.compile(r"(?<![\w])(?:địa chỉ|nơi ở|chỗ ở|nơi cư trú|thường trú|tạm trú|hộ khẩu)(?: (?:thường trú|tạm trú|cư trú|hiện tại|hiện nay|liên hệ|liên lạc|nhận thư))?\s*:\s*", re.IGNORECASE)
_CO_QUAN = re.compile(
    r"(?<![\w])(?:uỷ ban|ủy ban|ubnd|hđnd|hội đồng|toà án|tòa án|tand|viện kiểm sát|công an|chi cục|cục|phòng|văn phòng|ban|trạm|trường|"
    r"nhà văn hoá|nhà văn hóa|trung tâm|hội|đoàn|tổ hoà giải|tổ hòa giải|hợp tác xã|chợ|đình|chùa|nhà trẻ|chi bộ|mặt trận)(?![\w])"
    r"(?:(?!\s(?:tại|ở|trú)\s)[^,;:.()\n]){0,60}$", re.IGNORECASE)
# Sau "Địa chỉ:" mà mở đầu bằng số nhà nhưng thiếu chữ "đường": "12 Nguyễn Trãi", "số 5B ngõ 10 Láng"
_SO_NHA = re.compile(r"(?:số nhà|nhà số|số)?\s*\d+[A-Za-z]?(?:[/-]\d+[A-Za-z]?)*\s+(?=[^\W\d_])(?:(?! [-–] )[^,;:\n(]){2,50}", re.IGNORECASE)
# Căn hộ, phòng, toà nhà, chung cư ngay sau chữ "Địa chỉ": "căn hộ 1205 toà A chung cư Mẫu", "P. 301, nhà B2". Dừng trước phường/xã/quận…
# "Phòng Tài chính", "Toà án", "Nhà văn hoá", "P. 5" (phường 5) không phải số phòng.
_DAN_CAN_HO = re.compile(r"(?<![\w])(?:địa chỉ|nơi ở|chỗ ở|nơi cư trú|thường trú|tạm trú|hộ khẩu)(?: (?:thường trú|tạm trú|cư trú|hiện tại|hiện nay|liên hệ|liên lạc|nhận thư))?\s*"
                         r"(?::|(?=\s)(?:\s(?:là|tại|ở))?)\s*(?:(?:là|tại|ở|số)\s+)?", re.IGNORECASE)
_MA_PHONG = r"(?:số\s+)?(?:[A-Za-z]{0,3}[.-]?\d[\w.-]*|[A-Za-z]\b)"
_PHAN_CAN_HO = (r"(?:(?:căn hộ|căn|phòng|toà nhà|tòa nhà|toà|tòa|tháp|block|lô|tầng|lầu|nhà|số nhà|đơn nguyên|cầu thang)\s+" + _MA_PHONG +
                r"|P\.?\s?[A-Za-z]?\d{3,}[A-Za-z]?|CH\.?\s?[A-Za-z]?\d[\w.-]*"
                r"|(?:toà nhà|tòa nhà|chung cư|khu chung cư|nhà chung cư|cao ốc|khu tập thể|tập thể|ktx|ký túc xá|khu đô thị|kđt|kđtm)\s+"
                r"(?:(?!" + _HANH_CHINH + r"\s)[\w&'’.-]+(?:[ \t]+(?=\S)|(?=[,;\n]|$))){1,7})")
_CAN_HO = re.compile(_PHAN_CAN_HO + r"(?:\s*[,–-]?\s*" + _PHAN_CAN_HO + r")*(?:\s*,\s*" + _SO_NHA.pattern + r")?(?=\s*(?:[,;.\n(–-]|$|" + _HANH_CHINH + r"\s))", re.IGNORECASE)
# "tổ", "bản", "làng" còn nhiều nghĩa khác ("tổ chức", "02 bản"): chỉ nhận khi đứng đầu một phần của địa chỉ
_NHIEU_NGHIA = {"tổ", "bản", "làng", "sóc"}
_DAU_PHAN = re.compile(r"(?:^|[,:;(–-]|(?<![\w])(?:tại|ở|trú|chỉ))\s*$", re.IGNORECASE)
_TU_THUONG = re.compile(r"[^\W\d_]+(?:[ \t]+[^\W\d_]+){0,3}")

# ── Tên ───────────────────────────────────────────────────────────────────────
# Tên gõ chữ thường sau "Họ và tên:" ("lê văn cam"): lấy trọn phần tới dấu ngắt, chỉ khi là 2 đến 6 từ thuần chữ
_TT = r"[^\W\d_]+(?:['’ʼ‘`][^\W\d_]+)*"
_TEN_THUONG = re.compile(_TT + r"(?:[ \t]" + _TT + r"){1,5}(?=[ \t]*(?:[,;.(\n]|$))")
_KHONG_PHAI_TEN = re.compile(r"(?<![\w])(?:sinh|năm|ngày|số|ký|ghi|rõ|chức|địa|chỉ|bên|đại|diện|người)(?![\w])", re.IGNORECASE)
_TITLE = re.compile(r"(?<![\w])(Ông|Bà|Anh|Chị|ÔNG|BÀ|ông|bà|anh|chị)\s+(?=\S)")
_HO_TEN = re.compile(r"(?<![\w])(?:Họ và tên|Họ tên|HỌ VÀ TÊN|HỌ TÊN)\s*:\s*(?:(?:Ông|Bà|Anh|Chị)\s+)?", re.UNICODE)
_ORG_PREFIX = re.compile(
    r"(?<![\w])(?P<p>công ty|doanh nghiệp tư nhân|hộ kinh doanh|hợp tác xã|liên hiệp hợp tác xã|văn phòng luật sư)\s+",
    re.IGNORECASE)
_ORG_TYPE = {"công ty": "DOANH_NGHIEP", "doanh nghiệp tư nhân": "DOANH_NGHIEP", "hộ kinh doanh": "HO_KINH_DOANH"}
# Chữ thường được phép nằm giữa tên tổ chức ("Công ty TNHH một thành viên …", "Công ty cổ phần …").
_ORG_LOWER_OK = {"một", "thành", "viên", "trách", "nhiệm", "hữu", "hạn", "cổ", "phần", "và", "&", "-", "tư", "nhân",
                 "hai", "mtv"}
_BEN_HEAD = re.compile(r"^[ \t]*BÊN\b[^:\n]{0,80}:\s*", re.MULTILINE)
_TO_CHUC_KHAC = re.compile(r"(?:nhà (?:hàng|máy|thuốc|trẻ|văn|xuất)|cửa hàng|khách sạn|uỷ ban|ủy ban|ubnd|trường|trung tâm|ngân hàng|viện|bệnh viện|sở|cục|chi cục|chi nhánh|tổ|nhóm|hội|quỹ|xí nghiệp|cơ sở|tập đoàn|tổng công|ban quản|doanh nghiệp|văn phòng|phòng khám|đội|xưởng)(?!\w)", re.IGNORECASE)
_NHAY = "'’ʼ‘`"                                       # "H'Hen Niê", "K’Brôi": dấu nháy nằm giữa hai chữ cái là một phần của tên
_TU = r"[^\W\d_]+(?:[" + _NHAY + r"-][^\W\d_]+)*"
_WORD = re.compile(_TU + r"|&|-")
_DAU_TU, _CUOI_TU = r"(?<![^\W_])", r"(?![^\W_])"        # như \b nhưng coi "_" là khoảng trống: "____Trần Văn A____"
_WORD_OR_NUM = re.compile(_TU + r"|\d+(?:/\d+)?")


# ── Tên người đứng sau nhãn chỉ người ─────────────────────────────────────────
# "Đại diện: …", "Tôi là …", "Bên A: …", "em …", khối chữ ký, cột trong bảng. Không chắc cụm viết hoa sau nhãn chỉ người có phải tên không thì
# che (sót tên là lộ, che thừa một cụm không đổi nghĩa điều khoản). Chỉ bỏ qua khi cụm đó mở đầu bằng chức vụ, cơ quan, địa danh, tên luật,
# tên bên, hoặc là cụm từ thường viết hoa ("Phạm Vi Công Việc"). Chỗ không có nhãn, hoặc nhãn yếu, thì phải có thêm họ thường gặp.
_HO_NGUOI = frozenset("""nguyễn trần lê phạm hoàng huỳnh phan vũ võ đặng bùi đỗ hồ ngô dương lý đinh đoàn trịnh trương đào lâm phùng mạc quách tạ tô hà
thạch triệu khổng vương lục doãn nghiêm tăng châu kiều giang lò lữ thân mai diệp tống đàm quan ninh lương lưu cao chu thái tôn văn từ vi cung kim nông bế
cù la âu bạch phí tiêu viên đồng đổng khúc cam lại giáp hứa thiều sầm hầu an ông bàng mã tào hàn sử ma lã nhâm khương thẩm ngụy nguỵ tưởng đới lỗ mông vàng
giàng sùng thào hạng lầu cầm quàng tòng hoa điểu ung nhan mẫn cổ khuất mùa vừ sìn chảo phàn bàn siu ksor kpă rơ nay rmah rah y công ngân trà thi thiên lều
huỳnh hoá phó đường cung chế trang tiết lạc nhữ ngạc đậu tòng khà vì hoàn ninh bồ thang trì uông hồng sỹ sĩ lô bá đái quang liêu liễu lưỡng ngũ ngưu nhạc tân tề tô trưng ứng kha khâu điền khuông hy""".split())
_DEM = frozenset({"văn", "thị"})                      # "Nguyễn Văn …", "Lê Thị …": gần như chắc là tên người
# Cụm mở đầu bằng những từ này không phải tên người (so theo từ, chữ thường).
_KHONG_LA_TEN = tuple(x.strip() for x in """giám đốc|tổng giám|phó|một|ngành|chủ tịch|chủ nhiệm|chủ sở|chủ nhà|chủ hộ
chủ đầu|chủ xe|chủ nợ|chủ tài|chủ cửa|chủ|kế toán|kiểm soát|trưởng|thủ quỹ|thủ trưởng|thủ kho|thư ký|hiệu trưởng|viện trưởng|cục trưởng|chi cục|chánh|luật sư|công chứng|thành viên
nhân viên|cán bộ|chuyên viên|đại diện|người|quản lý|quản trị|điều hành|thừa phát|công ty|tổng công|tổng cục|tổng liên|tập đoàn|ngân hàng|uỷ ban|ủy ban|ubnd|hđnd|hđqt|hđtv|toà|tòa|tand|sở|bộ|cục|phòng
ban|trường|viện|trung tâm|hợp tác|liên hiệp|liên đoàn|hộ kinh|hộ gia|hộ|doanh nghiệp|doanh nhân|chi nhánh|văn phòng|hội|đoàn thanh|đoàn luật|đoàn đại|đoàn kiểm|đoàn thể|đảng|công an|quỹ|xí nghiệp|nhà
cửa hàng|tổ chức|tổ|cơ quan|cơ sở|bệnh viện|kho bạc|đơn vị|sàn|hệ thống|nhóm|gia đình|quý|khách|tỉnh|thành phố|thành viên|tp|quận|huyện|phường|xã|thị trấn|thị xã|đường phố|đường số|phố|thôn|ấp|xóm|khu
việt nam|bà rịa|bà nà|vũng tàu|cộng hoà|cộng hòa|điều|khoản|điểm|mục|chương|phần|bộ luật|luật|nghị|thông tư|thông báo|thông tin|hiến pháp|phụ lục|phụ cấp|hợp đồng|biên bản|giấy|văn bản|văn thư|quyết định|số
bên|các|hai bên|những|mỗi|ông|bà|anh|chị|anh em|bà con|cô chú|tôi|chúng|họ và|họ tên|năm sinh|sinh năm|sinh ngày|ngày|tháng|năm|địa chỉ|điện thoại|chức vụ|chức danh|căn cước|chứng minh|cccd|cmnd|email|mã số
tài khoản|tài sản|quốc tịch|dân tộc|nghề nghiệp|quyền|nghĩa vụ|trách nhiệm|thời hạn|thời gian|thanh toán|đặt cọc|tiền|giá|phương thức|mục đích|đối tượng|nội dung|đặc điểm|danh mục|danh sách|không|có|chưa|như|theo|trong|ngoài
trên|dưới|sau|trước|khi|nếu|và|hoặc|của|cho|được|phải|cam kết|đồng ý|ký|đã ký|ký tên|ký kết|chữ ký|trả tiền|giao nhà|giao hàng|giao tiền|nhận tiền|nhận hàng|bàn giao|bảo quản|bảo mật|bảo hành|bảo hiểm|bồi thường|giải quyết|sử dụng
xe|máy|căn hộ|căn nhà|nam|nữ|trang|đính kèm|kèm theo|ghi rõ|đóng dấu|xác nhận|con dấu|chú ý|chú thích|lưu ý|bản|nơi|cấp|số tiền|bằng chữ|bằng số|cùng|gồm|là|tại|từ ngày|đến ngày|hôm nay|chúng tôi|vợ chồng|con cái|cha mẹ""".replace("\n", "|").split("|") if x.strip())
# Hai từ đi liền thuộc văn bản chứ không thuộc tên người; lấy từ những cặp mở đầu bằng chữ trùng họ hay gặp nhất trong kho Pháp Điển.
_CUM_THUONG = frozenset(x.strip() for x in """từ ngày|từ ngữ|từ chối|từ khi|từ các|từ thời|từ tháng|từ bản|quan hệ|quan đến|hồ sơ|hồ chứa|thẩm quyền|thẩm định|thẩm tra|thẩm phán|văn bản|văn phòng|văn hoá|văn hóa|văn bằng|văn thư|văn kiện
vi phạm|phạm vi|phạm pháp|phạm quy|phạm tội|an toàn|an ninh|an táng|cung cấp|cung ứng|cung cầu|tiêu chuẩn|tiêu chí|tiêu thụ|tiêu dùng|tiêu huỷ|tiêu hủy|đào tạo|viên chức|lý do|lý lịch|lý nhà|tôn giáo|tôn trọng|nông nghiệp|nông thôn|nông dân|nông sản
đồng ý|đồng thời|đồng tiền|đồng hồ|đồng sở|đồng bộ|mã số|mã hiệu|mã vạch|cao tuổi|cao nhất|cao đẳng|cao ốc|cao cấp|lưu trữ|lưu giữ|lưu ý|lưu hành|lưu chiểu|lưu thông|lưu trú|trang thiết|trang bị|trang trại|trang trí|ninh trật|phí thực|phí bảo
phí dịch|phí quản|phí vận|phí công|phí gửi|phí môi|đoàn luật|đoàn đại|đoàn kiểm|đoàn thể|cổ phiếu|cổ phần|cổ tức|cổ đông|lục ban|cam kết|cam đoan|vũ trang|vũ khí|nghiêm trọng|nghiêm cấm|nghiêm ngặt|nghiêm chỉnh|nghiêm túc|thân nhân|thân thể|thân thích
triệu tập|triệu đồng|lương tối|lương cơ|lương theo|lương và|lương hưu|lương tháng|lương làm|lương chính|lại phải|tống đạt|cầm cố|cầm giữ|đường bưu|đường bộ|đường thủy|đường sắt|đường dây|tăng cường|tăng thêm|tăng giảm|tăng giá|tăng ca|hạng mục|hạng chức
đàm phán|kim loại|kim ngạch|ma tuý|ma túy|chu kỳ|chu cấp|lâm nghiệp|lâm sản|trương mục|mai táng|hoa hồng|hoa lợi|lỗ lãi|thái độ|giáp ranh|giáp lai|vương quốc|dương lịch|âm lịch|mẫu số|mẫu biểu|châu âu|châu á|hà nội|đà nẵng|quản lý|công việc|công trình|công cộng|công tác|công nợ
thanh toán|hợp đồng|điều khoản|tài sản|tài chính|dịch vụ|trách nhiệm|nghĩa vụ|quyền lợi|thời hạn|thời gian|pháp lý|pháp luật|bảo mật|bảo hành|bảo hiểm|chất lượng|giải quyết|tranh chấp|chấm dứt|kèm theo|kinh doanh|hành chính|nhân sự|kỹ thuật|điều hành|chính phủ|nhà nước
bất động|động sản|đầu tư|xây dựng|sản xuất|thương mại|khách hàng|nhân viên|lao động|bán hàng|đúng hạn|đầy đủ|giao dịch|giao nhận|nghiệm thu|bàn giao|phương thức|số lượng|đơn giá|mục đích|sử dụng|vệ sinh|an ninh|thiệt hại|trật tự|nội quy|quy định|cộng hoà|cộng hòa|xã hội|chủ nghĩa
tự do|hạnh phúc|việt nam|phụ lục|căn hộ|căn cước|đặt cọc|cho thuê|cho vay|tiền thuê|tiền cọc|thành phố|quốc tế|hoá đơn|hóa đơn|chìa khoá|chìa khóa|môi trường|thông tin""".replace("\n", "|").split("|") if x.strip())
_TINH = frozenset("""hà nội|đà nẵng|hải phòng|cần thơ|huế|hồ chí minh|an giang|bạc liêu|bắc giang|bắc kạn|bắc ninh|bến tre|bình dương|bình định|bình phước|bình thuận|cà mau|cao bằng|đắk lắk|đắk nông
điện biên|đồng nai|đồng tháp|gia lai|hà giang|hà nam|hà tĩnh|hải dương|hậu giang|hoà bình|hòa bình|hưng yên|khánh hoà|khánh hòa|kiên giang|kon tum|lai châu|lạng sơn|lào cai|lâm đồng|long an|nam định|nghệ an|ninh bình|ninh thuận
phú thọ|phú yên|quảng bình|quảng nam|quảng ngãi|quảng ninh|quảng trị|sóc trăng|sơn la|tây ninh|thái bình|thái nguyên|thanh hoá|thanh hóa|thừa thiên huế|tiền giang|trà vinh|tuyên quang|vĩnh long|vĩnh phúc|yên bái|vũng tàu""".replace("\n", "|").split("|"))
# Trong cụm viết hoa toàn bộ, những từ này là chỗ hết tên: "TRẦN THẾ THẮM VÀ VỢ", "TRẦN THẾ THẮM SINH NĂM 1980".
_HET_TEN = re.compile(_DAU_TU + r"(?:và|của|về|theo|trong|hoặc|các|những|với|khi|không|thì|này|nếu|để|đối|trên|cho|là|cùng|ông|bà|bên [a-zđ]|bên|sinh năm|sinh ngày|năm sinh|ngày sinh|ngày cấp|căn cước|cccd|cmnd|hộ chiếu|mã số"
                      r"|số (?:căn|cccd|cmnd|điện|tài|đt)|điện thoại|sđt|đt|địa chỉ|thường trú|chức vụ|chức danh|quốc tịch|dân tộc|nghề nghiệp|ngân hàng|tài khoản|đại diện|giám đốc|tổng giám|phó giám|kế toán|công ty|đã ký|ký tên|email|stk|mst)" + _CUOI_TU, re.IGNORECASE)
_CHUC = (r"(?:(?:phó |tổng |phó tổng )?giám đốc(?: điều hành| kinh doanh| tài chính| kỹ thuật| chi nhánh)?|(?:phó )?chủ tịch(?: hđqt| hđtv| hội đồng quản trị| hội đồng thành viên)?|kế toán(?: trưởng| viên)?|(?:phó |trưởng )(?:phòng|ban|bộ phận|nhóm)(?: hành chính| nhân sự| kinh doanh| kỹ thuật)*"
         r"|thủ quỹ|thủ kho|thủ trưởng|thư ký|hiệu trưởng|viện trưởng|công chứng viên|luật sư|quản lý|nhân viên)")
_HOC_VI = r"(?:(?:luật sư|bác sĩ|kỹ sư|tiến sĩ|thạc sĩ|ls|ths|th\.s|ts|bs|ks|gs|pgs|kts)\.?[ \t]+)*"
_DX = r"(?:ông|bà|anh|chị|em|cô|chú|cháu|bác|cậu|dì|mợ|thím|cụ)"
_DX_KEP = _DX + r"(?:[ \t]*[/,(-][ \t]*(?:ông|bà|anh|chị|cô)[ \t]*\)?)?"
_DX_SAU = re.compile(r"[ \t]*\(?" + _DX_KEP + r"\)?(?=[ \t:.…])", re.IGNORECASE)
_LA = r"(?:[ \t]+(?:tên|có tên))?(?:[ \t]+(?:là|gồm|gồm có))?"
_CUA = r"(?:[ \t]+(?:của[ \t]+)?(?:chúng tôi|tôi|mình|em|anh|chị|ông ấy|bà ấy|ông|bà|bên [a-zđ]))?"
_THEO = r"(?:[ \t]+(?:theo (?:pháp luật|uỷ quyền|ủy quyền)|hợp pháp|được uỷ quyền|được ủy quyền|bởi|bên [a-zđ]|cho bên [a-zđ]))*"
_VIEC = r"(?:cho vay|vay|cho thuê|thuê|bán|mua|cho|nhận|giao|tặng|ký|lập|viết|gửi|trả|liên hệ|làm chứng|chứng kiến|thụ hưởng|bảo lãnh|giám hộ|thừa kế|uỷ quyền|ủy quyền|được uỷ quyền|được ủy quyền|nhận tiền|giao tiền|đặt cọc|nhận đặt cọc)"
_VAI = (r"(?:(?:người[ \t]+)?đại diện" + _THEO + r"|người[ \t]+" + _VIEC + r"(?:[ \t]+(?:tiền|hàng|nhà|xe|giấy|biên bản|thứ nhất|thứ hai|số \d))?|nhân chứng|chủ (?:tài khoản|hộ|nhà|xe|đất|nợ|sở hữu)|khách (?:hàng|thuê|mua)"
        r"|bên (?:[a-zđ]" + _CUOI_TU + r"|" + _VIEC + r"(?:[ \t]+(?:tiền|hàng|nhà|xe))?)(?:[ \t]*\([^()\n]{1,40}\))?|" + _CHUC + r"|(?:họ(?:,)?(?: chữ đệm)?(?: và)? tên)(?: (?:người|bên|khách|chủ)[^:\n]{0,30})?"
        r"|tên (?:chủ )?tài khoản|tên (?:người|khách|chủ|bên)[^:\n]{0,30}|(?:tài khoản )?mang tên|đứng tên)")
_QUAN_HE = (r"(?:con (?:trai|gái|ruột|đẻ|nuôi|dâu|rể|chung|riêng|cả|út|đầu)|vợ|chồng|cha(?: đẻ| ruột)?|mẹ(?: đẻ| ruột| chồng| vợ)?|bố(?: đẻ| ruột| chồng| vợ)?|má|(?:anh|chị|em) (?:trai|gái|ruột|họ|rể|dâu)|cháu (?:nội|ngoại|ruột|gái|trai)|(?:ông|bà) (?:nội|ngoại)|bạn(?: trai| gái)?|người (?:thân|yêu))")
_TOI = r"(?:tên (?:chúng )?tôi|(?:chúng )?tôi(?: tên)?|tên)"
# (mẫu, đã là chỗ chỉ chắc một người): không chắc thì phải có dấu hai chấm, chữ "là", dòng riêng, hoặc cụm sau nó mở đầu bằng họ thường gặp.
_HET_NHAN = r"(?:(?<=\))|" + _CUOI_TU + r")"                # nhãn phải hết từ: "cha" không nằm trong "chau"
_NHAN_NGUOI = (
    ("dx", _DAU_TU + _DX_KEP + r"(?:[ \t]+(?:tên là|là|tên))?" + _HET_NHAN),
    ("quan_he", _DAU_TU + _QUAN_HE + _CUA + _LA + _HET_NHAN),
    ("toi", _DAU_TU + _TOI + _LA + _HET_NHAN),
    ("vai", _DAU_TU + _VAI + r"(?:[ \t]+là)?" + _HET_NHAN),
    ("nhan", _DAU_TU + r"(?:bên|người|chủ|khách|đại diện|nhân chứng)" + _CUOI_TU + r"[^\n:;.]{0,60}(?=:)"),
)
_NGAN = re.compile(r"(?P<a>[ \t|]*)(?P<hai>\n?[ \t]*[:：])?(?P<dan>(?:[ \t|]*(?:\.{2,}|…+|_{2,}|·{2,}))*)(?P<b>[ \t|]*(?:\n[ \t|]*){0,3})(?:\d{1,2}[.)][ \t]+)?[\"“(\[]?")
_CHUC_SAU = re.compile(r"[ \t]*" + _CHUC + r"[ \t]*(?P<n>[-–—:][ \t]*)?", re.IGNORECASE)
_CHUC_VU = re.compile(_DAU_TU + r"chức (?:vụ|danh)[ \t]*:[ \t]*" + _CHUC + r"[ \t]*(?:[-–—][-–—:.…_ \t|]*(?:\n[ \t]*){0,2}|[,:][-–—,:.…_ \t]*)", re.IGNORECASE)
_TRUOC_DIA_CHI = re.compile(_DAU_TU + r"(?:địa chỉ|quê(?: quán)?|nơi (?:ở|cư trú|sinh|cấp)|thường trú|tạm trú|trụ sở|điện thoại|email|số (?:tài khoản|điện thoại|cccd|cmnd|căn cước)|quốc tịch|dân tộc|ngân hàng|chi nhánh|tên (?:công ty|hàng|dự án|tài sản))" + _CUOI_TU + r"[^,;.:(\n]*$", re.IGNORECASE)
_TRONG_NHAN = re.compile(_DAU_TU + r"(?:địa chỉ|nơi|tại|số|chức vụ|quốc tịch|trách nhiệm|nghĩa vụ|quyền|nghề|ngân hàng|chi nhánh|điện thoại|email|đề|yếu|trương|đầu tư|trong|ngoài|cạnh|cam kết|thoả thuận|thỏa thuận|đồng ý|phải|được|không|sử dụng|sau|như|gồm|các|những|về|theo|nội dung)" + _CUOI_TU, re.IGNORECASE)
_KY_TEN = re.compile(r"\(?[ \t]*(?:đã[ \t]+)?ký\b[^\n()]{0,60}(?:tên|dấu)[^\n()]{0,30}\)?", re.IGNORECASE)
_DIA_DANH_TRUOC = re.compile(_DAU_TU + r"(?:đường|phố|đại lộ|ngõ|ngách|hẻm|quận|huyện|phường|xã|thị trấn|trường|thpt|thcs|tiểu học|đại học|học viện|bệnh viện|cầu|chợ|quỹ|giải thưởng|giải|công viên|quảng trường|toà nhà|tòa nhà|khu|sân bay|nhà hàng|cửa hàng"
                            r"|công ty|doanh nghiệp|hộ kinh doanh|số \d[\w/]*|\d[\w/]*)[ \t]+$", re.IGNORECASE)
_TIENG_ANH = re.compile(_DAU_TU + r"(?:tiếng|nước|người|vương quốc|quốc gia)[ \t]+$", re.IGNORECASE)
# "TUYÊN BỐ MẤT TÍCH", "Hai Bà Trưng", "CÔNG CỤ TÀI CHÍNH", "TRẺ EM": chữ trùng danh xưng nhưng là đuôi của từ khác
_KHONG_PHAI_DX = re.compile(r"(?:(?:tuyên|phân|công|ban) bố|hai bà|(?:công|dụng|nông|khí|quân|nhạc|giáo) cụ|(?:ghi|chua) chú|trẻ em)$", re.IGNORECASE)
# "anh thanh toán", "bà thu tiền": chữ sau danh xưng là động từ, dù trùng tên cuối của ai đó.
_DONG_TU = frozenset("thu trả giao nhận thanh thông hoà hòa hợp cung đồng bảo công chung an vay thành thương tiến tính tín hiểu lập minh ký phải trình tự toàn".split())


def _bo_dau(s: str) -> str:
    """Bỏ dấu từng chữ, giữ nguyên độ dài (chuỗi vào ở dạng NFC)."""
    return "".join(unicodedata.normalize("NFD", c)[0] for c in s).replace("đ", "d").replace("Đ", "D")


def _khong_dau(tap: Iterable[str]) -> frozenset[str]:
    return frozenset(_bo_dau(x) for x in tap)


_HO_KD, _CUM_KD, _TINH_KD, _KLT_KD = _khong_dau(_HO_NGUOI), _khong_dau(_CUM_THUONG), _khong_dau(_TINH), tuple(_bo_dau(x) for x in _KHONG_LA_TEN if " " in x)
_KLT_1, _KLT_2 = frozenset(x for x in _KHONG_LA_TEN if " " not in x), frozenset(x for x in _KHONG_LA_TEN if " " in x)
_NHAN_RE = [(k, re.compile(p, re.IGNORECASE), re.compile(_bo_dau(p), re.IGNORECASE)) for k, p in _NHAN_NGUOI]
_CHUC_VU_KD = re.compile(_bo_dau(_CHUC_VU.pattern), re.IGNORECASE)
_DX_SAU_KD = re.compile(_DX_SAU.pattern + "|" + _bo_dau(r"[ \t]*\(?(?:ông|bà)(?:[ \t]*[/,(-][ \t]*(?:ông|bà)[ \t]*\)?)?\)?(?=[ \t:.…])"), re.IGNORECASE)
_HET_TEN_KD = re.compile(_bo_dau(_HET_TEN.pattern), re.IGNORECASE)


def _is_cap(w: str) -> bool:
    return bool(w) and w[0].isupper()


@dataclass
class Masked:
    text: str
    spans: list[tuple[int, int, int, int, str]] = field(default_factory=list)
    mapping: dict[str, str] = field(default_factory=dict)
    co_san: tuple[str, ...] = ()               # nhãn trình duyệt đã đặt; máy chủ không biết giá trị thật

    # ── đổi offset ──
    def to_original(self, m: int) -> int:
        """Offset trên bản đã che → offset trên văn bản gốc (rơi vào giữa nhãn thì về đầu giá trị gốc)."""
        delta = 0
        for o_s, o_e, m_s, m_e, _ in self.spans:
            if m < m_s:
                break
            if m < m_e:
                return o_s
            delta = o_e - m_e
        return m + delta

    def to_original_end(self, m: int) -> int:
        """Như `to_original` cho offset kết thúc (rơi vào giữa nhãn thì về cuối giá trị gốc)."""
        delta = 0
        for o_s, o_e, m_s, m_e, _ in self.spans:
            if m <= m_s:
                break
            if m <= m_e:
                return o_e
            delta = o_e - m_e
        return m + delta

    def to_masked(self, o: int) -> int:
        """Offset trên văn bản gốc → offset trên bản đã che (rơi vào giữa giá trị thì về đầu nhãn)."""
        delta = 0
        for o_s, o_e, m_s, m_e, _ in self.spans:
            if o < o_s:
                break
            if o < o_e:
                return m_s
            delta = m_e - o_e
        return o + delta

    def unmask(self, text: str) -> str:
        return unmask(text, self.mapping)

    def summary(self) -> dict[str, int]:
        """Số nhãn theo loại — chỉ số đếm, an toàn để ghi log."""
        out: dict[str, int] = {}
        for lab in (*self.co_san, *self.mapping):
            k = lab.strip("[]").rsplit("_", 1)[0]
            out[k] = out.get(k, 0) + 1
        return out


# ── Phát hiện ─────────────────────────────────────────────────────────────────
@dataclass
class _Hit:
    start: int
    end: int
    kind: str
    value: str
    prio: int


def _norm_key(kind: str, value: str) -> str:
    v = unicodedata.normalize("NFC", value).strip()
    if kind in LOAI_TEN or kind == "DIA_CHI":
        return " ".join(re.sub(f"[{_NHAY}]", "'", v.casefold()).split())
    if kind in ("EMAIL",):
        return v.casefold()
    return re.sub(r"[\s.\-]", "", v).upper()


def _num_kind(text: str, start: int, digits: str, plus: bool) -> str:
    line_start = text.rfind("\n", 0, start) + 1
    before = text[max(line_start, start - 60):start]
    last = None
    for m in _KW_RE.finditer(before):
        last = m
    if last is not None:
        return last.lastgroup or "STK"
    n = len(digits)
    if plus or (n in (10, 11) and digits.startswith("0")):
        return "SDT"
    if n == 12:
        return "CCCD"
    if n == 9:
        return "CMND"
    return "STK"


def _numbers(text: str) -> list[_Hit]:
    hits: list[_Hit] = []
    for m in _EMAIL.finditer(text):
        hits.append(_Hit(m.start(), m.end(), "EMAIL", m.group(), 9))
    for m in _DKKD.finditer(text):
        hits.append(_Hit(m.start(1), m.end(1), "DKKD", m.group(1), 8))
    for m in _BIEN_SO.finditer(text):
        hits.append(_Hit(m.start(), m.end(), "BIEN_SO", m.group(), 7))
    for m in _LONG_NUM.finditer(text):
        raw = m.group()
        digits = re.sub(r"\D", "", raw)
        plus = raw.startswith("+")
        if not plus and _MONEY_GROUPS.fullmatch(raw):
            continue                                         # 2.700.000.000 — số tiền
        if not plus and not digits.startswith("0") and _MONEY_AFTER.match(text, m.end()):
            continue                                         # 480000000 đồng
        hits.append(_Hit(m.start(), m.end(), _num_kind(text, m.start(), digits, plus), raw, 6))
    for m in _PASSPORT.finditer(text):
        before = text[max(0, m.start() - 40):m.start()].casefold()
        if "hộ chiếu" in before or "passport" in before:
            hits.append(_Hit(m.start(), m.end(), "HO_CHIEU", m.group(), 6))
    for m in _DIA_CHI.finditer(text):
        span = _take_name(text, m.end(), max_words=6, min_words=1, digits=True)
        if span is not None:
            hits.append(_Hit(m.start(), span[1], "DIA_CHI", text[m.start():span[1]], 5))
    return hits + _dia_chi_khac(text)


def _dia_chi_khac(text: str) -> list[_Hit]:
    """Địa chỉ không có số nhà, và số nhà đứng ngay sau "Địa chỉ:" mà thiếu chữ "đường"."""
    hits: list[_Hit] = []
    for m in _NHAN_DIA_CHI.finditer(text):
        n = _SO_NHA.match(text, m.end())
        if n:
            v = n.group().rstrip(" .")
            hits.append(_Hit(n.start(), n.start() + len(v), "DIA_CHI", v, 4))
    for m in _DAN_CAN_HO.finditer(text):
        c = _CAN_HO.match(text, m.end())
        if c:
            v = c.group().rstrip(" .,-–")
            hits.append(_Hit(c.start(), c.start() + len(v), "DIA_CHI", v, 6))
    for m in _THON.finditer(text):
        dong = text.rfind("\n", 0, m.start()) + 1
        truoc = text[max(dong, m.start() - 200):m.start()]
        co_dan = _DAN_DIA_CHI.search(truoc) is not None
        dv = m.group().strip().casefold()
        if dv in _NHIEU_NGHIA and not _DAU_PHAN.search(truoc):
            continue
        so = _SO_THON_RE.match(text, m.end())
        span = (so.start(), so.end()) if so else _take_name(text, m.end(), max_words=5, min_words=1, digits=True)
        if span is not None and so is None:
            duoi = re.compile(r"\s\d+[A-Za-z]?(?![\w/%.])").match(text, span[1])          # "khu phố Tân Lập 2"
            span = (span[0], duoi.end()) if duoi else span
        if dv == "tổ" and so is None:
            continue                                         # tổ của địa chỉ luôn đánh số
        if span is None and _NHAN_DIA_CHI.search(truoc):     # người dùng gõ chữ thường: "địa chỉ: thôn đoài, xã yên bình"
            t = _TU_THUONG.match(text, m.end())
            if t and text[t.end():t.end() + 1] in ("", ",", ";", ".", "\n", " ") and _SAU_THON.match(text, t.end()):
                span = t.span()
        if span is None or _CO_QUAN.search(truoc):
            continue
        sau = _SAU_THON.match(text, span[1])
        if co_dan or (sau and (sau["ten"].isupper() or sau["ten"].isdigit())):
            hits.append(_Hit(m.start(), span[1], "DIA_CHI", text[m.start():span[1]], 4))
    return hits


def _take_name(text: str, pos: int, *, max_words: int = 5, org: bool = False, min_words: int = 2,
               digits: bool = False) -> tuple[int, int] | None:
    """
    Từ `pos` lấy các từ viết hoa liên tiếp, cách nhau đúng một dấu cách → (start, end), hoặc None nếu ít hơn
    `min_words` từ (tổ chức: ≥ 1 từ; chữ thường trong `_ORG_LOWER_OK` được nằm giữa). `digits`: nhận cả từ là số
    (tên đường "3 Tháng 2").
    """
    i, n = pos, len(text)
    words: list[tuple[int, int, str]] = []
    while i < n and len(words) < (12 if org else max_words):
        j = i
        while j < n and text[j] in " \t":
            j += 1
        if words and j - i != 1:
            break                                            # khoảng trắng dài: sang cột khác (dòng chữ ký)
        i = j
        m = (_WORD_OR_NUM if digits else _WORD).match(text, i)
        if not m:
            break
        w = m.group()
        if _is_cap(w) or (digits and w.isdigit()) or (org and words and w.casefold() in _ORG_LOWER_OK):
            words.append((m.start(), m.end(), w))
            i = m.end()
        else:
            break
    while words and not _is_cap(words[-1][2]):
        words.pop()                                          # tên tổ chức phải kết thúc bằng chữ viết hoa
    if len(words) < (1 if org else min_words):
        return None
    return words[0][0], words[-1][1]


def _ten_mot_tu(text: str, pos: int) -> tuple[int, int] | None:
    """Tên một từ chỉ nhận khi có dấu nháy ("K'Brôi"); tên thường phải từ hai từ."""
    span = _take_name(text, pos, min_words=1)
    return span if span and re.search(f"[{_NHAY}]", text[span[0]:span[1]]) else None


# ── Cụm viết hoa có phải tên người không ─────────────────────────────────────
_CHU_KINH_DOANH = frozenset("plaza group hotel spa shop mart land house center centre studio coffee cafe restaurant homestay villa resort jsc ltd co corp tnhh cp mtv store media tech city tower holdings".split())
# Sau danh xưng ("chị Như Quỳnh", "anh Nam", "ông Trường") nhiều từ một chữ vẫn là tên: chỉ loại những từ này.
_KLT_DX = frozenset("chủ người bên các những mỗi không điều và hoặc của".split())
_TU_DON_LOAI = _KLT_1 | frozenset(x.split()[0] for x in _KLT_2) | frozenset("kinh việt hai một trống sinh họ rịa nà đen đất nước ngoại nội con em bé gái trai ấy này đó ta mình đã sẽ cũng vẫn chỉ mới".split())
_DON_SAU_DX = frozenset("rịa nà đen trưng triệu ấy này đó ta mình chủ con bà ông em anh chị cháu bên người không có là và hoặc phải được đã sẽ ý quốc bé tô tổ già trẻ giám công hai nội ngoại đỡ".split())


@dataclass(frozen=True)
class _Cum:
    """Các từ viết hoa liền nhau, mỗi từ là (đầu, cuối, chữ)."""
    tu: tuple[tuple[int, int, str], ...]

    @property
    def span(self) -> tuple[int, int]:
        return self.tu[0][0], self.tu[-1][1]

    @property
    def hoa(self) -> bool:
        return all(w.isupper() for _, _, w in self.tu)

    @property
    def khoa(self) -> list[str]:
        return [w.casefold() for _, _, w in self.tu]


def _cum(text: str, pos: int, toi_da: int = 8) -> _Cum | None:
    """Từ `pos` lấy các từ viết hoa liên tiếp (cách nhau 1 hoặc 2 dấu cách; dài hơn là cột khác), dừng ở chỗ hết tên."""
    tu: list[tuple[int, int, str]] = []
    i = pos
    while len(tu) < toi_da:
        j = i
        while j < len(text) and text[j] in " \t":
            j += 1
        if tu and (not 1 <= j - i <= 2 or "\t" in text[i:j]):
            break
        m = _WORD.match(text, j)
        if not m or not _is_cap(m.group()):
            break
        tu.append((m.start(), m.end(), m.group()))
        i = m.end()
    if len(tu) > 1:
        hoa, ascii_ = all(w.isupper() for _, _, w in tu), all(w.isascii() for _, _, w in tu)
        for m in (_HET_TEN_KD if ascii_ else _HET_TEN).finditer(text, tu[1][0], min(len(text), tu[-1][1] + 12)):
            k = next((n for n, x in enumerate(tu) if x[0] == m.start()), None)
            if k is None:
                continue
            tu_don = " " not in m.group()
            danh_xung = m.group().casefold() in ("ông", "bà", "bên", "cccd", "cmnd", "sđt", "đt", "stk", "mst", "email")
            if tu_don and not danh_xung:
                rac = re.match(r"[ \t]*:", text[m.end():m.end() + 4])
                if not rac and (not hoa or k == len(tu) - 1):
                    continue                                 # "Nguyễn Văn Đối", "NGUYEN VAN BA": vẫn là tên
            tu = tu[:k]
            break
    while len(tu) > 2 and not tu[0][2].isupper() and re.fullmatch(r"[BCDĐGHKLMNPQRSTVX]{2,}", tu[-1][2]):
        tu.pop()                                             # chữ viết tắt dính sau tên: "Phan Thị Bình QNCN"
    return _Cum(tuple(tu)) if tu else None


def _so_cum_thuong(khoa: list[str], tap: frozenset[str]) -> int:
    n = i = 0
    while i < len(khoa) - 1:
        if f"{khoa[i]} {khoa[i + 1]}" in tap:
            n, i = n + 1, i + 2
        else:
            i += 1
    return n


def _co_ho(khoa: list[str]) -> bool:
    if khoa[0] in ("ông", "ong"):                            # vừa là họ, vừa là danh xưng
        return _co_dem(khoa)
    return khoa[0] in _HO_NGUOI or (all(k.isascii() for k in khoa) and khoa[0] in _HO_KD)


def _co_dem(k: list[str]) -> bool:
    """Chữ thứ hai là "Văn", "Thị" (gõ không dấu thì cả cụm phải không dấu: "HỢP ĐỒNG THI CÔNG" không phải tên)."""
    return len(k) > 1 and (k[1] in _DEM or (k[1] in ("van", "thi") and all(x.isascii() for x in k)))


def _la_ten(c: _Cum, *, chac: bool, dx: bool = False) -> bool:
    """`chac`: ngay sau nhãn chỉ người, nên không rõ thì coi là tên. Không `chac`: phải mở đầu bằng họ thường gặp và không có cụm từ thường nào."""
    k = c.khoa
    if len(k) < 2:
        return False
    kd = all(x.isascii() for x in k)
    hai = f"{k[0]} {k[1]}"
    ho = _co_ho(k)
    if ho and _co_dem(k) and len(k) > 2:
        return True
    if dx and ho and len(k) > 2 and hai not in ("công ty", "công an", "văn phòng"):
        return True                                          # "Ông Vương Quốc Bảo"
    if any(re.fullmatch(r"[A-ZĐ]{1,4}-[A-ZĐ]{1,4}", w) for _, _, w in c.tu):
        return False                                         # mã biểu mẫu "TP-LS"
    if not c.hoa and re.fullmatch(r"[BCDĐGHKLMNPQRSTVX]{2,}", c.tu[0][2]):
        return False                                         # "BLDS Điều 357"
    if hai in _KLT_2 or (kd and hai in _KLT_KD) or k[0] in (_KLT_DX if dx else _KLT_1):
        return False
    if not dx and (" ".join(k) in _TINH or (kd and " ".join(k) in _TINH_KD)):
        return False
    n = _so_cum_thuong(k, _CUM_KD if kd else _CUM_THUONG)
    if not chac:
        return ho and n == 0
    return not (n >= 2 or (n and not ho) or (n and len(k) == 2 and not dx))


def _loai_ten(c: _Cum, ben: bool) -> str:
    k = c.khoa
    if any(x in _CHU_KINH_DOANH for x in k):
        return "BEN"
    return "BEN" if ben and not (_co_ho(k) or k[1] in _DEM) else "CA_NHAN"


def _tach_hai_nguoi(c: _Cum) -> list[_Cum]:
    """Dòng chữ ký hai cột đã gộp khoảng trắng: "Mai Thị Lụa Lê Hữu Quyến" → hai tên. Tách sai chỗ thì cả hai phần vẫn được che."""
    k, n = c.khoa, len(c.tu)
    if n < 5:
        return [c]
    cho = [i for i in range(2, n - 1) if _co_ho(k[i:])]
    dem = [i for i in cho if _co_dem(k[i:])]
    if not dem and (n < 6 or not cho):
        return [c]
    i = min(dem or cho, key=lambda x: abs(x - n / 2))
    return [_Cum(c.tu[:i]), *_tach_hai_nguoi(_Cum(c.tu[i:]))]


def _dau_dong(text: str, i: int) -> int:
    return text.rfind("\n", 0, i) + 1


def _rieng_dong(text: str, i: int) -> bool:
    return re.fullmatch(r"[ \t|]*(?:\d{1,2}[.)]?[ \t]*)?", text[_dau_dong(text, i):i]) is not None


def _sau_nhan(text: str) -> tuple[list[_Hit], set[str]]:
    """Tên đứng sau nhãn chỉ người → (tên từ hai từ, tên gọi một từ chỉ che khi đứng sau danh xưng)."""
    hits: list[_Hit] = []
    don: set[str] = set()

    def them(c: _Cum, ben: bool) -> None:
        for x in _tach_hai_nguoi(c):
            hits.append(_Hit(*x.span, _loai_ten(x, ben), text[x.span[0]:x.span[1]], 3))
        i = c.span[1]
        while (m := re.compile(r"[ \t]*(?:,|;|&|(?:và|va|cùng|với)(?=[ \t]))[ \t]*(?:\d{1,2}[.)][ \t]*)?").match(text, i)):      # "Đỗ Quang Nhạ và Vũ Hến"
            sau = _cum(text, m.end())
            if sau is None or not _la_ten(sau, chac=False) or _DIA_DANH_TRUOC.search(text[max(0, m.start() - 20):m.end()]):
                break
            hits.append(_Hit(*sau.span, "CA_NHAN", text[sau.span[0]:sau.span[1]], 3))
            i = sau.span[1]

    for loai, co_dau, khong_dau in _NHAN_RE:
        ms = list(co_dau.finditer(text)) + [m for m in khong_dau.finditer(text) if m.group().isascii() and text[_dau_dong(text, m.start()):m.end()].isascii()]
        for m in ms:
            nhan = m.group().casefold()
            g = _NGAN.match(text, m.end())
            if g is None or not (g.group() or loai == "dx"):
                continue
            hai, dong_moi = g["hai"] is not None or g["dan"] != "", "\n" in g.group()
            la = re.search(r"(?:là|la|gồm|gom|gồm có)$", nhan) is not None
            rieng = _rieng_dong(text, m.start())
            truoc = text[max(_dau_dong(text, m.start()), m.start() - 60):m.start()]
            if loai == "dx" and nhan.startswith("anh") and not hai and _TIENG_ANH.search(truoc):
                continue
            if _KHONG_PHAI_DX.search(truoc + nhan.split()[0].rstrip("/,(-")):
                continue
            chac = hai or la
            if loai == "dx":
                chac = (not dong_moi or hai or rieng) and (hai or la or m.group() != m.group().upper() or nhan.startswith(("ông", "bà", "ong", "ba")))
                if m.re is khong_dau and not nhan.startswith(("ong", "ba")):
                    chac = hai or la                         # "đình chỉ", "có", "chủ" gõ không dấu trùng "chị", "cô", "chú"
            elif loai == "quan_he":
                chac = hai or la or not (dong_moi or m.group().isupper())
            elif loai == "toi" and re.match(r"(?:tên|ten)(?! (?:chúng )?tôi| (?:chung )?toi)", nhan):
                chac = False
            elif loai == "nhan":
                chac = _TRONG_NHAN.search(nhan) is None
            elif dong_moi and not hai and not la and not rieng:
                continue
            if loai in ("vai", "nhan") and _TRUOC_DIA_CHI.search(truoc):
                chac = False
            ben = nhan.startswith(("bên", "ben", "khách", "khach"))
            i = g.end()
            if loai != "dx" and (_DX_SAU if not nhan.isascii() else _DX_SAU_KD).match(text, i) and not re.compile(r"[ \t]*[ôo]ng[ \t]+(?:văn|thị|van|thi)(?!\w)", re.I).match(text, i):
                continue                                     # "Đại diện: Ông X": luật danh xưng lo
            i = re.compile(r"[ \t]*" + _HOC_VI, re.IGNORECASE).match(text, i).end()         # type: ignore[union-attr]
            if (cv := _CHUC_SAU.match(text, i)) and loai != "dx":
                i = cv.end()
            c = _cum(text, i)
            if c is None:
                t = _TEN_THUONG.match(text, i)               # gõ chữ thường: chỉ nhận khi có họ và "văn/thị"
                k = t.group().casefold().split() if t else []
                if chac and len(k) > 2 and _co_ho(k) and k[1] in _DEM and t is not None:
                    hits.append(_Hit(*t.span(), "CA_NHAN", t.group(), 3))
                continue
            if m.re is khong_dau and nhan.isascii() and m.re is not co_dau and not all(w.isascii() for _, _, w in c.tu) and co_dau.match(text, m.start()) is None:
                chac = False                                 # "Chi Cục trưởng" không phải "chị Cục"
            if dong_moi and re.match(r"[ \t]*:", text[c.span[1]:c.span[1] + 4]):
                continue                                     # dòng dưới là nhãn khác ("Đại diện:\nChức Vụ:")
            if len(c.tu) == 1:
                w, sau = c.tu[0][2], text[c.span[1]:c.span[1] + 3]
                if w.isupper() and not (len(w) > 1 and m.group().isupper() and (hai or nhan.startswith(("ông", "bà")))):
                    continue
                ket = re.match(r"[ \t]*(?:[;.()\n]|$)", sau) is not None
                ke = re.match(r"[ \t]+([^\W\d_])", text[c.span[1]:c.span[1] + 4])
                if loai == "dx" and chac and w.casefold() not in _DON_SAU_DX and not (ke and ke[1].isupper()) and not re.match(r"[ \t]*-", sau):
                    don.add(w)
                elif loai in ("vai", "nhan", "quan_he", "toi") and chac and not ben and ket and len(nhan.split()) < 7 and w.casefold() not in _TU_DON_LOAI:
                    don.add(w)
                    hits.append(_Hit(*c.span, "CA_NHAN", w, 3))
                continue
            chac = chac and not (dong_moi and ben and not _co_ho(c.khoa))
            if dong_moi and not hai and c.hoa and not _co_ho(c.khoa) and loai != "dx":
                chac = False
            if loai == "vai" and not ben and (_co_ho(c.khoa) or (not c.hoa and len(c.tu) > 2)):
                chac = True                                  # "Đại diện Vương Quốc Bảo"
            if _la_ten(c, chac=chac, dx=loai == "dx"):
                them(c, ben)
    for m in [*_CHUC_VU.finditer(text), *_CHUC_VU_KD.finditer(text)]:                        # "Chức vụ: Giám đốc - Trần Thế Thắm"
        c = _cum(text, m.end())
        if c and _la_ten(c, chac=True):
            them(c, False)
    return hits, don


_DONG = re.compile(r"[^\n]+")
_TIEU_DE_COT = re.compile(r"[ \t|]*(?:họ(?:,)?(?: chữ đệm)?(?: và)? tên|ho va ten|ông/bà|ong/ba|ông \(bà\)|tên (?:người|bên|khách|chủ)[^\n:]{0,30}|người [^\n:]{2,40}|nguoi [^\n:]{2,40}|đại diện|bên [a-zđ])[ \t]*:?[ \t|]*", re.IGNORECASE)
_CAT_KHOI = re.compile(r"[ \t]*(?:điều|phụ lục|dieu|phu luc|chương|trang|nơi nhận)(?!\w)", re.IGNORECASE)
_DUOI_DONG = re.compile(r"[ \t]*[-–—,(][ \t]*\(?" + _CHUC, re.IGNORECASE)


def _tren_dong(text: str) -> list[_Hit]:
    """Tên đứng riêng một dòng: dưới "(Ký, ghi rõ họ tên)", trong cột "Họ và tên" của bảng Word (mỗi ô thành một dòng), hoặc rõ là tên."""
    hits: list[_Hit] = []
    ky = cot = 0                                             # còn bao nhiêu dòng nữa thuộc khối chữ ký / bảng
    thay = False
    for d in _DONG.finditer(text):
        chu = d.group()
        if not chu.strip(" \t|"):
            continue
        if _KY_TEN.search(chu) and len(chu) < 200:
            ky, thay = 9, False
            continue
        if _TIEU_DE_COT.fullmatch(chu):
            cot = 60
        elif len(chu) > 120 or _CAT_KHOI.match(chu):
            cot = ky = 0
        i, cum = d.start() + len(chu) - len(chu.lstrip(" \t|")), []
        so = re.compile(r"\d{1,3}[.)]?[ \t|]+").match(text, i)
        i = so.end() if so else i
        while i < d.end() and (c := _cum(text, i, 12)) is not None:
            cum.append(c)
            i = c.span[1]
            while i < d.end() and text[i] in " \t|":
                i += 1
        het = i >= d.end()
        sau = _DUOI_DONG.match(text, i) is not None or (ky > 0 and re.compile(r"[ \t]*[(–-]").match(text, i) is not None)
        co = False
        if cum and (het or sau) and all(len(c.tu) > 1 for c in cum):
            for c in cum:
                trong = ky > 0
                hop = _la_ten(c, chac=trong and not (c.hoa and not _co_ho(c.khoa)))
                if not trong and hop:
                    dem = _co_dem(c.khoa)
                    hop = dem or (cot > 0 and not (c.hoa and len(c.tu) > 5)) or (not c.hoa and 3 <= len(c.tu) <= 5)
                if hop:
                    co = True
                    hits += [_Hit(*x.span, "CA_NHAN", text[x.span[0]:x.span[1]], 3) for x in _tach_hai_nguoi(c)]
        ky = 0 if thay and not co else max(0, ky - 1)
        thay = (thay or co) and ky > 0
        cot = max(0, cot - 1)
    return hits


_NHAN_THAN = re.compile(r"[ \t]*[,(–-]?[ \t]*(?:sinh (?:năm|ngày)|năm sinh|(?:số |giấy )?(?:cccd|cmnd|căn cước|chứng minh)|sinh nam|sinh ngay|nam sinh|can cuoc)" + _CUOI_TU, re.IGNORECASE)
_HO_CHINH = "Nguyễn|Trần|Lê|Phạm|Huỳnh|Hoàng|Phan|Vũ|Võ|Đặng|Bùi|Đỗ|Ngô|Dương|Đinh|Trịnh|Đoàn"
_TEN_RO = re.compile(_DAU_TU + r"(?=[^\W\d_]+[ \t](?:Văn|Thị|VĂN|THỊ|Van|Thi|VAN|THI)[ \t]|(?:" + _HO_CHINH + r")[ \t][^\W\d_]+[ \t])[^\W\d_]")


def _khong_nhan(text: str) -> list[_Hit]:
    """Tên không có nhãn nhưng rõ là người: "Nguyễn Văn …", đủ họ và hai chữ viết hoa, hoặc ngay trước "sinh năm", "CCCD"."""
    hits: list[_Hit] = []
    for m in _NHAN_THAN.finditer(text):
        dau = max(_dau_dong(text, m.start()), m.start() - 60)
        w = re.search(r"(?:" + _TU + r"[ \t]){1,7}" + _TU + r"$", text[dau:m.start()])
        if not w:
            continue
        for v in re.finditer(_TU, w.group()):
            c = _cum(text, dau + w.start() + v.start())
            if c and c.span[1] == m.start() and _co_ho(c.khoa) and _la_ten(c, chac=True):
                hits.append(_Hit(*c.span, "CA_NHAN", text[c.span[0]:c.span[1]], 3))
                break
    for m in _TEN_RO.finditer(text):
        c = _cum(text, m.start())
        if c is None or len(c.tu) < 3 or not _la_ten(c, chac=False):
            continue
        dem = _co_dem(c.khoa)
        truoc = text[max(_dau_dong(text, m.start()), m.start() - 40):m.start()]
        if _DIA_DANH_TRUOC.search(truoc) or (not dem and (c.hoa or len(c.tu) > 4 or re.search(r"[A-ZĐÀ-Ỹ][^\W\d_]*[ \t]$", truoc))):
            continue
        hits += [_Hit(*x.span, "CA_NHAN", text[x.span[0]:x.span[1]], 3) for x in _tach_hai_nguoi(c)]
    return hits


def _names(text: str, don: set[str] | None = None) -> list[_Hit]:
    """Ứng viên tên. `don` (nếu có) nhận thêm tên gọi một từ, chỉ che khi đứng sau danh xưng."""
    hits: list[_Hit] = []
    for m in _ORG_PREFIX.finditer(text):
        span = _take_name(text, m.end(), org=True)
        if span is None:
            continue
        kind = _ORG_TYPE.get(m.group("p").casefold(), "TO_CHUC")
        hits.append(_Hit(m.start(), span[1], kind, text[m.start():span[1]], 4))
    for m in _TITLE.finditer(text):
        span = _ten_mot_tu(text, m.end())                    # "Ông K'Brôi"; tên từ hai từ: _sau_nhan
        if span is not None:
            hits.append(_Hit(span[0], span[1], "CA_NHAN", text[span[0]:span[1]], 3))
    for m in _HO_TEN.finditer(text):
        t = _TEN_THUONG.match(text, m.end())
        c = _cum(text, m.end())
        if t and c and len(c.tu) > 1 and len(text[c.span[1]:t.end()].split()) > 1:
            continue                                         # "Họ và tên: Lê An cam kết trả đủ": tên chỉ là phần viết hoa
        span = t.span() if t and not _KHONG_PHAI_TEN.search(t.group()) else _ten_mot_tu(text, m.end())
        if span is not None:
            hits.append(_Hit(span[0], span[1], "CA_NHAN", text[span[0]:span[1]], 3))
    for m in _BEN_HEAD.finditer(text):                       # tên cơ sở, cơ quan không có "Công ty": "BÊN A: NHÀ HÀNG SEN"
        if _TITLE.match(text, m.end()) or _ORG_PREFIX.match(text, m.end()) or not _TO_CHUC_KHAC.match(text, m.end()):
            continue
        span = _take_name(text, m.end())
        if span is not None:
            hits.append(_Hit(span[0], span[1], "BEN", text[span[0]:span[1]], 2))
    sau, goi = _sau_nhan(text)
    if don is not None:
        don |= goi
    return hits + sau + _tren_dong(text) + _khong_nhan(text)


def _dedupe_names(hits: list[_Hit]) -> dict[str, tuple[str, str]]:
    """
    Tên → (loại, giá trị chuẩn). Ứng viên lấy theo "Ông/Bà + các từ viết hoa" nên có hai kiểu sai, sửa bằng ba luật:
    1. "Bà Ông Thị Sen" sinh thêm "Thị Sen" (từ "Ông" bị coi là danh xưng) → bỏ tên ngắn là đuôi của tên dài mà phần
       thừa chỉ là một danh xưng.
    2. Dòng chữ ký hai cột sau khi gộp khoảng trắng: "Ông Thị Sen Lục Minh Trí" → bỏ tên dài chứa trọn một tên khác
       khi phần còn lại cũng đủ hai từ (là tên người khác).
    3. Còn lại: tên ngắn là đuôi của tên dài ("Văn An" ⊂ "Nguyễn Văn An") → giữ tên dài.
    """
    rank = {k: i for i, k in enumerate(("DOANH_NGHIEP", "HO_KINH_DOANH", "TO_CHUC", "CA_NHAN", "BEN"))}
    cand: dict[str, tuple[str, str]] = {}
    for h in hits:
        key = _norm_key(h.kind, h.value)
        old = cand.get(key)
        if old is None or rank[h.kind] < rank[old[0]]:
            cand[key] = (h.kind, " ".join(h.value.split()))
    titles = {"ông", "bà", "anh", "chị"}
    keys = set(cand)
    keys = {s for s in keys
            if not any(l != s and l.endswith(" " + s) and l[: -len(s) - 1] in titles for l in keys)}
    keys = {l for l in keys
            if not any(s != l and f" {s} " in f" {l} " and len(l.split()) - len(s.split()) >= 2 for s in keys)}
    keys = {s for s in keys if not any(l != s and l.endswith(" " + s) for l in keys)}
    return {k: cand[k] for k in sorted(keys, key=len, reverse=True)}


def _bang_ten(hits: list[_Hit]) -> list[tuple[str, str, str]]:
    """→ [(cách viết cần tìm, loại, tên chuẩn)]: tên đã gộp, cộng những cách viết khác của cùng người mà `_dedupe_names` bỏ đi."""
    hits = [h for h in hits if " " in h.value.strip() or re.search(f"[{_NHAY}]", h.value)]      # tên một từ ("Thu", "An") không tìm khắp văn bản
    ten = _dedupe_names(hits)
    cand = {_norm_key(h.kind, h.value): (h.kind, " ".join(h.value.split())) for h in sorted(hits, key=lambda h: h.kind == "CA_NHAN")}
    for k, (kind, value) in cand.items():
        if k in ten or len(k.split()) < 2:
            continue
        con = f" {k} "                                       # "A B C D E F" chứa sẵn một tên đã biết: phần còn lại cũng là tên
        for x in ten:
            con = con.replace(f" {x} ", " | ")
        if "|" in con:
            ten.update({c: (kind, value[(f" {k} ").index(f" {c} "):][:len(c)]) for c in (p.strip() for p in con.split("|"))
                        if len(c.split()) >= 2 and kind == "CA_NHAN" and c not in ten})
    ra = [(v, kind, v) for kind, v in ten.values()]
    khong_dau: dict[str, set[str]] = {}
    for k in ten:
        khong_dau.setdefault(_bo_dau(k), set()).add(k)
    for k, (kind, value) in list(ten.items()):               # "TRAN THE THAM" là cách viết không dấu của đúng một tên đã biết
        that = khong_dau[_bo_dau(k)] - {k}
        if k.isascii() and len(that) == 1 and kind == "CA_NHAN" and ten[next(iter(that))][0] in ("CA_NHAN", "BEN"):
            ra.remove((value, kind, value))
            ra.append((value, *ten[that.pop()]))
    for k, (kind, value) in cand.items():
        if k in ten or len(k.split()) < 2:
            continue
        dai = [v for x, v in ten.items() if x.endswith(" " + k)]
        if len(dai) == 1 and not (kind == "CA_NHAN" and dai[0][0] not in ("CA_NHAN", "BEN")):
            ra.append((value, *dai[0]))                      # "ông Văn An" của "Nguyễn Văn An"
        elif dai:
            ra.append((value, kind, value))
    return ra


_DX_TRUOC = _DAU_TU + _DX_KEP + r"(?:[ \t]*:)?\s+"


def _name_occurrences(text: str, names: list[tuple[str, str, str]], don: Iterable[str] = ()) -> list[_Hit]:
    """Mọi lần xuất hiện của tên đã biết (không phân biệt hoa thường, có dấu hay không dấu), kể cả "bà Lan", "em Lan" cho tên cá nhân."""
    hits: list[_Hit] = []
    phang = _bo_dau(text)
    goi: dict[str, set[tuple[str, str]]] = {}
    for viet, kind, value in names:
        tu = viet.split()
        mau = re.sub(f"[{_NHAY}]", f"[{_NHAY}]", r"\s+".join(re.escape(w) for w in tu))
        for m in re.finditer(_DAU_TU + mau + _CUOI_TU, text, re.IGNORECASE):
            if len(tu) == 2 and m.group().islower() and not viet.islower() and kind in ("CA_NHAN", "BEN"):
                continue                                     # "phạm vi", "an bình" gõ thường là từ thường
            hits.append(_Hit(m.start(), m.end(), kind, value, 10))
        if kind == "CA_NHAN" and len(tu) > 1:
            for m in re.finditer(_DAU_TU + _bo_dau(mau) + _CUOI_TU, phang, re.IGNORECASE):
                x = text[m.start():m.end()]
                if x[0].isupper() and (x.isascii() or viet.isascii()):
                    hits.append(_Hit(m.start(), m.end(), kind, value, 10))
        if kind == "CA_NHAN":
            goi.setdefault(tu[-1].casefold(), set()).add((kind, value))
            if len(tu) > 2:
                goi.setdefault(" ".join(tu[-2:]).casefold(), set()).add((kind, value))
    for d in don:
        goi.setdefault(d.casefold(), {("CA_NHAN", d)})
    if not goi:
        return hits
    chon = "|".join(re.sub(r"(?:\\)? ", r"\\s+", re.escape(g)) for g in sorted(goi, key=len, reverse=True))
    for nguon, mau in ((text, _DX_TRUOC), (text, _bo_dau(_DX_TRUOC))):
        for m in re.finditer(mau + "(" + chon + ")" + _CUOI_TU, nguon, re.IGNORECASE):
            g = m.group(1)
            if mau != _DX_TRUOC and not text[_dau_dong(text, m.start()):m.start(1)].isascii():
                continue
            if _KHONG_PHAI_DX.search(text[max(0, m.start() - 8):m.start()] + m.group().split()[0]):
                continue
            if not g[0].isupper() and (" " in g or not re.match(r"(?:ông|bà|anh|chị|cô|chú)(?!\w)", m.group(), re.I)):
                continue
            sau = re.compile(r"[ \t]+([^\W\d_]+)").match(text, m.end())
            if sau and g.casefold() in _DONG_TU and ((g.islower() and sau[1].islower()) or (g.isupper() and sau[1].isupper())):
                continue                                     # "bà thu tiền"
            ai = goi[" ".join(g.casefold().split())]
            kind, value = next(iter(ai)) if len(ai) == 1 else ("CA_NHAN", " ".join(g.split()).title())     # hai người trùng tên gọi: nhãn riêng
            hits.append(_Hit(m.start(1), m.end(1), kind, value, 1))
    return hits


def _resolve(hits: list[_Hit]) -> list[_Hit]:
    """Bỏ chồng lấn: ưu tiên prio cao, rồi dài hơn, rồi đứng trước."""
    chosen: list[_Hit] = []
    for h in sorted(hits, key=lambda h: (-h.prio, -(h.end - h.start), h.start)):
        if all(h.end <= c.start or h.start >= c.end for c in chosen):
            chosen.append(h)
    return sorted(chosen, key=lambda h: h.start)


_AN = "\u200b\u200c\u200d\u2060\ufeff\u00ad"            # ký tự rộng bằng không
# Dải khoảng trắng, dải chấm, dòng trống dài vô hạn chỉ làm regex chạy chậm: rút còn vừa đủ để phân biệt cột.
_DAI_LAP = re.compile(r"(?<=[ \t]{12})[ \t]+|(?<=\n{4})\n+|(?<=[.…_·]{12})[.…_·]+")


def _chuan_nfc(text: str) -> tuple[str, list[int] | None]:
    """Văn bản để tìm: dạng NFC, bỏ ký tự rộng bằng không, dấu cách cứng thành dấu cách, rút dải lặp → (chữ, vị trí từng ký tự trên bản gốc)."""
    chu = text.replace("\xa0", " ")
    bo = [m.span() for m in _DAI_LAP.finditer(chu)]
    if not bo and unicodedata.is_normalized("NFC", chu) and not any(c in chu for c in _AN):
        return chu, None
    ra: list[str] = []
    cho: list[int] = []
    dau = 0
    for a, b in [*bo, (len(chu), len(chu))]:
        for m in re.finditer(r"(?s).[\u0300-\u036f]*", chu[dau:a]):
            if m.group()[0] in _AN:
                continue
            for c in unicodedata.normalize("NFC", m.group()):
                ra.append(c)
                cho.append(dau + m.start())
        dau = b
    return "".join(ra), [*cho, len(text)]


def mask(text: str) -> Masked:
    """Che `text`; nhãn đánh số theo thứ tự xuất hiện trong từng loại. Một mức che cho mọi luồng: rà soát, hỏi đáp, soạn thảo, sửa file."""
    san = [(m.start(), m.end(), m.group(1), int(m.group(2))) for m in _NHAN_CO_SAN.finditer(text)]
    tim, cho = _chuan_nfc(text)
    # nhãn trình duyệt đã đặt không phải chữ để tìm tên: thay bằng dấu gạch cùng độ dài
    tim = _NHAN_CO_SAN.sub(lambda m: "¤" * len(m.group()), tim)
    don: set[str] = set()
    ten = _names(tim, don)
    hits = _numbers(tim) + _name_occurrences(tim, _bang_ten(ten), don) + [_Hit(h.start, h.end, h.kind, h.value, 1) for h in ten if len(h.value.split()) == 1]
    if cho is not None:
        hits = [_Hit(cho[h.start], cho[h.end], h.kind, h.value, h.prio) for h in hits]
    hits = _resolve([h for h in hits if not any(h.start < e and s < h.end for s, e, _, _ in san)])
    labels: dict[tuple[str, str], str] = {}
    counters: dict[str, int] = {}
    for _, _, kind, n in san:
        counters[kind] = max(counters.get(kind, 0), n)
    mapping: dict[str, str] = {}
    out: list[str] = []
    spans: list[tuple[int, int, int, int, str]] = []
    pos = mpos = 0
    for h in hits:
        key = (h.kind, _norm_key(h.kind, h.value))
        lab = labels.get(key)
        if lab is None:
            counters[h.kind] = counters.get(h.kind, 0) + 1
            lab = f"[{h.kind}_{counters[h.kind]}]"
            labels[key] = lab
            mapping[lab] = h.value if h.kind in LOAI_TEN else text[h.start:h.end]
        out.append(text[pos:h.start])
        mpos += h.start - pos
        out.append(lab)
        spans.append((h.start, h.end, mpos, mpos + len(lab), lab))
        mpos += len(lab)
        pos = h.end
    out.append(text[pos:])
    return Masked("".join(out), spans, mapping, tuple(dict.fromkeys(text[s:e] for s, e, _, _ in san)))


# ── Thay ngược ────────────────────────────────────────────────────────────────
def unmask(text: str, mapping: dict[str, str]) -> str:
    if not text or not mapping:
        return text

    def rep(m: re.Match) -> str:
        return mapping.get(f"[{m.group(1)}_{m.group(2)}]", m.group())
    return _LABEL_RE.sub(rep, text)


def unmask_obj(obj: Any, mapping: dict[str, str]) -> Any:
    """Bản sao của obj (dict/list/str lồng nhau) với mọi chuỗi đã thay nhãn bằng giá trị thật."""
    if isinstance(obj, str):
        return unmask(obj, mapping)
    if isinstance(obj, dict):
        return {k: unmask_obj(v, mapping) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return type(obj)(unmask_obj(v, mapping) for v in obj)
    return copy.copy(obj)


def leaked(text: str, values: Iterable[str]) -> list[str]:
    """Giá trị nào còn trong `text` (so không phân biệt hoa thường, bỏ khoảng trắng thừa) — dùng cho test."""
    t = " ".join(text.casefold().split())
    return [v for v in values if v and " ".join(v.casefold().split()) in t]
