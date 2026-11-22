"""
Module: ui_gui/main_window.py
Mục đích: Lớp cửa sổ chính (CustomTkinter Dark Mode) tích hợp Sidebar và Chat Area.

Thư viện cần dùng (Imports):
- `customtkinter`, `typing`, `core_common.models`, `ui_gui` components

Tên Hàm / Tên Lớp & Quy ước Tham số chuẩn:
Class `MainWindow(customtkinter.CTk)`:
• `__init__(my_name: str, my_tcp_port: int, controller: Any)`
  - Khởi tạo cửa sổ CustomTkinter Dark Mode tích hợp Sidebar và Chat Area.
• `update_peer_list(peers: List[Peer], unread_counts: Dict[str, int]) -> None`
  - Hàm thread-safe cập nhật danh sách bạn bè từ luồng mạng: `self.after(0, ...)`.
• `append_chat_message(sender_name: str, text: str, is_me: bool) -> None`
  - Cập nhật tin nhắn mới lên khung chat thread-safe: `self.after(0, ...)`.
• `update_file_progress(direction: str, filename: str, total_size: int, pct: int, done: bool) -> None`
  - Cập nhật thanh tiến trình gửi/nhận file.
• `show_system_notice(notice: str) -> None`
  - Hiển thị thông báo hệ thống lên giao diện.
• `on_closing() -> None`
  - Xử lý khi đóng cửa sổ: dọn dẹp tài nguyên và tắt ứng dụng an toàn.
"""
