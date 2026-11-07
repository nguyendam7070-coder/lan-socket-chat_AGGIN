"""
Module: chat_management/unread_tracker.py
Mục đích: Đếm và quản lý số tin nhắn chưa đọc khi có người thứ ba nhắn tới.

Quy ước Dữ liệu (System Architecture):
- Đầu vào (Input):
    + Tín hiệu tin nhắn đến: (peer_id: str)
    + Trạng thái người đang mở chat: (current_partner_id: str | None)
    + Yêu cầu đặt lại bộ đếm: `reset_unread(peer_id: str)`
- Đầu ra (Output):
    + `increment_unread(peer_id) -> int`: Số lượng tin chưa đọc mới của peer đó.
    + `get_unread_count(peer_id) -> int`: Trả về số tin nhắn chưa đọc hiện tại.
    + `has_unread() -> bool`: Kiểm tra có bất kỳ ai có tin chưa đọc không.
"""

