"""
Module: mock_testing/mock_controller.py
Mục đích: Giả lập bộ điều khiển logic với 3 người bạn ảo (Minh, Lan, Huy) để test UI mà không cần mạng LAN.

Thư viện cần dùng (Imports):
- `time`, `threading`, `logging`, `typing`, `core_common.models`

Tên Hàm / Tên Lớp & Quy ước Tham số chuẩn:
Class `MockController`:
• `get_online_peers_list() -> List[Peer]`
  - Cung cấp danh sách 3 bạn ảo (Minh, Lan, Huy) với trạng thái online, away.
• `start_chat_with(target_name_or_index: str) -> Optional[Peer]`
  - Giả lập chọn đối tác trò chuyện.
• `send_chat_message(text: str) -> None`
  - Tự động tạo phản hồi tin nhắn giả sau 1–2 giây để kiểm tra hiển thị UI.
• `simulate_file_transfer(filename: str) -> threading.Thread`
  - Giả lập tiến trình gửi/nhận file 0% ... 100% để kiểm thử thanh tiến trình.
"""
