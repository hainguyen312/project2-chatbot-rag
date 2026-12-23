/** Khoá lưu lựa chọn nền sáng/tối, dùng chung cho mọi trang (hooks/useThemeMode). */
export const THEME_KEY = "vnlaw-theme";

/** Chạy trong HTML trước khi vẽ trang: gắn class "dark" ngay để nền tối không loé sáng lúc tải. Cùng quy tắc với readDark(). */
export const THEME_SCRIPT = `{let t;try{t=localStorage.getItem("${THEME_KEY}")}catch{}if(t?t==="dark":matchMedia("(prefers-color-scheme: dark)").matches)document.documentElement.classList.add("dark")}`;
