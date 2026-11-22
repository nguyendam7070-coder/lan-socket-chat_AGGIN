"""
Module: chat_management/unread_tracker.py
Mục đích: Đếm và quản lý số tin nhắn chưa đọc khi có người thứ ba nhắn tới.

Thư viện cần dùng (Imports):
- `threading`, `typing`

Tên Hàm / Tên Lớp & Quy ước Tham số chuẩn:
Class `UnreadTracker`:
• `increment_unread(peer_id: str) -> int`
  - Tăng số tin chưa đọc của peer_id lên 1 khi người đó gửi tin mà chưa mở khung chat.
• `get_unread_count(peer_id: str) -> int`
  - Lấy số tin nhắn chưa đọc của một peer cụ thể (mặc định 0).
• `reset_unread(peer_id: str) -> None`
  - Đặt lại số tin nhắn chưa đọc về 0 khi người dùng bấm vào xem chat.
• `has_unread() -> bool`
  - Kiểm tra xem có bất kỳ ai có tin nhắn chưa đọc hay không.
• `get_all_unread() -> Dict[str, int]`
  - Lấy bản sao từ điển toàn bộ các người có tin chưa đọc để hiển thị chuông 🔔(N).
"""
