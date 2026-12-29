import { useEffect, useRef, useState } from "react";
import Link from "next/link";
import { ArrowUp, FileSearch, Pencil, X } from "lucide-react";
import { KhoiView } from "@/components/chat/DraftDoc";
import { banGui, dungVanBan } from "@/lib/draft-build";
import { chamNghin } from "@/lib/draft-form";
import { DRAFTING } from "@/lib/drafting";
import { buildExample, examples, readExample, type Fields, type Request } from "./draftExamples";
import s from "./DraftShowcase.module.css";

function initial(r: Request): Fields {
  return { money: r.money, months: r.months, first: "Nguyễn Minh An", second: "Trần Thu Hà", place: "Hà Nội", date: "2027-01-04" };
}

type Step = "edit" | "document" | "confirm" | "review";

export default function DraftShowcase({ onClose }: { onClose: () => void }) {
  const dialog = useRef<HTMLDialogElement>(null);
  const body = useRef<HTMLDivElement>(null);
  const [step, setStep] = useState<Step>("edit");
  const [request, setRequest] = useState(() => readExample(examples[0].prompt)!);
  const [text, setText] = useState(request.text);
  const [error, setError] = useState("");
  const [fields, setFields] = useState(() => initial(request));
  const { index } = request;
  const rent = index === 0;
  const { title } = examples[index];
  const draft = step === "edit" ? null : buildExample(index, fields);

  useEffect(() => {
    const el = dialog.current!;
    el.showModal();
    return () => el.close();
  }, []);
  useEffect(() => {
    body.current?.scrollTo?.(0, 0);
    body.current?.focus();
  }, [step]);

  function send(message: string) {
    const parsed = readExample(message);
    if (!parsed) {
      setError("Hãy thử một câu mẫu bên trên rồi đổi số triệu và số tháng. Bản demo chỉ hỗ trợ khoản vay không lãi.");
      return;
    }
    setError("");
    setRequest(parsed);
    setFields(initial(parsed));
    setText(message);
  }

  function field(key: keyof Fields, label: string, type = "text") {
    return (
      <label>{label}
        <input required type={key === "money" ? "text" : type} value={key === "money" ? chamNghin(fields.money) : fields[key]}
          inputMode={key === "money" ? "numeric" : undefined} maxLength={key === "money" ? 15 : 60}
          min={type === "number" ? 1 : type === "date" ? "2000-01-01" : undefined}
          max={key === "months" ? 120 : type === "date" ? "2099-12-31" : undefined}
          pattern={key === "money" ? "[1-9][0-9.]*" : type === "text" ? ".*\\S.*" : undefined}
          onChange={e => setFields({ ...fields, [key]: key === "money" ? e.target.value.replace(/\D/g, "").slice(0, 12) : e.target.value })} />
      </label>
    );
  }

  const blocks = draft ? dungVanBan(draft.template, draft.values) : [];
  const reviewArticle = rent ? "4" : "3";
  const anchor = blocks.findIndex(k => k.k === "dieu" && k.so === reviewArticle);
  const clause = blocks[anchor + 1];
  const active = step === "edit" ? 0 : step === "document" ? 1 : 2;

  return (
    <dialog ref={dialog} className={s.dialog} aria-labelledby="draft-title" onCancel={onClose}>
      <header className="flex items-center justify-between gap-2 border-b border-[var(--border)] px-5 py-3">
        <h2 className="font-display text-2xl" id="draft-title">Thử soạn văn bản</h2>
        <button type="button" aria-label="Đóng" onClick={onClose} className="rounded-full p-2 hover:bg-[var(--bg-hover)]"><X size={19} /></button>
      </header>
      <ol className={s.steps}>
        {["Chat và điền", "Văn bản", "Rà soát"].map((label, i) => (
          <li key={label} aria-current={active === i ? "step" : undefined}>{i + 1}. {label}</li>
        ))}
      </ol>
      <div ref={body} tabIndex={-1} className={s.body}>
        {step === "edit" ? (
          <>
            <div className="flex flex-wrap gap-2">
              {examples.map((e, i) => <button type="button" key={e.title} className={s.pill}
                aria-pressed={index === i} onClick={() => send(e.prompt)}>{e.title}</button>)}
            </div>
            <p className={s.note}>Chọn câu mẫu hoặc đổi số triệu và số tháng rồi gửi thử. Chỉ dùng dữ liệu giả.</p>
            <form className={s.message} onSubmit={e => { e.preventDefault(); send(text); }}>
              <textarea aria-label="Tin nhắn mẫu" maxLength={240} rows={2} value={text} onChange={e => { setText(e.target.value); setError(""); }}
                onKeyDown={e => { if (e.key === "Enter" && !e.shiftKey && !e.nativeEvent.isComposing) { e.preventDefault(); send(text); } }} />
              <button aria-label="Gửi thử" className={s.primary}><ArrowUp size={17} /></button>
            </form>
            {error && <p role="alert" className="text-[var(--danger-text)]">{error}</p>}
            {text === request.text && <form key={request.text} id="draft-form" className={s.answer}
              onSubmit={e => { e.preventDefault(); setStep("document"); }}>
              <p className="font-semibold">VNLaw</p>
              <p className="mt-1">Mình đã chọn mẫu <b>{title.toLowerCase()}</b> và điền {chamNghin(request.money)} đồng{rent ? "/tháng" : ""} theo tin nhắn của bạn. Bạn kiểm tra và bổ sung thông tin bên dưới nhé.</p>
              <div className={s.fields}>
                {field("money", rent ? "Giá thuê mỗi tháng (đồng)" : index === 1 ? "Số tiền vay (đồng)" : "Số tiền còn nợ (đồng)", "number")}
                {field("months", index === 2 ? "Trả sau (tháng)" : "Thời hạn (tháng)", "number")}
                {field("first", rent ? "Bên cho thuê" : "Bên cho vay")}
                {field("second", rent ? "Bên thuê" : "Bên vay")}
                {field("date", "Ngày ký", "date")}
                {field("place", "Nơi ký")}
              </div>
              <p className={s.note}>{rent ? "Ví dụ này dùng tiền cọc bằng một tháng thuê, trả tiền mặt hằng tháng." : "Ví dụ này không tính lãi và trả một lần khi đến hạn."} Các mục khác dùng dữ liệu mẫu hoặc để trống.</p>
            </form>}
          </>
        ) : (
          <>
            {step === "confirm" && <div className={s.answer}>
              <b>Xác nhận rà soát bản vừa tạo</b>
              <p className="mt-2">Trong chat, tên và thông tin cá nhân nhận ra được sẽ được che trước khi gửi. Bản thử này chỉ chạy trên trình duyệt.</p>
              <details className="mt-3"><summary className="cursor-pointer">Xem nội dung đã che</summary>
                <p className="mt-2 whitespace-pre-line break-words">{draft && banGui(draft.template, draft.values)?.chu}</p>
              </details>
            </div>}
            {step === "review" && <div className={s.answer}>
              <b>Rà soát minh họa · {title}</b>
              <p className="my-2">{rent
                ? `Kiểm tra khoản cọc ${chamNghin(fields.money)} đồng và thời hạn hoàn cọc 7 ngày ở Điều 4. Hai bên đã thống nhất cách xử lý khi trả nhà sớm chưa?`
                : `Đối chiếu thời hạn ${fields.months} tháng với lịch trả một lần cho khoản ${chamNghin(fields.money)} đồng. Bạn có muốn chia thành nhiều kỳ không?`}</p>
              <blockquote className="border-l-2 border-[var(--border-strong)] pl-3 text-[var(--text-secondary)]">{blocks[anchor]?.chu} · {clause?.chu}</blockquote>
              <p className={s.note}>Đây là ví dụ về điểm cần kiểm tra, chưa phải kết quả phân tích của AI.</p>
            </div>}
            <article className={s.paper}><KhoiView khoi={blocks} /></article>
          </>
        )}
      </div>
      <footer className={s.actions}>
        {step === "edit" ? (
          <>
            {DRAFTING && <Link className={s.pill} href={`/chat?q=${encodeURIComponent("Tôi muốn soạn " + title.toLowerCase())}`}>Mở trong chat</Link>}
            {text !== request.text ? <button className={s.pill} onClick={() => { setText(request.text); setError(""); }}>Quay lại bản đang điền</button>
              : <button className={s.primary} form="draft-form">Tạo văn bản</button>}
          </>
        ) : step === "confirm" ? (
          <>
            <button className={s.pill} onClick={() => setStep("document")}>Quay lại</button>
            <button className={s.primary} onClick={() => setStep("review")}>Xem rà soát minh họa</button>
          </>
        ) : (
          <>
            <button className={s.pill} onClick={() => setStep("edit")}><Pencil size={14} /> Sửa thông tin</button>
            {step === "document" && <button className={s.primary} onClick={() => setStep("confirm")}><FileSearch size={15} /> Rà soát bản này</button>}
            {step === "review" && <button className={s.primary} onClick={() => setStep("document")}>Xem văn bản</button>}
          </>
        )}
      </footer>
    </dialog>
  );
}
