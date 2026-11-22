"""
Module: ui_cli/console_app.py
Mục đích: Ứng dụng dòng lệnh độc lập chạy với cờ `--cli`.

Thư viện cần dùng (Imports):
- `sys`, `msvcrt`, `threading`, `logging`, `typing`, `command_handler`, `ui_cli.ansi_display`

Tên Hàm / Tên Lớp & Quy ước Tham số chuẩn:
• `run_cli(my_name: str, my_port: int, controller: Any) -> None`
  - Khởi chạy giao diện dòng lệnh: đăng ký callback in tin nhắn, chạy luồng đọc bàn phím và giữ tiến trình.
• `_keyboard_listener_loop(controller: Any, input_buffer: List[str], print_lock: threading.Lock) -> None`
  - Vòng lặp đọc phím qua msvcrt.getwch() (trên Windows) vào input_buffer; khi nhấn Enter gửi sang command_router.py.
"""
