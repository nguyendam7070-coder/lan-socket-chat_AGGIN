# Hướng dẫn cài đặt & sử dụng LANMESS

## Tải về ứng dụng (Windows `.exe`)

Nếu bạn xem repo này trên GitHub (nhánh `main` chỉ chứa mã nguồn và tài liệu), hãy tải bản dựng sẵn tại mục **Releases**:
* Trang tải về: **https://github.com/nguyendam7070-coder/lan-socket-chat_AGGIN/releases**
* Chọn phiên bản mới nhất (Latest), sau đó tải một trong hai tệp trong phần **Assets**:
  * **`LANMESS_Setup.exe`** — Bộ cài đặt Windows hoàn chỉnh (khuyên dùng).
  * **`LANMESS.exe`** — Bản chạy trực tiếp (portable), không cần cài đặt.

*(Nếu bạn tải gói nộp bài đầy đủ có sẵn thư mục `app/`, các tệp `.exe` nằm ngay trong thư mục `app/`.)*

---

## 1. Cách cài đặt & Chạy nhanh (Bộ cài đặt Windows — Khuyên dùng)

Nếu chỉ muốn cài và dùng ngay (không cần cài Python):
1. Tải **`LANMESS_Setup.exe`** từ mục **Releases** (hoặc mở `app\LANMESS_Setup.exe` nếu có sẵn) rồi chạy tệp cài đặt.
   *(Nếu Windows SmartScreen hiện cảnh báo "Windows protected your PC", bấm **More info → Run anyway**).*
2. Ấn **Next → Install → Finish**.
3. Mở **LANMESS** từ Desktop hoặc Start Menu, nhập **Tên hiển thị** và **Cổng TCP** (mặc định `49152`).
   * Cấu hình & lịch sử chat lưu tại: `%LOCALAPPDATA%\LANMESS`
   * File nhận được lưu tại: `Downloads\LANMESS`
   * Gỡ cài đặt qua **Windows Settings → Apps → Installed apps → LANMESS → Uninstall**.

---

## 2. Chạy trực tiếp không cần cài đặt (`LANMESS.exe`)

Nếu muốn chạy nhanh để thử nghiệm mà không cần cài đặt vào máy:
1. Tải **`LANMESS.exe`** từ mục **Releases** (hoặc mở `app\LANMESS.exe` nếu có sẵn) rồi bấm đúp để chạy thẳng.
2. Nhập **Tên hiển thị** và **Cổng TCP** ở lần mở đầu tiên (nếu chạy 2 cửa sổ trên cùng máy thì chọn cổng khác).
   * Cấu hình, lịch sử chat và file vẫn lưu tại `%LOCALAPPDATA%\LANMESS` và `Downloads\LANMESS`.

---

## 3. Cách cài đặt & Chạy từ mã nguồn (Python)

### Yêu cầu
* **Python 3.10+**

### Cài đặt thư viện
```powershell
cd sources
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

### Chạy ứng dụng
* **Giao diện Đồ họa (GUI — mặc định):**
  ```powershell
  # Cửa sổ / Máy 1 (Tên 1 - Cổng TCP 49152)
  .\.venv\Scripts\python.exe main.py --name ten_1 --port 49152

  # Cửa sổ / Máy 2 (Tên 2 - Cổng TCP 49153)
  .\.venv\Scripts\python.exe main.py --name ten_2 --port 49153
  ```
* **Giao diện Dòng lệnh (Console CLI):**
  ```powershell
  .\.venv\Scripts\python.exe main.py --name ten --port 49152 --cli
  ```
---

## 4. Các lệnh hỗ trợ trong ứng dụng
| Lệnh | Mô tả |
| :--- | :--- |
| `/list` | Hiển thị danh sách bạn bè đang online |
| `/chat <tên\|STT>` | Mở cuộc trò chuyện TCP với người dùng được chọn |
| `/send <đường_dẫn>` | Gửi file tới đối tác đang chat |
| `/leave` | Rời khỏi cuộc trò chuyện hiện tại |
| `/status <online\|away>` | Đổi trạng thái hiển thị (phát qua UDP) |
| `/help` | Xem danh sách các lệnh hỗ trợ |
| `/quit` | Thoát chương trình |

---

## 5. Lưu ý
1. Khi thử nghiệm qua mạng LAN/Wi-Fi, hai máy cần kết nối **cùng mạng LAN/Wi-Fi** (không bị router bật *AP/Client Isolation* chặn gói UDP Broadcast cổng `9999`).
2. Nếu chạy từ mã nguồn (`python.exe`), cần cho phép `python.exe` qua **Windows Firewall** để nhận UDP `9999` và kết nối TCP (`49152`, `49153`...).
3. Nên chọn TCP port trong dải **`49152–65535`** để tránh xung đột cổng với các phần mềm đã đăng ký trước.
