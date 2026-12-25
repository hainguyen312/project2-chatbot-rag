# Credit Tavily tháng 12/2026

Lập ngày 25/12/2026. Mỗi lần tìm web tốn 2 credit (`SEARCH_DEPTH = "advanced"`). Production và máy phát triển dùng chung một khoá.

| Nguồn số liệu | Số |
|---|---|
| Tavily báo (`/usage`) | 990 / 1000 credit của gói |
| Production, bảng `usage_calls`, 23–25/12 | **0** lần tìm web |
| Kết quả đo trong repo có ghi số lần tìm web, 21–25/12 | 547 lần, tối đa 1.094 credit |

- **Gần như toàn bộ credit đi vào các lần đo**, nhất là đo rà soát hợp đồng ngày 21–23/12, không phải người dùng thật.
- 547 lần là cận trên: vài lần đo chạy tiếp từ bản ghi cũ nên có lượt bị đếm hai lần. Vì vậy con số này vượt 990.
- Production chỉ bắt đầu ghi từ 23/12, nên không biết được số lần tìm trước ngày đó. Các lần thử tay ở máy phát triển không được ghi.
- Số Tavily báo có thể trễ: vẫn đứng ở 990 sau khi tìm thêm hơn 10 lần trong ngày 25/12.

Từ nay: lần tìm lặp lại trong 24 giờ dùng kết quả lưu tạm (0 credit); hết hạn mức thì log có dòng `[Tavily] HẾT HẠN MỨC` và `usage_calls.extra` ghi `{"loi": "het_han_muc"}`.
