** Nhấn tổ hợp phím **`Ctrl + Shift + V`** để mở chế độ xem Markdown trực quan!
# 🧩 TÀI LIỆU 05: MÔ HÌNH HOẠT ĐỘNG DỰ ÁN & QUY TẮC PHỐI HỢP A - B - C
*(Giải thích mục tiêu, vai trò từng người, cách 3 file kết nối với nhau, và quy tắc khi chỉnh sửa code)*

---

## 1. BỨC TRANH KIẾN TRÚC: 3 PHẦN KẾT NỐI VỚI NHAU NHƯ THẾ NÀO?

Dự án của chúng ta được chia thành **3 tầng độc lập** (giống như một công ty có 3 phòng ban phối hợp nhịp nhàng):

```text
+-----------------------------------------------------------------------------+
| 👤 THÀNH VIÊN C: PHÒNG GIAO DIỆN & TIẾP KHÁCH (member_c_gui.py)             |
|   - Hiển thị cửa sổ CustomTkinter (Dark Mode) hoặc màn hình Console (--cli) |
|   - Nhận thao tác chuột và bàn phím của người dùng (/list, /chat, /send...) |
+-----------------------------------------------------------------------------+
                    |                                     ^
       (1) Gọi hàm của B khi                   (4) B gọi ui_callbacks của C
       người dùng bấm nút/gõ lệnh              để vẽ tin nhắn / thanh % lên màn hình
                    v                                     |
+-----------------------------------------------------------------------------+
| 👤 THÀNH VIÊN B: BỘ NÃO LOGIC & QUẢN LÝ PHIÊN (member_b_logic.py)           |
|   - Lưu danh sách Online Peers, tự động xóa người im lặng quá 10 giây       |
|   - Quản lý đang chat với ai, lịch sử tin nhắn, đếm tin chưa đọc (unread)   |
|   - Tạo luồng riêng (FileSenderThread) khi người dùng bấm gửi file          |
+-----------------------------------------------------------------------------+
                    |                                     ^
       (2) Gọi hàm của A để phát               (3) A gọi callbacks của B khi
       UDP, đóng gói MSG/FILE/BYE              nhận được gói tin từ dây mạng
                    v                                     |
+-----------------------------------------------------------------------------+
| 👤 THÀNH VIÊN A: PHÒNG VẬN CHUYỂN & GIAO THỨC MẠNG (member_a_network.py)    |
|   - Phát loa UDP mỗi 3 giây và nghe cổng UDP 9999                           |
|   - Mở cổng TCP chờ bạn bè kết nối tới                                      |
|   - Đọc chính xác từng byte (recv_exact) chống dính gói / xé gói            |
|   - Lưu file nhận được vào thư mục downloads/                               |
+-----------------------------------------------------------------------------+
```

---

## 2. MỤC TIÊU, MỤC ĐÍCH & QUY TẮC SỬA CODE CỦA TỪNG THÀNH VIÊN

---

### 👤 THÀNH VIÊN A — CHUYÊN GIA MẠNG & GIAO THỨC (`member_a_network.py`)

* **Mục tiêu & Mục đích:**
  * Đảm bảo máy tính có thể gửi và nhận dữ liệu qua mạng LAN bằng cả 2 giao thức **UDP** (nhanh, phát quảng bá cổng 9999) và **TCP** (tin cậy, truyền tin nhắn và file).
  * Giải quyết bài toán khó nhất của tầng TCP: **Đóng khung bản tin (Message Framing)** bằng `recv_exact()` và `recv_until_pipe()` để không bao giờ bị dính 2 tin nhắn vào nhau hoặc bị cắt cụt dữ liệu khi truyền file lớn.
* **Vùng Tự Do Sửa Đổi (KHÔNG CẦN BÁO AI):**
  * Thêm các hàm phụ trợ riêng trong `member_a_network.py` (ví dụ: hàm in log mạng, hàm kiểm tra gói tin hợp lệ, hàm lọc IP, tối ưu vòng lặp đọc/ghi file).
  * Thay đổi cách lấy địa chỉ IP mạng LAN (`get_all_local_ips`).
  * Chỉnh sửa đoạn code test dưới khối `if __name__ == "__main__":` ở cuối file để tự kiểm thử.
* **Vùng "Hợp Đồng" (NẾU SỬA PHẢI BÁO CHO BẠN B):**
  1. **Tên Class và Hàm khởi tạo:** `NetworkEngine(my_name, my_tcp_port, callbacks, udp_port)`
  2. **Các hàm mà B đang gọi trực tiếp từ A:**
     * `engine.start()`, `engine.stop()`, `engine.broadcast_now()`
     * `engine.start_receiver_thread(sock, peer_ip, peer_name, peer_tcp_port)`
     * `pack_peer_handshake(my_name, my_tcp_port)`
     * `pack_chat_message(text)`
     * `pack_file_header(filename, file_size)`
     * `pack_bye_message()`
  3. **Các khóa trong từ điển `callbacks` mà A gọi sang B:**
     * `on_peer_hello(name, sender_ip, tcp_port, status)`
     * `on_peer_bye_udp(name, sender_ip, tcp_port)`
     * `on_incoming_connection(sock, peer_name, peer_ip, peer_tcp_port)`
     * `on_message_received(peer_id, sender_label, text, sock)`
     * `on_peer_bye_tcp(peer_id, peer_name)`
     * `on_peer_disconnected(peer_id, peer_name)`
     * `on_file_progress(direction, filename, total_size, pct, done)`
     * `on_file_complete(sender_name, final_path, total_size)`
     * `on_file_error(error_msg)`

---

### 👤 THÀNH VIÊN B — CHUYÊN GIA LOGIC & QUẢN LÝ PHIÊN (`member_b_logic.py`)

* **Mục tiêu & Mục đích:**
  * Đóng vai trò "Bộ não điều phối" giữ cho dữ liệu của ứng dụng luôn chính xác khi có nhiều luồng chạy cùng lúc (bảo vệ bằng `self.lock = threading.RLock()`).
  * Quản lý danh sách bạn bè Online (xóa người im lặng quá 10 giây), quản lý việc chuyển đổi người chat (`/chat`), lưu trữ tin nhắn chờ và tăng bộ đếm **`unread`** khi có người thứ 3 nhắn tới, đồng thời điều khiển luồng gửi file ngầm (`_file_sender_worker`).
* **Vùng Tự Do Sửa Đổi (KHÔNG CẦN BÁO AI):**
  * Thêm các hàm xử lý logic nội bộ trong `member_b_logic.py` (ví dụ: tìm kiếm bạn bè thông minh hơn, lưu lịch sử chat ra file `.txt`, kiểm tra điều kiện file trước khi gửi...).
  * Tối ưu hóa cách khóa luồng (`self.lock`) hoặc cách quản lý bộ nhớ.
  * Chỉnh sửa kịch bản kiểm thử tự động dưới khối `if __name__ == "__main__":` ở cuối file.
* **Vùng "Hợp Đồng" (NẾU SỬA PHẢI BÁO CHO BẠN C HOẶC A):**
  1. **Tên Class:** `ChatController(my_name, my_tcp_port, ui_callbacks)`
  2. **Các hàm mà Giao diện của C đang gọi trực tiếp từ B:**
     * `controller.start()`, `controller.shutdown()`
     * `controller.get_online_peers_list()`
     * `controller.get_unread_count(peer_id)`
     * `controller.get_current_partner()`
     * `controller.change_status(new_status)`
     * `controller.start_chat_with(target_name_or_number)`
     * `controller.send_chat_message(text)`
     * `controller.leave_current_chat()`
     * `controller.send_file(filepath)`
  3. **Các khóa trong `ui_callbacks` mà B gọi sang C:**
     * `on_system_notice(notice_str)`
     * `on_chat_message(sender_name, text, is_me)`
     * `on_peers_updated(peers_list)`
     * `on_partner_changed(partner_peer_or_none, history_list)`
     * `on_file_progress(direction, filename, total_size, pct, done)`

---

### 👤 THÀNH VIÊN C — CHUYÊN GIA GIAO DIỆN GUI/CLI & KIỂM THỬ (`member_c_gui.py`)

* **Mục tiêu & Mục đích:**
  * Mang lại trải nghiệm trực quan, hiện đại cho người dùng thông qua cửa sổ đồ họa **CustomTkinter (Dark Mode)** VÀ chế độ màn hình đen **Console (`--cli`)** giữ nguyên chữ đang gõ bằng mã ANSI `\r\033[K` (đạt trọn 15% điểm UI của thầy).
  * Phân tích chính xác 7 câu lệnh `/list`, `/chat`, `/send`, `/leave`, `/status`, `/help`, `/quit`.
  * Phụ trách kiểm thử tích hợp toàn hệ thống và bắt gói tin **Wireshark** cho báo cáo.
* **Vùng Tự Do Sửa Đổi (KHÔNG CẦN BÁO AI):**
  * Thay đổi toàn bộ thiết kế giao diện trong `LanChatGUI`: màu sắc, bố cục khung, cỡ chữ, thêm biểu tượng (icon/emoji), thêm hiệu ứng, chỉnh thanh tiến trình `CTkProgressBar`.
  * Cải tiến giao diện dòng lệnh trong `ConsoleCLI` hoặc nâng cấp `MockController` để có nhiều kịch bản test giả lập thú vị hơn.
* **Vùng "Hợp Đồng" (NẾU SỬA PHẢI BÁO CHO BẠN B):**
  * Khi C muốn tạo thêm một nút bấm chức năng mới mà trong `ChatController` của B chưa có hàm xử lý (ví dụ: nút *"Xóa lịch sử trò chuyện"* hoặc *"Gửi hàng loạt cho tất cả mọi người"*), C hãy nhắn cho B để B viết thêm hàm tương ứng trong `ChatController`.

---

## 3. TÌNH HUỐNG MẪU: KHI MUỐN THÊM TÍNH NĂNG MỚI THÌ 3 NGƯỜI PHỐI HỢP THẾ NÀO?

**Ví dụ:** Nhóm muốn tự làm thêm tính năng **"Bấm nút Rung màn hình (Buzz/Nudge) bạn đang chat"** để gây ấn tượng với thầy khi Demo:
1. **Bạn A (`member_a_network.py`):** Thêm hàm đóng gói `pack_buzz_message()` tạo chuỗi byte `b"BUZZ|"` và trong `_tcp_receiver_loop` thêm nhánh `elif frame_type == "BUZZ":` gọi `self.callbacks["on_buzz_received"](peer_name)`.
2. **Bạn B (`member_b_logic.py`):** Thêm hàm `send_buzz()` gửi gói `pack_buzz_message()` qua socket đang chat; và khi nhận `on_buzz_received` thì báo lên UI: `self._notify_ui(f"[*] 🔔 {peer_name} vừa gửi tín hiệu BUZZ cho bạn!")`.
3. **Bạn C (`member_c_gui.py`):** Thêm nút bấm **`🔔 Buzz`** cạnh nút `Send` (hoặc lệnh `/buzz`), khi bấm vào thì gọi `self.controller.send_buzz()`.
$\rightarrow$ Chỉ mất 10 phút phối hợp theo đúng chuỗi **A $\leftrightarrow$ B $\leftrightarrow$ C** là có ngay một tính năng mới hoàn chỉnh!
