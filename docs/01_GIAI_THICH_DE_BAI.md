** Nhấn tổ hợp phím **`Ctrl + Shift + V`** để mở chế độ xem Markdown trực quan!
# 📘 TÀI LIỆU 01: GIẢI THÍCH CHI TIẾT YÊU CẦU ĐỀ BÀI CỦA THẦY
**Môn học:** Mạng Máy Tính (Socket Programming Project)  
**Tên đề tài:** LAN Chat & File Sharing (Using TCP and UDP Sockets)

---

## 1. BỨC TRANH TỔNG QUAN: ĐỀ BÀI YÊU CẦU LÀM GÌ?

Hãy tưởng tượng 3 thành viên trong nhóm mang 3 chiếc laptop lên phòng học, cùng bắt chung một mạng Wi-Fi (hoặc mạng dây LAN), nhưng **không có Internet** và **không có máy chủ trung tâm (Server)** như Zalo hay Messenger.

Thầy yêu cầu nhóm viết **một chương trình duy nhất (`lanchat.py`)** mà mọi máy tính đều chạy giống nhau (mô hình **Peer-to-Peer - Ngang hàng**). Chương trình này phải tự động làm được 4 việc chính:
1. **Tự động tìm bạn (Peer Discovery - UDP):** Vừa bật chương trình lên là tự động phát hiện những ai đang online trong cùng mạng LAN, hiển thị tên, địa chỉ IP, cổng và trạng thái (`online` hoặc `away`) của họ. Nếu ai tắt máy quá **10 giây**, tự động xóa người đó khỏi danh sách và thông báo ra màn hình.
2. **Trò chuyện thời gian thực (Chat - TCP):** Chọn một người trong danh sách để mở kết nối riêng và nhắn tin qua lại.
3. **Nhận tin nhắn từ nhiều người cùng lúc (Multi-peer & Unread Counter):** Khi bạn đang mở khung chat với người A, nếu người B nhắn tin tới cho bạn thì chương trình không làm gián đoạn cuộc trò chuyện với A mà âm thầm lưu tin nhắn của B lại, tăng bộ đếm **tin chưa đọc (`unread`)** và hiện thông báo: `[*] New message from B (1 unread)`. Khi nào bạn chuyển sang chat với B thì toàn bộ tin nhắn chưa đọc đó sẽ hiện ra.
4. **Truyền File có thanh tiến trình (File Transfer - TCP):** Gửi bất kỳ file nào cho người đang chat, hiển thị phần trăm tiến độ (`0% ... 100%`) và lưu vào thư mục `downloads/` của người nhận. **Yêu cầu bắt buộc:** Việc gửi file phải chạy trên một luồng (thread) riêng để trong lúc file nặng đang tải, hai người vẫn nhắn tin trò chuyện bình thường mà không bị đơ ứng dụng.

---

## 2. TẠI SAO ĐỀ BÀI BẮT BUỘC DÙNG CẢ UDP LẪN TCP?
*(Đây là câu hỏi lý thuyết quan trọng nhất ở Mục 1 & Mục 2 của đề bài mà giảng viên chắc chắn sẽ hỏi khi vấn đáp)*

| Tiêu chí | Giao thức UDP (User Datagram Protocol) | Giao thức TCP (Transmission Control Protocol) |
| :--- | :--- | :--- |
| **Đặc điểm kỹ thuật** | Không kết nối (*Connectionless*), gửi từng gói rời rạc (*Datagram*), **nhanh nhưng không đảm bảo** (rớt gói không gửi lại). | Hướng kết nối (*Connection-oriented*), truyền dòng byte liên tục (*Byte stream*), **đáng tin cậy 100% và đúng thứ tự**. |
| **Ví dụ đời thực** | Giống như **chiếc loa phóng thanh** hét lên giữa sân trường. | Giống như **cuộc gọi điện thoại riêng** giữa 2 người. |
| **Ứng dụng trong Đề bài** | **Dùng cho Peer Discovery & Status (Mục 3.1, 3.2):**<br>• Cứ **3 giây**, máy phát 1 gói UDP Broadcast ra cổng `9999` cho toàn mạng LAN biết mình đang online.<br>• Lỡ mất 1 gói ở giây thứ 3 thì giây thứ 6 lại có gói mới, hoàn toàn chấp nhận được. | **Dùng cho Chat & File Transfer (Mục 3.3, 3.4):**<br>• Tin nhắn chữ và dữ liệu File (PDF, ảnh, zip...) **không được phép mất dù chỉ 1 byte**.<br>• Vì vậy phải mở kết nối TCP trực tiếp giữa 2 máy. |

---

## 3. TÓM TẮT CHI TIẾT TỪNG MỤC TRONG FILE PDF CỦA THẦY

### Mục 3.1 & 3.2: Peer Discovery & Online Status (Qua UDP Cổng 9999)
* **Chu kỳ phát (Broadcast):** Mỗi máy phát bản tin hiện diện mỗi **3 giây** trên cổng UDP cố định `9999`.
* **Nội dung bản tin UDP:** `HELLO|<name>|<tcp_port>|<status>`
  * Ví dụ: `HELLO|Quan|5000|online` hoặc `HELLO|Lan|5002|away`.
* **Lắng nghe (Listen):** Mỗi máy lắng nghe cổng UDP `9999` và duy trì danh sách những người đang online gồm: `(name, IP, TCP port, status)`.
* **Timeout (10 giây):** Nếu một người dùng không gửi bản tin `HELLO` nào trong vòng **10 giây**, xóa người đó khỏi danh sách Online và in thông báo lên màn hình.
* **Trạng thái (Status):** Người dùng có thể đổi trạng thái giữa `online` và `away` bằng lệnh `/status <online|away>` hoặc nút gạt trên giao diện GUI.

### Mục 3.3: Chat (Qua TCP)
* Khi chọn 1 người dùng đang online (`/chat <name|number>` hoặc click chuột trên GUI), chương trình mở kết nối TCP tới `(IP, TCP port)` của người đó.
* Hai bên gửi và nhận tin nhắn bất kỳ lúc nào.
* Tin nhắn đến từ một người **không phải** là người đang mở khung chat hiện tại sẽ được lưu vào bộ nhớ và hiển thị thông báo kèm số lượng chưa đọc: `[*] New message from Huy (1 unread)`.

### Mục 3.4: File Transfer (Qua TCP)
* Người dùng gửi file cho người đang chat bằng lệnh `/send <file>` hoặc nút chọn file trên GUI.
* Hiển thị tiến độ phần trăm (`0% ... 100% Done.`).
* File nhận được tự động lưu vào thư mục `downloads/`.
* Quá trình gửi file **bắt buộc chạy trong luồng riêng (`File sender thread`)** để không làm khóa cứng việc nhắn tin chat.

### Mục 4.1: Bảng 7 Câu Lệnh Chuẩn (Hỗ trợ trên cả GUI và Console `--cli`)
Mọi văn bản bình thường được gửi đi như tin nhắn chat. Văn bản bắt đầu bằng dấu `/` là câu lệnh điều khiển:
1. `/list` — Hiển thị danh sách người dùng đang online kèm số thứ tự, tên, IP và trạng thái.
2. `/chat <name|number>` — Mở cuộc trò chuyện với người dùng đã chọn (theo tên hoặc số thứ tự).
3. `<any text>` — Gửi tin nhắn văn bản cho người đang chat hiện tại.
4. `/send <file>` — Gửi một file cho người đang chat hiện tại.
5. `/leave` — Đóng cuộc trò chuyện hiện tại.
6. `/status <online|away>` — Đổi trạng thái của bản thân (cập nhật qua UDP).
7. `/help` — Hiển thị danh sách hướng dẫn các lệnh.
8. `/quit` — Thoát chương trình an toàn.

### Mục 4.3: Xử lý Giao diện khi Vừa Gõ Phím Vừa Có Tin Nhắn Đến
* **Trên Giao diện Đồ họa (GUI CustomTkinter):** Ô nhập chữ ở dưới và khung hiển thị lịch sử chat ở trên tách biệt nhau, nên khi có tin nhắn mới đến hoàn toàn không bao giờ làm hỏng chữ đang gõ.
* **Trên Giao diện Dòng lệnh (`--cli`):** Sử dụng mã điều khiển ANSI `\r\033[K` để xóa dòng đang gõ dở, in tin nhắn mới đến, sau đó vẽ lại dấu nhắc `> ` kèm các ký tự người dùng đã gõ từ bộ đệm (`input_buffer`), được bảo vệ bởi `print_lock`.

### Mục 5.1: Mô hình 6 Luồng (Thread Model)
Chương trình sử dụng đa luồng (`threading`) với 6 vai trò luồng rõ ràng:
1. **Main Thread:** Đọc bàn phím / chạy giao diện GUI, xử lý lệnh và gửi tin nhắn.
2. **UDP broadcaster:** Cứ 3 giây phát bản tin hiện diện `HELLO`.
3. **UDP listener:** Nghe các gói UDP trên cổng `9999` và cập nhật danh sách Online.
4. **TCP acceptor:** Chờ các kết nối TCP mới đến và tạo luồng `TCP receiver` cho từng peer.
5. **TCP receiver (1 luồng cho mỗi peer):** Đọc dữ liệu từ socket của peer đó, hiển thị tin nhắn, lưu file.
6. **File sender (1 luồng cho mỗi lần gửi file):** Đọc và gửi file mà không làm chặn luồng chat.
* **Lưu ý bắt buộc:** Dữ liệu dùng chung (danh sách online, lịch sử chat, bộ đếm unread) phải được bảo vệ bằng khóa (`threading.Lock` / `RLock`).

### Mục 5.2: Thiết kế Giao thức & Đóng khung bản tin TCP (TCP Framing)
Vì TCP là dòng byte liên tục (*byte stream*) không có ranh giới tự nhiên giữa các gói tin, mọi bản tin TCP đều bắt đầu bằng phần Header chỉ rõ loại gói và độ dài byte:
* `MSG|<length>|<utf-8 text>` — Tin nhắn chat (`<length>` là số byte UTF-8).
* `FILE|<filename>|<size_in_bytes>|<raw file bytes>` — Truyền file nhị phân.
* `BYE|` — Thông báo đóng phiên chat.
* `PEER|<name>|<tcp_port>|` — Bản tin định danh người gửi ngay khi mới thiết lập kết nối TCP.
* Bên nhận bắt buộc phải lặp gọi `recv()` (`recv_exact`) cho đến khi đọc đủ chính xác `<length>` hoặc `<size_in_bytes>` byte.

### Mục 5.3: Yêu cầu Xử lý Lỗi (Error Handling)
1. **Bạn chat đóng kết nối hoặc bị sập (crash):** Hiện thông báo và đưa người dùng về màn hình chính.
2. **Kết nối tới người dùng vừa offline:** Hiện thông báo lỗi, không được làm sập chương trình.
3. **Không tìm thấy file hoặc đứt mạng khi đang truyền file:** Hiện thông báo lỗi và **xóa ngay file đang tải dở dang (`.part`)**.
4. **Nhập sai lệnh `/...`:** Hiện thông báo hướng dẫn ngắn gọn.

---

## 4. THANG ĐIỂM CHẤM CỦA THẦY (MỤC 8 - GRADING RUBRIC)

| STT | Tiêu chí chấm điểm | Điểm | Tỷ trọng |
| :-: | :--- | :-: | :-: |
| 1 | **UDP discovery, online list, status** (Tự tìm bạn, danh sách online, đổi status, timeout 10s) | 15 | **15%** |
| 2 | **TCP chat** (Gửi/nhận mọi lúc, hỗ trợ nhiều peer cùng lúc, đếm tin chưa đọc `unread`) | 20 | **20%** |
| 3 | **File transfer** (Có thanh tiến trình `%`, lưu đúng vào `downloads/`, không chặn chat) | 15 | **15%** |
| 4 | **Giao diện Console UI hoặc GUI** (Đang gõ phím không bị vỡ dòng bởi tin nhắn đến / GUI mượt) | 15 | **15%** |
| 5 | **Protocol design & message framing** (Thiết kế header và đọc đủ byte chống dính/xé gói) | 10 | **10%** |
| 6 | **Error handling & stability** (Xử lý rớt mạng, xóa file lỗi, không bị crash) | 10 | **10%** |
| 7 | **Report (Báo cáo 5–10 trang)** (Kiến trúc, mô hình luồng, giao thức, ảnh chụp Wireshark) | 10 | **10%** |
| 8 | **Live Demo (10 phút) & Code quality** (Demo trực tiếp trên ít nhất 2 máy tính, code sạch) | 5 | **5%** |
| | **TỔNG CỘNG** | **100** | **100%** |
