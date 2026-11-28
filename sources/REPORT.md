# BÁO CÁO ĐỒ ÁN MÔN MẠNG MÁY TÍNH
## ỨNG DỤNG CHAT NGANG HÀNG & CHIA SẺ TỆP TIN TRONG MẠNG LAN (LANMESS)
*(Sử dụng Python Native Socket API: UDP Broadcast & TCP Stream)*

---

## MỤC LỤC
1. [Giới thiệu đề tài](#1-tổng-quan-đề-tài--mục-tiêu)
2. [Kiến trúc hệ thống](#2-kiến-trúc-hệ-thống-system-architecture)
3. [Đa luồng và đồng bộ dữ liệu](#3-mô-hình-đa-luồng--đồng-bộ-dữ-liệu-thread-model)
4. [Thiết kế giao thức](#4-thiết-kế-giao-thức--đóng-khung-thông-điệp-protocol-format)
5. [Giao diện người dùng](#5-giao-diện-người-dùng-console-cli--customtkinter-gui)
6. [Các vấn đề gặp phải và giải pháp](#6-các-vấn-đề-gặp-phải--giải-pháp-khắc-phục-problems-faced--solutions)
7. [Phân tích gói tin bằng Wireshark](#7-phân-tích-gói-tin-bằng-wireshark)
8. [Kết luận](#8-kết-luận--hướng-phát-triển)

---

## 1. Tổng quan đề tài & Mục tiêu

### 1.1. Sơ lược về dự án
**LANMESS** là ứng dụng nhắn tin và truyền tệp tin ngang hàng (P2P) hoạt động trong mạng cục bộ hoặc nhiều tiến trình trên cùng một máy tính. Không cần máy chủ trung tâm, mỗi máy chạy cùng một chương trình, phát hiện người dùng đang hoạt động, hiển thị trạng thái, cho phép trò chuyện 1-1 và gửi tệp tin dung lượng lớn song song với việc nhắn tin.

### 1.2. Lý do kết hợp cả hai giao thức UDP và TCP
LANMESS có các chức năng khác nhau, và mỗi chức năng yêu cầu 1 kiểu giao thức, cụ thể được biểu thị ở bảng sau:

|  | UDP (`SOCK_DGRAM`) | TCP (`SOCK_STREAM`) |
| :--- | :--- | :--- |
| **Mục đích** | Khám phá bạn bè và cập nhật trạng thái hoạt động | Truyền tin nhắn văn bản, video, file, kết thúc phiên |
| **Đặc tính** | Không kết nối, gửi thông báo từ một tiến trình cho nhiều tiến trình, độ trễ thấp | Hướng kết nối, bắt tay 3 bước, đảm bảo tin cậy, đúng thứ tự, không mất gói tin |
| **Xử lý mất gói** | Chấp nhận mất gói đơn lẻ (phát lại mỗi 3 giây, timeout 10 giây) | Giao thức tầng transport tự truyền lại; tầng ứng dụng dùng framing đọc đủ byte |

---

## 2. Kiến trúc hệ thống (System Architecture)

Hệ thống được thiết kế theo kiến trúc **phân tầng theo module (Modular Layered Architecture)** giúp tách biệt rõ tầng mạng, tầng nghiệp vụ và tầng giao diện:

```text
+-------------------------------------------------------------------+
|                   Tầng Giao Diện (Presentation)                   |
|   - ui_gui/ (CustomTkinter: MainWindow, ChatView, PeerListView)   |
|   - ui_cli/ (Console CLI: console_app, ansi_display)              |
+---------------------------------+---------------------------------+
                                  |
                                  v
+-------------------------------------------------------------------+
|               Tầng Điều Phối & Lệnh (Orchestration)               |
|   - main.py (_AppController)                                      |
|   - command_handler/ (command_router, command_actions)            |
+----------------+---------------------------------+----------------+
                 |                                 |
                 v                                 v
+---------------------------------+ +-------------------------------+
|   Tầng Quản Lý Phiên & Dữ Liệu  | |   Tầng Khám Phá Bạn Bè (UDP)  |
| - chat_management/              | | - peer_discovery/             |
|   + session_manager.py          | |   + udp_broadcaster.py        |
|   + unread_tracker.py           | |   + udp_listener.py           |
|   + message_store.py            | |   + peer_tracker.py           |
+----------------+----------------+ +-------------------------------+
                 |
                 v
+-------------------------------------------------------------------+
|             Tầng Giao Vận & Đóng Khung (TCP & Framing)            |
|   - tcp_transport/ (tcp_server, tcp_client, tcp_connection_handler)|
|   - file_transfer/ (file_sender, file_receiver)                   |
|   - network_framing/ (protocol_packer, protocol_parser,           |
|                       socket_reader)                              |
+-------------------------------------------------------------------+
|                  Lõi Dùng Chung (core_common/)                    |
|   - constants.py | models.py | utils.py | emoji_text.py           |
+-------------------------------------------------------------------+
```

### Vai trò các module chính
1. **`core_common/` & `shared_models.py`**: Định nghĩa các hằng số hệ thống (`UDP_PORT = 9999`, `BROADCAST_INTERVAL = 3.0`, `PEER_TIMEOUT = 10.0`, `CHUNK_SIZE = 65536`, `DOWNLOAD_DIR = "downloads"`), mô hình dữ liệu `Peer`, `ChatMessage` và các hàm tiện ích (`get_all_local_ips`, `format_file_size`, `ensure_download_dir`).
2. **`peer_discovery/`**:
   * `UDPBroadcaster`: Định kỳ `3.0s` gửi gói tin điểm danh qua tất cả các giao diện mạng cục bộ (`255.255.255.255`, broadcast của từng subnet, và `127.0.0.1`).
   * `UDPListener`: Lắng nghe trên cổng `9999`, lọc bỏ gói tin của chính mình và chuẩn hóa địa chỉ nội bộ.
   * `PeerTracker`: Duy trì danh sách bạn bè trực tuyến, tự động loại bỏ peer nếu quá `10.0s` không nhận được gói `HELLO`.
3. **`network_framing/`**: Giải quyết bài toán *TCP Byte Stream* không có ranh giới thông điệp bằng bộ đóng gói (`protocol_packer.py`), bộ đọc chính xác byte (`socket_reader.py`: `recv_until_pipe`, `recv_exact`) và bộ phân tích khung (`protocol_parser.py`).
4. **`tcp_transport/`**:
   * `tcp_server.py`: Mở cổng TCP lắng nghe kết nối đến từ các peer khác.
   * `tcp_client.py`: Chủ động mở kết nối TCP tới `ip:tcp_port` của peer được chọn và gửi gói định danh `PEER`.
   * `tcp_connection_handler.py`: Vòng lặp tiếp nhận các khung `PEER`, `MSG`, `FILE`, `BYE` trên từng socket kết nối.
5. **`file_transfer/`**: Đọc và gửi tệp tin theo từng khối `65536` bytes (64 KB) trên luồng riêng, đồng thời cập nhật tiến độ (`%`) cho người gửi và lưu tệp an toàn vào thư mục `downloads/` ở phía người nhận (xóa tệp dở dang `.part` / partial file nếu đứt kết nối).
6. **`chat_management/`**: Quản lý peer đang trò chuyện hiện tại (`SessionManager`), đếm số tin nhắn chưa đọc từ các peer khác (`UnreadTracker`), và lưu lịch sử trò chuyện bền vững (`MessageStore`).
7. **`command_handler/`**: Phân tích và thực thi 7 lệnh chuẩn: `/list`, `/chat`, `/send`, `/leave`, `/status`, `/help`, `/quit`.
8. **`ui_cli/` & `ui_gui/`**: Hỗ trợ song song hai chế độ giao diện dòng lệnh (`--cli`) và giao diện đồ họa hiện đại (`CustomTkinter`).

---

## 3. Mô hình đa luồng & Đồng bộ dữ liệu (Thread Model)

Do ứng dụng vừa phải lắng nghe mạng liên tục, vừa phải gửi broadcast định kỳ, truyền tệp tin và giữ giao diện phản hồi tức thì khi người dùng đang nhập liệu, hệ thống vận hành theo mô hình **đa luồng (Multi-threading)** với các luồng nền (`daemon=True`):

| STT | Tên luồng | Tác vụ chờ (Blocks on) | Trách nhiệm chính |
| :-: | :--- | :--- | :--- |
| 1 | **Main Thread (UI)** | Sự kiện giao diện (Tkinter event loop) hoặc bàn phím (`msvcrt.getwch` / `input`) | Nhận thao tác người dùng, chạy lệnh `/`, gửi tin nhắn, vẽ lại giao diện |
| 2 | **UDP Broadcaster** | `time.sleep` / `threading.Event.wait(3.0)` | Phát gói `HELLO\|<name>\|<tcp_port>\|<status>` mỗi 3 giây |
| 3 | **UDP Listener** | `sock.recvfrom(4096)` trên UDP `9999` | Nhận gói điểm danh từ các peer và cập nhật vào `PeerTracker` |
| 4 | **Peer Timeout Cleaner** | `time.sleep` định kỳ | Quét `PeerTracker`, xóa peer không phản hồi quá `10.0s` và báo offline |
| 5 | **TCP Acceptor** | `server_sock.accept()` trên TCP port của máy | Chấp nhận kết nối TCP mới và sinh ra 1 luồng `TCP Receiver` cho kết nối đó |
| 6 | **TCP Receiver (mỗi peer 1 luồng)** | `recv_until_pipe()` / `recv_exact()` trên socket peer | Đọc khung `PEER`, `MSG`, `FILE`, `BYE`; đẩy tin nhắn hoặc ghi file nhận được |
| 7 | **File Sender (mỗi lần gửi 1 luồng)** | Đọc đĩa & `sock.sendall(chunk)` | Truyền tệp 64 KB/lần và báo tiến độ `%` mà không làm đơ giao diện hay nghẽn chat |

### Cơ chế đồng bộ hóa (Thread Safety)
* **`PeerTracker._lock` (`threading.RLock`)**: Bảo vệ từ điển `_peers` khi `UDPListener` ghi/cập nhật, `PeerTimeoutCleanerThread` xóa peer hết hạn và luồng UI đọc danh sách hiển thị.
* **`SessionManager` & `UnreadTracker` Locks**: Bảo vệ `active_peer_id`, bảng kết nối socket đang mở và bộ đếm `unread_counts` giữa các luồng `TCP Receiver` và `Main Thread`.
* **Khoá luồng gửi trên Socket (`send_lock`)**: Đảm bảo nếu người dùng đang gửi tệp tin (`FILE`) và nhắn tin (`MSG`) cùng lúc trên cùng kết nối hoặc đa luồng, dữ liệu khung không bị đan xen lẫn nhau trên đường truyền.
* **Khoá màn hình CLI (`stdout_lock`)**: Ngăn chặn hai luồng cùng in ra console dẫn đến vỡ chữ khi tin nhắn đến đúng lúc người dùng đang gõ.

---

## 4. Thiết kế giao thức & Đóng khung thông điệp (Protocol Format)

### 4.1. Giao thức khám phá bạn bè qua UDP (Port `9999`)
Mỗi gói tin UDP là một datagram UTF-8 duy nhất theo định dạng:
```text
HELLO|<name>|<tcp_port>|<status>
```
* **Ví dụ:** `HELLO|Quan|5001|online` hoặc `HELLO|Minh|5002|away`
* **Quy tắc:**
  * Bỏ qua gói tin nếu thiếu trường hoặc sai tiền tố `HELLO`.
  * Bỏ qua gói tin nếu `sender_ip` thuộc máy cục bộ **và** `tcp_port == my_tcp_port` (tránh tự phát hiện chính mình).
  * Nếu `sender_ip` nằm trong `self.local_ips` nhưng khác `my_tcp_port` (chạy nhiều cửa sổ trên cùng máy), chuẩn hóa về `127.0.0.1` để gộp thành một peer duy nhất.

### 4.2. Giao thức đóng khung trên luồng TCP (Message Framing)
Vì TCP là **luồng byte liên tục (byte stream)** không có ranh giới gói tin, hai bản tin liên tiếp có thể bị dính vào nhau (*sticky packets*) hoặc một bản tin lớn bị chia nhỏ (*fragmentation*). Dự án thiết kế 4 loại khung ứng dụng:

1. **Khung định danh ban đầu (`PEER`):**
   ```text
   PEER|<sender_name>|<sender_tcp_port>|
   ```
   Gửi ngay sau khi thiết lập kết nối TCP để bên nhận biết chính xác `peer_id` (`ip:tcp_port`) của đối tác.

2. **Khung tin nhắn văn bản (`MSG`):**
   ```text
   MSG|<length_in_bytes>|<utf8_payload>
   ```
   * Ví dụ: `MSG|11|Xin chao 12` (độ dài tính theo **số byte UTF-8**, không phải số ký tự Unicode, giúp hỗ trợ tiếng Việt có dấu và emoji chính xác tuyệt đối).

3. **Khung truyền tệp tin (`FILE`):**
   ```text
   FILE|<filename>|<size_in_bytes>|<raw_file_bytes>
   ```
   * Bên gửi gửi header trước, sau đó đọc từng chunk `65536` bytes từ ổ đĩa và truyền đủ `size_in_bytes` bytes thô.
   * Bên nhận đọc header lấy `filename` (lọc `os.path.basename` chống path traversal) và `size_in_bytes`, sau đó lặp `recv()` từng khối cho đến khi đủ tổng kích thước tệp.

4. **Khung kết thúc phiên (`BYE`):**
   ```text
   BYE|
   ```
   Thông báo đối phương chủ động rời cuộc trò chuyện (`/leave`) hoặc thoát chương trình (`/quit`).

### 4.3. Thuật toán đọc an toàn (`recv_until_pipe` & `recv_exact`)
Trong `network_framing/socket_reader.py`:
* `recv_until_pipe(sock, delimiter=b"|")`: Đọc từng byte (`sock.recv(1)`) cho đến khi gặp dấu `|` để tách từng trường header mà **không đọc lố** sang phần payload kế tiếp.
* `recv_exact(sock, num_bytes)`: Lặp `sock.recv(num_bytes - len(buffer))` cho đến khi gom đủ đúng `num_bytes` hoặc trả về `None` nếu kết nối đóng đột ngột.

---

## 5. Giao diện người dùng (Console CLI & CustomTkinter GUI)

### 5.1. Giao diện Console CLI (`--cli`)
Tuân thủ yêu cầu mục 4.3 của đề bài: dòng cuối cùng luôn là thanh nhập liệu (`> ...`). Khi có tin nhắn đến đúng lúc người dùng đang gõ dở:
1. Dùng mã ANSI `\r\033[K` để xóa sạch dòng nhập hiện tại trên màn hình.
2. In tin nhắn mới đến kèm xuống dòng.
3. Vẽ lại dấu nhắc `> ` cùng toàn bộ nội dung người dùng đang gõ dở trong bộ đệm bàn phím (`msvcrt.getwch()` trên Windows).

### 5.2. Giao diện đồ họa GUI (`CustomTkinter`)
* **Danh sách bạn bè trực tuyến (`PeerListView`)**: Hiển thị avatar chữ cái đầu, tên, địa chỉ `IP:Port`, chấm trạng thái xanh (`online`) / vàng (`away`), và huy hiệu thông báo số tin nhắn chưa đọc (`unread`) kèm biểu tượng chuông.
* **Khung trò chuyện (`ChatView`)**:
  * Hỗ trợ hai chủ đề giao diện **Trắng (Light)** và **Đen (Dark)** đồng bộ toàn bộ thành phần.
  * Thanh gợi ý lệnh `/` tự động khi gõ dấu gạch chéo (hỗ trợ đóng bằng `Esc` hoặc click ra ngoài).
  * Gửi và hiển thị **Emoji (Twemoji)**, **Ảnh**, **GIF động** (có nút phát/tạm dừng) và **Video inline** ngay trong khung chat.
  * Thanh tiến độ gửi/nhận tệp tin (`ProgressBarWidget`) gắn riêng cho đúng cặp peer đang truyền tệp.

---

## 6. Các vấn đề gặp phải & Giải pháp khắc phục (Problems Faced & Solutions)

| STT | Vấn đề thực tế gặp phải | Nguyên nhân gốc rễ | Giải pháp đã triển khai |
| :-: | :--- | :--- | :--- |
| 1 | **Dính gói / Xé gói trên TCP** khi gửi nhiều tin liên tiếp hoặc gửi tiếng Việt/file | TCP là byte stream, một lần `recv()` có thể nhận nửa gói hoặc gộp 2 gói | Thiết kế header độ dài theo byte (`MSG\|<len>\|...`), dùng `recv_until_pipe` đọc header và `recv_exact` lặp đủ byte |
| 2 | **Chạy 2 cổng trên cùng 1 máy hiện thành 3 người giống nhau** | Máy tính có nhiều giao diện mạng (Loopback `127.0.0.1`, Wi-Fi, Radmin VPN); `UDPBroadcaster` phát qua tất cả interface nên `UDPListener` nhận 3 IP khác nhau cho cùng 1 cổng | Trong `UDPListener._listen_loop()`, nếu `sender_ip in self.local_ips`, chuẩn hóa `sender_ip = "127.0.0.1"` trước khi cập nhật `PeerTracker` |
| 3 | **Gửi file giữa Quân → Minh nhưng Trang (người thứ 3) cũng hiện thanh tiến độ** | Callback `on_file_progress` phát chung toàn cục thay vì gắn định danh `peer_id` | Bổ sung tham số `peer_id` vào `on_file_progress`; `ChatView` chỉ hiển thị thanh tiến độ khi `peer_id == current_peer_id` |
| 4 | **Treo giao diện hoặc lỗi Unicode khi nhập emoji qua bộ gõ Windows** | Bộ gõ Windows đôi khi đẩy ký tự dạng cặp *UTF-16 surrogate* (`0xD800..0xDFFF`), gây lỗi `.encode('utf-8')` | Viết `_safe_utf8()` trong `protocol_packer.py` chuẩn hóa surrogate trước khi mã hóa UTF-8 và tích hợp bộ chọn Twemoji ngay trong app |
| 5 | **Bấm `Esc` đóng popup gợi ý lệnh `/` nhưng thả phím ra lại tự mở lại** | Sự kiện `<KeyRelease>` trên `RichEmojiEntry` vẫn kích hoạt `_schedule_sync()` -> `on_text_changed` khi thả phím `Esc` | Lọc bỏ các phím điều khiển (`Escape`, `Return`, mũi tên, `Shift`, `Ctrl`, `Alt`, `Tab`) trong `_on_key_release` và chỉ gọi `on_text_changed` khi nội dung thực sự thay đổi |
| 6 | **Gửi file lớn làm đơ chat hoặc để lại file rác khi mất mạng** | Nếu gửi trên luồng chính sẽ chặn UI/chat; nếu ngắt giữa chừng file nhận bị thiếu byte | Tách luồng `FileSender` riêng; bên nhận ghi vào file tạm và xóa sạch phần dở dang nếu `recv()` trả về `None` hoặc lỗi socket |

---

## 7. Phân tích gói tin bằng Wireshark

> **Hướng dẫn hoàn thiện mục này:** Mở **Wireshark** trong lúc chạy ứng dụng giữa 2 máy (hoặc trên adapter *Npcap Loopback* nếu chạy 1 máy), chụp 2 ảnh theo bộ lọc bên dưới và dán vào đúng vị trí tương ứng.

### 7.1. Bắt gói tin UDP Broadcast (Khám phá bạn bè)
* **Bộ lọc Wireshark:** `udp.port == 9999`
* **[CHÈN ẢNH WIRESHARK UDP BROADCAST TẠI ĐÂY]**
* **Giải thích ngắn:**
  * Giao thức: **UDP** (User Datagram Protocol), cổng đích **9999**.
  * Địa chỉ đích: Địa chỉ quảng bá **255.255.255.255** (hoặc địa chỉ broadcast của subnet LAN như `192.168.1.255`).
  * Nội dung Data (Payload): Chuỗi ASCII/UTF-8 `HELLO|<Tên>|<Cổng TCP>|<Trạng thái>` (ví dụ `HELLO|Quan|5001|online`), được phát lặp lại đều đặn theo chu kỳ **3 giây/lần** để các máy trong mạng LAN tự động nhận diện nhau.

### 7.2. Bắt quá trình bắt tay ba bước TCP (TCP Three-way Handshake)
* **Bộ lọc Wireshark:** `tcp.port == 5001` *(hoặc cổng TCP của máy nhận kết nối)*
* **[CHÈN ẢNH WIRESHARK TCP 3-WAY HANDSHAKE TẠI ĐÂY]**
* **Giải thích ngắn:**
  * Khi người dùng A chọn trò chuyện với người dùng B (`/chat B`), socket TCP phía A chủ động kết nối tới `IP_B:5001` và thực hiện quá trình bắt tay 3 bước trước khi truyền dữ liệu:
    1. **`[SYN]`**: Máy A gửi cờ `SYN` kèm số thứ tự khởi tạo (`Seq=0`) tới máy B để xin thiết lập kết nối.
    2. **`[SYN, ACK]`**: Máy B đang lắng nghe trên cổng `5001` chấp nhận kết nối, phản hồi cờ `SYN, ACK` (`Seq=0, Ack=1`).
    3. **`[ACK]`**: Máy A xác nhận lại bằng gói `ACK` (`Seq=1, Ack=1`). Kết nối TCP chính thức được thiết lập; ngay sau đó hai bên trao đổi khung `PEER|...` và các khung `MSG|...`, `FILE|...`.

---

## 8. Kết luận & Hướng phát triển

### 8.1. Kết luận
Dự án **LANMESS** đã hoàn thành đầy đủ các yêu cầu cốt lõi và nâng cao của đề tài:
* Khám phá bạn bè tự động qua **UDP Broadcast** (chu kỳ `3s`, timeout `10s`, hỗ trợ trạng thái `online`/`away`).
* Nhắn tin hai chiều đa kết nối và truyền tệp tin qua **TCP** với cơ chế đóng khung chống dính/xé gói (`PEER`, `MSG`, `FILE`, `BYE`).
* Hỗ trợ song song cả **Console CLI** (chống vỡ dòng khi đang gõ) và **CustomTkinter GUI** (Light/Dark theme, gửi ảnh/GIF/video, tiến độ truyền file theo từng peer).

### 8.2. Hướng phát triển tương lai
* Bổ sung mã hóa đầu cuối (TLS/SSL hoặc AES) cho luồng TCP để bảo mật nội dung tin nhắn và tệp tin trong mạng LAN công cộng.
* Hỗ trợ trò chuyện nhóm (Group Chat / Multicast Room).
* Đóng gói thành bộ cài đặt Windows (`Setup.exe`) tự động cấu hình quy tắc Windows Firewall khi cài đặt.
