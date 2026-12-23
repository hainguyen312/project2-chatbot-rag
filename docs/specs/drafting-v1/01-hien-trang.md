# 01. Hiện trạng

Đọc ở commit `bfd5cfd` (23/12/2026). Lệch với code thì code đúng.

## Dùng lại được

| Có sẵn | Dùng cho |
|---|---|
| `frontend/src/components/chat/IntakeCard.tsx`, `lib/review-intake.ts` | Khuôn thẻ trong tin nhắn: `kind`, trạng thái lưu cùng chat, bấm xong thì khoá |
| `MessageRow.tsx` rẽ theo `m.kind` | Thêm `kind: "draft"` |
| `intake.py`: code trước, LLM khi `chua_chac`, code quyết định hành động | Khuôn cho nhận diện yêu cầu soạn thảo |
| `scopes/{vay,thue_nha,dat_coc,mua_ban,dich_vu}.yaml` | Mã loại, tên, vai trò các bên |
| `rules/dan_su.yaml` (`LAI_SUAT_VAY_TRAN`, 20%/năm, Điều 468) | Kiểm lãi suất người dùng nhập |
| `lib/review-v2.ts`, `lib/review-chat.ts` (sessionStorage, `maskWith`, `unmaskWith`) | Cách giữ giá trị thật ở trình duyệt |
| `/review/prepare` nhận chữ (`text`), luôn che trước khi gọi LLM; `PrepareCard`, `/review/analyze` theo `draft_id` | Nút "Rà soát bản này" (`03-thiet-ke.md` mục 5) |
| `breach.py` `ban_nhap()` | Tiền lệ: văn bản dựng bằng khuôn của code, không để LLM viết |

## Chỗ cản, đã thử trên code

1. **Câu yêu cầu soạn bị coi là câu chào.** `is_meta_conversation` khớp `giúp tôi`, `giúp`, `chào`, câu ≤ 80 ký tự.
   Chạy thử 23/12/2026, các câu sau bị trả lời bằng đoạn tự giới thiệu:
   "giúp tôi soạn hợp đồng vay tiền", "soạn giúp tôi giấy uỷ quyền", "làm giúp tôi giấy ủy quyền",
   "bạn có thể soạn hợp đồng không", "chào bạn, soạn hộ mình giấy bán xe".
   Câu mở đầu bằng chữ trùng tiền tố khoá chào cũng dính: "**hi**ện tôi muốn soạn hợp đồng vay" (khoá `hi`), "**ok**ay
   soạn cho tôi hợp đồng đặt cọc".
   → Nhận diện soạn thảo phải chạy **trước** `run_pre_retrieve`.
2. **Bộ nhớ không phải nguồn điền sẵn đầy đủ.** `memory_manager` cố ý không lưu số giấy tờ, số tài khoản, địa chỉ đầy
   đủ; fact là câu văn ("Người dùng sinh năm 2003"), không phải trường. Prompt trích fact liệt kê năm sinh, giới tính,
   nghề nghiệp, trường học… nhưng **không nhắc họ tên**, nên fact họ tên có thể hiếm và không có mẫu câu cố định.
   `GET /memory/{uid}` (`list_user_memories`) vẫn trả fact khi người dùng đã để chế độ bộ nhớ `off`.
3. **`pii.mask` bỏ sót tên trong câu chat.** Thử: "Soạn hợp đồng cho Nguyễn Văn Bình vay 50 triệu, căn cước
   001203004567" → căn cước bị che, **tên không bị che** (hàm tìm tên theo cụm đứng trước như "Bên A: Ông", "chị").
   Cũng sót: "anh Bình" (một chữ), tên viết thường, "Nguyễn Văn Bình vay tôi…" (tên ở đầu câu).
   → Không dựa vào `pii.mask` để hứa "không lộ tên" ở bước nhận diện (`03-thiet-ke.md` mục 5).
   Với văn bản đã dựng: tên chỉ được nhận sau "Ông/Bà/Anh/Chị", "Họ và tên:", "BÊN …:"; địa chỉ chỉ khi có dạng "số …
   đường/phố/ngõ/thôn…".
4. **Kho Pháp Điển thiếu luật cho vài loại** (ghi trong `scopes/*.yaml` mục `thieu_trong_kho`): Luật Nhà ở 2023, Luật
   Đất đai 2024. Mẫu thuê nhà cần nguồn căn cứ khác (`06-van-ban.md`). Tìm trong các file `law-crawler/phap-dien/demuc`
   ngày 23/12/2026: cũng không có Luật Nhà ở 27/2023/QH15 và Thông tư 79/2024/TT-BCA (giấy bán xe).
5. Chưa có thư viện tạo Word ở cả hai phía. `docx_to_text` chỉ đọc.
6. **Tin nhắn soạn thảo còn hai đường tới LLM.** (a) Lượt đầu, `nameChatWithLLM` gửi nguyên câu hỏi tới `/chat/title`;
   `provisionalTitle` lấy 40 ký tự đầu làm tên tạm. (b) `onSend` và văn phòng 3D gửi cả `history`, nên lượt hỏi luật sau
   đó đưa câu yêu cầu soạn vào `rewrite_query_v2` và agent.
7. **Chat đang gắn hợp đồng** đã có đường tạo văn bản riêng: tool `breach_guide` trả `ban_nhap` cho câu như "soạn văn bản
   yêu cầu trả tiền". Nhận diện soạn thảo chạy trước nên phải nhường các câu này.
8. `/review/intake` coi chữ dưới 800 ký tự là tin nhắn thường và cần ba cờ (`DOC_REVIEW_CHAT_INTAKE`, `DOC_REVIEW_V2`,
   `DOC_REVIEW_CHAT_CONTEXT`). `/review/prepare` không có ngưỡng này và chỉ cần `DOC_REVIEW_V2`.
9. `contract_types.norm` không bỏ dấu và không đồng nhất "uỷ/ủy", "thoả/thỏa".
10. `/rag/stream`, `/rag/chat` qua `question_quota`: mỗi lượt trừ trần chung `DAILY_QUESTION_CAP` (mặc định 300/ngày) trước
    khi vào hàm xử lý.
11. **Khung căn cứ pháp lý chưa dùng lại nguyên được** (đọc ở `a3ad274`, 23/12/2026). `PassagePanel` rộng `min(28rem, 32vw)`, hẹp
    cho trang A4. `chat/page.tsx` dựng **hai bản** cùng lúc (máy tính và di động), ẩn một bản bằng CSS. Khung không nhận tiêu
    điểm khi mở, không đóng bằng Esc, không trả tiêu điểm khi đóng. Trạng thái mở là `selectedPassages`, không có chỗ cho loại
    khung khác, và không xoá khi đổi đoạn chat.
12. **`services/review_history.py` là khuôn cho lưu trữ, trừ năm điểm:** (a) lưu bản rõ, không mã hoá; (b) `list` cắt ở 100 mục mà
    không báo, mục cũ hơn không thấy và không xoá được từ giao diện; (c) `title` lấy từ tên văn bản, có thể chứa tên người; (d)
    route nhận `user_id` từ query (có token thì bỏ qua); (e) `retag` gắn dữ liệu của mã `demo_…` sang tài khoản. Phần giữ lại: mọi hàm
    lọc theo `user_id`, của người khác trả 404, trả `Cache-Control: no-store` khi tải.
13. **uid:** `require_login` lấy uid từ Firebase ID token, không nhận uid từ client. Khách chưa đăng nhập không gửi được tin
    nhắn chat, nên **không tới được thẻ soạn**; "chưa đăng nhập" chỉ xảy ra khi phiên hết hạn hoặc đăng xuất giữa chừng.
14. **Sao lưu:** `scripts/backup.sh` chạy `mongodump` cả cơ sở dữ liệu, giữ 7 bản gần nhất, có thể chép sang ổ khác. Xoá trong
    Mongo không xoá trong bản sao lưu.
15. `cryptography` đã có trong `requirements.lock.txt` (kéo theo từ thư viện khác), chưa khai trong `requirements.txt`.
16. Ứng dụng chưa có trang cài đặt; tuỳ chọn duy nhất của người dùng nằm trong `MemoryPanel`. Đăng xuất không xoá `sessionStorage`.
