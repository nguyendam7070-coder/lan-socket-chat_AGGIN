"""
Module: peer_discovery/udp_listener.py
Mục đích: Lắng nghe cổng UDP 9999 để phát hiện bạn bè trong mạng LAN.

Quy ước Dữ liệu (System Architecture):
- Đầu vào (Input):
    + Cổng UDP lắng nghe (9999).
    + Danh sách IP nội bộ từ `core_common/utils.py` (để lọc bỏ gói tin của chính mình).
- Đầu ra (Output):
    + Dữ liệu bóc tách từ gói tin UDP hợp lệ:
        * Callback gọi sang `peer_tracker.py` hoặc Tầng Logic:
        * `on_peer_hello(name: str, sender_ip: str, tcp_port: int, status: str)`
"""

