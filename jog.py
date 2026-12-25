"""Windows keyboard console. Only --scan exits without entering the controller."""
import argparse
import os
import sys
import time
from console_keys import Keyboard
from serial.tools import list_ports
from arm import Arm, Fault, IDS, sdk, sms_sts

NAMES = ("Đế", "Vai", "Khuỷu", "Gập cổ tay", "Xoay cổ tay", "Kẹp")
SPEED = 400


def choose():
    while True:
        ports = sorted(list_ports.comports())
        for n, p in enumerate(ports, 1):
            print(f"{n}. {p.device}   {p.description}")
        answer = input("Chọn số cổng | Enter quét lại | q thoát > ").strip()
        if answer.lower() == "q":
            return None
        if answer.isdecimal() and 1 <= int(answer) <= len(ports):
            return ports[int(answer)-1].device


def snapshot(arm, seen, selected):
    rows = []
    for i, name in zip(IDS, NAMES):
        label = f"{'>' if i == selected else ' '} {i}   {name:<14}"
        if i not in seen:
            rows.append(label + " offline")
            continue
        try:
            pos, t = arm.state(i)
            rows.append(f"{label} {pos:4}   {pos*360/4096:6.1f}°    {'GIỮ' if t else 'THẢ'}")
        except Fault as exc:
            arm.ready = False
            rows.append(label + " " + str(exc))
    return rows


def interact(arm, port, seen, step=50):
    if not sys.stdin.isatty() or not sys.stdout.isatty():
        raise SystemExit("Mở StartJogManual.cmd trong cửa sổ console Windows.")
    os.system("")
    keys = Keyboard()
    selected, pending, close = 1, None, "-"
    message = "Chọn khớp rồi nhấn T và Enter để bật giữ."
    print("\033[2J\033[?25l", end="")
    try:
        while True:
            rows = snapshot(arm, seen, selected)
            if not arm.ready:
                pending = None
            state = "ĐÃ KẾT NỐI" if arm.ready else "KHÓA GHI • R quét lại"
            rows[selected-1] = "\033[1;30;106m" + rows[selected-1].ljust(54) + "\033[0m"
            prompt = message
            if pending:
                action = "BẬT GIỮ" if pending == "t" else "THẢ LỰC"
                prompt = f"{action} ID {selected} · Đỡ tay trước! Enter xác nhận / Esc hủy"
            display = [
                f"\033[1;96m  SO-ARM101   /   {port}   /   1 Mbps   /   {state}\033[0m",
                "  " + "─"*52, "  ID  Khớp           Tick      Góc     Torque", *rows,
                "  " + "─"*52,
                f"  Tốc độ {SPEED}   •   Bước {step} tick ({step*360/4096:.1f}°)   •   Acc 50",
                "", "  ↑ ↓  Chọn khớp       ← →  Nhích một bước  (− / +)",
                "  Space  Gắp           Shift + Space  Nhả     [ID 6]",
                f"  G  Đảo chiều kẹp     Gắp hiện tại: {close}{min(step,20)} tick",
                "  T  Bật giữ           F  Thả lực     R  Quét lại    Q  Thoát",
                "", "  \033[93m" + prompt + "\033[0m",
                "  Đỡ tay trước khi thả. Thoát giữ nguyên torque."
            ]
            print("\033[H" + "\n".join(line + "\033[K" for line in display) + "\033[J",
                  end="", flush=True)
            until = time.monotonic() + .1
            key = keys.poll()
            while not key and time.monotonic() < until:
                time.sleep(.01)
                key = keys.poll()
            if not key:
                continue
            previous, pending, message = pending, None, ""
            if key == "q":
                return
            if key in ("up", "down"):
                selected = (selected - 1 + (1 if key == "down" else -1)) % 6 + 1
            elif key in "123456":
                selected = int(key)
            elif key == "g":
                close = "+" if close == "-" else "-"
                message = "Đã đảo chiều gắp / nhả cho phiên này."
            elif key == "r":
                print("\033[2J\033[H", end="")
                seen = arm.scan()
                message = "Chỉ có ID 1. Cấu hình từng ID riêng." if seen == {1} else "Đã quét lại."
                keys.poll()
            elif key in ("t", "f") and arm.ready:
                pending = key
            elif key == "esc":
                message = "Đã hủy."
            elif arm.ready:
                target, amount, action = selected, step, None
                if key in ("left", "right"):
                    action = "+" if key == "right" else "-"
                elif key in ("space", "release"):
                    target, amount = 6, min(step, 20)
                    action = close if key == "space" else ("+" if close == "-" else "-")
                elif key == "enter":
                    action = previous
                if action:
                    try:
                        message = arm.command(target, action, amount, SPEED)
                    except Fault as exc:
                        message = str(exc)
    finally:
        print("\033[0m\033[?25h", flush=True)


def main():
    parser = argparse.ArgumentParser(description="SO-ARM101 • STS3215")
    parser.add_argument("--port", help="COM3")
    parser.add_argument("--wide", action="store_true", help="ID 1–20")
    parser.add_argument("--scan", action="store_true", help="Chỉ đọc rồi thoát")
    parser.add_argument("--step", type=int, default=50)
    args = parser.parse_args()
    if not (1 <= args.step <= 100):
        parser.error("step 1–100")
    device = args.port or choose()
    if not device:
        return
    return run_port(device, wide=args.wide, scan=args.scan, step=args.step)


def run_port(device, *, wide=False, scan=False, step=50):
    port = sdk.PortHandler(device)
    port.baudrate = 1_000_000
    try:
        if not port.openPort():
            raise Fault("Không mở được cổng")
        port.ser.write_timeout = .5
        arm = Arm(sms_sts(port))
        seen = arm.scan(20 if wide else 6)
        if scan:
            return 0 if arm.ready else 1
        input("Đỡ tay, kiểm tra ID và khoảng trống. Enter mở bảng điều khiển > ")
        print("\033[2J", end="")
        interact(arm, device, seen, step)
    finally:
        if port.is_open:
            port.closePort()
        print("\nĐã kết thúc. Không tự thay đổi torque khi thoát.")


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (EOFError, KeyboardInterrupt):
        sys.exit(130)
    except (Fault, OSError, ValueError) as exc:
        sys.exit(f"Lỗi kết nối: {exc}. Kiểm tra cổng, nguồn và ứng dụng đang giữ COM.")
