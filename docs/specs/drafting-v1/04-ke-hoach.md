# 04. Kế hoạch

Mỗi bước = một nhánh = một PR vào `main`. Bước sau chỉ bắt đầu khi chủ repo đồng ý kết quả bước trước.

Điều kiện xong chung: `pytest` và `npm test` xanh toàn bộ; tắt cờ thì test cũ xanh không sửa kỳ vọng; PR đổi prompt hay
từ khoá nhận diện kèm bảng eval trước/sau; mô tả PR có Thay đổi / Tại sao / Cách kiểm tra.

| # | Nhánh | Việc | Phụ thuộc | Xong khi |
|---|---|---|---|---|
| 0 | `docs/drafting-v1-spec` | Bộ đặc tả này + bộ câu thử bản nháp | | Chủ repo duyệt đặc tả; mục "Đã chốt" bên dưới |
| 1 | `eval/drafting-intent` | Script chấm `evaluation/eval_drafting_intent.py`, thêm câu dev, phiếu thu câu holdout, suite trong evalhub (`05-eval.md` mục 1) | 0 | Có số mốc của bản hiện tại (mọi câu soạn đều trượt) |
| 2 | `feature/drafting-intent` | `flags.py`, `intent.py` (hai tầng, quyết định bằng code), gọi trước `run_pre_retrieve`, sự kiện `draft`, chặn trích fact và cache, tên đoạn chat và `history` (`03-thiet-ke.md` mục 5); `types.py` với khai báo tối thiểu cho mọi loại | 1 | Đạt cổng ở `05-eval.md`; 5 câu ở `01-hien-trang.md` mục 1 không còn bị coi là câu chào; câu hỏi pháp luật thường không gọi thêm LLM (test đếm) |
| 3 | `feature/drafting-card` | `DraftCard` (làm rõ, điền, hướng dẫn), sessionStorage, điền từ bộ nhớ và tin nhắn, kiểm trường, đóng thẻ bằng lời (`huy`), hỏi trước khi bỏ bản đang điền; `types/vay.yaml` đầy đủ | 2 | Test spy: không giá trị nào trong thẻ có trong request/bản lưu chat; bàn phím và 360px dùng được |
| 4 | `feature/drafting-render` | Bộ dựng khối, khung xem trước bên phải và thẻ file (`03-thiet-ke.md` mục 11), phiên bản, Word, số tiền bằng chữ, nút rà soát qua `/review/prepare` và `PrepareCard` trong chat. Văn bản chỉ ở `sessionStorage` | 3 | Word mở được ở Word và LibreOffice; vòng khép kín soạn → rà soát của `vay` ra 0 "trái luật"; mỗi lúc một khung; bàn phím, tiêu điểm và 360px dùng được; sửa rồi cập nhật không ghi đè bản cũ; khung căn cứ chạy như cũ khi tắt cờ |
| 4b.1 | `feature/drafting-storage-server` | Máy chủ: bảng `drafting_docs`, mã hoá, API, sao lưu riêng 14 ngày (`03-thiet-ke.md` mục 12), cờ `DRAFTING_STORAGE` mặc định tắt | 4 | Test máy chủ ở `05-eval.md` mục 4 |
| 4b.2 | `feature/drafting-storage-ui` | [Lưu vào tài khoản], [Lưu bản mới], hộp đồng ý, trang "Văn bản của tôi", ba lựa chọn khi xoá chat | 4b.1 | Test spy ở `05-eval.md` mục 4; xem trên Chrome ở 360px và 1280px |
| 4c | `feature/drafting-users` | `DRAFTING_USERS`: chỉ người trong danh sách được soạn (`03-thiet-ke.md` mục 9) | 4b.2 | Test hai loại người dùng ở backend và trang chat |
| 5 | `feature/drafting-types-1` | `xac_nhan_no`, `uy_quyen_don_gian`, `thue_nha` | 4 | Mỗi loại: vòng khép kín hoặc danh mục kiểm tay (`05-eval.md`), căn cứ đã xác minh |
| 6.1 | `feature/drafting-privacy` | Chặn thông tin nhận dạng ở ô chat, trước khi lưu và gửi; khay giá trị trên thẻ; nhắc khi ghi âm (`07-sua-bang-loi.md` mục 1–7) | 4c | Bảng ngưỡng ở `05-eval.md` mục 6 trên bộ dev; test theo dõi request |
| 6.2 | `feature/drafting-update` | Sửa ô bằng lời, chỉ bằng code: bảng trước → sau, nhiều thay đổi, hoàn tác (mục 8) | 6.1 | Như trên; sau đó chủ dự án chạy holdout |
| 6.3 | `feature/drafting-buttons` | Nút [Soạn văn bản] trên ô chat, nút [Soạn văn bản này] sau câu trả lời | 6.2 | |
| 6.4 | `feature/drafting-llm-edit` | Quy tắc lãi dưới 5%, số viết bằng chữ, giữ câu có ý sửa mà chưa hiểu, chặn agent nói "đã đổi"; mô hình cho câu code chưa hiểu sau cờ `DRAFTING_SUA_LLM` (`07-sua-bang-loi.md` mục 8, 10, 11) | 6.2 | Bảng ngưỡng ở `05-eval.md` mục 6 trên bộ dev, báo riêng code và code + mô hình; sau đó chủ dự án chạy holdout mới |
| 6.4b | `feature/drafting-llm-route` | Mọi câu code chưa hiểu (trừ câu hỏi, kể chuyện) tới được mô hình; ba bản lời dặn và script so có trần tiền; kiểm nhãn trước khi đo | 6.4 | Đã so 24/12/2026, chọn v2. Holdout 2 **chưa đạt ngưỡng** (`05-eval.md` mục 6), xem "Đã chốt" 13 |
| 7 | `feature/drafting-types-2` | `dat_coc`, `mua_ban`, `ban_xe`, `dich_vu` | 5 | Như bước 5 |
| 8.1 | `feature/drafting-guide-c` | Hướng dẫn cho nhóm C, đơn và tờ khai chỉ một câu (`08-loai-chua-co-mau.md`), cờ `DRAFTING_HUONG_DAN` | 2 | Mọi mục có căn cứ, ngày kiểm; chủ dự án duyệt từng mục ở `09-cau-chu-huong-dan.md` |
| 8.2 | `feature/drafting-guide-b` | Nhóm B: nội dung nên ghi, nút [Tôi có bản sẵn, rà soát giúp]; loại có trong kế hoạch mà chưa bật mẫu | 8.1 | Như trên |
| 8.3 | `feature/drafting-history` | "Lịch sử soạn thảo": chỉ loại văn bản và thời điểm, đọc từ thẻ file trong đoạn chat (`03-thiet-ke.md` mục 14) | 4c | Người khác không thấy, không token thì 401; giá trị giả có dấu riêng không có trong PATCH đoạn chat, `/history`, log; giờ tạo không đổi khi cập nhật; dùng được ở 360px |
| 9 | `chore/drafting-enable` | Bật ở production theo từng loại qua `DRAFTING_TYPES` | tất cả | Mở cho mọi người dùng: chỉ loại `da_duyet`; nhóm dùng thử: `thu_nghiem` kèm dòng cảnh báo |

Bước 3 làm trọn `vay` trước để chốt khuôn; từ bước 5, thêm loại là PR dữ liệu, gần như không đổi code.

**Thêm mẫu loại khác thì phải xem lại câu đồng ý.** `services/drafting/dong_y.yaml` bản 3 (26/12/2026) nói chung cho cả 8 loại có mẫu:
lưu lựa chọn, số tiền, ngày tháng, thời hạn; không lưu địa chỉ nhà cho thuê, mô tả tài sản, biển số, số khung, số máy, phần tự mô tả, nơi ký, nơi giao, nơi làm việc. Loại mới lưu thêm thứ khác thì đổi câu và tăng `phien_ban`; người
đã đồng ý câu cũ được hỏi lại ở lần lưu bản sửa kế tiếp. Sửa cùng lúc câu đầu trang "Văn bản của tôi" (`frontend/src/app/documents/page.tsx`).

**Chưa đo:** prompt tầng 2 chưa biết hai loại ngoài phạm vi `uy_quyen_luong_huu`, `uy_quyen_luong` (tầng 1 đã biết). Thêm vào prompt thì phải đo lại bằng model production.

## Đã chốt (23/12/2026)

1. **Người duyệt mẫu.** AI đối chiếu nguồn luật (`ai_doi_chieu`), chủ dự án Nguyễn Đức Hải đọc và
   duyệt từng mẫu (`chu_du_an_duyet`): đủ để demo, dùng thử, bảo vệ đồ án. Trước khi mở rộng rãi vẫn cần một người có
   chuyên môn luật ở `nguoi_duyet`.
2. **Đóng thẻ trình duyệt thì mất phần đang điền dở** (`sessionStorage`). Văn bản đã tạo thì lưu được vào tài khoản nếu người dùng tự
   bấm (bước 4b); chưa bấm lưu thì đóng thẻ trình duyệt vẫn mất.
3. **Thiếu số căn cước thì nhắc, không chặn**; chỗ thiếu in dòng chấm.
4. **"Viết giấy vay tiền" thì hỏi lại**: sắp vay hay đã đưa tiền (`vay` / `xac_nhan_no`). Chỉ áp cho loại vay.
5. **Làm trọn hợp đồng vay trước**, rồi mới thêm loại khác.
6. **Xem trước ở khung bên phải**, dùng chung chỗ với căn cứ pháp lý, mỗi lúc một khung; sửa thì ra phiên bản mới.
7. **Lưu từng văn bản một, người dùng tự bấm**, hỏi đồng ý mỗi văn bản mới; không lưu thông tin nhận dạng của bên kia; thiếu khoá thì không lưu.
8. **Văn bản đã xoá còn trong bản sao lưu riêng, ở dạng mã hoá, tối đa 14 ngày**; máy chủ tắt thì xoá khi bật lại. Khôi phục không làm văn bản đã xoá sống lại.
9. **Khoá mã hoá do chủ dự án cất riêng một bản**; giao diện không ghi "chỉ bạn đọc được".
10. **Khai `cryptography` trong `requirements.txt`** ở bước 4b.1.
11. **[Sửa thông tin] và [Rà soát bản này] từ trang "Văn bản của tôi"** mở đoạn chat mới có thẻ file của văn bản đó.
12. **Tắt `DRAFTING_STORAGE` chỉ chặn ghi mới**: xem, tải, xoá văn bản đã lưu vẫn chạy.

Chốt thêm 24/12/2026, sau khi có số Holdout 2:

13. **`DRAFTING_SUA_LLM` mặc định vẫn 0.** Chủ dự án tự bật khi dùng thử cho riêng mình. Chưa mở cho người khác.
14. **Không làm phần hỏi mô hình song song với chat** (`07-sua-bang-loi.md` mục 13).
15. **Không sửa quy tắc hay lời dặn để cố đạt ngưỡng.** Số chưa đạt thì ghi là chưa đạt.

Chốt 26/12/2026:

16. **Không lưu văn bản lên máy chủ.** File Word tự tải về máy, mang kèm giá trị các ô để mở lại (`03-thiet-ke.md` mục 13). Thay mục 2, 7, 8, 9, 11, 12 ở trên; code phần lưu giữ nguyên, `DRAFTING_STORAGE` tiếp tục tắt.

Chốt 29/12/2026:

17. **Ghi lịch sử soạn thảo, chỉ loại văn bản và thời điểm.** Không nội dung, không file, không bảng mới; xoá đoạn chat thì mất dòng (`03-thiet-ke.md` mục 14). Mục 16 giữ nguyên.

Nếu sau này đổi ý, trước khi bật `DRAFTING_STORAGE` ở production: tạo khoá và cất một bản ở chỗ riêng, cài timer sao lưu riêng, thử khôi phục (`docs/deploy/BACKUP.md`). Lúc đầu chỉ
bật cho tài khoản của chủ dự án với dữ liệu giả; mở cho người khác sau khi hỏi người có chuyên môn về hồ sơ đánh giá tác động (Luật 91/2025/QH15 Điều 20, 21).
