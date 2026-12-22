"""
Ghi và phát lại lời gọi LLM / tra cứu của eval rà soát (docs/specs/contract-review-v2/05-eval.md mục 4).

--record DIR  gọi dịch vụ thật, ghi mỗi lời gọi theo khoá hash:
                LLM     sha256(toàn bộ tham số chat.completions.create: model, messages, temperature,
                        max_tokens, response_format, …) → nội dung trả về + usage (hoặc lỗi)
                tra cứu sha256(kênh "search"/"web", câu truy vấn) → danh sách kết quả (hoặc lỗi)
--replay DIR  không gọi mạng; trả đúng các phản hồi đã ghi. Thiếu khoá nào → ghi lại khoá thiếu, cuối lượt
              eval dừng và liệt kê, không ghi file kết quả, không tự gọi thật.

Mỗi lượt (case, rep) một file DIR/<case>__r<rep>.json.gz; cùng khoá lặp lại trong một lượt thì trả theo
thứ tự ghi. Bản ghi chỉ có hash của prompt (không có prompt), phản hồi của model (trích hợp đồng mẫu, PII giả)
và kết quả tra cứu (văn bản luật). Khi ghi, phản hồi đưa cho luồng rà soát cũng là bản đã qua JSON như lúc
phát lại, nên số của lượt ghi và lượt phát lại trùng nhau.
"""
from __future__ import annotations

import gzip
import hashlib
import json
import os
import threading
from collections import defaultdict, deque
from types import SimpleNamespace
from typing import Any, Callable, Optional

MANIFEST = "manifest.json"
FORMAT = 1


class ReplayMiss(Exception):
    """Lời gọi không có trong bản ghi (prompt, model hay câu tra cứu đã đổi)."""


def llm_key(kwargs: dict) -> str:
    return hashlib.sha256(json.dumps(kwargs, sort_keys=True, ensure_ascii=False, default=str)
                          .encode("utf-8")).hexdigest()


def _tool_arg(q: Any, kw: dict) -> Any:
    """Khoá của lời gọi tra cứu: chỉ câu truy vấn (như bản ghi cũ); có tham số phụ (vd top_k của bước 7b) → gộp vào."""
    return {"q": q, **kw} if kw else q


def tool_key(channel: str, query: Any) -> str:
    return hashlib.sha256(json.dumps([channel, query], ensure_ascii=False, default=str)
                          .encode("utf-8")).hexdigest()


def _jsonable(x: Any) -> Any:
    """Bản đi qua JSON (vd. numpy float → float), giống hệt thứ phát lại sau này."""
    return json.loads(json.dumps(x, ensure_ascii=False, default=lambda o: float(o) if hasattr(o, "__float__")
                                 else str(o)))


def _llm_out(resp: Any) -> dict:
    ch = resp.choices[0]
    u = getattr(resp, "usage", None)
    return {"content": ch.message.content, "finish_reason": getattr(ch, "finish_reason", None),
            "usage": {"prompt_tokens": getattr(u, "prompt_tokens", 0) or 0,
                      "completion_tokens": getattr(u, "completion_tokens", 0) or 0} if u else None}


def _llm_resp(out: dict) -> Any:
    u = out.get("usage")
    usage = SimpleNamespace(prompt_tokens=u["prompt_tokens"], completion_tokens=u["completion_tokens"],
                            total_tokens=u["prompt_tokens"] + u["completion_tokens"]) if u else None
    msg = SimpleNamespace(content=out.get("content"), tool_calls=None, role="assistant")
    return SimpleNamespace(choices=[SimpleNamespace(message=msg, finish_reason=out.get("finish_reason"))],
                           usage=usage)


def _raise(out: dict):
    raise RuntimeError(out["error"])


def run_path(root: str, case_id: str, rep: int) -> str:
    return os.path.join(root, f"{case_id}__r{rep}.json.gz")


class _Base:
    """Bọc client / search / web_search; begin() và end() quanh mỗi lượt (case, rep)."""

    def __init__(self, root: str):
        self.root = root
        self._lock = threading.Lock()
        self.case_id: Optional[str] = None
        self.rep: Optional[int] = None
        self.client = SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=self._llm)))
        self._memo: dict[str, dict] = {}
        self._key_locks: dict[str, threading.Lock] = {}

    def _reset_memo(self) -> None:
        self._memo, self._key_locks = {}, {}

    def _once(self, key: str, produce: Callable[[], dict]) -> dict:
        """Cùng một lời gọi tra cứu (cùng khoá) trong một lượt → chỉ gọi/phát lại một lần, các lần sau dùng lại kết quả.
        Nếu không: hai rủi ro cùng câu tra chạy song song, web trả thứ tự khác nhau mỗi lần, và lúc phát lại hai luồng
        có thể lấy hai bản ghi đảo thứ tự → ứng viên đổi → lời gọi đối chiếu không còn khớp khoá."""
        with self._lock:
            lk = self._key_locks.setdefault(key, threading.Lock())
        with lk:
            if key not in self._memo:
                self._memo[key] = produce()
            return self._memo[key]

    def tool(self, channel: str, fn: Optional[Callable] = None) -> Optional[Callable]:
        raise NotImplementedError

    def _llm(self, **kw):
        raise NotImplementedError


class Recorder(_Base):
    def __init__(self, root: str, client: Any):
        super().__init__(root)
        os.makedirs(root, exist_ok=True)
        self._client = client
        self._calls: list[dict] = []

    def begin(self, case_id: str, rep: int) -> None:
        self.case_id, self.rep, self._calls = case_id, rep, []
        self._reset_memo()

    def _add(self, kind: str, key: str, out: dict) -> dict:
        with self._lock:
            self._calls.append({"kind": kind, "key": key, "out": out})
        return out

    def _llm(self, **kw):
        key = llm_key(kw)
        try:
            out = _jsonable(_llm_out(self._client.chat.completions.create(**kw)))
        except Exception as e:                                   # noqa: BLE001 — ghi lỗi để phát lại y hệt
            self._add("llm", key, {"error": f"{type(e).__name__}: {e}"})
            raise
        return _llm_resp(self._add("llm", key, out))

    def tool(self, channel: str, fn: Optional[Callable] = None) -> Optional[Callable]:
        if fn is None:
            return None

        def wrapped(q, **kw):
            key = tool_key(channel, _tool_arg(q, kw))
            out = self._once(f"{channel}:{key}", lambda: self._live_tool(channel, key, fn, q, kw))
            return _raise(out) if "error" in out else _jsonable(out["hits"])
        return wrapped

    def _live_tool(self, channel: str, key: str, fn: Callable, q: Any, kw: dict) -> dict:
        try:
            hits = _jsonable(fn(q, **kw))
        except Exception as e:                                   # noqa: BLE001 — ghi lỗi, ném lại lỗi gốc (không nhớ)
            self._add(channel, key, {"error": f"{type(e).__name__}: {e}"})
            raise
        return self._add(channel, key, {"hits": hits})

    def end(self, keep: bool = True) -> None:
        if keep:
            data = {"format": FORMAT, "case": self.case_id, "rep": self.rep, "calls": self._calls}
            raw = json.dumps(data, ensure_ascii=False, sort_keys=True).encode("utf-8")
            with open(run_path(self.root, self.case_id, self.rep), "wb") as fh:
                fh.write(gzip.compress(raw, mtime=0))            # mtime=0: ghi lại cùng nội dung → cùng byte
        self.case_id = self.rep = None


class Replayer(_Base):
    def __init__(self, root: str):
        super().__init__(root)
        if not os.path.isdir(root):
            raise SystemExit(f"Không có thư mục bản ghi: {root}")
        self.missing: list[dict] = []
        self.unused = 0
        self._q: dict[str, deque] = {}

    def begin(self, case_id: str, rep: int) -> None:
        self.case_id, self.rep = case_id, rep
        self._q = defaultdict(deque)
        self._reset_memo()
        path = run_path(self.root, case_id, rep)
        if not os.path.exists(path):
            self.missing.append({"case": case_id, "rep": rep, "kind": "luot", "key": os.path.basename(path)})
            return
        with open(path, "rb") as fh:
            data = json.loads(gzip.decompress(fh.read()).decode("utf-8"))
        for c in data["calls"]:
            self._q[f'{c["kind"]}:{c["key"]}'].append(c["out"])

    def _take(self, kind: str, key: str) -> dict:
        with self._lock:
            q = self._q.get(f"{kind}:{key}")
            if not q:
                self.missing.append({"case": self.case_id, "rep": self.rep, "kind": kind, "key": key})
                raise ReplayMiss(f"{kind} {key[:12]} không có trong bản ghi")
            return q.popleft()

    def _llm(self, **kw):
        out = self._take("llm", llm_key(kw))
        return _raise(out) if "error" in out else _llm_resp(out)

    def tool(self, channel: str, fn: Optional[Callable] = None) -> Optional[Callable]:
        def wrapped(q, **kw):
            key = tool_key(channel, _tool_arg(q, kw))
            out = self._once(f"{channel}:{key}", lambda: self._take(channel, key))
            return _raise(out) if "error" in out else _jsonable(out["hits"])
        return wrapped

    def end(self, keep: bool = True) -> None:
        self.unused += sum(len(q) for q in self._q.values())
        self.case_id = self.rep = None


class Overlay(Recorder):
    """
    --record NEW --replay-base OLD: lời gọi có trong bản ghi OLD thì phát lại, lời gọi mới (vd. bước thêm vào luồng)
    thì gọi thật; ghi toàn bộ vào NEW (NEW tự phát lại được). Dùng để đo một thay đổi chỉ THÊM lời gọi: phần LLM cũ
    giữ nguyên câu trả lời, chênh lệch trước/sau chỉ do phần mới.
    """

    def __init__(self, root: str, client: Any, base: str):
        super().__init__(root, client)
        if not os.path.isdir(base):
            raise SystemExit(f"Không có thư mục bản ghi: {base}")
        self.base = base
        self._q: dict[str, deque] = {}
        self.replayed = 0
        self.live = 0

    def begin(self, case_id: str, rep: int) -> None:
        super().begin(case_id, rep)
        self._q = defaultdict(deque)
        path = run_path(self.base, case_id, rep)
        if os.path.exists(path):
            with open(path, "rb") as fh:
                data = json.loads(gzip.decompress(fh.read()).decode("utf-8"))
            for c in data["calls"]:
                self._q[f'{c["kind"]}:{c["key"]}'].append(c["out"])

    def _old(self, kind: str, key: str) -> Optional[dict]:
        with self._lock:
            q = self._q.get(f"{kind}:{key}")
            if q:
                self.replayed += 1
                return q.popleft()
            self.live += 1
            return None

    def _llm(self, **kw):
        key = llm_key(kw)
        out = self._old("llm", key)
        if out is None:
            return super()._llm(**kw)
        self._add("llm", key, out)
        return _raise(out) if "error" in out else _llm_resp(out)

    def tool(self, channel: str, fn: Optional[Callable] = None) -> Optional[Callable]:
        live = super().tool(channel, fn)
        if live is None:
            return None

        def produce(key: str, q: Any, kw: dict) -> dict:
            out = self._old(channel, key)
            return self._live_tool(channel, key, fn, q, kw) if out is None else self._add(channel, key, out)

        def wrapped(q, **kw):
            key = tool_key(channel, _tool_arg(q, kw))
            out = self._once(f"{channel}:{key}", lambda: produce(key, q, kw))
            return _raise(out) if "error" in out else _jsonable(out["hits"])
        return wrapped


def clean_run(root: str, case_id: str, rep: int, bad_markers: tuple[str, ...]) -> bool:
    """Lượt đã ghi và không có lỗi kiểu bad_markers (vd. hết credit) → --resume phát lại thay vì gọi lại."""
    path = run_path(root, case_id, rep)
    if not os.path.exists(path):
        return False
    with open(path, "rb") as fh:
        calls = json.loads(gzip.decompress(fh.read()).decode("utf-8"))["calls"]
    return not any(m in (c["out"].get("error") or "") for c in calls for m in bad_markers)


def write_manifest(root: str, meta: dict) -> None:
    with open(os.path.join(root, MANIFEST), "w", encoding="utf-8") as fh:
        json.dump({"format": FORMAT, **meta}, fh, ensure_ascii=False, indent=1, sort_keys=True)


def read_manifest(root: str) -> dict:
    path = os.path.join(root, MANIFEST)
    if not os.path.exists(path):
        raise SystemExit(f"Thiếu {MANIFEST} trong {root} (không phải thư mục bản ghi?)")
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)
