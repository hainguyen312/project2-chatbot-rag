# Chatbot RAG — Hỏi đáp pháp luật (Pháp Điển)

Hệ thống hỏi–đáp pháp luật tiếng Việt dựa trên **Retrieval-Augmented Generation (RAG)** và **agentic tool-calling**: lớp pre-retrieve (quick / spam / sentiment), truy xuất vector (Milvus), mở rộng đồ thị (Neo4j), tùy chọn web (Tavily), rồi tổng hợp câu trả lời bằng LLM.

## Kiến trúc tổng quan

```
┌─────────────────┐     SSE / REST      ┌──────────────────┐
│  Next.js UI     │ ◄──────────────────►│  rag_api.py      │
│  (frontend/)    │   /api/stream       │  FastAPI :8001   │
│  MongoDB chats  │   /api/chats        └────────┬─────────┘
└────────┬────────┘                              │
         │                                       ├── agents/pipeline (pre-retrieve)
         │                                       ├── services/agentic_rag.py
         │                                       └── retrieve/GraphRAGRetriever
         │                                              ├── Milvus (vector)
         │                                              ├── Neo4j (graph)
         │                                              └── Tavily (web, tùy chọn)
         │
┌────────┴────────┐
│ MySQL `law`     │  ← nguồn gốc từ law-crawler
└─────────────────┘
```

| Thành phần | Vai trò |
|-----------|---------|
| **MySQL** | Lưu Pháp Điển đã crawl (`pddieu`, chủ đề, chương, đề mục) |
| **Milvus** | Embedding + tìm kiếm semantic (`phapdien_simple_tendieu`) |
| **Neo4j** | Tầng cấu trúc + quan hệ: phân cấp, Khoản, VanBan, dẫn chiếu `THAM_CHIEU` (~24,7k), `LIEN_QUAN`, sửa đổi/bãi bỏ; nội dung full cho agent |
| **rag_api** | API RAG, stream SSE, TTS/STT (Firebase tùy chọn) |
| **frontend** | Chat UI (dark mode), markdown, passages, TTS/STT, lịch sử MongoDB |

> Docker dùng cho **MySQL** (`law-crawler/`), **Milvus + Neo4j** (`test_raptor/`). Code Python và Next.js chạy trên host (venv + `npm`).

---

## Yêu cầu

- Python ≥ 3.10
- Node.js ≥ 20 (frontend Next.js 16)
- Docker & Docker Compose
- `OPENAI_API_KEY` (embedding `text-embedding-3-small`, chat, rerank LLM tùy chọn)
- Tuỳ chọn: `TAVILY_API_KEY`, MongoDB (lịch sử chat), Firebase (TTS lưu file công khai)

---

## 1. Cài đặt Python

```bash
cd project2-chatbot-rag
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
pip install pymysql           # seed Milvus từ MySQL
pip install firebase-admin    # tùy chọn — TTS upload Firebase
```

Tạo file `.env` ở thư mục gốc (tham khảo các biến ở mục 3).

---

## 2. Chuẩn bị dữ liệu

### 2.1 Crawl Pháp Điển → MySQL

Tải dữ liệu từ [Pháp Điển](https://phapdien.moj.gov.vn/), giải nén vào `law-crawler/phap-dien/` (`chude.json`, `demuc.json`, `treeNode.json`, thư mục `demuc/`).

```bash
cd law-crawler
docker compose up -d          # MySQL + phpMyAdmin
pip install -r requirements.txt
# Lần đầu: bỏ comment db.create_tables trong main.py nếu DB trống
python main.py
```

MySQL mặc định: `localhost:3306`, DB `law`, user `root`, password `123456789`, phpMyAdmin `http://localhost:8081`.

### 2.2 Index Milvus

```bash
cd test_raptor
docker compose up -d          # etcd, minio, milvus-standalone, neo4j
```

Đợi healthy: `curl http://localhost:9091/healthz` → `OK`.

```bash
cd ..
source .venv/bin/activate
cd data_processing
python seed_data_batch.py              # ingest mới (drop collection cũ)
python seed_data_batch.py --resume     # tiếp tục nếu bị gián đoạn
```

- Collection: `phapdien_simple_tendieu`
- Embed theo **tên điều** (`tendieu`), metadata JSON (có `mapc`, `noidung` tự cắt nếu vượt ~64KB Milvus)
- Lỗi embed ghi vào `embed_errors.csv`

### 2.3 Build đồ thị Neo4j

```bash
cd ..
python -m retrieve.build_graph      # ~5–10 phút, chạy lại an toàn (MERGE; THAM_CHIEU dựng lại)
```

Đồ thị suy ra hoàn toàn từ MySQL (nguồn chuẩn), logic ở `retrieve/legal_graph.py`:

```
(:ChuDe)→(:DeMuc)→(:Chuong)-[:CO_DIEU]->(:Dieu {mapc, ten, noidung, vbqppl, so_hieu, so_dieu})
(:Dieu)-[:CO_KHOAN]->(:Khoan)                         ~196k khoản (điều có ≥ 2 khoản)
(:Dieu)-[:THUOC]->(:VanBan {so_hieu, loai, hieu_luc_tu})          ~4,5k văn bản (từ vbqppl)
(:Dieu)-[:THAM_CHIEU {khoan, diem, pham_vi}]->(:Dieu)  ~24,7k — parser "khoản 2 Điều 5 của Luật này",
                                                        "Điều 11, Điều 12 Nghị định số 22/2019/NĐ-CP"…
(:Dieu)-[:LIEN_QUAN]-(:Dieu)                           "mục liên quan" của Pháp Điển
(:Dieu)-[:DUOC_SUA_DOI_BOI]->(:VanBan)-[:SUA_DOI_BO_SUNG|BAI_BO|THAY_THE|HOP_NHAT]->(:VanBan)
```

Khi admin duyệt văn bản / cập nhật pháp điển, Neo4j được đồng bộ từng phần cùng Milvus + BM25
(`services/lawdata` → `store.sync_graph`); lỗi thì mục chuyển `publish_error`, bấm "Thử lại" để làm nốt.
Backend in cảnh báo khi khởi động nếu đồ thị rỗng.

Neo4j Browser: `http://localhost:7474` — `neo4j` / `password123`.

---

## 3. Chạy backend RAG (FastAPI)

```bash
source .venv/bin/activate
uvicorn rag_api:app --host 0.0.0.0 --port 8001 --reload
```

| Endpoint | Mô tả |
|----------|--------|
| `GET /health` | Health check |
| `POST /rag/chat` | Chat đồng bộ (JSON) |
| `POST /rag/stream` | Chat SSE (xem bảng sự kiện bên dưới) |
| `POST /tts` | Text-to-speech (MP3 stream hoặc URL Firebase) |
| `POST /stt` | Speech-to-text (upload audio) |

**Body chung** (`RagChatRequest`):

```json
{
  "prompt": "Điều kiện ly hôn?",
  "history": [{"role": "user", "content": "..."}],
  "query_mode": "normal"
}
```

`query_mode`: `"normal"` (rewrite + intent) hoặc `"situation"` (mô tả tình huống — agent dùng prompt gốc, system prompt chế độ tình huống).

### Luồng xử lý

**Bước 1 — Pre-retrieve** (`agents/pipeline.py` → `AgentsManager`):

| Action | Ý nghĩa |
|--------|---------|
| `quick` | Câu hỏi FAQ — trả lời ngay, không RAG |
| `spam` | Từ chối spam |
| `escalate` | Sentiment tiêu cực — đề xuất chuyển cán bộ |
| `proceed` | Tiếp tục agentic RAG |

**Bước 2 — Khi `proceed`:** `rewrite_query_v2` + `detect_intent`. Nếu intent ngoài phạm vi → trả lời từ chối.

**Bước 3 — Agentic loop** (`services/agentic_rag.agent_events`, tối đa 6 vòng — một vòng lặp duy nhất dùng chung cho `/rag/chat` và `/rag/stream`):

- Kiểm tra web chạy **trước** khi model viết: sau mỗi vòng tool, câu hỏi về mức phạt / mức tiền / quy định hiện hành hoặc kết quả Pháp Điển yếu → lượt kế tiếp buộc gọi `web_search` (không sinh rồi bỏ bản nháp).
- `/rag/stream` stream **thật**: token của câu trả lời được đẩy ra ngay khi model sinh (câu dạo đầu đi kèm tool call bị giữ lại, không hiển thị).
- `vector_search` tự kèm **khoản cấm / ngoại lệ** nối với top kết quả qua đồ thị (`ngoai_le_cua`) — loại "điều chính cho phép nhưng điều liên quan cấm" (đủ tuổi kết hôn ↔ cấm kết hôn trong phạm vi ba đời; được sa thải ↔ không được kỷ luật lao động nữ mang thai); prompt buộc đối chiếu trước khi kết luận "được".

| Tool | Mô tả |
|------|--------|
| `vector_search` | Hybrid (Milvus + BM25) → hydrate Neo4j → **rerank** → tự kèm điều/khoản được top-3 **dẫn chiếu** tới (`THAM_CHIEU`) |
| `graph_traverse` | Mở rộng có trọng số: dẫn chiếu đi ra (0.8) > được dẫn chiếu — văn bản hướng dẫn (0.65) > `LIEN_QUAN` (0.5); hop 2 chỉ qua `THAM_CHIEU` → rerank |
| `web_search` | Tavily (khi có `TAVILY_API_KEY`) |
| `get_full_article` | Full một điều theo `mapc` |

Passages trả về UI lấy **full text từ Neo4j** (bucket agent), không phụ thuộc snippet Milvus. MySQL là fallback khi Neo4j thiếu node.

**Truy hồi (`hybrid_new`, pipeline duy nhất)** — `GraphRAGRetriever._hybrid_search` + `_rerank`:
1. BM25 (tên điều ×3 + nội dung, điều dài tách theo khoản) và Milvus `phapdien_simple_tendieu` (embed tên điều, `text-embedding-3-small`), mỗi nguồn lấy 50 ứng viên.
2. Gộp bằng RRF: `score = Σ w / (60 + hạng + 1)`, w(BM25) = 1.0, w(vector) = `RRF_W_VECTOR` (0.5); chuẩn hoá về (0, 1].
3. Rerank từ khoá: `0.7 × RRF + 0.3 × độ phủ` (âm tiết + bigram của câu hỏi có trong tên điều ×2 / nội dung ×1).
4. Hậu xử lý trong `vector_search`: hiệu lực (điều bị bãi bỏ ×0.4) → kiểm tra ngoại lệ (Neo4j) → kèm điều được dẫn chiếu (top 3, tối đa 4 điều, ≤ 1500 ký tự) → rút gọn điều dài (≤ 4000 ký tự).

**Điều dài:** gửi LLM phần mở đầu + các **khoản khớp truy vấn nhất** (không cắt 4000 ký tự đầu); BM25 index điều > 6000 ký tự theo nhóm khoản.

**Hiệu lực:** sổ cái admin (`vanban`, `dieu_hieuluc`) ưu tiên, sau đó ghi chú "được sửa đổi / bị bãi bỏ bởi …" trong `vbqppl` của Pháp Điển; điều bị bãi bỏ bị hạ điểm.

### Sự kiện SSE (`POST /rag/stream`)

| `type` | Nội dung |
|--------|----------|
| `status` | Tiến trình agent (`text`, `iteration`, `max`) |
| `meta` | `action`, `normalized_query`, `passages`, `sources`, `iterations`, `agentic` |
| `token` | Đoạn text câu trả lời |
| `done` | Kết thúc stream |
| `error` | Lỗi (`message`) |

### Biến môi trường (backend)

```bash
OPENAI_API_KEY=sk-...
OPENAI_MODEL=gpt-4o-mini
OPENAI_AGENT_MODEL=gpt-4.1

# MySQL (fallback khi Neo4j thiếu node)
MYSQL_HOST=localhost
MYSQL_PORT=3306
MYSQL_USER=root
MYSQL_PASSWORD=123456789
MYSQL_DATABASE=law

# Agent / RAG
AGENT_LLM_MAX_NOIDUNG_CHARS=4000
AGENT_LLM_MAX_PASSAGE_CHARS=4000
AGENT_VECTOR_POOL_MULT=3
RRF_W_VECTOR=0.5               # vector_weight: trọng số Milvus (tên điều) trong RRF; BM25 cố định 1.0

# Đồ thị (Neo4j)
NEO4J_URI=bolt://localhost:7687
NEO4J_USER=neo4j
NEO4J_PASSWORD=password123
AGENT_REF_CLOSURE=1            # tự kèm điều/khoản được dẫn chiếu
AGENT_REF_CLOSURE_MAX=4
BM25_SPLIT_LONG=1              # tách điều dài theo khoản khi index BM25
AGENT_EXCEPTION_CHECK=1        # tự kèm khoản cấm/ngoại lệ liên quan (đồ thị)

# Tavily (web_search)
TAVILY_API_KEY=tvly-...

# MongoDB: memory, semantic cache, feedback / TTS của lịch sử chat
MONGODB_URI=
MONGODB_DB=chatbot_rag
MONGODB_COLLECTION=conversations

# Firebase TTS (tùy chọn)
FIREBASE_CRED_PATH=firebase-credentials.json
FIREBASE_STORAGE_BUCKET=your-bucket
```

---

## 4. Chạy frontend (Next.js)

```bash
cd frontend
cp .env.local.example .env.local
npm install
npm run dev
```

Mở `http://localhost:3000`.

### `.env.local` (frontend)

```bash
# Chỉ gốc host:port — route API tự nối /rag/stream, /rag/chat, /tts, /stt
RAG_BACKEND_URL=http://127.0.0.1:8001

MONGODB_URI=                    # tùy chọn; không có thì lưu chat trong RAM
MONGODB_DB=chatbot_rag
MONGODB_COLLECTION=conversations
```

### Tính năng UI

- **Hỏi đáp thường** / **Phân tích tình huống** (`query_mode`)
- Chat qua `POST /api/stream` → proxy SSE tới backend
- Sau khi nhận **đủ** câu trả lời: hiển thị **typewriter** (markdown qua `react-markdown`)
- Panel **passages** bên phải (full `noidung` từ meta SSE)
- **TTS** / **STT** (proxy `/api/tts`, `/api/stt`); ghi âm + waveform
- Lịch sử hội thoại: `GET/POST /api/chats`, `PATCH/DELETE /api/chats/[id]` (MongoDB hoặc RAM)
- Dark mode, sidebar pin/rename/delete

---

## Cấu trúc thư mục chính

```
project2-chatbot-rag/
├── rag_api.py                 # FastAPI entry
├── services/
│   ├── agentic_rag.py         # Tool-calling, hydrate Neo4j, rerank, SSE helpers
│   ├── utils.py               # rewrite, intent, generate
│   └── history.py             # Mongo / SQLite / JSON chat
├── retrieve/
│   ├── build_graph.py         # MySQL → Neo4j + GraphRAGRetriever
│   ├── legal_graph.py         # parser dẫn chiếu/khoản/vbqppl, ghi + đồng bộ Neo4j
│   ├── lexical_bm25.py        # BM25 tiếng Việt
│   ├── two_stage_search.py    # kết nối dùng chung: OpenAI client, Milvus collection, MySQL engine
│   └── tavily_fallback.py
├── agents/
│   ├── pipeline.py            # run_pre_retrieve
│   ├── agents_manager.py      # quick, spam, sentiment
│   └── *_agent.py
├── data_processing/
│   └── seed_data_batch.py     # MySQL → Milvus
├── law-crawler/               # Crawl + MySQL docker
├── test_raptor/               # Milvus + Neo4j docker-compose
├── evaluation/                # eval retrieval / tool-call / memory / ngoại lệ (xem "Đánh giá")
├── legacy/                    # chiến lược + eval thử nghiệm đã thôi dùng (xem "Đã lược bỏ")
└── frontend/                  # Next.js 16 + Tailwind 4
    └── src/
        ├── app/api/stream/    # SSE proxy
        ├── app/api/chats/     # MongoDB chat CRUD
        ├── components/chat/   # MessageRow, PassagePanel, VoiceMessage
        └── store/chat-store.ts
```

---

## Xử lý sự cố

| Triệu chứng | Gợi ý |
|-------------|--------|
| `Collection 'phapdien_simple_tendieu' not exist` | Chạy `seed_data_batch.py` sau khi Milvus healthy |
| Milvus `Connection refused` | `docker compose up -d` trong `test_raptor`, đợi `healthz` |
| Neo4j crash / transaction log | Reset volume: stop neo4j, xóa `test_raptor/volumes/neo4j/databases` + `transactions`, `up -d`, chạy lại `build_graph.py` |
| `etcd` exited | `docker compose up -d` lại stack Milvus; có thể `docker rm` container etcd kẹt rồi tạo mới |
| API import lỗi `retrieve` | Chạy từ root repo; `build_graph.py` đã thêm `sys.path` khi chạy trực tiếp |
| Seed lỗi JSON > 65536 byte | Script tự cắt `noidung`; dùng `--resume` nếu ingest gián đoạn |
| Frontend không có câu trả lời | `RAG_BACKEND_URL` phải là `http://127.0.0.1:8001` (không thêm `/rag/chat`); kiểm tra `uvicorn` port 8001 |
| Stream không hiện status | Kiểm tra proxy `/api/stream` và CORS/network local |

---

## Đánh giá

```bash
pip install -r evaluation/requirements.txt
# Retrieval: pooled LLM-judge (Claude) trên câu hỏi thật + known-item (100 câu tổng hợp, cache sẵn)
python evaluation/eval_retrieval_nogt.py --judge-model claude-sonnet-5-5 --judge-effort low --synthetic 100
python evaluation/eval_retrieval_nogt.py --skip-judge --synthetic 100      # chỉ known-item, không gọi Claude
# Hồi quy agent / bộ nhớ / kiểm tra ngoại lệ
python evaluation/eval_tool_calls.py --model gpt-4.1          # 23 case
python evaluation/eval_memory.py                              # 14 case
python evaluation/eval_exceptions.py --n 30 [--answers]       # 30 case "cho phép nhưng có ngoại lệ"
```

### Trang admin: tab "Đánh giá & test"

`/admin` → **Đánh giá & test** (backend `services/evalhub`, API `/admin/eval/*`, cần quyền admin):

- **Tổng quan**: mỗi bộ (retrieval, tool-call, bộ nhớ, ngoại lệ, unit test) hiển thị chỉ số chính của lần chạy gần nhất, chênh lệch so với lần trước và sparkline.
- **Một bộ**: biểu đồ xu hướng theo chỉ số tuỳ chọn (lọc theo biến thể, vd. model), bảng các lần chạy; tick 2 lần chạy → **So sánh** (chỉ số A/B, case mới trượt / mới đạt).
- **Chi tiết lần chạy**: thẻ chỉ số, bảng pipeline × chỉ số, bảng từng case (lọc đạt/trượt, nhóm, tìm), bấm case để xem câu trả lời / tool call / lỗi; ghi chú cho lần chạy.
- **Chạy**: form sinh từ khai báo tham số; chạy dưới dạng tiến trình con, có hàng đợi (`EVAL_MAX_CONCURRENT`, mặc định 1), log trực tiếp, huỷ được.

**Chi phí** (không gọi API có phí khi xem / ước tính):

- Tổng quan: chi phí từng bộ (lần gần nhất, mỗi case, 30 ngày, tổng); chỉ số `Chi phí lần chạy`, `Chi phí / case`, token vào/ra có trong biểu đồ xu hướng và màn so sánh.
- Chi tiết lần chạy: bảng **"Nếu đổi model"** — tính lại chi phí với mọi model cùng nhà cung cấp từ số token đã dùng
  (lần chạy cũ chỉ có số tiền: quy đổi theo tỉ lệ giá, chính xác khi hai model cùng tỉ lệ giá output/input).
- Hộp thoại Chạy: **ước tính chi phí** theo model + số lần lặp đã chọn, lấy mốc là lần chạy gần nhất cùng model (không có thì quy đổi từ model khác và ghi chú).
- **Bảng giá** ($/1M token) sửa được trên trang, lưu ở `evaluation/pricing.json` (đè giá mặc định trong `services/evalhub/pricing.py`).
  Giá Claude đã đối chiếu tài liệu Anthropic (2026-11); giá OpenAI lấy từ repo — kiểm tra lại trước khi dựa vào.
- Từ nay các script ghi số token thật (`usage` / `tokens_in` / `tokens_out`) vào file kết quả. Thêm cờ chọn model:
  `eval_memory.py --model`, `eval_exceptions.py --gen-model` (đã có: `eval_tool_calls.py --model`, `eval_retrieval_nogt.py --judge-model`).

**Trên production (Docker):** image chỉ mang kết quả eval (`evaluation/results/*.json`) để xem, không mang script → nút Chạy tắt,
không tiêu key thật. Bảng giá + lần chạy mới ghi vào volume `eval_data` (`EVAL_DATA_DIR=/data/eval`). Chạy eval trên máy dev,
commit kết quả rồi deploy để hiện trên production. `EVAL_RUNS_ENABLED=0` tắt chạy từ UI ở bất kỳ máy nào.

Lần chạy từ CLI và từ UI dùng chung `evaluation/results/`; UI ghi thêm trạng thái + log vào `evaluation/runs/` (không commit).

**Thêm một bộ đánh giá mới:** script ghi JSON và nhận `--out <path>`, rồi thêm một `Suite` vào `services/evalhub/suites.py`
(tham số, danh sách chỉ số + chiều tốt hơn, adapter `normalize` về định dạng chung). Frontend không cần sửa.
Khi scale: thay `store.py` (file → DB) và `LocalRunner` (thread → worker/queue riêng) mà giữ nguyên API.

`eval_retrieval_nogt.py` chỉ còn 2 pipeline: `hybrid_new` (đúng pipeline chatbot) và `bm25_only` (mốc tham chiếu).
Kết quả lưu ở `evaluation/results/` (các file cũ có cả pipeline đã lược bỏ — giữ làm số liệu lịch sử).

### Đã lược bỏ

Mã chuyển vào `legacy/` (không xoá); chatbot và eval hiện tại không import gì từ đó.

| Mục | Lý do |
|---|---|
| Đợt 1: `semantic_search`, `hybrid_search`, `two_stage_search`, `hybrid_rerank` + eval ROUGE-L / BLEU / semantic similarity | Chỉ 5 câu có đáp án; đã có bản thay thế tốt hơn ở đợt 2 (pooled judge 50 câu + known-item 100 câu) |
| `old` | Rerank cũ (điểm hằng 0.8 + đếm cả hư từ) — kém mọi pipeline hybrid |
| `vector_new`, `ctx_only` | Vector thuần (tên điều hoặc chunk nội dung) kém hybrid ở mọi chỉ số (known-item Hit@10 0.35 / 0.50 so với 0.69) |
| `hybrid_norerank` | Kém `hybrid_new` ở mọi chỉ số — rerank từ khoá luôn có lợi |
| `hybrid3_*` (thêm nguồn `phapdien_ctx_chunks`) | Không tăng chỉ số retrieval (hoà `hybrid_new`), tốn thêm một lượt tìm Milvus. Collection vẫn còn trong Milvus |
| `hybrid_graph` (cộng điểm theo liên kết đồ thị) | Không tăng chỉ số retrieval (known-item Hit@1 0.27 → 0.22) |
| `hybrid_closure` | Không tăng chỉ số retrieval; phần kèm điều được dẫn chiếu vẫn giữ trong `vector_search` của agent |
| `hybrid_wv*` | Gộp thành một tham số `RRF_W_VECTOR` (0.5) |
| `app.py` + module đi kèm: `.streamlit/`, `retrieve/elastic_search.py`, `data_processing/ingest.py` (nạp Elasticsearch), `testz/test_connect_elasticsearch.py`, các hàm Streamlit trong `services/utils.py` (`generate_response*`, `retrieve_parallel`, `analyze_complex_situation`, `rewrite_query*`, Elasticsearch), `GraphRAGRetriever.retrieve()`, phần Tavily realtime / decompose trong `retrieve/tavily_fallback.py`, `engine` SQLAlchemy trong `retrieve/two_stage_search.py` | Giao diện Streamlit cũ, đã thay bằng Next.js; không chạy được vì thiếu streamlit |
| LLM rerank (`RAG_AGENT_LLM_RERANK`, `hybrid_llmrr`) | Chưa từng đo trên `hybrid_new`, vốn tắt mặc định. Nếu làm lại (top 20 → gpt-4o-mini chấm 0–1 → top 10), tham khảo prompt chấm điểm trong `legacy/services/llm_rerank.py` thay vì viết từ đầu |

### Vấn đề đã biết, ngoài phạm vi dọn dẹp

Chưa sửa trong branch dọn dẹp; ghi lại để xử lý riêng.

- **Quy tắc buộc `web_search` bỏ sót một số loại câu hỏi.** Quy tắc dựa trên từ khoá (phạt, mức tiền, hiện hành…) và ngưỡng điểm Pháp Điển 0.5, nên câu hỏi kiểu tranh chấp đất ("Hàng xóm xây nhà lấn sang đất nhà tôi thì xử lý sao?", case `gap_encroach`) không bị buộc kiểm tra web. Ngưỡng 0.5 chưa được hiệu chỉnh trên dữ liệu.
- **Điểm truy hồi tính theo thứ hạng nên ngưỡng 0,5 (`AGENT_WEB_VERIFY_SCORE`) hiếm khi buộc được `web_search`.** Điểm của mỗi điều = 0,7 × điểm RRF đã chuẩn hoá + 0,3 × độ trùng chữ. RRF chỉ nhìn thứ hạng: điều đứng đầu BM25 luôn có điểm RRF từ 0,67 trở lên, dù nội dung lạc đề, tức đã có sẵn 0,47 trước khi cộng độ trùng chữ. Chỉ cần trùng khoảng 11% chữ là qua 0,5. Ca "Luật AI thì sao": kết quả lạc đề, câu trả lời sai, vẫn hiện 61%. Chưa sửa ngưỡng; câu hỏi nêu tên văn bản không có trong kết quả đã được buộc tìm web bằng cách khác (`services/ten_van_ban.py`). Cũng vì vậy `confidence_score` không được hiện cho người dùng: nó không đo câu trả lời đúng hay sai.
- **Tool-call eval mới chạy 1 lần mỗi case nên dễ nhiễu.** Agent không tất định: cùng một câu, lúc gọi `web_search` lúc không. Muốn có mốc tin cậy cần chạy mỗi case ít nhất 3 lần (`--repeat 3`) và so tỉ lệ đạt.
- **RRF đánh rơi điều BM25 xếp hạng 1 khi vector tên điều yếu.** Ví dụ `scope_pregnant` ("Lao động nữ đang mang thai có bị sa thải không?"): Điều 137 BLLĐ đứng hạng 1 ở BM25, hạng 66–97 ở vector (ngoài pool 50), hạng 14–16 sau RRF và 13 sau rerank, nên không đến được agent. Khớp với known-item: Hit@1 của hybrid 0.27 so với BM25 0.42. Hướng xử lý sau: giảm `RRF_W_VECTOR` hoặc đổi model embedding.
- **`setuptools<81` đang được ghim** vì pymilvus 2.4 import `pkg_resources` (đã bị gỡ khỏi setuptools ≥ 81). Lâu dài nên nâng pymilvus để bỏ ghim.

---

## License

Dự án học thuật / đồ án — tuỳ chính sách nhóm phát triển.
