import axios from "axios";

/** Dev: /api (Vite proxy). Production: set VITE_API_BASE_URL. */
export const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || "/api",
  withCredentials: true,
  timeout: 300_000,
});

function formatApiError(detail: unknown, status?: number): string {
  if (status === 401) return "Bạn cần đăng nhập để tiếp tục.";
  if (typeof detail === "string") {
    if (detail === "Email already exists" || detail.includes("đã được đăng ký")) {
      return "Email này đã được đăng ký.";
    }
    if (detail === "Invalid credentials" || detail.includes("không đúng")) {
      return "Email hoặc mật khẩu không đúng.";
    }
    return detail;
  }
  if (Array.isArray(detail)) {
    return detail
      .map((item) => {
        if (typeof item === "object" && item && "msg" in item) {
          return String((item as { msg: string }).msg);
        }
        return String(item);
      })
      .join(" · ");
  }
  if (status === 502 || status === 504) {
    return "Backend chưa chạy. Mở terminal: cd backend && .venv/bin/uvicorn app.main:app --reload --port 8001";
  }
  return `Lỗi máy chủ (HTTP ${status ?? "?"}). Kiểm tra backend port 8001.`;
}

api.interceptors.response.use(
  (res) => res,
  (error) => {
    const status = error.response?.status;
    const detail = error.response?.data?.detail;

    if (!error.response) {
      if (error.code === "ECONNABORTED") {
        error.message = "Máy chủ phản hồi quá lâu. Sinh đề AI có thể mất vài phút nếu model đang bận.";
      } else {
        error.message =
          "Không gọi được API. (1) Chạy backend port 8001. (2) Chạy frontend bằng npm run dev (không mở file HTML trực tiếp). (3) Refresh trang.";
      }
    } else {
      error.message = formatApiError(detail, status);
    }
    return Promise.reject(error);
  },
);

export async function checkApiHealth(): Promise<boolean> {
  try {
    const res = await api.get("/health", { timeout: 5000 });
    return res.data?.status === "ok";
  } catch {
    return false;
  }
}
