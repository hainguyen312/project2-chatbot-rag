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

## Chạy lệnh ở đâu

| Ký hiệu | Cách vào, gõ trong PowerShell trên Windows | Dùng cho |
|---|---|---|
| **[deploy]** | `wsl -d Ubuntu -u deploy` | Mọi lệnh có `$D`, `$C`, sửa `.env.prod` |
| **[root]** | `wsl -d Ubuntu -u root` | `systemctl`, chép file vào `/etc/systemd`. User `deploy` không có sudo |

Gõ `exit` để ra. Không lệnh nào trong tài liệu này chạy thẳng trong PowerShell, trừ hai lệnh vào máy ở trên. Không mở Docker Desktop: nó làm hỏng Docker đang chạy trong Ubuntu.

Đã kiểm ngày 24/12/2026, **chỉ đọc**: hai user, đường dẫn, `docker compose` với đúng các tham số dưới đây (`ps`, `config -q`), file timer, `openssl`, `nano`. Các lệnh có ghi (deploy, tạo lại backend,
cài timer, sao lưu, khôi phục) chưa chạy thử.

## Chuẩn bị

- Code đã ở `main`, CI xanh. Máy tự deploy trong khoảng 5 phút sau khi CI xanh, cộng thời gian build.
- uid của bạn: Firebase console → Authentication → Users → cột "User UID" ở dòng tài khoản của bạn.
- Chọn lúc vắng người: mỗi lần tạo lại backend, trang gián đoạn khoảng 1–2 phút.

**[deploy]** Đặt lệnh tắt. Mất khi `exit`, nên **mỗi lần vào lại máy, và sau mỗi lần deploy, dán lại bốn dòng này**. Thiếu `IMAGE_TAG` thì compose tìm image `local` không có trên máy.

```bash
cd ~
D=/home/deploy/deploy
export IMAGE_TAG=$(cat $D/state/current_tag) FIREBASE_CRED_FILE=$D/secrets/firebase-credentials.json
C="docker compose -p chatbot -f $D/repo/docker-compose.prod.yml --env-file $D/secrets/.env.prod"
```

**[deploy]** Chỉ một lần, trước khi sửa gì (`-n`: đã có bản chép thì không ghi đè). Bản chép chứa bí mật, xoá khi xong:

```bash
cp -np /home/deploy/apps/chatbot/.env.prod /home/deploy/apps/chatbot/.env.prod.truoc-soan-thao
```

**[deploy]** Xem máy đang chạy bản nào và đã biết các cờ chưa:

```bash
git -C $D/repo log --oneline -1 $IMAGE_TAG
grep -c 'DRAFTING_SUA_LLM:' $D/repo/docker-compose.prod.yml      # phải là 1
grep -c 'DRAFTING_HUONG_DAN:' $D/repo/docker-compose.prod.yml    # 1 mới dùng được DRAFTING_HUONG_DAN
```

Tối 24/12/2026 máy chạy `24276a215a7b` (tới PR #71): dòng thứ hai ra 1, dòng thứ ba ra **0**. PR #75 (gồm cả #74) phải vào `main` và lên máy thì `DRAFTING_HUONG_DAN` mới có tác dụng.

## Bước 1. Bật phần soạn

**[deploy]** Mở file: `nano /home/deploy/apps/chatbot/.env.prod` (lưu Ctrl+O, Enter; thoát Ctrl+X). `$D/secrets/.env.prod` là liên kết tới chính file này. Hiện file chưa có dòng `DRAFTING` nào; thêm vào cuối:

```
DRAFTING=1
DRAFTING_TYPES=vay,xac_nhan_no
DRAFTING_USERS=<uid của bạn>
NEXT_PUBLIC_DRAFTING=1
```

`DRAFTING_TYPES` phải ghi rõ mã: hai mẫu này ở mức `thu_nghiem`, để trống thì không mẫu nào chạy. Mẫu `nhap` có ghi vào cũng không chạy.
Mẫu thứ ba, giấy uỷ quyền (`uy_quyen_don_gian`), thêm sau: mục "Thêm giấy uỷ quyền" bên dưới.

**Lựa chọn thêm cho giai đoạn dùng thử.** Không thêm thì coi như tắt; bật sau cũng được, không cần build:

```
DRAFTING_SUA_LLM=1
DRAFTING_HUONG_DAN=1
```

- `DRAFTING_SUA_LLM=1`: câu sửa mà code chưa hiểu thì hỏi gpt-4o-mini. **Chỉ bật khi `DRAFTING_USERS` có đúng một mình bạn**: số đo trên câu lạ chưa đạt ngưỡng (`05-eval.md` mục 6), nên phải đọc bảng trước → sau
  rồi mới bấm [Đồng ý]. Thêm người khác vào danh sách thì đưa về `0` trước.
- `DRAFTING_HUONG_DAN=1`: loại chưa có mẫu thì hiện hướng dẫn ngắn. **Chỉ hiện mục đã duyệt**; mục chưa duyệt thì người dùng vẫn thấy câu cũ "chưa soạn được". Tới 24/12/2026 chưa mục nào được duyệt, nên bật
  lúc này chưa thấy gì khác. Duyệt một mục (làm trong repo, không phải trên máy chủ):
  1. đọc mục đó ở `docs/specs/drafting-v1/09-cau-chu-huong-dan.md`;
  2. tự điền `chu_du_an_duyet` của mục trong `services/drafting/huong_dan.yaml`;
  3. chạy `python scripts/ghi_cau_chu_huong_dan.py`, rồi `python -m pytest tests/test_drafting_huong_dan.py`. Test sẽ báo đỏ và in dòng cần thêm vào `tests/data_drafting_huong_dan_da_duyet.yaml`, dưới mã của mục;
  4. mở PR, CI xanh, merge, chờ máy tự deploy.

**[deploy]** Build lại giao diện rồi khởi động cả hai:

```bash
FORCE=1 $D/bin/deploy.sh
```

Lệnh này lấy bản mới nhất của `main`, build, khởi động, chờ hai dịch vụ khoẻ, và tự lùi code nếu lỗi. Nếu `main` vừa có commit mới thì commit đó cũng được đưa lên. Hai trường hợp lệnh thoát mà **chưa làm gì**:
CI của commit mới nhất chưa xanh (có thể không in gì), hoặc "Đang có deploy/rollback khác chạy". Chờ vài phút rồi chạy lại. Chạy xong thì dán lại bốn dòng ở phần chuẩn bị.

**Kiểm:**

1. **[deploy]** `tail -5 $D/logs/deploy.log` có dòng `=== Deploy … OK` với giờ vừa chạy.
2. Đăng nhập tài khoản của bạn, tải lại trang, gõ "soạn hợp đồng cho vay 10 triệu". Phải ra thẻ điền có dòng "Mẫu thử nghiệm, chưa được người có chuyên môn luật duyệt."
3. Điền dữ liệu giả, tạo văn bản, tải Word. Dòng "Mẫu thử nghiệm…" có ở đầu bản xem trước và đầu mọi trang Word.
4. Gõ "soạn hợp đồng thuê nhà". Không được ra thẻ điền. Tắt `DRAFTING_HUONG_DAN` hoặc mục đó chưa duyệt: trả lời là chưa soạn được loại này. Bật và mục đã duyệt: ra hướng dẫn ngắn có
   căn cứ, kèm nút [Tôi có bản sẵn, rà soát giúp].
5. Hỏi "lãi suất vay tối đa là bao nhiêu". Phải trả lời có căn cứ như trước.
6. Đăng nhập **tài khoản khác**, gõ lại câu ở mục 2. Phải được trả lời như trước khi bật, không có thẻ, thanh bên không có "Văn bản của tôi". Có thẻ thì tắt ngay
   (mục "Tắt lại") rồi xem lại `DRAFTING_USERS`.
7. Nếu bật `DRAFTING_SUA_LLM`: khi thẻ đang mở, nhắn một câu sửa nói vòng. Phải hiện bảng trước → sau hoặc nói chưa hiểu; ô chỉ đổi sau khi bấm [Đồng ý].

Chưa bật lưu thì đóng thẻ trình duyệt là mất văn bản. Đó là đúng thiết kế.

## Thêm giấy uỷ quyền (`uy_quyen_don_gian`)

Chủ dự án duyệt để thử nghiệm ngày 26/12/2026; chưa có người có chuyên môn luật duyệt. Chỉ làm khi bước 1 đã chạy tốt. Không cần build lại giao diện.

1. **[deploy]** Dán lại bốn dòng ở phần chuẩn bị, rồi xem bản **đang chạy** đã có lần duyệt chưa. Phải ra `1`:

   ```bash
   git -C $D/repo show $IMAGE_TAG:services/drafting/types/uy_quyen_don_gian.yaml | grep -c '^chu_du_an_duyet: {'
   ```

   Ra `0` là mẫu trên máy còn ở mức `nhap`: ghi mã vào cũng không chạy. Chờ PR vào `main` và máy tự deploy xong rồi làm lại từ đầu mục này.
2. **[deploy]** Trong `.env.prod`, **sửa dòng `DRAFTING_TYPES` đã có**, không thêm dòng thứ hai. Các mã cách nhau dấu phẩy, không dấu cách:

   ```
   DRAFTING_TYPES=vay,xac_nhan_no,uy_quyen_don_gian
   ```

   Giữ nguyên `DRAFTING_USERS`: mẫu `thu_nghiem` chỉ mở cho nhóm dùng thử, đừng đặt `*`.
3. **[deploy]** Tạo lại backend, trang gián đoạn khoảng 1–2 phút:

   ```bash
   $C up -d --no-build backend && $C ps backend
   ```

**Kiểm (dùng dữ liệu giả):**

1. Tải lại trang, gõ "soạn giấy uỷ quyền nhận kết quả hồ sơ". Phải ra thẻ điền có dòng "Mẫu thử nghiệm, chưa được người có chuyên môn luật duyệt."
2. Chọn "Cả hai người" ký, tạo văn bản, tải Word. Dòng địa danh, ngày tháng canh phải ngay trên chỗ ký; tên hai bên thẳng hàng; cả giấy nằm trong một trang A4; bản xem trước giống file Word.
3. Gõ "soạn giấy uỷ quyền nhận lương hưu cho mẹ" và "làm giấy uỷ quyền cho anh tôi bán nhà". Cả hai không được ra thẻ điền.
4. Gõ "soạn hợp đồng cho vay 10 triệu". Vẫn ra thẻ như trước.
5. Tài khoản ngoài `DRAFTING_USERS` gõ lại câu ở mục 1: không có thẻ.

Mẫu này không có nút [Rà soát bản này], vì bộ rà soát chưa có loại uỷ quyền. Muốn tắt riêng mẫu này: đưa dòng trên về `DRAFTING_TYPES=vay,xac_nhan_no` rồi chạy lại lệnh ở mục 3.

## Bước 2. Bật lưu văn bản

Chỉ làm khi bước 1 đã chạy tốt.

1. **[root] Sao lưu riêng trước.** Cài timer bằng khối lệnh ở `BACKUP.md` mục "Văn bản của tôi" (tối 24/12/2026 chưa cài). Lần chạy đầu chưa có văn bản nào là bình thường; thư mục
   `/home/deploy/backups-drafting` tự được tạo.
2. **[deploy] Tạo khoá** ở máy chủ, cất ngay một bản trong trình quản lý mật khẩu. Mất khoá là mất mọi văn bản đã lưu; khoá không nằm trong bản sao lưu nào.

   ```bash
   printf 'k1:%s\n' "$(openssl rand -base64 32)"
   ```

3. **[deploy]** Thêm vào `.env.prod`:

   ```
   DRAFTING_STORAGE=1
   DRAFTING_STORAGE_USERS=<uid của bạn>
   DRAFTING_STORAGE_KEYS=<dòng vừa tạo>
   DRAFTING_STORAGE_CONTACT_NAME=<tên hiện trong câu đồng ý>
   DRAFTING_STORAGE_CONTACT_EMAIL=<email hiện trong câu đồng ý>
   ```

   Thiếu một trong các biến này thì nút lưu không hiện. `DRAFTING_STORAGE_USERS` để trống là không ai lưu được.
4. **[deploy]** Tạo lại backend, không cần build (dán lại bốn dòng ở phần chuẩn bị nếu vừa vào lại máy):

   ```bash
   $C up -d --no-build backend && $C ps backend
   ```

**Kiểm (dùng dữ liệu giả):**

1. Tài khoản của bạn: mở văn bản, bấm [Lưu vào tài khoản]. Hộp đồng ý có đúng tên và email liên hệ. Đồng ý xong hiện "Đã lưu Bản 1".
2. Đăng xuất, đăng nhập lại, vào "Văn bản của tôi" rồi mở văn bản. Ô của bên kia phải trống.
3. Tài khoản khác: không có nút lưu, không có mục "Văn bản của tôi".
4. Chạy sao lưu một lần rồi thử khôi phục không ghi: **[root]** `systemctl start chatbot-backup-drafting.service`, sau đó **[deploy]** `$D/bin/restore_drafting.sh`.
5. Xoá văn bản thử, tải lại trang, văn bản không còn trong danh sách.
6. **[deploy]** `$C logs --since 30m backend` không có tên hay số bạn vừa điền.

Trước khi thêm uid của người khác: hỏi người có chuyên môn về hồ sơ đánh giá tác động (Luật 91/2025/QH15 Điều 20, 21; `docs/specs/drafting-v1/04-ke-hoach.md`).

## Tắt lại

Mọi lệnh ở đây chạy ở **[deploy]**, sau khi dán bốn dòng ở phần chuẩn bị.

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

Xong việc thì xoá bản chép có bí mật, **[deploy]**: `rm /home/deploy/apps/chatbot/.env.prod.truoc-soan-thao`.
