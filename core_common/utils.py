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

import os
import socket
from typing import List
from .constants import DOWNLOAD_DIR

def get_all_local_ips() ->List[str]:
    """Thu thập mọi địa chỉ IPv4 nội bộ của máy (luôn gồm 127.0.0.1) qua hostname và UDP socket giả lập."""
    ips = {"127.0.0.1"}

    #Lấy danh sách các IP thông qua hostname
    try:
        hostname = socket.gethostname()
        for ip in socket.gethostbyname_ex(hostname)[2]:
            if not ip.startswith("127."):
                ips.add(ip)
    except Exception:
        pass

    #Mở 1 UDP dummy socket để xác định IP card mạng chính đang kết nối ra ngoài
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8",80))
        primary_ip = s.getsockname()[0]
        ips.add(primary_ip)
        s.close()
    except Exception:
        pass

    return list(ips)


#Kiểm tra, tạo thư mục lưu file tải về và trả đường dẫn hợp lệ
def ensure_download_dir() -> str:
    os.makedirs(DOWNLOAD_DIR, exist_ok=True)
    return DOWNLOAD_DIR

#Định dạng kích thước file
def format_file_size(size_in_bytes: int) -> str:
    if size_in_bytes < 1024:
        return f"{size_in_bytes} B"
    elif size_in_bytes < 1024 * 1024:
        return f"{size_in_bytes/1024:.1f} KB"
    else:
        return f"{size_in_bytes / (1024 * 1024):.1f} MB"

