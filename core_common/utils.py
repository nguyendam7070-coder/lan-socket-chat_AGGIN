"""
Module: core_common/utils.py
Mục đích: Cung cấp các hàm tiện ích mạng và hệ thống tập tin.

Quy ước Dữ liệu (System Architecture):
- Đầu vào (Input):
    + Yêu cầu kiểm tra môi trường mạng từ Tầng Mạng (không đối số).
    + Dung lượng file dạng byte (size_in_bytes: int) từ Tầng Truyền File.
- Đầu ra (Output):
    + `get_all_local_ips() -> list[str]`: Danh sách các địa chỉ IP nội bộ của máy.
    + `ensure_download_dir() -> str`: Đường dẫn thư mục `downloads/` hợp lệ trên ổ cứng.
    + `format_file_size(size_in_bytes: int) -> str`: Chuỗi định dạng dung lượng thân thiện (B, KB, MB).
"""

