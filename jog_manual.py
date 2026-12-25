"""Start the existing Jog controller using the actual Windows COM number."""
import re

from jog import run_port


def main():
    while True:
        answer = input("Nhập số cổng COM (ví dụ 8 cho COM8, Q để thoát) > ").strip().upper()
        if answer == "Q":
            return
        match = re.fullmatch(r"(?:COM)?([1-9][0-9]*)", answer)
        if not match:
            print("Cổng không hợp lệ. Nhập số nguyên dương, ví dụ 8.")
            continue
        device = "COM" + match[1]
        print(f"Đang kết nối {device} ...", flush=True)
        try:
            run_port(device)
        except EOFError:
            raise
        except Exception as exc:
            print(f"Lỗi khi dùng {device} ({type(exc).__name__}): {exc}")
            print("Kiểm tra cáp, nguồn và ứng dụng đang giữ cổng trước khi thử lại.")
            continue
        return


if __name__ == "__main__":
    try:
        main()
    except (EOFError, KeyboardInterrupt):
        print("Đã dừng nhập.")
        raise SystemExit(130)
