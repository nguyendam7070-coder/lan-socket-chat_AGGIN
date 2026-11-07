"""
Module: command_handler/command_actions.py
Mục đích: Thực thi logic chi tiết của 7 câu lệnh điều khiển hệ thống.

Quy ước Dữ liệu (System Architecture):
- Đầu vào (Input):
    + Tên lệnh và tham số: (cmd: str, args: list[str])
    + Tham chiếu đến Tầng Logic (SessionManager, PeerTracker, FileTransfer).
- Đầu ra (Output):
    + Thực thi hành vi tương ứng:
        * `/list`: Trích xuất danh sách peer từ PeerTracker và in ra màn hình.
        * `/chat <name|index>`: Gọi `session_manager.start_chat_with(...)`.
        * `/send <file>`: Kích hoạt gửi file qua `file_sender.py`.
        * `/leave`: Thoát phiên chat hiện tại.
        * `/status <online|away>`: Cập nhật trạng thái bản thân và phát lại broadcast.
        * `/help`: Hiển thị hướng dẫn cú pháp 7 lệnh.
        * `/quit`: Dừng toàn bộ luồng và thoát chương trình.
"""

