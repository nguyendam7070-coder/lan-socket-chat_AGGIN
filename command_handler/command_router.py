"""
Module: command_handler/command_router.py
Mục đích: Tiếp nhận chuỗi người dùng nhập vào, phân tách giữa câu lệnh '/' và tin nhắn thường.

Thư viện cần dùng (Imports):
- `typing`

Tên Hàm / Tên Lớp & Quy ước Tham số chuẩn:
• `parse_command_line(raw_input: str) -> Tuple[str, List[str]]`
  - Bóc tách chuỗi gõ từ bàn phím thành (cmd_name, args_list).
• `is_command(raw_input: str) -> bool`
  - Kiểm tra nhanh chuỗi nhập vào có phải lệnh bắt đầu bằng '/' hay không.
• `route_input(raw_input: str, actions_handler: Any, session_manager: Any, print_notice: Callable[[str], None]) -> bool`
  - Điều hướng: nếu là lệnh '/' gọi command_actions tương ứng, nếu là chat thường chuyển sang send_chat_message().
"""
