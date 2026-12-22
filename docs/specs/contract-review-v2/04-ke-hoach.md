# 04. Kế hoạch thực hiện

Mỗi bước = **một nhánh = một PR** vào `main`, làm đúng phạm vi bước đó. Thứ tự theo phụ thuộc; bước sau chỉ bắt đầu
khi chủ repo đồng ý với kết quả bước trước.

Điều kiện xong chung cho mọi PR:
- `pytest` xanh (toàn bộ, không chỉ test mới); test mới cho mọi hành vi mới.
- Tắt hết cờ → `tests/test_doc_review.py` và `tests/test_review_history.py` vẫn xanh, không sửa kỳ vọng của chúng.
- PR đổi prompt, luồng rà soát hay tra cứu: kèm bảng eval trước/sau (`05-eval.md`).
- Mô tả PR: Thay đổi / Tại sao / Cách kiểm tra (lệnh đã chạy, số test, commit).

| # | Nhánh | Việc | Phụ thuộc | Xong khi |
|---|---|---|---|---|
| 0 | `docs/contract-review-v2-spec` | Commit bộ đặc tả này (sau khi chủ repo đọc và sửa) | | Chủ repo duyệt |
| 1 | `feature/review-eval` | Bộ eval có nhãn + script chạy + Suite trong evalhub; **đo bản hiện tại làm mốc** | 0 | Có file kết quả mốc trong `evaluation/results/`, tab admin hiện được |
| 1b | `eval/review-other-types` | Thêm vào bộ eval: case hợp đồng loại khác (≥ 4 loại: gia công, vận chuyển, hợp tác kinh doanh, uỷ quyền…, mỗi loại 1 cài lỗi bất lợi + 1 sạch) bộ câu hỏi chat trên hợp đồng mẫu (cả kiểu nhiều lượt, hai hợp đồng, gọi lại) và bộ nhận diện từ ô chat (`05-eval.md` mục 1b); đo lại v1 trên case mới (PR riêng, chỉ dữ liệu + code chấm) | 1 | Validator xanh; có số mốc v1 trên case loại khác; bộ câu hỏi chat và bộ nhận diện có nhãn |
| 2 | `feature/review-clauses-quotes` | `clauses.py`, `quotes.py`; v1 cũng kiểm `trich_dan` của rủi ro theo offset (loại câu bịa; câu bất lợi bị bỏ chữ giữa câu → đoạn liền, `03-thiet-ke.md` mục 6); thẻ bọc từ HMAC (`03-thiet-ke.md` mục 8; cờ để tắt, chưa qua eval) | 1 | Eval: số phát hiện có câu trích bịa = 0; precision không giảm |
| 2b | `eval/review-replay` | Chế độ `--record` / `--replay` của `eval_review.py` theo `05-eval.md` mục 4 (khoá hash lời gọi LLM và tra cứu, thiếu khoá thì dừng); một lượt ghi mốc v1 (~$0.12) vào `evaluation/replay/`; cổng đọc được số replay | 2 | Replay mốc cho đúng số của lượt ghi; replay không gọi mạng (test); từ bước 3, PR chỉ đổi code xử lý sau LLM chấm bằng replay |
| 2c | `feature/review-in-chat` | Giao diện chat trước, backend ghép sau (chốt 21/12/2026): ô chat nhận file/link/chữ dài; nhận diện hợp đồng **tạm ở trình duyệt** (tiêu đề "HỢP ĐỒNG", số Điều, "Bên A/Bên B"; bước 4d thay bằng `intake.py`); tin nhắn "Rà soát hợp đồng này?" [Rà soát] / [Chỉ hỏi đáp]; [Rà soát] gọi `/review/analyze` v1 có sẵn, tiến trình và kết quả là thẻ tin nhắn trong chat (link sang `/review` xem đầy đủ); hỏi tiếp tạm như chat thường, gắn `review_id` ở bước 4c; cờ `NEXT_PUBLIC_REVIEW_IN_CHAT` | 2 | Tắt cờ thì trang chat như cũ; không gửi file hay chữ đi đâu trước khi người dùng bấm [Rà soát] / [Chỉ hỏi đáp]; build và kiểm kiểu xanh; thử tay ba đường vào (file, link, chữ) và văn bản không phải hợp đồng |
| 3 | `feature/review-pii-mask` | `pii.py`, che trước LLM/Tavily/embedding, nhãn tên giữ loại chủ thể (`03-thiet-ke.md` mục 5), test spy, lịch sử lưu bản đã che, tuỳ chọn lưu file gốc (mặc định không) | 2 | Test spy xanh trên toàn bộ case eval; eval không giảm quá ngưỡng |
| 4 | `feature/review-prepare-party` | `POST /review/prepare`, `party.py`, `fields.py` (loại HĐ chính/phụ trên văn bản đã che theo `03-thiet-ke.md` mục 11, loại `khac` + tên gợi ý và `muc_ho_tro` theo mục 12, các bên, ngày ký); giao diện bước chọn bên và sửa loại HĐ; khuôn result v2 tối thiểu | 3 | Người dùng chọn bên trước khi phân tích; tắt cờ thì giao diện cũ; eval: phân loại đúng trên văn bản đã che không thấp hơn trên văn bản gốc; case loại khác ra `khac` (không bị ép vào 6 loại) và kết quả ghi rõ "chưa có bộ kiểm tra riêng" |
| 4c | `feature/review-chat-contract` | Kết quả rà soát là tin nhắn trong chat, hỏi tiếp trong cùng cuộc trò chuyện (`03-thiet-ke.md` mục 13): tin nhắn `review_result` + thẻ kết quả, cuộc trò chuyện giữ `review_ids`, `RagChatRequest.review_id`, kiểm chủ sở hữu mỗi lượt, `chat_tools.py` (`contract_clause`, `review_findings`, `find_my_contract`), ngữ cảnh ngắn trong system prompt, kiểm câu trích hợp đồng theo offset, tắt semantic cache; bộ nhớ: chặn trích fact ở lượt dùng hợp đồng (hàm code có test), con trỏ "có hợp đồng <loại>" do code ghi và xoá cùng lần rà soát; nút "Hỏi trong chat" ở `/review`; trình duyệt che câu hỏi bằng bảng ánh xạ; cờ `DOC_REVIEW_CHAT_CONTEXT` | 2, 3, 4, 1b | Test: người khác không dùng được `review_id` (kể cả qua `find_my_contract`); tắt cờ thì `/rag/chat` và `/rag/stream` như cũ; test spy: câu hỏi có tên một bên → payload LLM chỉ có nhãn; xoá lần rà soát → con trỏ bộ nhớ mất, chat báo hợp đồng đã xoá; eval chat (`05-eval.md`): đúng Điều, trích có thật, 0 bịa điều khoản, câu hỏi pháp luật chung không kém chat hiện tại, hai hợp đồng một cuộc trò chuyện, gắn lại từ cuộc trò chuyện khác, rò PII = 0 kể cả trong `memories` |
| 4d | `feature/review-chat-intake` | Ô chat nhận file/link/chữ dài (`03-thiet-ke.md` mục 14): `intake.py` nhận diện hợp đồng (tầng code, LLM trên bản đã che khi chưa chắc), tin nhắn "Rà soát hợp đồng này?" với [Rà soát] / [Chỉ hỏi đáp], nhận ý "rà soát" bằng từ khoá, văn bản không phải hợp đồng → chat thường với nội dung làm ngữ cảnh; link dùng lại `fetch_link`; cờ `DOC_REVIEW_CHAT_INTAKE` | 4c, 1b | Tắt cờ thì ô chat như cũ; không gọi LLM hay gửi file đi trước khi người dùng bấm (trừ phân loại trên bản đã che khi `chua_chac`, test spy); eval nhận diện (`05-eval.md` mục 1b): đề nghị rà soát nhầm văn bản không phải hợp đồng = 0, nhận ra hợp đồng ≥ 0.95, đoạn trích ngắn không bị đề nghị rà soát |
| 4e | `feature/review-type-support` | Loại chưa hỗ trợ và xác nhận loại (`03-thiet-ke.md` mục 11, 12, 14; chốt 22/12/2026): `ho_tro` trong `scopes/*.yaml`, test cổng loại đọc kết quả eval theo loại; v2 trả `trang_thai: chua_ho_tro` cho `khac`/`ho_tro: false` mà không gọi LLM rà soát; `/review` hiện thông báo chưa hỗ trợ và thẻ đổi loại; trong chat (cùng 4d): thẻ xác nhận loại khi `do_tin_cay: thap`, tin nhắn chưa hỗ trợ kèm [Hỏi đáp về hợp đồng này] / [Đổi loại hợp đồng]; thống kê tên loại chưa hỗ trợ; cờ `DOC_REVIEW_TYPE_GATE` | 4; phần chat sau 4c, 4d | Tắt cờ thì như hiện tại; eval case loại khác: 100% `chua_ho_tro`, 0 phát hiện, 0 lời gọi LLM rà soát (test spy); 6 loại đang hỗ trợ không đổi số; nhận diện: loại tin cậy thấp luôn hiện thẻ xác nhận, không tự rà soát |
| 4b | `feature/review-handwriting` | **Trước tiên đọc `services/lawdata/pdf_extract.py` và chỗ gọi, tóm tắt hành vi hiện tại, chờ chủ repo xem** (`03-thiet-ke.md` mục 9); test khoá hành vi `extract_pdf` hiện tại; cài và ghim PaddleOCR; `ocr_regions.py` (OCR giữ độ tin cậy + toạ độ, tìm vùng viết tay/đọc kém), endpoint ảnh cắt và xác nhận vùng, màn xác nhận (ô số không điền sẵn khi kém tin cậy), nhận ảnh JPG/PNG; ràng buộc giá trị chưa xác nhận ở mục 9 `03-thiet-ke.md` | 4 | Mô tả PR có mục "Đã đọc pdf_extract.py"; test `extract_pdf` cũ xanh, luồng nạp luật không đổi; eval mục 05: recall vùng viết tay ≥ mục tiêu đặt ở bước 1; 0 phát hiện "trái luật" dựa trên giá trị chưa xác nhận; giá trị viết tay được che PII sau khi ghép |
| 5 | `feature/review-rules` | `rules/engine.py` + YAML cho danh sách ở `03-thiet-ke.md` mục 4 (chỉ rule đã xác minh căn cứ trong kho); đọc số bằng code; bỏ qua giá trị viết tay chưa xác nhận | 4, 4b | ≥ 3 test/rule; eval: recall nhóm lỗi định lượng tăng, không tăng báo nhầm trên bản sạch |
| 6a | `docs/review-checklist-items` | Chủ repo chốt danh mục ở `06-checklist.md` mục 3 (tên mục, yếu tố, mức theo vai trò, nguồn đã đối chiếu kho); **gắn nhãn `thieu`/`yeu` cho mọi case** theo danh mục đó (PR riêng, chỉ nhãn); đo lại bản hiện tại trên nhãn mới làm mốc tầng danh mục | 1 | Mọi case có nhãn danh mục đã soát; có số mốc precision/recall danh mục của v1 |
| 6 | `feature/review-checklist` | Theo `06-checklist.md`: YAML + loader, prompt, lời gọi theo nhóm, verifier thuần, mức yếu tố theo vai trò, `xem_lai`; ghi replay `ChecklistResponse`; thay `thieu_sot` tự do sau cờ | 2, 3, 4, 6a | Mỗi lý do loại có test; eval danh mục: precision và recall đạt ngưỡng ở `05-eval.md`, 0 báo nhầm danh mục trên bản sạch; case cặp đổi bên cho kết quả "yếu" đổi theo |
| 7 | `feature/review-party-risk` | Tầng bất lợi theo bên người dùng (prompt mới), tách khỏi "trái luật" | 4 | Eval: cùng hợp đồng, đổi bên → phát hiện bất lợi đổi theo (case cặp) |
| 7b | `feature/review-scoped-search` | `scope.py` + `scopes/*.yaml` cho 6 loại HĐ (chỉ văn bản đã xác minh trong kho, văn bản thiếu ghi `thieu_trong_kho`); chấm lại kết quả tra cứu theo phạm vi, dự phòng toàn kho; cờ `DOC_REVIEW_SCOPED_SEARCH`; thêm vài case hợp đồng lai vào bộ eval (PR riêng, trước khi đo; case loại khác đã có từ bước 1b); `scopes/chung.yaml` cho loại `khac` | 4, 7 | Test: mọi `so_hieu` trong `scopes/*.yaml` có trong kho; eval theo loại HĐ: căn cứ đúng tăng, căn cứ ngoài phạm vi giảm, recall không giảm, báo nhầm không tăng |
| 8 | `feature/review-effective-date` | `effective.py`, lọc căn cứ theo ngày ký, ghi chú hiệu lực | 4 | Test với ngày ký trước/sau ngày hiệu lực |
| 9 | `feature/review-remedies` | Hướng xử lý theo pháp luật (`03-thiet-ke.md` mục 15): `tinh_trang` ở `/review/prepare`, `remedies.yaml` (căn cứ xác minh trong kho, chủ repo chốt danh mục), `remedies.py` chọn biện pháp bằng code theo tầng + tình trạng + loại HĐ, trường `bien_phap` trong rule và checklist; câu sửa trước → sau có nút sao chép; cờ `DOC_REVIEW_REMEDIES` | 5–7 | Unit test chọn biện pháp; câu sửa không chứa nhãn che chưa thay; eval: biện pháp đúng nhãn, 0 căn cứ của loại HĐ khác, 0 số điều ngoài căn cứ trong câu LLM viết; chấm tay mẫu 20 câu sửa |
| 9b | `feature/review-breach-guide` | Khi bên kia vi phạm (`03-thiet-ke.md` mục 16, US12): tool `breach_guide`, `vi_pham/*.yaml` cho 4 loại vi phạm đầu (căn cứ xác minh trong kho), phép tính ngày/tiền/lãi bằng code, bản nháp văn bản yêu cầu; cờ `DOC_REVIEW_BREACH_GUIDE` | 4c, 5, 9 | Unit test mọi phép tính (biên: trả một phần, hạn theo tháng, năm nhuận); eval câu hỏi `xu_ly_vi_pham`: đúng điều khoản, số liệu khớp đáp án 100%, 0 căn cứ của loại khác, hỏi lại khi thiếu dữ kiện |
| 10 | `feature/review-ui-v2` | Tô sáng câu trích trên văn bản, nhóm theo tầng, "đã kiểm tra những gì", tương thích lịch sử cũ | 4–9 | Mở được lịch sử cũ và mới; không render HTML từ nội dung |
| 11 | `feature/review-export` (P2) | Xuất báo cáo PDF/DOCX (thay nhãn che ở trình duyệt hoặc chỉ xuất bản đã che); thống kê loại `khac` ở tab admin (`03-thiet-ke.md` mục 12) | 10 | Báo cáo không chứa nhãn che chưa thay; thống kê không chứa nội dung hợp đồng |
| 12 | `chore/review-v2-cleanup` | Bật mặc định, xoá cờ và đường cũ khi đã ổn | tất cả | Eval và test xanh sau khi xoá |

Ghi chú:
- Bước 1 đứng đầu vì mọi bước sau cần số trước/sau. Không nới ngưỡng, không sửa nhãn eval để PR qua cổng.
- Bước 4b phải xong trước bước 5: rule đọc số tiền/% từ hợp đồng, mà số viết tay là chỗ OCR sai nhiều nhất.
- Bước 4b chưa viết code khi chưa đọc `pdf_extract.py` và chủ repo chưa xem bản tóm tắt; `extract_pdf` dùng chung với
  luồng nạp văn bản luật, sửa nhầm thì hỏng cả kho luật.
- Bước 2 có ích ngay cho luồng hiện tại (câu trích bịa) nên làm cả cho v1.
- Bước 2b (replay) đặt ngay sau bước 2 (chốt 21/12/2026): LLM dao động giữa các lượt (ổn định "trái luật" của v1 chỉ
  0.71), nên PR chỉ đổi code phải được chấm trên cùng một bộ phản hồi LLM; thẻ bọc HMAC của bước 2 giữ prompt ổn định.
- Bước 4c (hỏi về hợp đồng trong chat) đặt sớm, ngay sau bước 4, vì đây là nửa còn lại của luồng mục tiêu (gửi hợp đồng
  → rà soát → hỏi tiếp). Nó chỉ cần tách Điều/khoản (2), che PII (3) và loại HĐ + bên (4); các tầng sau làm phát hiện
  tốt hơn nhưng không chặn chat. Bước 11 cũ (P2 "hỏi tiếp trong chat") đã chuyển thành bước này.
- Kết quả rà soát là tin nhắn trong chat thường thay cho chat riêng (chốt 21/12/2026): người dùng hỏi tiếp ngay trong
  cuộc trò chuyện. Bước 4d (gửi hợp đồng từ ô chat) đặt sau 4c vì nhận ra hợp đồng mà chưa hỏi tiếp được thì luồng bị
  đứt giữa chừng; 4d không cần các tầng 5–7.
- Bước 2c làm giao diện chat trước, backend ghép sau (chốt 21/12/2026): người dùng thấy luồng mới sớm với rà soát v1;
  bước 4c thay hỏi tiếp tạm bằng chat gắn `review_id`, bước 4d thay nhận diện ở trình duyệt bằng `intake.py`. Nhận
  diện tạm chỉ quyết định có hỏi "Rà soát?" hay không; không gửi gì ra ngoài.
- Bước 9 mở rộng từ "câu sửa" thành "hướng xử lý theo pháp luật" (chốt 21/12/2026): `khuyen_nghi` tự do của v1 có
  lúc dẫn căn cứ của loại hợp đồng khác. Bước 9b (bên kia vi phạm) cần chat gắn hợp đồng (4c), trần và mức luật của
  tầng luật (5) và danh mục biện pháp (9), nên đứng sau 9.
- Hợp đồng loại khác (`03-thiet-ke.md` mục 12): bước 4 nhận `khac`, bước 5 không áp rule chéo loại, bước 6 có
  `chung.yaml`, bước 7b có `scopes/chung.yaml`. Từ 22/12/2026 loại chưa hỗ trợ không được rà soát (bước 4e, sau cờ
  `DOC_REVIEW_TYPE_GATE`); các bước vẫn đo case loại khác khi tắt cờ, để biết khi nào một loại đủ tốt để bật `ho_tro`.
- Thêm loại HĐ có bộ kiểm tra riêng sau đợt đầu: một PR dữ liệu (YAML scope/checklist/rule + ≥ 4 case eval có nhãn),
  không đổi code; căn cứ mới phải xác minh trong kho như mọi rule.
- Bước 6a trước bước 6: ở P-030, precision tầng danh mục từ 0.31 lên 0.48 chỉ nhờ bổ sung nhãn bị sót. Không có nhãn
  đầy đủ thì không biết verifier tốt lên thật hay không. Sau khi có replay, chỉnh verifier và mức yếu tố không cần gọi
  lại LLM; chỉ ghi lại bản ghi khi đổi prompt hoặc model.
- Bước 7b chỉ đổi thứ hạng kết quả tra cứu, không lọc cứng: phân loại sai hoặc loại `khac` thì vẫn có kết quả toàn kho
  như v1. Hệ số tăng/giảm và ngưỡng dự phòng chọn bằng eval, ghi vào mô tả PR.
- Tầng luật chỉ làm rule khi căn cứ có trong kho Pháp Điển; nếu kho thiếu văn bản (vd Luật Đất đai 2024), ghi vào PR
  và để rule đó lại, không chép nguyên văn luật từ trí nhớ của model.
