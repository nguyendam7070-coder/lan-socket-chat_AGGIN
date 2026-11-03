** Nhấn tổ hợp phím **`Ctrl + Shift + V`** để mở chế độ xem Markdown trực quan!
# ✅ TÀI LIỆU 06: BẢNG CHẤM CÔNG CHUNG CỦA NHÓM & RIÊNG TỪNG THÀNH VIÊN
*(Cách dùng: Khi hoàn thành mục nào, bạn chỉ cần sửa `[ ]` thành `[x]` rồi đẩy lên GitHub. Trên trang web GitHub, các ô `[x]` sẽ hiển thị thành các ô tích màu xanh cực kỳ trực quan!)*

---

# 📊 PHẦN 1: BẢNG CHẤM CÔNG & TIẾN ĐỘ CHUNG CỦA CẢ NHÓM (MASTER RUBRIC TRACKER)

Bảng này đối chiếu trực tiếp với **Thang điểm 100 điểm (Mục 8 - Grading Rubric)** và **5 Cột mốc (Mục 6 - Milestones)** trong đề bài của thầy:

### Tuần 1: Khởi động & Phát hiện Bạn bè qua UDP (Milestone 1 & 2 — 15% Điểm)
- [x] **M1.1:** Khởi tạo kho chứa GitHub, cấu trúc 3 module độc lập A, B, C và môi trường `.venv`.
- [ ] **M1.2:** Mở 2 cửa sổ terminal trên cùng 1 máy tính (`--port 5001`, `--port 5002`) tự động tìm thấy nhau qua UDP cổng `9999`.
- [ ] **M1.3:** Lệnh `/list` và cột bên trái trên GUI hiển thị đúng STT, Tên, Địa chỉ IP, Cổng TCP và Trạng thái (`online`/`away`).
- [ ] **M1.4:** Đổi trạng thái bằng lệnh `/status <online|away>` hoặc nút gạt trên GUI $\rightarrow$ các máy khác cập nhật ngay trong vòng 3 giây.
- [ ] **M1.5:** Tắt 1 cửa sổ ứng dụng $\rightarrow$ sau đúng **10 giây** (timeout), các máy còn lại tự động xóa người đó khỏi danh sách Online và in thông báo `went offline`.

### Tuần 2: Đóng khung Gói tin (Framing) & Chat TCP Đa Phiên (Milestone 3 — 30% Điểm)
- [ ] **M2.1:** Đóng gói và giải mã chuẩn xác các bản tin `MSG|<length>|<utf-8 text>` và `BYE|` (hàm `recv_exact` chống dính gói/xé gói).
- [ ] **M2.2:** Hai người dùng mở kết nối TCP bằng lệnh `/chat <name|number>` (hoặc click chuột trên GUI) và nhắn tin tiếng Việt có dấu qua lại thời gian thực.
- [ ] **M2.3:** Khi đang chat với người A mà người B nhắn tin tới $\rightarrow$ lưu tin nhắn của B vào hộp thư chờ, tăng bộ đếm **`unread`** và hiện thông báo `[*] New message from B (1 unread)`.
- [ ] **M2.4:** Khi chuyển sang chat với người B (`/chat B`) $\rightarrow$ hiển thị `[*] Switched to B — N unread:` kèm toàn bộ các tin nhắn chưa đọc và đưa `unread` về 0.
- [ ] **M2.5:** Lệnh `/leave` đóng cuộc trò chuyện hiện tại lịch sự và đưa người dùng về màn hình chính.

### Tuần 3: Truyền File Đa Luồng & Giao Diện Không Vỡ Dòng (Milestone 4 — 30% Điểm)
- [ ] **M3.1:** Gửi file bằng lệnh `/send <file>` hoặc nút **`📎 Send File`** trên GUI; file nhận được lưu nguyên vẹn 100% vào thư mục `downloads/`.
- [ ] **M3.2:** Hiển thị phần trăm tiến độ truyền file (`0% ... 100% Done.`) trên cả thanh `CTkProgressBar` (GUI) và dòng thông báo (Console).
- [ ] **M3.3:** Truyền file chạy trên luồng riêng (`FileSender thread`) $\rightarrow$ trong lúc gửi file nặng (20MB–100MB), hai bên vẫn nhắn tin chat qua lại bình thường không bị khựng.
- [ ] **M3.4:** Ở chế độ Console (`--cli`), khi người dùng đang gõ dở chữ trên dòng lệnh mà có tin nhắn đến, chữ đang gõ vẫn được bảo toàn nguyên vẹn nhờ mã ANSI `\r\033[K`.

### Tuần 4: Bắt Lỗi Thực Tế, Chụp Wireshark, Báo Cáo & Live Demo (Milestone 5 — 25% Điểm)
- [ ] **M4.1:** Khi bạn chat tắt đột ngột (`Ctrl+C`), chương trình báo mất kết nối và quay về màn hình chính mà không bị văng lỗi đỏ (crash).
- [ ] **M4.2:** Khi đang truyền file mà bị ngắt mạng giữa chừng $\rightarrow$ hiện thông báo lỗi và **tự động xóa file `.part` bị tải dở dang**.
- [ ] **M4.3:** Chụp đủ **2 ảnh màn hình Wireshark** có giải thích: (1) Gói tin UDP Broadcast cổng `9999` và (2) Quá trình bắt tay 3 bước TCP (`SYN`, `SYN-ACK`, `ACK`) + gói `MSG`.
- [ ] **M4.4:** Hoàn thiện file Báo cáo kỹ thuật (5–10 trang) và chạy thử kịch bản **Live Demo 10 phút** trên ít nhất 2 máy tính vật lý cùng mạng Wi-Fi.

---

# 👤 PHẦN 2: BẢNG CHẤM CÔNG RIÊNG — THÀNH VIÊN A (MẠNG & GIAO THỨC)
* **File phụ trách:** [member_a_network.py](file:///d:/MMT/SOCKET/member_a_network.py)
* **Trọng trách:** Đảm bảo tầng Socket UDP/TCP và bộ đóng khung bản tin (`recv_exact`, `recv_until_pipe`) hoạt động chuẩn xác 100%.

### Tuần 1: Làm chủ UDP Broadcast & Listener (Cổng 9999)
- [ ] Chạy thử độc lập file của mình: `.\.venv\Scripts\python.exe member_a_network.py --name Quan --port 5001`.
- [ ] Đọc hiểu và giải thích được cách tạo socket UDP với tùy chọn `SO_BROADCAST` và `SO_REUSEADDR` (trong hàm `start()` và `_send_udp_packet()`).
- [ ] Đọc hiểu vòng lặp `_udp_broadcaster_loop()` phát bản tin `HELLO|<name>|<tcp_port>|<status>` mỗi 3 giây.
- [ ] Đọc hiểu vòng lặp `_udp_listener_loop()` nhận gói tin ở cổng `9999` và cách dùng `get_all_local_ips()` để bỏ qua gói tin do chính mình phát ra.

### Tuần 2: Làm chủ TCP Server & Message Framing (Mục 5.2)
- [ ] Giải thích được tại sao TCP là *byte stream* và tại sao hàm `recv_exact(sock, num_bytes)` phải dùng vòng lặp `while len(buffer) < num_bytes:`.
- [ ] Giải thích được cách hàm `recv_until_pipe(sock)` đọc từng byte cho đến dấu `|` để lấy loại gói tin (`PEER`, `MSG`, `FILE`, `BYE`) và độ dài `<length>`.
- [ ] Giải thích được tại sao trong `pack_chat_message(text)` phải tính độ dài sau khi `.encode('utf-8')` (để hỗ trợ tiếng Việt có dấu không bị thiếu byte).
- [ ] Kiểm tra luồng `_tcp_acceptor_loop()` và `_tcp_receiver_loop()` khi có nhiều bạn bè kết nối tới cùng lúc.

### Tuần 3: Làm chủ Luồng Nhận File & Xử lý File Dở Dang
- [ ] Đọc hiểu hàm `_receive_file_payload()`: cách đọc dữ liệu file theo từng khối `CHUNK_SIZE = 65536` (64KB) để không bị tràn bộ nhớ RAM.
- [ ] Giải thích được cơ chế lưu vào file tạm `.part` trong thư mục `downloads/`, chỉ khi nhận đủ 100% số byte mới đổi tên sang file chính thức.
- [ ] Kiểm thử tình huống đang nhận file lớn thì tắt ngang bên gửi $\rightarrow$ xác nhận khối `except:` tự động xóa sạch file `.part` bị lỗi (Mục 5.3).

### Tuần 4: Kiểm thử Chịu lỗi & Chụp gói tin Wireshark
- [ ] Phối hợp cùng Thành viên C mở phần mềm **Wireshark**, lọc `udp.port == 9999` để chụp gói tin `HELLO|...` giải thích vào báo cáo.
- [ ] Viết phần nội dung Báo cáo mục: *Thiết kế Giao thức Ứng dụng (Protocol Format & TCP Framing)*.

---

# 👤 PHẦN 3: BẢNG CHẤM CÔNG RIÊNG — THÀNH VIÊN B (LOGIC & QUẢN LÝ PHIÊN)
* **File phụ trách:** [member_b_logic.py](file:///d:/MMT/SOCKET/member_b_logic.py)
* **Trọng trách:** Đảm bảo logic danh sách Online (timeout 10s), chuyển đổi phòng chat, đếm tin chưa đọc (`unread`), luồng gửi file (`FileSender`) và khóa đồng bộ (`RLock`).

### Tuần 1: Làm chủ Danh sách Online & Timeout 10 Giây
- [ ] Chạy thử kịch bản kiểm thử tự động: `.\.venv\Scripts\python.exe member_b_logic.py`.
- [ ] Đọc hiểu và giải thích được tại sao phải dùng `with self.lock:` (`threading.RLock`) khi truy cập `self.peers`, `self.chat_histories`, `self.unread_counts`.
- [ ] Đọc hiểu hàm `on_peer_hello()` (thêm bạn mới hoặc cập nhật thời gian `last_seen` và trạng thái `online`/`away`).
- [ ] Đọc hiểu vòng lặp `_timeout_cleaner_loop()` quét mỗi giây để tự động xóa người dùng có `is_expired(10.0) == True`.

### Tuần 2: Làm chủ Phiên Chat TCP & Bộ Đếm Tin Chưa Đọc (`unread`)
- [ ] Đọc hiểu hàm `start_chat_with(target)`: cách tìm bạn theo số thứ tự (`1`, `2`...) hoặc theo tên (`Minh`), cách đặt `sock.settimeout(3.0)` khi `connect()` để tránh treo máy nếu bạn vừa offline.
- [ ] Giải thích được logic trong `on_message_received()`:
  * Khi `peer_id == self.current_partner_id` $\rightarrow$ hiển thị ngay lên màn hình chat.
  * Khi `peer_id != self.current_partner_id` $\rightarrow$ lưu vào `chat_histories`, cộng `unread_counts[peer_id] += 1` và báo `[*] New message from <Name> (<N> unread)`.
- [ ] Kiểm tra logic khi chuyển sang người có tin chưa đọc: in dòng `[*] Switched to <Name> — <N> unread:` kèm các tin nhắn đó rồi đặt lại `unread = 0`.

### Tuần 3: Làm chủ Luồng Gửi File Độc Lập (`FileSenderThread`)
- [ ] Đọc hiểu hàm `send_file(filepath)` và `_file_sender_worker(partner, filepath)`.
- [ ] Giải thích được tại sao mỗi lần gửi file lại tạo 1 `threading.Thread` riêng và mở 1 kết nối TCP phụ tới cổng của người nhận (để không làm nghẽn tin nhắn chat đang gửi trên kết nối chính!).
- [ ] Kiểm tra phép tính phần trăm tiến độ `pct = int(sent_bytes * 100 / total_size)` và xử lý trường hợp file rỗng `0 bytes`.

### Tuần 4: Xử lý Ngắt Kết Nối & Đóng góp Báo cáo
- [ ] Kiểm tra hàm `_handle_broken_connection()` khi bạn đang chat tự nhiên thoát hoặc rớt mạng $\rightarrow$ tự động đặt `current_partner_id = None` và báo về màn hình chính.
- [ ] Viết phần nội dung Báo cáo mục: *Mô hình Đa luồng (Thread Model) & Cơ chế Đồng bộ hóa Dữ liệu (Synchronization/Locks)*.

---

# 👤 PHẦN 4: BẢNG CHẤM CÔNG RIÊNG — THÀNH VIÊN C (GIAO DIỆN GUI/CLI & TÍCH HỢP)
* **File phụ trách:** [member_c_gui.py](file:///d:/MMT/SOCKET/member_c_gui.py) và [lanchat.py](file:///d:/MMT/SOCKET/lanchat.py)
* **Trọng trách:** Đảm bảo giao diện đồ họa **CustomTkinter** đẹp mắt, chế độ **Console (`--cli`)** không vỡ chữ khi đang gõ, xử lý 7 câu lệnh `/` và chủ trì kiểm thử / Wireshark.

### Tuần 1: Làm chủ Khung Giao diện CustomTkinter & Bộ Xử Lý Lệnh `/`
- [ ] Chạy thử giao diện ở chế độ giả lập độc lập: `.\.venv\Scripts\python.exe member_c_gui.py`.
- [ ] Đọc hiểu hàm `handle_command_or_text()` phân tích toàn bộ 7 câu lệnh chuẩn Mục 4.1: `/list`, `/chat`, `/send`, `/leave`, `/status`, `/help`, `/quit` và bắt lỗi khi gõ sai lệnh.
- [ ] Đọc hiểu bố cục cửa sổ trong `_build_layout()` của class `LanChatGUI`: Thanh tiêu đề, nút gạt `online/away`, cột danh sách Peers bên trái, khung chat bên phải.

### Tuần 2: Làm chủ Tương tác Chat & Hiển thị Huy hiệu `Unread`
- [ ] Giải thích được tại sao khi cập nhật giao diện từ luồng mạng phải bọc qua hàm `self.after(0, ...)` của Tkinter (để đảm bảo an toàn luồng trên GUI).
- [ ] Đọc hiểu hàm `refresh_peer_sidebar()`: cách tự động tạo nút bấm cho từng bạn đang online, hiển thị chấm xanh `🟢` (`online`), chấm vàng `🟡` (`away`) và chuông báo `🔔(unread)`.
- [ ] Kiểm tra sự kiện bấm chuột vào tên bạn bè ở cột trái hoặc bấm nút `Leave (/leave)` ở thanh tiêu đề khung chat.

### Tuần 3: Làm chủ Thanh Tiến Trình File & Chế độ Console (`--cli`)
- [ ] Đọc hiểu hàm `_on_pick_file_clicked()` (mở hộp thoại chọn file của Windows) và `update_file_progress()` (cập nhật thanh `CTkProgressBar` từ `0%` đến `100%`).
- [ ] Chạy thử chế độ Console: `.\.venv\Scripts\python.exe lanchat.py --name Quan --port 5001 --cli`.
- [ ] Giải thích được hàm `safe_print()` và vòng lặp `msvcrt.getwch()` trong class `ConsoleCLI`: cách dùng chuỗi ANSI `\r\033[K` để xóa dòng đang gõ, in tin nhắn mới đến, rồi vẽ lại `> ` + `input_buffer` (Mục 4.3 của thầy).

### Tuần 4: Chụp Wireshark TCP Handshake, Tổng hợp Báo cáo & Kịch bản Demo
- [ ] Mở phần mềm **Wireshark**, lọc `tcp.port == 5001 or tcp.port == 5002` để chụp ảnh quá trình bắt tay 3 bước (`SYN`, `SYN-ACK`, `ACK`) và gói tin `MSG`/`FILE`.
- [ ] Viết phần nội dung Báo cáo mục: *Thiết kế Giao diện (GUI & Console Redraw) và Kết quả Kiểm thử / Wireshark*.
- [ ] Cùng A và B tổng duyệt kịch bản **Live Demo 10 phút** trên 2 máy tính trước ngày bảo vệ.
