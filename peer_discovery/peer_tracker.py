"""
Module: peer_discovery/peer_tracker.py
Mục đích: Quản lý danh bạ trực tuyến (Online list) và tự động xóa peer hết hạn (10s).

Quy ước Dữ liệu (System Architecture):
- Đầu vào (Input):
    + Tín hiệu từ `udp_listener.py`: (name: str, sender_ip: str, tcp_port: int, status: str)
    + Yêu cầu kiểm tra từ Timer loop (quét mỗi 1s).
- Đầu ra (Output):
    + Danh sách các đối tượng Peer đang online:
        * `get_online_peers() -> list[Peer]`
    + Tín hiệu thông báo thay đổi (callback lên Tầng Logic / UI):
        * `on_peers_updated(peer_list)`
        * `on_peer_offline(peer: Peer)`
"""
