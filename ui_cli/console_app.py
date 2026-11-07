"""
Module: ui_cli/console_app.py
Mục đích: Ứng dụng dòng lệnh độc lập chạy với cờ `--cli`.

Quy ước Dữ liệu (System Architecture):
- Đầu vào (Input):
    + Tham số dòng lệnh: (name: str, port: int)
    + Bộ điều phối logic: (controller: ChatController / SessionManager)
- Đầu ra (Output):
    + Vòng lặp đọc bàn phím qua `msvcrt.getwch()` (trên Windows) vào bộ đệm `input_buffer`.
    + Khi nhấn Enter: Gửi toàn bộ chuỗi đến `command_router.py`.
    + Đảm bảo chạy an toàn đa luồng giữa luồng đọc phím và luồng in tin nhắn đến.
"""

