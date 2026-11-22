"""
Module: ui_cli/ansi_display.py
Mục đích: Quản lý hiển thị ký tự và vẽ lại dòng lệnh (Redraw) bằng mã điều khiển ANSI.

Thư viện cần dùng (Imports):
- `sys`, `threading`

Tên Hàm / Tên Lớp & Quy ước Tham số chuẩn:
• `clear_current_line() -> None`
  - Sử dụng mã ANSI `\r\033[K` để xóa sạch dòng hiện tại con trỏ đang đứng.
• `print_message_clean(text: str, current_buffer: str, print_lock: threading.Lock, prompt: str = "> ") -> None`
  - Xóa dòng đang gõ dở (`\r\033[K`), in dòng tin nhắn mới đến, khôi phục lại dấu nhắc `> ` cùng chuỗi đang gõ dở nguyên vẹn.
• `redraw_prompt(current_buffer: str, prompt: str = "> ") -> None`
  - Vẽ lại dòng dấu nhắc và bộ đệm ký tự người dùng đang gõ.
"""
