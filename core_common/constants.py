"""
Module: core_common/constants.py
Mục đích: Định nghĩa các hằng số cấu hình chuẩn toàn hệ thống.

Quy ước Dữ liệu (System Architecture):
- Đầu vào (Input):
    + Không nhận đầu vào từ module khác.
- Đầu ra (Output):
    + Cung cấp hằng số cho Tầng Mạng:
        * UDP_PORT: int (mặc định 9999)
        * BROADCAST_INTERVAL: float (3.0s)
        * CHUNK_SIZE: int (65536 bytes)
    + Cung cấp hằng số cho Tầng Logic:
        * PEER_TIMEOUT: float (10.0s)
        * DOWNLOAD_DIR: str ("downloads")
"""

