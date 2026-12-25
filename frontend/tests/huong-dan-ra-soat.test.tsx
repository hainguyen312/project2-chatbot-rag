// @vitest-environment jsdom
/** Cờ HUONG_DAN ở /review, REVIEW_V2 bật: thẻ "Có 3 bước" ở màn tải tệp. */
import { act, cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import ReviewPage from "@/app/review/page";

vi.hoisted(() => { process.env.NEXT_PUBLIC_HUONG_DAN = "1"; process.env.NEXT_PUBLIC_REVIEW_V2 = "1"; });
const token = vi.hoisted(() => async () => "tok");
vi.mock("@/hooks/useAuth", () => { const user = { uid: "u1" }; return { useAuth: () => ({ user, loading: false, configured: true, getIdToken: token, signOut: async () => {} }) }; });
vi.mock("next/navigation", () => ({ useRouter: () => ({ push: () => {}, replace: () => {} }) }));
vi.mock("@/components/motion/LottiePlayer", () => ({ LottiePlayer: () => null, preloadLottie: () => {} }));
const KHOA = "vnlaw-huong-dan", MO_TA = "Tải lên hợp đồng mua bán, thuê nhà", ok = (d: unknown, status = 200) => new Response(JSON.stringify(d), { status });
const the = () => screen.queryByRole("region", { name: "Hướng dẫn lần đầu" });
const buoc = () => within(the()!).getAllByRole("listitem").map((x) => x.textContent);
let tra: (u: string) => Response = () => ok({});
beforeEach(() => {
  localStorage.clear(); sessionStorage.clear(); window.history.replaceState(null, "", "/review"); tra = () => ok({});
  vi.stubGlobal("matchMedia", () => ({ matches: true, addEventListener: () => {}, removeEventListener: () => {} }));
  vi.stubGlobal("fetch", vi.fn(async (u: RequestInfo | URL) => (String(u).includes("history") ? ok({ items: [] }) : tra(String(u)))));
  Element.prototype.scrollIntoView = () => {}; window.scrollTo = (() => {}) as typeof window.scrollTo;
});
afterEach(() => { cleanup(); vi.unstubAllGlobals(); });
const mo = async () => { render(<ReviewPage />); await act(async () => {}); };
const bam = (ten: string | RegExp) => act(async () => { fireEvent.click(screen.getByRole("button", { name: ten })); });
const phanTich = async () => { fireEvent.click(screen.getByRole("tab", { name: "Dán nội dung" })); fireEvent.change(document.querySelector("textarea")!, { target: { value: "Nội dung giả ".repeat(30) } }); await bam("Phân tích văn bản"); };

it("lần đầu, dù đã xem phần hỏi: đúng chữ, thay đoạn mô tả, không lấy tiêu điểm; Đã hiểu thì còn nút mở lại, tải lại không hiện", async () => {
  localStorage.setItem(KHOA, '{"hoi":1}'); await mo();
  expect(within(the()!).getByRole("heading").textContent).toBe("Có 3 bước");
  expect(buoc()).toEqual(["Tải tệp Word hoặc PDF lên, hoặc dán nội dung.", "Xem lại loại hợp đồng và chọn bạn là bên nào.", "Đọc phần cần lưu ý, bấm vào căn cứ để tự kiểm."]);
  const nhan = screen.getByRole("checkbox").closest("label")!.textContent!.trim();
  expect(the()!.textContent).toContain(`Kết quả để tham khảo, không thay luật sư. Không muốn giữ tệp thì bỏ dấu tích “${nhan}”.`);      // khớp chữ cạnh ô thật
  expect(document.body.textContent).not.toContain(MO_TA); expect(document.activeElement).toBe(document.body);
  expect(the()!.compareDocumentPosition(document.querySelector("form")!) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
  await bam("Đã hiểu");
  expect(the()).toBeNull(); expect(document.body.textContent).toContain(MO_TA); expect(document.activeElement).toBe(screen.getByRole("button", { name: "Xem hướng dẫn" }));
  expect(JSON.parse(localStorage.getItem(KHOA)!)).toEqual({ hoi: 1, ra_soat: 1 });
  await bam("Xem hướng dẫn"); expect(document.activeElement).toBe(within(the()!).getByRole("heading"));
  cleanup(); await mo(); expect(the()).toBeNull();
});

it("bấm phân tích thì ghi đã xem, dù lỗi; không hiện khi đang phân tích", async () => {
  await mo(); tra = () => ok({ detail: "Không đọc được." }, 400); await phanTich();
  await waitFor(() => expect(screen.getByRole("alert").textContent).toContain("Không đọc được."));
  expect(the()).toBeNull(); expect(JSON.parse(localStorage.getItem(KHOA)!)).toEqual({ ra_soat: 1 });
});

it("đang xem kết quả không lưu, form vẫn còn trên trang: không có thẻ lẫn nút mở lại", async () => {
  const kq = { type: "result", document: { type: "text", chars: 400, truncated: false }, tieu_de: "Kết quả giả", loai_van_ban: "Vay", cac_ben: [], tom_tat: "Tóm tắt giả.", y_chinh: [], thieu_sot: [], canh_bao: [], can_xem_lai: [], passages: [], warnings: [], disclaimer: "" };
  await mo(); tra = (u) => (u.endsWith("/prepare") ? ok({}, 404) : new Response(`data: ${JSON.stringify(kq)}\n\n`, { status: 200 })); await phanTich();
  await waitFor(() => expect(document.body.textContent).toContain("Tóm tắt giả."));
  expect(document.querySelector("form")).toBeTruthy(); expect(the()).toBeNull(); expect(screen.queryByRole("button", { name: "Xem hướng dẫn" })).toBeNull();
});
