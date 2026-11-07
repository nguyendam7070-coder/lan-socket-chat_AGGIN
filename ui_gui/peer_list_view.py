"""
Module: ui_gui/peer_list_view.py
Mục đích: Widget hiển thị danh sách bạn bè trực tuyến bên cột trái cửa sổ GUI.

Quy ước Dữ liệu (System Architecture):
- Đầu vào (Input):
    + Danh sách bạn bè cập nhật: (peers: list[Peer])
    + Số lượng tin chưa đọc: (unread_counts: dict[str, int])
- Đầu ra (Output):
    + Vẽ lại các nút bấm tương ứng với từng bạn bè:
        * Tên và IP:Port.
        * Chấm trạng thái: Xanh lá `🟢` (online) hoặc Vàng `🟡` (away).
        * Huy hiệu thông báo tin mới: `🔔(N)`.
    + Sự kiện click chuột: Gọi `session_manager.start_chat_with(peer_id)`.
"""

