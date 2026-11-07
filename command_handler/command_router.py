"""
Module: command_handler/command_router.py
Mục đích: Tiếp nhận chuỗi người dùng nhập vào, phân tách giữa câu lệnh '/' và tin nhắn thường.

Quy ước Dữ liệu (System Architecture):
- Đầu vào (Input):
    + Chuỗi thô nhập từ UI hoặc CLI: (raw_input: str)
- Đầu ra (Output):
    + Điều hướng luồng xử lý:
        * Nếu bắt đầu bằng '/': Gọi hàm tương ứng trong `command_actions.py`.
        * Nếu là văn bản thường: Chuyển sang `session_manager.send_chat_message(text)`.
    + `parse_command_line(raw_input: str) -> tuple[str, list[str]]`: (cmd_name, args_list)
"""

