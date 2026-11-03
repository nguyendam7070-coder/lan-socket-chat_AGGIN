** Nhấn tổ hợp phím **`Ctrl + Shift + V`** để mở chế độ xem Markdown trực quan!
# 💬 LAN Chat & File Sharing (TCP & UDP Socket Project)

Dự án môn **Mạng Máy Tính** — Ứng dụng Chat ngang hàng (Peer-to-Peer) và Chia sẻ File trên mạng LAN sử dụng **Python Native Socket API (`UDP` + `TCP`)**, kết hợp giao diện đồ họa **CustomTkinter (Dark Mode)** và giao diện dòng lệnh **Console CLI (`--cli`)**.

---

## 📚 MỤC LỤC TÀI LIỆU HƯỚNG DẪN CHO NHÓM (ĐỌC TRƯỚC KHI CODE)

Toàn bộ tài liệu hướng dẫn chi tiết đã được biên soạn sẵn trong thư mục [`docs/`](./docs/). Các thành viên hãy đọc theo thứ tự sau:

1. 📘 **[01_GIAI_THICH_DE_BAI.md](./docs/01_GIAI_THICH_DE_BAI.md)** — Giải thích chi tiết toàn bộ yêu cầu đề bài của thầy, tại sao dùng cả UDP lẫn TCP, mô hình 6 luồng và thang điểm Rubric 100 điểm.
2. 🛠️ **[02_CAI_DAT_VA_TAI_DU_AN.md](./docs/02_CAI_DAT_VA_TAI_DU_AN.md)** — Hướng dẫn tải dự án từ GitHub (`git clone`), tạo môi trường ảo `.venv`, cài thư viện `customtkinter` và mở tường lửa Windows.
3. 📅 **[03_QUY_TRINH_MOI_NGAY.md](./docs/03_QUY_TRINH_MOI_NGAY.md)** — Quy trình 3 bước **Trước khi code — Trong khi code — Sau khi code** mỗi ngày để không bao giờ bị xung đột Git.
4. 🧰 **[04_TONG_HOP_LENH_GIT.md](./docs/04_TONG_HOP_LENH_GIT.md)** — Bảng tra cứu nhanh tất cả các lệnh Git thường dùng và cách xử lý sự cố (hoàn tác file sửa nhầm, cất tạm code...).
5. 🧩 **[05_MO_HINH_VA_PHOI_HOP_ABC.md](./docs/05_MO_HINH_VA_PHOI_HOP_ABC.md)** — Giải thích kiến trúc kết nối giữa 3 thành viên **A - B - C**, mục tiêu/vai trò của từng người, phần nào được tự sửa, phần nào sửa phải báo cho nhau.
6. ✅ **[06_BANG_CHAM_CONG_CHUNG_VA_RIENG.md](./docs/06_BANG_CHAM_CONG_CHUNG_VA_RIENG.md)** — Bảng chấm công tiến độ chung của nhóm và bảng checklist công việc riêng cho từng thành viên A, B, C qua 4 tuần.

---

## 👥 PHÂN CÔNG VAI TRÒ 3 THÀNH VIÊN TRONG NHÓM

| Thành viên | File phụ trách chính | Mục tiêu & Vai trò cốt lõi | Lệnh tự chạy kiểm thử riêng |
| :--- | :--- | :--- | :--- |
| **👤 Thành viên A**<br>*(Network & Protocol)* | [`member_a_network.py`](./member_a_network.py) | • Phát/Nghe UDP Broadcast cổng `9999` (chu kỳ 3s).<br>• Mở cổng TCP Server đón kết nối mới.<br>• Đóng khung/Bóc tách gói tin `MSG`, `FILE`, `BYE` (`recv_exact` chống dính/xé gói) và lưu file vào `downloads/`. | `.\.venv\Scripts\python.exe member_a_network.py --name Quan --port 5001` |
| **👤 Thành viên B**<br>*(Core Logic & Session)* | [`member_b_logic.py`](./member_b_logic.py) | • Quản lý danh sách Online Peers, tự xóa người quá **10s** không phản hồi.<br>• Xử lý kết nối `/chat`, `/leave`, lưu lịch sử và đếm tin chưa đọc (`unread`).<br>• Tạo luồng gửi file ngầm (`FileSenderThread`) kèm tính `%` tiến độ. | `.\.venv\Scripts\python.exe member_b_logic.py` |
| **👤 Thành viên C**<br>*(GUI/CLI & Integration)* | [`member_c_gui.py`](./member_c_gui.py)<br>[`lanchat.py`](./lanchat.py) | • Giao diện đồ họa **CustomTkinter (Dark Mode)** + thanh `CTkProgressBar`.<br>• Giao diện **Console CLI (`--cli`)** chống vỡ dòng khi đang gõ bằng mã ANSI `\r\033[K`.<br>• Phân tích 7 câu lệnh `/` và chụp gói tin **Wireshark**. | `.\.venv\Scripts\python.exe member_c_gui.py` |
| **🤝 Dùng chung** | [`shared_models.py`](./shared_models.py) | • Chứa hằng số (`UDP_PORT = 9999`, `PEER_TIMEOUT = 10.0`) và class `Peer`, `ChatMessage`. | — |

---

## 🚀 HƯỚNG DẪN CHẠY NHANH (QUICK START)

### 1. Cài đặt lần đầu sau khi `git clone`
```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install customtkinter
```

### 2. Chạy ứng dụng (Mở 2–3 cửa sổ Terminal để chat thật với nhau trên 1 máy hoặc nhiều máy)
* **Chế độ Giao diện Đồ họa (GUI CustomTkinter - Mặc định):**
  ```powershell
  # Cửa sổ 1 (Quân - Cổng TCP 5001):
  .\.venv\Scripts\python.exe lanchat.py --name Quan --port 5001

  # Cửa sổ 2 (Minh - Cổng TCP 5002):
  .\.venv\Scripts\python.exe lanchat.py --name Minh --port 5002
  ```
* **Chế độ Giao diện Dòng lệnh (Console CLI chuẩn Mục 4.2 & 4.3 của thầy):**
  ```powershell
  .\.venv\Scripts\python.exe lanchat.py --name Quan --port 5001 --cli
  ```
* **Chế độ Giả lập (Mock Mode - Có sẵn 3 bạn ảo tự trả lời để test giao diện):**
  ```powershell
  .\.venv\Scripts\python.exe lanchat.py --name Quan --port 5001 --mock
  ```
