"""
Module: file_transfer/file_receiver.py
Mục đích: Nhận luồng byte file từ socket, lưu vào file tạm .part và đổi tên khi hoàn tất.

Quy ước Dữ liệu (System Architecture):
- Đầu vào (Input):
    + Thông tin file từ header: (filename: str, total_size: int)
    + Socket kết nối nhận: (sock: socket.socket)
    + Thư mục lưu: (downloads/ từ `core_common/utils.py`)
- Đầu ra (Output):
    + Ghi dữ liệu vào file tạm: `downloads/<filename>.part`.
    + Báo tiến độ nhận:
        * `progress_callback(direction="rx", filename=..., total_bytes=..., pct=int, done=bool)`
    + Khi thành công: Đổi tên thành file chính thức `downloads/<filename>`.
    + Khi đứt mạng/lỗi: Tự động xóa file `.part` dở dang để bảo vệ ổ cứng.
"""

