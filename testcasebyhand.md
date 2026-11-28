# Bảng Checklist Test Case Thủ Công — LANMESS

Dùng bảng này để kiểm thử trực tiếp toàn bộ tính năng khi trải nghiệm app trên **1 máy (2 cửa sổ)** và **2 máy cùng mạng LAN / Radmin VPN**.

---

## 1. Khởi động, Đăng nhập & Giao diện (UI / Theme)

| ID | Hạng mục | Các bước thực hiện | Kết quả mong đợi | Trạng thái |
| :--- | :--- | :--- | :--- | :---: |
| **UI-01** | Nhập tên & port lần đầu | Xóa `user_config.json` (nếu có), chạy `.\.venv\Scripts\python.exe main.py` | Hiện hộp thoại nhập Tên hiển thị & Cổng TCP (gợi ý sẵn tên máy + cổng trống `5001`) | [ ] |
| **UI-02** | Tự đăng nhập lần sau | Tắt app rồi mở lại `main.py` lần 2 (không truyền `--name`) | Vào thẳng giao diện chính với tên & port đã lưu, **không hỏi lại** | [ ] |
| **UI-03** | Mở cửa sổ thứ 2 cùng máy | Khi cửa sổ 1 đang giữ cổng `5001`, mở thêm `main.py` | Phát hiện cổng `5001` đang bận → tự gợi ý cổng trống tiếp theo (`5002`) | [ ] |
| **UI-04** | Đổi theme & giữ icon khi mở lại | Bấm icon Cài đặt (`⚙`) → Chủ đề → chọn **Đen**, tắt app rồi mở lại | Toàn bộ nền tối, các icon (cài đặt, đính kèm, mặt cười, gửi, rời phòng, user, port) đổi sang **màu trắng rõ nét**, không trùng màu nền | [ ] |
| **UI-05** | Thanh tiến trình ẩn mặc định | Quan sát góc dưới khung chat ngay khi mới mở app | Không hiện thanh tải file cho tới khi thực sự gửi/nhận file | [ ] |
| **UI-06** | Căn chỉnh ô nhập tin nhắn | Click vào bất kỳ vị trí nào trong ô nhập (chữ placeholder, mép trái/phải) và gõ `"hello"` | Con trỏ vào được ô nhập ngay, placeholder biến mất, chữ `"hello"` nằm **căn giữa theo chiều dọc** | [ ] |

---

## 2. Phát hiện bạn bè (LAN Discovery) & Trạng thái

| ID | Hạng mục | Các bước thực hiện | Kết quả mong đợi | Trạng thái |
| :--- | :--- | :--- | :--- | :---: |
| **NET-01** | Tự tìm thấy nhau (1 máy) | Mở 2 cửa sổ (`May1` cổng `5001`, `May2` cổng `5002`) | Sau 1–3 giây cả 2 bên đều thấy tên nhau ở cột **Bạn bè trực tuyến** | [ ] |
| **NET-02** | Tự tìm thấy nhau (2 máy LAN / Radmin VPN) | Chạy trên 2 máy chung mạng LAN hoặc chung phòng Radmin VPN, đã cho phép Firewall | Sau 1–3 giây 2 máy thấy tên và IP thực (`192.168.x.x` hoặc `26.x.x.x`) của nhau | [ ] |
| **NET-03** | Đổi trạng thái Online / Away | Vào Cài đặt → Trạng thái hoạt động → tắt gạt sang **Tắt hoạt động** | Chấm xanh đổi sang chấm vàng; sau vài giây máy bên kia cũng cập nhật trạng thái `[away]` | [ ] |
| **NET-04** | Tự xóa peer offline sau 10s | Tắt hẳn app ở máy 2 và đợi ~10–12 giây | Máy 1 tự xóa máy 2 khỏi danh sách Online và hiện thông báo hệ thống offline | [ ] |

---

## 3. Chat văn bản, Emote Twemoji, `Win + .` & Thông báo Unread

| ID | Hạng mục | Các bước thực hiện | Kết quả mong đợi | Trạng thái |
| :--- | :--- | :--- | :--- | :---: |
| **MSG-01** | Gửi/nhận tiếng Việt có dấu | Nhắn `"Xin chào, kiểm tra tiếng Việt: ắ ằ ộ ễ ỷ!"` | Cả 2 bên hiển thị đúng dấu, bong bóng bên phải (mình) / bên trái (đối phương) | [ ] |
| **MSG-02** | Bảng chọn Emote Twemoji | Bấm nút mặt cười → chuyển qua lại 4 tab (`Mặt cười`, `Cảm xúc`, `Cử chỉ`, `Biểu tượng`) | Chữ `"Biểu tượng"` hiển thị đúng dấu; icon Twemoji màu sắc nét; click chọn hiện ngay ảnh màu trong ô nhập | [ ] |
| **MSG-03** | Gửi emote thuần & kèm chữ | Gửi riêng `"😀🔥"` và gửi `"Chào bạn 😂❤️"` | Tin chỉ có emote hiện cỡ lớn không nền; tin chữ+emote hiển thị ảnh màu nội dòng, không ký tự lạ | [ ] |
| **MSG-04** | Dùng bảng Emoji Windows (`Win + .`) | Đặt con trỏ vào ô nhập → bấm `Win + .` → chọn emoji bất kỳ (vd `🫠`, `🫶`, `🥑`, `🚀`, `👍🏽`) rồi Enter | Không biến thành ký tự lạ (`??` / ô vuông), gửi đi bên nhận xem được bình thường | [ ] |
| **MSG-05** | Thông báo tin chưa đọc (Unread) | Máy 1 đang ở sảnh chờ (hoặc chat với người khác), Máy 2 gửi 1 emote (`😀`) và 1 tin nhắn rất dài (> 50 ký tự) | Hiện chuông `🔔(2)` ở danh sách bạn bè; thông báo badge hiện `[emote]` cho tin emote và cắt gọn `...` cho tin dài | [ ] |
| **MSG-06** | Thanh cuộn khi ít tin nhắn | Mở một đoạn chat chỉ có 1–3 tin nhắn ngắn | Tin nhắn nằm gọn từ trên xuống, **không bị thanh cuộn đẩy mất khỏi màn hình** | [ ] |

---

## 4. Hệ thống câu lệnh Slash (`/`) & Popup gợi ý

| ID | Hạng mục | Các bước thực hiện | Kết quả mong đợi | Trạng thái |
| :--- | :--- | :--- | :--- | :---: |
| **CMD-01** | Hiện & lọc danh sách gợi ý | Gõ `/` rồi gõ tiếp `he` hoặc `ch` | Bảng gợi ý hiện đủ 7 lệnh (`/list`, `/chat`, `/send`, `/leave`, `/status`, `/help`, `/quit`) và lọc theo chữ đang gõ | [ ] |
| **CMD-02** | Thu nhỏ cửa sổ | Kéo thu nhỏ chiều cao/chiều rộng cửa sổ rồi gõ `/` | Tất cả các dòng gợi ý hiển thị đầy đủ phía trên ô nhập, **không bị che mất phần dưới** | [ ] |
| **CMD-03** | Tự tắt bảng gợi ý | Thử 4 cách: (1) gõ `/help` + **Enter**, (2) click 1 lệnh trong bảng, (3) bấm `Esc`, (4) click ra ngoài ô nhập | Bảng gợi ý tự động biến mất ngay lập tức ở cả 4 trường hợp | [ ] |
| **CMD-04** | Chạy lệnh trực tiếp | Thử lần lượt `/help`, `/list`, `/chat <tên>`, `/status away`, `/status online`, `/leave`, `/quit` | Thực thi đúng chức năng tương ứng ngay trên GUI (kể cả khi chưa chọn bạn chat) | [ ] |
| **CMD-05** | Rời phòng chat | Bấm nút mũi tên rời phòng (`←`) ở góc trên khung chat hoặc gõ `/leave` | Quay về sảnh chờ, thông báo `"Đã rời khỏi cuộc trò chuyện..."` hiển thị **đầy đủ dấu tiếng Việt** | [ ] |

---

## 5. Gửi & Xem Media (Ảnh, GIF, Video, File)

| ID | Hạng mục | Các bước thực hiện | Kết quả mong đợi | Trạng thái |
| :--- | :--- | :--- | :--- | :---: |
| **MED-01** | Gửi ảnh (`.png`, `.jpg`) | Bấm nút đính kèm (`📎`) chọn 1 ảnh → gửi sang máy kia | Ảnh bo góc hiển thị trực tiếp, **không có khung nền bong bóng**; bấm vào ảnh mở xem cỡ lớn | [ ] |
| **MED-02** | Gửi ảnh động (`.gif`) | Gửi 1 file `.gif` | GIF phát tự động, bo góc, **không khung nền bong bóng**, bấm để tạm dừng / phát tiếp | [ ] |
| **MED-03** | Gửi & phát Video (`.mp4`, `.avi`) | Gửi 1 video → bấm vào nút Play ở giữa thumbnail hoặc dưới thanh điều khiển | Video **chạy trực tiếp trong khung chat** (không mở cửa sổ mới), có icon **Play / Pause**, thanh tua và đồng hồ thời gian | [ ] |
| **MED-04** | Gửi tệp tin thường (`.pdf`, `.zip`, `.txt`) | Gửi 1 file dung lượng vài MB | Thanh tiến trình hiện ra dưới khung chat (`0% → 100% ✅`) rồi tự ẩn sau ~3 giây; bên nhận lưu đúng vào `downloads/` | [ ] |

---

## 6. Lưu lịch sử chat (Persistence)

| ID | Hạng mục | Các bước thực hiện | Kết quả mong đợi | Trạng thái |
| :--- | :--- | :--- | :--- | :---: |
| **HIS-01** | Lưu & nạp lại khi mở lại app | Nhắn tin + gửi emote/ảnh với `May2` → tắt hẳn app → mở lại app → click lại vào `May2` | Toàn bộ tin nhắn & media của phiên trước hiện lại đầy đủ theo đúng thứ tự và giờ gửi cũ | [ ] |
| **HIS-02** | Kiểm tra file lưu cục bộ | Mở thư mục `history/` trong thư mục chạy app | Thấy file `<Tên_của_bạn>.json` lưu lịch sử sạch sẽ theo từng đối tác | [ ] |
