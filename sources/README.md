# LANMESS — LAN Chat & File Sharing (TCP & UDP Sockets)

Ứng dụng chat ngang hàng (Peer-to-Peer) và chia sẻ file trong mạng LAN sử dụng **Python Native Socket API (`UDP` + `TCP`)**, hỗ trợ cả **Giao diện Đồ họa (GUI - CustomTkinter)** và **Giao diện Dòng lệnh (Console CLI)**.

---

## 1. Cấu trúc thư mục mã nguồn

```text
sources/
├── main.py                  # Điểm khởi chạy chính (hỗ trợ GUI và --cli)
├── shared_models.py         # Lớp dùng chung (Peer, ChatMessage) & hằng số
├── requirements.txt         # Danh sách thư viện Python cần cài đặt
├── core_common/             # Hằng số, model, tiện ích xử lý chuỗi/emoji
├── peer_discovery/          # Khám phá bạn bè qua UDP Broadcast (cổng 9999)
├── network_framing/         # Đóng khung & phân tích gói tin TCP (MSG/FILE/BYE)
├── tcp_transport/           # TCP Server, TCP Client, xử lý kết nối từng peer
├── file_transfer/           # Gửi & nhận file đa luồng, lưu vào downloads/
├── chat_management/         # Quản lý phiên chat, lịch sử & đếm tin chưa đọc
├── command_handler/         # Bộ phân tích & thực thi lệnh (/list, /chat, /send...)
├── ui_cli/                  # Giao diện dòng lệnh (--cli) với ANSI chống vỡ dòng
└── ui_gui/                  # Giao diện đồ họa CustomTkinter + assets/icons
```

---

## 2. Yêu cầu môi trường & Cài đặt

* **Python**: 3.10 trở lên (khuyến nghị tạo môi trường ảo `.venv`).
* **Hệ điều hành**: Windows 10/11 (hoặc Linux/macOS với Python + Tk).

### Các bước cài đặt
```powershell
# 1. Tạo và kích hoạt môi trường ảo (tùy chọn)
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# 2. Cài đặt thư viện phụ thuộc
pip install -r requirements.txt
```

Thư viện sử dụng trong `requirements.txt`:
* `customtkinter`: Giao diện đồ họa hiện đại (Light/Dark theme).
* `pillow`: Xử lý ảnh, GIF động và bộ biểu tượng Twemoji.
* `opencv-python-headless`: Đọc frame và dựng thumbnail/phát video inline.

---

## 3. Hướng dẫn chạy ứng dụng

### Chạy chế độ Giao diện Đồ họa (GUI - mặc định)
```powershell
# Máy 1 (ví dụ tên Quan, cổng TCP 5001)
python main.py --name Quan --port 5001

# Máy 2 (ví dụ tên Minh, cổng TCP 5002)
python main.py --name Minh --port 5002
```
*(Nếu chạy không truyền `--name` hoặc `--port`, ứng dụng sẽ mở hộp thoại/màn hình nhập thông tin hoặc dùng cấu hình mặc định).*

### Chạy chế độ Giao diện Dòng lệnh (Console CLI)
```powershell
python main.py --name Quan --port 5001 --cli
```

### Lưu ý khi chạy trên 2 máy tính qua LAN / Wi-Fi
1. Hai máy phải kết nối **cùng mạng LAN/Wi-Fi** (không bị router bật *AP/Client Isolation* chặn gói UDP Broadcast).
2. **Mở Windows Firewall** cho `python.exe` (cả *Private* và *Public* nếu cần) để nhận gói **UDP cổng `9999`** và kết nối **TCP cổng `5001`, `5002`...**
3. Nếu thử nghiệm nhiều cửa sổ trên **cùng 1 máy**, chạy mỗi cửa sổ với `--port` khác nhau (ví dụ `5001`, `5002`).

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
