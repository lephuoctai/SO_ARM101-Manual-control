"""STS3215 single-turn control via feetech-servo-sdk 1.0.0."""
import struct
import scservo_sdk as sdk

IDS = range(1, 7)
MODE, TORQUE, ACC, GOAL, POSITION = 33, 40, 41, 42, 56


class Fault(Exception):
    pass


def checked(reply):
    *values, comm, error = reply
    if comm != sdk.COMM_SUCCESS or error:
        raise Fault(f"communication={comm}, servo_error={error}")
    if values:
        return values[0]


class sms_sts:
    """PyPI lacks FTServo's sms_sts class. Use its little-endian register layout."""
    def __init__(self, port):
        self.port = port
        self.packet = sdk.PacketHandler(0)

    def ping(self, i):
        return checked(self.packet.ping(self.port, i))

    def byte(self, i, addr):
        return checked(self.packet.read1ByteTxRx(self.port, i, addr))

    def word(self, i, addr):
        return checked(self.packet.read2ByteTxRx(self.port, i, addr))

    def ReadPos(self, i):
        pos = self.word(i, POSITION)
        if not 0 <= pos <= 4095:
            raise Fault(f"ID {i}: vị trí ngoài miền {pos}")
        return pos

    def WritePosEx(self, i, pos, speed, acc=50):
        data = list(struct.pack("<BHHH", acc, pos, 0, speed))
        checked(self.packet.writeTxRx(self.port, i, ACC, len(data), data))

    def enable(self, i, on):
        checked(self.packet.write1ByteTxRx(self.port, i, TORQUE, on))


class Arm:
    def __init__(self, bus):
        self.bus = bus
        self.ready = False

    def state(self, i):
        t = self.bus.byte(i, TORQUE)
        if t not in (0, 1):
            raise Fault(f"ID {i}: torque={t}")
        return self.bus.ReadPos(i), t

    def scan(self, end=6):
        self.ready = False
        seen, valid = set(), set()
        for i in range(1, end + 1):
            status = "không phản hồi"
            try:
                model = self.bus.ping(i)
                seen.add(i)
                status = f"online model={model}"
                pos, torque = self.state(i)
                print(f"ID {i:2}  {status}  {pos:4}  {pos*360/4096:6.1f}°  torque={torque}")
                if model == 777:
                    valid.add(i)
            except Fault as exc:
                print(f"ID {i:2}  {status}  {exc}")
        if seen == {1}:
            print("Chỉ thấy ID 1. Hãy cấu hình từng servo riêng lẻ thành ID 1–6 trước.")
        self.ready = set(IDS) <= valid
        if not self.ready:
            print("Chỉ đọc. Cần đủ ID 1–6, model 777 và dữ liệu hợp lệ.")
        return seen

    def command(self, i, key, step=50, speed=400, *, before_move=None):
        if not self.ready or i not in IDS or key not in ("+", "-", "t", "f"):
            raise Fault("Lệnh bị khóa")
        if not 1 <= step <= 100 or not 100 <= speed <= 500:
            raise Fault("Step hoặc speed sai")
        b = self.bus
        # Lock on any exception, including a lost acknowledgement. Never retry writes.
        self.ready = False
        if b.ping(i) != 777 or b.byte(i, MODE) != 0:
            raise Fault("Cần STS3215 ở chế độ vị trí (mode 0)")
        pos, torque = self.state(i)
        if key in ("+", "-"):
            if not torque:
                self.ready = True
                raise Fault(f"ID {i} đang thả. Chọn {i}, nhấn T rồi Enter để bật giữ.")
            lo, hi = b.word(i, 9), b.word(i, 11)
            if not 0 <= lo <= pos <= hi <= 4095 or lo == hi:
                raise Fault(f"Kiểm tra giới hạn servo {lo}..{hi}")
            pos = b.ReadPos(i)
            if not lo <= pos <= hi:
                raise Fault("Ngoài giới hạn servo")
            target = min(hi, max(lo, pos + (step if key == "+" else -step)))
            if target != pos:
                if before_move:
                    before_move(pos, target)
                b.WritePosEx(i, target, speed)
                if b.word(i, GOAL) != target:
                    raise Fault("Không xác nhận được đích")
            result = f"ID {i}: {pos} → đích {target}"
        else:
            on = int(key == "t")
            if on != torque:
                if on:
                    # Replace a stale target before enabling torque.
                    b.WritePosEx(i, pos, speed)
                    if b.word(i, GOAL) != pos or abs(b.ReadPos(i)-pos) > 3:
                        raise Fault("Đỡ và giữ yên khớp trước khi bật")
                b.enable(i, on)
                if b.byte(i, TORQUE) != on:
                    raise Fault("Không xác nhận được torque")
            result = f"ID {i}: torque={on}"
        self.ready = True
        return result
