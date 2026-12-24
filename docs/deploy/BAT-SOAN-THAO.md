# Bật soạn thảo văn bản ở production

Hai phần bật riêng: **soạn** (chat ra thẻ điền, xem trước, tải Word) và **lưu** (nút [Lưu vào tài khoản], trang "Văn bản của tôi").
Tài liệu này chưa được chạy ở production. Bí mật và cách vào máy: `RUNBOOK.md`.

## Đọc trước: ai thấy phần soạn

| Biến | Giới hạn theo tài khoản | Đổi thì phải làm gì |
|---|---|---|
| `DRAFTING`, `DRAFTING_TYPES` | Không, nhưng chỉ có tác dụng với người trong `DRAFTING_USERS` | Tạo lại backend, không build |
| `DRAFTING_USERS` | **Có**: danh sách uid. Trống là không ai, đúng một dấu `*` là mọi người | Tạo lại backend, không build |
| `DRAFTING_SUA_LLM` | Không, nhưng chỉ có tác dụng với người trong `DRAFTING_USERS`. Bật thì câu sửa mà code chưa hiểu được gửi cho mô hình, mọi giá trị đã thay bằng nhãn. Mặc định `0` | Tạo lại backend, không build |
| `DRAFTING_HUONG_DAN` | Không, nhưng chỉ có tác dụng với người trong `DRAFTING_USERS`. Bật thì loại chưa có mẫu nhận hướng dẫn ngắn; chỉ hiện mục đã duyệt trong `huong_dan.yaml`. Mặc định `0` | Tạo lại backend, không build |
| `NEXT_PUBLIC_DRAFTING` | Không. Nằm trong file giao diện, chung cho mọi người | **Build lại giao diện** |
| `DRAFTING_STORAGE` và bốn biến đi kèm | **Có**: phải ở cả `DRAFTING_USERS` lẫn `DRAFTING_STORAGE_USERS` | Tạo lại backend, không build |

Người ngoài danh sách nhận câu trả lời như lúc tắt cờ, trang chat không hiện gì về phần soạn, không lấy được mẫu. Mẫu `thu_nghiem` chỉ mở cho nhóm dùng thử:
**đừng đặt `*` khi còn mẫu `thu_nghiem`**. Đừng ghi `*` lẫn với uid; khi đó chỉ các uid ghi rõ được soạn.

Thêm người: thêm uid, tạo lại backend, người đó tải lại trang. Bớt người: xoá uid, tạo lại backend; họ vẫn mở, tải và xoá được văn bản đã lưu, nhưng văn bản chưa lưu trong
thẻ trình duyệt thì không mở lại được từ chat. Báo họ lưu hoặc tải Word trước.

## Chuẩn bị

- Code đã ở `main`, CI xanh, máy chủ đang chạy đúng bản đó: `cat /home/deploy/deploy/state/current_tag`.
- uid của bạn: Firebase console → Authentication → Users → cột "User UID" ở dòng tài khoản của bạn.
- Chọn lúc vắng người: mỗi lần tạo lại backend, trang gián đoạn khoảng 1–2 phút.

Đặt lệnh tắt trong phiên làm việc (user `deploy`). Phải có `IMAGE_TAG`; thiếu nó thì compose tìm image `local` không có trên máy.

```bash
D=/home/deploy/deploy
export IMAGE_TAG=$(cat $D/state/current_tag) FIREBASE_CRED_FILE=$D/secrets/firebase-credentials.json
C="docker compose -p chatbot -f $D/repo/docker-compose.prod.yml --env-file $D/secrets/.env.prod"
cp -p /home/deploy/apps/chatbot/.env.prod /home/deploy/apps/chatbot/.env.prod.truoc-soan-thao     # chứa bí mật: xoá khi xong
```

## Bước 1. Bật phần soạn

Sửa `/home/deploy/apps/chatbot/.env.prod`:

```
DRAFTING=1
DRAFTING_TYPES=vay,xac_nhan_no
DRAFTING_USERS=<uid của bạn>
NEXT_PUBLIC_DRAFTING=1
```

`DRAFTING_TYPES` phải ghi rõ mã: hai mẫu này ở mức `thu_nghiem`, để trống thì không mẫu nào chạy. Mẫu `nhap` có ghi vào cũng không chạy.

Build lại giao diện rồi khởi động cả hai:

```bash
FORCE=1 $D/bin/deploy.sh
```

Lệnh này lấy bản mới nhất của `main`, build, khởi động, chờ hai dịch vụ khoẻ, và tự lùi nếu lỗi. Nếu `main` vừa có commit mới thì commit đó cũng được đưa lên.
Chạy xong thì đặt lại `IMAGE_TAG` như ở phần chuẩn bị.

**Kiểm:**

1. `tail -5 $D/logs/deploy.log` có dòng `Deploy … OK`.
2. Đăng nhập tài khoản của bạn, tải lại trang, gõ "soạn hợp đồng cho vay 10 triệu". Phải ra thẻ điền có dòng "Mẫu thử nghiệm, chưa được người có chuyên môn luật duyệt."
3. Điền dữ liệu giả, tạo văn bản, tải Word. Dòng "Mẫu thử nghiệm…" có ở đầu bản xem trước và đầu mọi trang Word.
4. Gõ "soạn hợp đồng thuê nhà". Phải trả lời là chưa soạn được loại này, không ra thẻ điền.
5. Hỏi "lãi suất vay tối đa là bao nhiêu". Phải trả lời có căn cứ như trước.
6. Đăng nhập **tài khoản khác**, gõ lại câu ở mục 2. Phải được trả lời như trước khi bật, không có thẻ, thanh bên không có "Văn bản của tôi". Có thẻ thì tắt ngay
   (mục "Tắt lại") rồi xem lại `DRAFTING_USERS`.

Chưa bật lưu thì đóng thẻ trình duyệt là mất văn bản. Đó là đúng thiết kế.

## Bước 2. Bật lưu văn bản

Chỉ làm khi bước 1 đã chạy tốt.

1. **Sao lưu riêng trước.** Cài timer theo `BACKUP.md` mục "Văn bản của tôi". Lần chạy đầu chưa có văn bản nào là bình thường.
2. **Tạo khoá** ở máy chủ, cất ngay một bản trong trình quản lý mật khẩu. Mất khoá là mất mọi văn bản đã lưu; khoá không nằm trong bản sao lưu nào.

   ```bash
   printf 'k1:%s\n' "$(openssl rand -base64 32)"
   ```

3. Thêm vào `.env.prod`:

   ```
   DRAFTING_STORAGE=1
   DRAFTING_STORAGE_USERS=<uid của bạn>
   DRAFTING_STORAGE_KEYS=<dòng vừa tạo>
   DRAFTING_STORAGE_CONTACT_NAME=<tên hiện trong câu đồng ý>
   DRAFTING_STORAGE_CONTACT_EMAIL=<email hiện trong câu đồng ý>
   ```

   Thiếu một trong các biến này thì nút lưu không hiện. `DRAFTING_STORAGE_USERS` để trống là không ai lưu được.
4. Tạo lại backend, không cần build:

   ```bash
   $C up -d --no-build backend && $C ps backend
   ```

**Kiểm (dùng dữ liệu giả):**

1. Tài khoản của bạn: mở văn bản, bấm [Lưu vào tài khoản]. Hộp đồng ý có đúng tên và email liên hệ. Đồng ý xong hiện "Đã lưu Bản 1".
2. Đăng xuất, đăng nhập lại, vào "Văn bản của tôi" rồi mở văn bản. Ô của bên kia phải trống.
3. Tài khoản khác: không có nút lưu, không có mục "Văn bản của tôi".
4. Chạy sao lưu một lần rồi thử khôi phục không ghi: `systemctl start chatbot-backup-drafting.service` (root), sau đó `$D/bin/restore_drafting.sh`.
5. Xoá văn bản thử, tải lại trang, văn bản không còn trong danh sách.
6. `$C logs --since 30m backend` không có tên hay số bạn vừa điền.

Trước khi thêm uid của người khác: hỏi người có chuyên môn về hồ sơ đánh giá tác động (Luật 91/2025/QH15 Điều 20, 21; `docs/specs/drafting-v1/04-ke-hoach.md`).

## Tắt lại

| Muốn | Sửa `.env.prod` | Chạy |
|---|---|---|
| Ngừng soạn ngay | `DRAFTING=0` | `$C up -d --no-build backend` |
| Ngừng với một người | bỏ uid khỏi `DRAFTING_USERS` | `$C up -d --no-build backend` |
| Chỉ ngừng một loại | bỏ mã khỏi `DRAFTING_TYPES` | `$C up -d --no-build backend` |
| Ngừng gọi mô hình cho câu sửa | `DRAFTING_SUA_LLM=0` | `$C up -d --no-build backend` |
| Ngừng hướng dẫn loại chưa có mẫu | `DRAFTING_HUONG_DAN=0` | `$C up -d --no-build backend` |
| Ngừng lưu mới | `DRAFTING_STORAGE=0` | `$C up -d --no-build backend` |
| Bỏ hẳn khỏi giao diện | `DRAFTING=0` và `NEXT_PUBLIC_DRAFTING=0` | `FORCE=1 $D/bin/deploy.sh` |

- Tắt `DRAFTING` là đủ để không ai ra thẻ mới. Không cần chờ build giao diện.
- Tắt lưu chỉ chặn ghi mới: văn bản đã lưu vẫn xem, tải và xoá được. **Giữ nguyên `DRAFTING_STORAGE_KEYS`**, bỏ khoá thì không mở được chúng nữa.
- Không gỡ timer sao lưu khi còn văn bản: chính nó xoá các bản sao lưu quá hạn 14 ngày.
- `rollback.sh` lùi code, không lùi `.env.prod`. Muốn tắt cờ thì sửa biến như bảng trên.

Xong việc thì xoá bản chép có bí mật: `rm /home/deploy/apps/chatbot/.env.prod.truoc-soan-thao`.
