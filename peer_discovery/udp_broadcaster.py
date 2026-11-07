"""
Module: peer_discovery/udp_broadcaster.py
Mục đích: Phát bản tin hiện diện định kỳ (3s) ra mạng LAN cổng UDP 9999.

Quy ước Dữ liệu (System Architecture):
- Đầu vào (Input):
    + Thông tin định danh của chính mình: (my_name: str, my_tcp_port: int)
    + Trạng thái hiện tại: (status: str, "online" hoặc "away")
    + Hằng số từ core_common: (UDP_PORT=9999, BROADCAST_INTERVAL=3.0)
- Đầu ra (Output):
    + Gói tin UDP Datagram phát tán tới địa chỉ broadcast ('<broadcast>' hoặc '127.255.255.255'):
        * Định dạng: `HELLO|<name>|<tcp_port>|<status>`
"""

