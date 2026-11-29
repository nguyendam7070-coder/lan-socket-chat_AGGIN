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

from typing import Any, Callable, List, Tuple


def is_command(raw_input: str) -> bool:
    """Kiểm tra chuỗi người dùng nhập có phải câu lệnh bắt đầu bằng dấu `/` hay không."""
    return raw_input.strip().startswith("/")


def parse_command_line(raw_input: str) -> Tuple[str, List[str]]:
    """Tách dòng lệnh thành tuple (tên_lệnh_chữ_thường, danh_sách_tham_số)."""
    stripped = raw_input.strip()
    if not stripped:
        return ("", [])
    parts = stripped.split()
    cmd_name = parts[0].lower()
    args_list = parts[1:]
    return (cmd_name, args_list)


def route_input(
    raw_input: str,
    actions_handler: Any,
    session_manager: Any,
    print_notice: Callable[[str], None],
) -> bool:
    """Điều hướng dữ liệu nhập: nếu không bắt đầu bằng `/` thì gửi tin nhắn chat; nếu là lệnh thì gọi handler tương ứng (trả False khi `/quit`)."""
    if not raw_input or not raw_input.strip():
        return True

    if not is_command(raw_input):
        session_manager.send_chat_message(raw_input)
        return True

    cmd_name, args_list = parse_command_line(raw_input)

    if cmd_name == "/list":
        actions_handler.handle_list()
    elif cmd_name == "/chat":
        target = " ".join(args_list)
        actions_handler.handle_chat(target)
    elif cmd_name == "/send":
        filepath = " ".join(args_list)
        actions_handler.handle_send(filepath)
    elif cmd_name == "/leave":
        actions_handler.handle_leave()
    elif cmd_name == "/status":
        new_status = args_list[0].lower() if args_list else ""
        actions_handler.handle_status(new_status)
    elif cmd_name == "/help":
        actions_handler.handle_help()
    elif cmd_name == "/quit":
        actions_handler.handle_quit()
        return False
    else:
        print_notice(f"Lệnh không hợp lệ: {cmd_name}. Gõ /help để xem hướng dẫn.")

    return True

