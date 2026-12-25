# SO-ARM101 Manual Control

Điều khiển 6 servo STS3215 bằng bàn phím trên Windows. Chọn cổng COM theo số thực của cổng. Chương trình kết nối ở 1 Mbps và quét ID 1–6 trước khi mở bảng điều khiển.

## Cài đặt

Cài Python 3.10 trở lên (đã dùng Python 3.12 trên Windows). Mở PowerShell tại thư mục chứa mã nguồn và chạy một lần.

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --no-cache-dir -r requirements.txt
```

Nếu máy không có lệnh `py`, thay `py -3` bằng `python` nếu đã có Python trong PATH.

## Kết nối

1. Xem số COM trong Device Manager và đóng ứng dụng đang giữ cổng.
2. Nhấp đúp **StartJogManual.cmd**. Nhập **8** hoặc **COM8** rồi nhấn Enter để mở COM8. Nếu mở cổng thất bại, cửa sổ giữ thông báo để bạn đọc và nhập lại. Nhập Q rồi Enter để thoát.
3. Kiểm tra kết quả quét. Chương trình khóa ghi khi chưa đọc đủ 6 ID hợp lệ với model 777. Đỡ tay robot và kiểm tra khoảng trống trước khi nhấn Enter để vào bảng điều khiển.

**Thoát bằng Q vẫn giữ nguyên trạng thái torque.** Chưa kiểm chứng chuyển động thực tế của bản này. Tên khớp dựa trên thứ tự SO-101 thông dụng. Góc hiển thị chưa hiệu chuẩn cơ khí.

## Điều khiển

| Phím | Thao tác |
|---|---|
| ↑ / ↓ hoặc 1–6 | Chọn dòng tô xanh |
| T rồi Enter / F rồi Enter | Bật giữ / thả lực khớp đang chọn. Esc hủy xác nhận |
| ← / → | Giảm / tăng 50 tick (~4,39°) ngay khi nhấn |
| Space / Shift + Space | Gắp / nhả từng bước 20 tick ở ID 6, giữ nguyên dòng chọn |
| G | Đảo chiều gắp/nhả trong phiên, không gửi lệnh tới servo |
| R / Q | Quét lại 1–6 / thoát giữ nguyên torque |

Tốc độ cố định 400, Acc 50. Từng khớp phải bật giữ trước. Muốn dùng kẹp, chọn 6 rồi T và Enter một lần nếu đang THẢ. Mặc định gắp giảm tick, nhả tăng tick. Để kiểm tra chiều, khi ID 6 đang THẢ và không tải, nhẹ nhàng khép kẹp bằng tay và xem số tick. Nếu tăng, nhấn G trước khi điều khiển. Không ép kẹp khi gặp vật cản. Khi thử lần đầu có thể chạy với --step 5 để giảm bước cả tay và kẹp.

Bảng đọc phím bằng [KEY_EVENT_RECORD của Windows](https://learn.microsoft.com/en-us/windows/console/key-event-record-str). Chạy StartJogManual.cmd trong cửa sổ console Windows. Nhấn giữ Shift trước khi nhấn Space. Không giữ phím để chạy liên tục. Chờ khớp dừng trước bước kế tiếp.

Đỡ tay trước khi thay đổi torque. Bật giữ đặt đích tại vị trí vừa đọc để giảm nguy cơ giật. Khớp vẫn có thể dịch chuyển. Thoát không dừng khẩn. Giữ vùng chuyển động trống, chuẩn bị ngắt nguồn và đỡ tải. Giới hạn điện tử không ngăn tự va chạm hoặc kẹp tay. Mất phản hồi sau ghi có thể nghĩa là lệnh đã chạy. Kiểm tra thực tế trước khi thử lại.

* Nếu chỉ thấy ID 1, kiểm tra nguồn và gán ID riêng khi chỉ nối từng servo. Tool không thay đổi ID hay EEPROM. Không dùng khi nghi trùng ID.

## Kiểm thử

Chạy kiểm thử mô phỏng không cần robot hoặc chỉ quét cổng thật bằng lệnh thứ hai. Thay COM8 bằng cổng của bạn.

```powershell
.\.venv\Scripts\python.exe -m unittest discover
.\.venv\Scripts\python.exe jog.py --port COM8 --scan
```
