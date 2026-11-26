# 📋 QUY TRÌNH PHÁT TRIỂN & QUẢN LÝ MÃ NGUỒN (GIT WORKFLOW)
**Dự án:** LAN Chat & File Sharing (Python Native Socket)  
**Thành viên:** Khánh, Nguyên, Mạnh  
**Tài liệu tham chiếu:** `pipeline.md`

---

## 1. Nguyên Tắc Cốt Lõi Khi Lập Trình (Coding Rules)

### 1.1. Quy tắc "Vượt tối đa 1 Tier" (N+1 Rule)
* Dự án được chia làm **5 Tier** từ nền tảng lên giao diện (`Tier 1` $\rightarrow$ `Tier 5`).
* Tại một thời điểm, nếu tiến độ chung của nhóm đang ở **Tier N**, các thành viên chỉ được phép code trước tối đa đến **Tier N+1**.
* **Ví dụ:** Nhóm đang hoàn thiện **Tier 1** (`core_common`, `network_framing`), thành viên xong việc sớm chỉ được phép bắt tay vào làm **Tier 2** (`peer_discovery`, `tcp_transport`), **tuyệt đối không nhảy cóc** sang code Tier 3 hay Tier 4.
* **Lý do:** Đảm bảo các tầng dưới chốt xong cấu trúc hàm và dữ liệu (API Contract) trước khi tầng trên gọi tới, tránh tình trạng viết xong phải sửa lại toàn bộ do lệch tham số.

### 1.2. Giữ mã nguồn sạch (Clean Module)
* Không để lại các đoạn code test nháp (`if __name__ == "__main__":`) bên trong các file module thành phần (`constants.py`, `tcp_server.py`, `session_manager.py`...).
* Mọi kiểm thử cục bộ phải được đặt trong thư mục `tests/` hoặc chạy qua `mock_testing/` và phải dọn dẹp sạch trước khi tạo Pull Request.

---

## 2. Phân Bổ Luồng Công Việc Theo Tier (Dựa trên Pipeline)

Để tránh việc thành viên bị rảnh rỗi (chờ đợi) ở giai đoạn đầu, nhóm áp dụng lộ trình triển khai sau:

| Giai đoạn | Khánh | Nguyên | Mạnh | Mục tiêu kiểm thử (DoD) |
| :--- | :--- | :--- | :--- | :--- |
| **Giai đoạn 1**<br>*(Tier 1)* | Code `core_common/`<br>*(Models, Constants, Utils)* | Code `network_framing/`<br>*(Packer, Parser, Socket Reader)* | Chuẩn bị bộ dữ liệu giả lập `mock_testing/` & test case cho Tier 1 | Đóng gói và bóc tách chuẩn 4 header (`PEER`, `MSG`, `FILE`, `BYE`), không dính gói. |
| **Giai đoạn 2**<br>*(Tier 2)* | Code `tcp_transport/`<br>*(Server, Client, Handler)* | Code `peer_discovery/`<br>*(UDP Broadcaster, Listener)* | Code `peer_discovery/`<br>*(Peer Tracker & Timeout 10s)* | 2 máy trong mạng LAN tự nhìn thấy nhau sau 3s và kết nối được TCP. |
| **Giai đoạn 3**<br>*(Tier 3)* | Code `command_handler/`<br>*(Command Actions)* | Code `command_handler/`<br>*(Command Router)* | Code `chat_management/`<br>*(Session, Store, Unread)* | Chạy đủ 7 lệnh `/`, chuyển phòng chat mượt mà, không xung đột luồng (`RLock`). |
| **Giai đoạn 4**<br>*(Tier 4)* | Code `ui_gui/`<br>*(CustomTkinter Dark Mode)* | Code `ui_cli/`<br>*(Console ANSI Redraw)* | Code `file_transfer/`<br>*(Sender & Receiver `.part`)* | Gửi/nhận file 64KB có thanh `%`, giao diện GUI/CLI không bị đơ khi truyền file. |
| **Giai đoạn 5**<br>*(Tier 5)* | Ghép nối `main.py` & Fix bug | Đo kiểm Wireshark & Fix bug | Hoàn thiện Mock Test & Fix bug | Chạy hoàn chỉnh toàn bộ hệ thống, xuất báo cáo & quay demo. |

---

## 3. Quy Trình Quản Lý Nhánh Git & Thứ Tự Merge

### 3.1. Quy tắc đặt tên nhánh (Branch Naming)
Mỗi thư mục tính năng phải được tách ra một nhánh riêng từ nhánh `main` mới nhất. **Không code trực tiếp trên `main`.**
* **Cấu trúc tên nhánh:** Lấy chính xác **tên thư mục đang làm** (không kèm dấu `/`).
* **Danh sách tên nhánh chuẩn theo từng Tier:**
  * **Tier 1:** `core_common`, `network_framing`
  * **Tier 2:** `peer_discovery`, `tcp_transport`
  * **Tier 3:** `chat_management`, `command_handler`
  * **Tier 4:** `file_transfer`, `ui_gui`, `ui_cli`
  * **Tier 5:** `mock_testing`
* *(Lưu ý: Với các thư mục có 2 người cùng làm như `peer_discovery` hoặc `command_handler`, cả hai cùng checkout và làm việc chung trên một nhánh này, nhớ `git pull` trước khi code để tránh đè file của nhau).*

### 3.2. Quyền hạn Merge (Pull Request Only)
* **Các thành viên KHÔNG tự ý merge nhánh của mình vào `main`.**
* Khi hoàn thành xong một thư mục:
  1. Push code lên nhánh tương ứng trên GitHub/GitLab.
  2. Tạo **Pull Request (PR)** yêu cầu gộp vào nhánh `main`.
  3. Tag **Leader / Reviewer** (và thành viên làm module liên quan) vào kiểm tra code.
  4. Chỉ Leader (hoặc người được ủy quyền quản lý `main`) mới bấm nút **Merge** sau khi đã kiểm tra không có xung đột (conflict) và code chạy không lỗi.

### 3.3. Thứ tự Merge bắt buộc: Từ Tier Thấp đến Tier Cao (Bottom-Up)
> ⚠️ **LƯU Ý QUAN TRỌNG:** Nhánh `main` bắt buộc phải tuân thủ thứ tự merge **từ Tier 1 $\rightarrow$ Tier 2 $\rightarrow$ Tier 3 $\rightarrow$ Tier 4 $\rightarrow$ Tier 5**.

1. **Tại sao phải merge Tier thấp trước?**
   * Các module ở Tier cao (như `tcp_transport`, `chat_management`, `ui_gui`) đều phải `import` các hàm và class từ Tier thấp (`core_common`, `network_framing`).
   * Nếu merge Tier cao vào `main` trước khi có Tier thấp, nhánh `main` sẽ bị gãy (lỗi `ImportError`) và không thể chạy kiểm thử tích hợp.
2. **Quy trình đồng bộ khi có Tier mới được merge:**
   * Ngay sau khi **Tier 1** (`core_common`, `network_framing`) được Leader merge thành công vào `main`, các thành viên đang làm **Tier 2** phải thực hiện lệnh cập nhật ngay lập tức trước khi tiếp tục code hoặc tạo PR:
     ```bash
     git checkout main
     git pull origin main
     git checkout ten_thu_muc_dang_lam
     git merge main
     ```
3. **Cách kiểm thử Tier cao khi Tier thấp chưa xong:**
   * Trong lúc chờ Tier thấp merge vào `main`, thành viên code vượt trước 1 Tier (Tier N+1) sẽ kiểm thử độc lập trên nhánh cá nhân bằng dữ liệu giả lập từ `mock_testing/` hoặc viết unit test giả lập (mock object). Tuyệt đối không đưa dữ liệu giả lập cứng (hardcode) vào code chính khi tạo PR.

---

## 4. Checklist Trước Khi Tạo Pull Request (PR)

Trước khi gửi yêu cầu merge cho Leader, thành viên tự kiểm tra 5 mục sau:
- [ ] Đã kéo code mới nhất từ `main` về nhánh của mình và xử lý hết xung đột (nếu có).
- [ ] Các nhánh của Tier thấp hơn mà module này phụ thuộc đã được merge vào `main`.
- [ ] Đã xóa toàn bộ code test nháp, `print()` debug thừa và các thư viện import không sử dụng.
- [ ] Đặt tên biến, hàm rõ ràng, tuân thủ đúng các hằng số quy định trong `core_common/constants.py`.
- [ ] Code chạy ổn định trên máy cá nhân không báo lỗi cú pháp hay ngoại lệ chưa xử lý.