"""
Module: ui_gui/chat_view.py
Mục đích: Widget hiển thị lịch sử trò chuyện và ô nhập tin nhắn kèm các nút bấm gửi.

Thư viện cần dùng (Imports):
- `customtkinter`, `tkinter.filedialog`, `typing`, `core_common.models`

Tên Hàm / Tên Lớp & Quy ước Tham số chuẩn:
Class `ChatView(customtkinter.CTkFrame)`:
• `__init__(master: Any, on_send_message: Callable[[str], None], on_send_file: Callable[[str], None], **kwargs)`
  - Khởi tạo khung hiển thị lịch sử, ô nhập text và các nút gửi.
• `set_partner_info(partner_name: str, partner_id: str) -> None`
  - Đặt thông tin người đang trò chuyện cùng lên tiêu đề khung chat.
• `display_history(history: List[ChatMessage]) -> None`
  - Hiển thị toàn bộ lịch sử tin nhắn khi chuyển phòng chat.
• `add_message(sender_name: str, text: str, is_me: bool) -> None`
  - Hiển thị tin nhắn lên TextBox với định dạng màu sắc phân biệt.
• `clear_chat() -> None`
  - Xóa trắng khung chat khi rời phòng.
"""
