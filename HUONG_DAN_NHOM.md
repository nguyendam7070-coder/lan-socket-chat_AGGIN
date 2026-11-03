# HƯỚNG DẪN LÀM VIỆC NHÓM 3 NGƯỜI TRÊN VS CODE
**Dự án:** LAN Chat & File Sharing (TCP & UDP Sockets)

> **Mẹo đọc file này đẹp nhất trên VS Code:** Nhấn tổ hợp phím **`Ctrl + Shift + V`** để mở chế độ xem Markdown trực quan!

---

## 1. BẢN ĐỒ CÁC FILE TRONG DỰ ÁN (AI LÀM FILE NÀO?)

Dự án đã được chia sẵn thành **5 file độc lập** để 3 thành viên làm việc song song mà không bao giờ đụng code của nhau:

| Tên File | Người phụ trách | Nhiệm vụ chính | Cách chạy thử riêng (Chỉ cần bấm Run hoặc gõ lệnh) |
| :--- | :--- | :--- | :--- |
| [shared_models.py](file:///d:/MMT/SOCKET/shared_models.py) | **Cả nhóm dùng chung** | Chứa hằng số (`UDP_PORT = 9999`, `PEER_TIMEOUT = 10s`), class `Peer`, `ChatMessage`. | Không cần sửa. |
| [member_a_network.py](file:///d:/MMT/SOCKET/member_a_network.py) | **👤 Thành viên A**<br>*(Mạng & Giao thức)* | Phát/Nghe loa UDP cổng `9999`, Mở cổng TCP nhận kết nối, đóng gói/mổ xẻ `MSG`, `FILE`, `BYE` (`recv_exact`). | `.\.venv\Scripts\python.exe member_a_network.py --name Quan --port 5001` |
| [member_b_logic.py](file:///d:/MMT/SOCKET/member_b_logic.py) | **👤 Thành viên B**<br>*(Logic & Quản lý Phiên)* | Quản lý danh sách Online, xóa người im lặng quá 10s, kết nối `/chat`, đếm tin nhắn `unread`, luồng gửi file `FileSender`. | `.\.venv\Scripts\python.exe member_b_logic.py` |
| [member_c_gui.py](file:///d:/MMT/SOCKET/member_c_gui.py) | **👤 Thành viên C**<br>*(Giao diện GUI & CLI)* | Cửa sổ **CustomTkinter** (Dark Mode), xử lý 7 lệnh `/list`, `/chat`, `/send`..., thanh `% Progress Bar`, chế độ `--cli`. | `.\.venv\Scripts\python.exe member_c_gui.py` *(Chạy với 3 bạn ảo tự trả lời!)* |
| [lanchat.py](file:///d:/MMT/SOCKET/lanchat.py) | **File ghép tổng** | Ghép code của cả A + B + C thành ứng dụng hoàn chỉnh. | Xem mục 2 bên dưới! |

---

## 2. CÁCH CHẠY THỬ 3 NGƯỜI CHAT VỚI NHAU TRÊN CÙNG 1 MÁY TÍNH

Nhờ đã bật tùy chọn `SO_REUSEADDR` và phát Broadcast tới `127.255.255.255` theo đúng Mục 9 của đề bài, mỗi bạn ở nhà chỉ cần **1 chiếc laptop** cũng mở được 3 cửa sổ chat với nhau!

### Cách mở 3 cửa sổ trên VS Code:
Mở **Terminal** trong VS Code (`` Ctrl + ` ``), bấm dấu **`+`** (hoặc biểu tượng **Split Terminal `[|]`**) để tạo 3 cửa sổ Terminal và chạy 3 lệnh sau:

* **Cửa sổ 1 (Quân - Cổng TCP 5001):**
  ```powershell
  .\.venv\Scripts\python.exe lanchat.py --name Quan --port 5001
  ```
* **Cửa sổ 2 (Minh - Cổng TCP 5002):**
  ```powershell
  .\.venv\Scripts\python.exe lanchat.py --name Minh --port 5002
  ```
* **Cửa sổ 3 (Huy - Cổng TCP 5003):**
  ```powershell
  .\.venv\Scripts\python.exe lanchat.py --name Huy --port 5003
  ```

> **Lưu ý:** Nếu thầy muốn xem chế độ màn hình đen Console (chuẩn Mục 4.2 & 4.3 trong PDF), chỉ cần thêm `--cli` vào cuối lệnh:
> ```powershell
> .\.venv\Scripts\python.exe lanchat.py --name Quan --port 5001 --cli
> ```

---

## 3. LỘ TRÌNH HỌC & HIỂU CODE TRONG 4 TUẦN (NHẸ NHÀNG ~4 TIẾNG/TUẦN)

Vì bộ khung code đã hoạt động hoàn chỉnh và có chú thích tiếng Việt từng dòng, nhiệm vụ của 3 bạn trong 4 tuần là **vừa đọc hiểu, vừa tự tay tùy chỉnh/thử nghiệm theo từng cột mốc**:

### 📅 Tuần 1: Hiểu UDP Discovery & Khung Giao diện (Milestone 1 & 2)
* **Bạn A:** Mở [member_a_network.py](file:///d:/MMT/SOCKET/member_a_network.py), đọc hiểu 2 hàm `_udp_broadcaster_loop` và `_udp_listener_loop`. Thử đổi `BROADCAST_INTERVAL` hoặc in gói tin `HELLO|...` ra màn hình để thấy cứ 3 giây nó phát 1 lần.
* **Bạn B:** Mở [member_b_logic.py](file:///d:/MMT/SOCKET/member_b_logic.py), đọc hiểu hàm `on_peer_hello` và `_timeout_cleaner_loop`. Giải thích được cho nhóm: *Tại sao phải dùng `with self.lock:` khi thêm/xóa bạn bè trong `self.peers`?*
* **Bạn C:** Mở [member_c_gui.py](file:///d:/MMT/SOCKET/member_c_gui.py), chạy thử `.\.venv\Scripts\python.exe member_c_gui.py`, đọc hiểu hàm `_build_layout` và `handle_command_or_text` (xử lý lệnh `/list`, `/status`, `/help`, `/quit`).

### 📅 Tuần 2: Hiểu TCP Framing (Chống dính/xé gói) & Chat Đa Phiên (Milestone 3)
* **Bạn A:** Đọc kỹ 2 hàm `recv_exact` và `recv_until_pipe` ở đầu file [member_a_network.py](file:///d:/MMT/SOCKET/member_a_network.py). Hiểu tại sao phải dùng `len(text.encode('utf-8'))` thay vì `len(text)` khi gửi tiếng Việt có dấu.
* **Bạn B:** Đọc hiểu hàm `start_chat_with` và `on_message_received` trong [member_b_logic.py](file:///d:/MMT/SOCKET/member_b_logic.py). Thực hành kịch bản: Quân đang chat với Minh, Huy nhắn 2 tin cho Quân $\rightarrow$ thấy báo `(2 unread)` $\rightarrow$ Quân bấm sang tên Huy để đọc.
* **Bạn C:** Đọc hiểu hàm `refresh_peer_sidebar` (cách vẽ chấm xanh `🟢`, chấm vàng `🟡` và chuông báo `🔔(2)`).

### 📅 Tuần 3: Hiểu Truyền File Đa Luồng & Chế độ Console `--cli` (Milestone 4)
* **Bạn A:** Đọc hiểu hàm `_receive_file_payload` trong [member_a_network.py](file:///d:/MMT/SOCKET/member_a_network.py): Tại sao lại lưu vào file tạm `.part` trước rồi mới đổi tên sang file thật? (Để nếu đứt mạng giữa chừng thì xóa file `.part` theo đúng yêu cầu Mục 5.3 của thầy!).
* **Bạn B:** Đọc hiểu hàm `send_file` và `_file_sender_worker` trong [member_b_logic.py](file:///d:/MMT/SOCKET/member_b_logic.py): Tại sao gửi file lại mở 1 kết nối TCP phụ trên luồng riêng? (Để không làm nghẽn tin nhắn chat đang gửi!).
* **Bạn C:** Đọc hiểu hàm `update_file_progress` (cập nhật thanh `CTkProgressBar`) và class `ConsoleCLI` (cách dùng `\r\033[K` xóa dòng đang gõ dở rồi vẽ lại khi chạy `--cli`).

### 📅 Tuần 4: Bắt gói tin Wireshark, Viết Báo cáo & Tập Demo (Milestone 5)
Để lấy trọn điểm Mục 7.3 (*Wireshark screenshots showing UDP broadcast packets and TCP three-way handshake*):
1. Tải và mở phần mềm **Wireshark** (chọn card mạng **Adapter for loopback traffic capture** nếu chạy trên 1 máy, hoặc chọn card **Wi-Fi** nếu chạy trên 2 máy).
2. **Chụp ảnh 1 (UDP Broadcast):** Trên thanh lọc (Filter) của Wireshark, gõ:
   ```text
   udp.port == 9999
   ```
   $\rightarrow$ Bấm vào 1 gói tin sẽ thấy rõ dòng chữ `HELLO|Quan|5001|online` ở khung dưới cùng! Chụp màn hình lại đưa vào Báo cáo.
3. **Chụp ảnh 2 (TCP Three-Way Handshake & Framing):** Trên thanh lọc của Wireshark, gõ:
   ```text
   tcp.port == 5001 or tcp.port == 5002
   ```
   $\rightarrow$ Khi Quân bấm chat với Minh, bạn sẽ thấy 3 dòng đầu tiên màu xám là `[SYN]`, `[SYN, ACK]`, `[ACK]` (bắt tay 3 bước của TCP), ngay bên dưới là các gói `[PSH, ACK]` chứa `PEER|...` và `MSG|...`! Chụp màn hình lại đưa vào Báo cáo.
