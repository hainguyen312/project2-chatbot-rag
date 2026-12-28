// @vitest-environment jsdom
import { afterEach, expect, it, vi } from "vitest";
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import DraftShowcase from "@/components/landing/DraftShowcase";
import { examples } from "@/components/landing/draftExamples";

vi.mock("@/lib/drafting", async (original) => ({ ...await original<object>(), DRAFTING: true }));
HTMLDialogElement.prototype.showModal = function () { this.open = true; };
HTMLDialogElement.prototype.close = function () { this.open = false; };
afterEach(cleanup);

it.each(examples)("dựng $title, che tên và rà soát đúng bản", ({ title }) => {
  render(<DraftShowcase onClose={() => {}} />);
  const click = (name: string) => fireEvent.click(screen.getByRole("button", { name }));
  click(title);
  fireEvent.change(screen.getByLabelText(/Bên cho/), { target: { value: "Lê Minh Thử" } });
  expect(screen.getByRole("link").getAttribute("href")).toBe("/chat?q=" + encodeURIComponent("Tôi muốn soạn " + title.toLowerCase()));
  click("Tạo văn bản");
  const doc = screen.getByRole("article");
  expect(doc.textContent).toContain("Lê Minh Thử");
  expect(doc.textContent).toContain("Điều 9.");
  expect(doc.textContent).not.toMatch(/undefined|NaN|\{\w+\}/);
  click("Rà soát bản này");
  expect(screen.getByText("Xem nội dung đã che").parentElement?.textContent).toContain("[CA_NHAN_1]");
  expect(screen.getByText("Xem nội dung đã che").parentElement?.textContent).not.toContain("Lê Minh Thử");
  click("Xem rà soát minh họa");
  expect(screen.getByText("Rà soát minh họa · " + title)).toBeTruthy();
  click("Sửa thông tin");
  expect((screen.getByLabelText(/Bên cho/) as HTMLInputElement).value).toBe("Lê Minh Thử");
});

it("lấy loại, số tiền và thời hạn từ tin nhắn mới", () => {
  render(<DraftShowcase onClose={() => {}} />);
  fireEvent.change(screen.getByLabelText("Tin nhắn mẫu"), { target: { value: "Tôi muốn vay 27 triệu trong 8 tháng" } });
  fireEvent.click(screen.getByLabelText("Gửi thử"));
  expect((screen.getByLabelText("Số tiền vay (đồng)") as HTMLInputElement).value).toBe("27.000.000");
  fireEvent.click(screen.getByText("Tạo văn bản"));
  expect(screen.getByRole("article").textContent).toContain("27.000.000");
  expect(screen.getByRole("article").textContent).toContain("8 tháng");
});
