// @vitest-environment jsdom
/** Nút [Tôi có bản sẵn, rà soát giúp] dưới hướng dẫn cho loại chưa có mẫu (08-loai-chua-co-mau.md), trên trang chat thật. */
import { fireEvent, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { bam, dongMay, dungMay, guiCau, luong, may, moChat } from "./may-chat";
import { pickOption, planDraft, type DraftEvent } from "@/lib/drafting";

vi.hoisted(() => { process.env.NEXT_PUBLIC_DRAFTING = "1"; process.env.NEXT_PUBLIC_REVIEW_IN_CHAT = "1"; });
const user = { uid: "u1" }, lay = async () => "tok";
vi.mock("react", async (goc) => ({ ...(await goc<typeof import("react")>()), ViewTransition: ({ children }: { children: React.ReactNode }) => children }));
vi.mock("@/hooks/useAuth", () => ({ useAuth: () => ({ user, loading: false, configured: true, getIdToken: lay, signOut: async () => {} }) }));
vi.mock("@/components/auth/AuthButton", () => ({ AuthButton: () => null }));
vi.mock("@/components/motion/LottiePlayer", () => ({ LottiePlayer: () => null, preloadLottie: () => {} }));
vi.mock("@/components/motion/Mascot", () => ({ Mascot: () => null }));

const E = (them: object = {}): DraftEvent => ({ type: "draft", the: "huong_dan", loai: "dat_coc", ten: "hợp đồng đặt cọc", loi: "Mình chưa soạn được hợp đồng đặt cọc.", ...them });
const nut = () => screen.queryByRole("button", { name: "Tôi có bản sẵn, rà soát giúp" });
const tep = () => document.querySelector<HTMLInputElement>("input[type=file]")!;

beforeEach(dungMay);
afterEach(dongMay);

it("bấm thì mở ô chọn tệp; chọn tệp xong vẫn chưa gửi gì đi", async () => {
  may.suKien = [E({ moi_ra_soat: "Đã có bản sẵn?" }), { type: "done" }];
  await moChat();
  await guiCau("soạn hợp đồng đặt cọc");
  await waitFor(() => expect(nut()).toBeTruthy());
  expect(document.body.textContent).toContain("Đã có bản sẵn?");
  expect([...may.chats.values()][0].messages).toMatchObject([{ role: "user" }, { role: "assistant", content: "Mình chưa soạn được hợp đồng đặt cọc.", moi_ra_soat: "Đã có bản sẵn?" }]);
  const mo = vi.spyOn(tep(), "click").mockImplementation(() => {}), truoc = may.goi.length;
  await bam("Tôi có bản sẵn, rà soát giúp");
  expect(mo).toHaveBeenCalledTimes(1);
  fireEvent.change(tep(), { target: { files: [new File(["hợp đồng"], "coc.txt", { type: "text/plain" })] } });
  await waitFor(() => expect(document.body.textContent).toContain("coc.txt"));
  expect(may.goi.length).toBe(truoc); expect(luong()).toHaveLength(1);
});

it("máy chủ không mời thì không có nút", async () => {
  may.suKien = [E(), { type: "done" }];
  await moChat();
  await guiCau("soạn hợp đồng đặt cọc");
  await waitFor(() => expect(document.body.textContent).toContain("Mình chưa soạn được hợp đồng đặt cọc."));
  expect(nut()).toBeNull();
});

it("người ngoài danh sách không thấy nút, kể cả với đoạn chat cũ", async () => {
  may.soan = false;
  may.chats.set("c1", { _id: "c1", title: "Cũ", title_source: "llm", pinned: false, updated_at: "2026-12-24T09:00:00Z", messages: [{ role: "user", content: "soạn cọc" }, { role: "assistant", content: "Chưa soạn được.", moi_ra_soat: "Đã có bản sẵn?" }] });
  await moChat();
  await waitFor(() => expect(document.body.textContent).toContain("Chưa soạn được."));
  expect(nut()).toBeNull(); expect(document.body.textContent).not.toContain("Đã có bản sẵn?");
});

it("bấm một lựa chọn ở câu làm rõ cũng kèm lời mời", () => {
  const hoi = planDraft([], E({ the: "lam_ro", lua_chon: [{ nhan: "Đặt cọc", loai: "dat_coc", loi: "Chưa.", moi_ra_soat: "Đã có bản sẵn?" }, { nhan: "Xe", loai: "ban_xe", loi: "Chưa." }] }), "q", () => false).messages;
  expect(pickOption(hoi, "q", 0, "x", () => false).messages.at(-1)).toEqual({ role: "assistant", content: "Chưa.", moi_ra_soat: "Đã có bản sẵn?" });
  expect(pickOption(hoi, "q", 1, "x", () => false).messages.at(-1)).toEqual({ role: "assistant", content: "Chưa." });
});
