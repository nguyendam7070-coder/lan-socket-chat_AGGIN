"""
Module: command_handler/command_actions.py
Mục đích: Thực thi logic chi tiết của 7 câu lệnh điều khiển hệ thống.

Thư viện cần dùng (Imports):
- `os`, `typing`

Tên Hàm / Tên Lớp & Quy ước Tham số chuẩn:
• `handle_list(tracker: Any, print_callback: Callable[[str], None]) -> None`
  - Thực thi lệnh /list: In danh sách bạn bè online kèm STT, Tên, IP:Port và trạng thái.
• `handle_chat(args: List[str], session_manager: Any, tracker: Any, print_callback: Callable[[str], None]) -> None`
  - Thực thi lệnh /chat <tên|STT>: Mở phiên trò chuyện với người được chỉ định.
• `handle_send(args: List[str], session_manager: Any, file_sender_callback: Callable, print_callback: Callable[[str], None]) -> None`
  - Thực thi lệnh /send <file>: Kích hoạt gửi file tới đối tác đang chat qua file_sender.py.
• `handle_leave(session_manager: Any, print_callback: Callable[[str], None]) -> None`
  - Thực thi lệnh /leave: Rời khỏi phiên chat hiện tại về sảnh chờ.
• `handle_status(args: List[str], change_status_callback: Callable, print_callback: Callable[[str], None]) -> None`
  - Thực thi lệnh /status <online|away>: Cập nhật trạng thái bản thân và phát lại broadcast.
• `handle_help(print_callback: Callable[[str], None]) -> None`
  - Thực thi lệnh /help: Hiển thị hướng dẫn cú pháp 7 lệnh chuẩn.
• `handle_quit(quit_callback: Callable, print_callback: Callable[[str], None]) -> None`
  - Thực thi lệnh /quit: Dừng toàn bộ luồng và thoát chương trình an toàn.
"""
