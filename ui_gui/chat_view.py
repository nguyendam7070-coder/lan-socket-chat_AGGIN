"""
Module: ui_gui/chat_view.py
Mục đích: Widget hiển thị lịch sử trò chuyện và ô nhập tin nhắn kèm các nút bấm gửi.

Quy ước Dữ liệu (System Architecture):
- Đầu vào (Input):
    + Lịch sử trò chuyện: (history: list[ChatMessage])
    + Tin nhắn mới nhận: (sender_name: str, text: str, is_me: bool)
    + Tên người đang trò chuyện cùng.
- Đầu ra (Output):
    + Hiển thị tin nhắn lên khung cuộn (TextBox) với định dạng màu sắc phân biệt.
    + Sự kiện bấm `Send` hoặc nhấn Enter: Chuyển text đến `command_router.py`.
    + Nút bấm `📎 Send File`: Mở hộp thoại chọn file của hệ điều hành.
"""

