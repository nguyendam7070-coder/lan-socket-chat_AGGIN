"""
Module: ui_gui/peer_list_view.py
Mục đích: Widget hiển thị danh sách bạn bè trực tuyến bên cột trái cửa sổ GUI.

Thư viện cần dùng (Imports):
- `customtkinter`, `typing`, `core_common.models`

Tên Hàm / Tên Lớp & Quy ước Tham số chuẩn:
Class `PeerListView(customtkinter.CTkScrollableFrame)`:
• `__init__(master: Any, on_peer_selected: Callable[[str], None], **kwargs)`
  - Khởi tạo khung cuộn danh sách bạn bè.
• `render_peers(peers: List[Peer], unread_counts: Dict[str, int], current_partner_id: Optional[str] = None) -> None`
  - Vẽ lại các nút bấm tương ứng với từng bạn bè: Tên và IP:Port, chấm trạng thái (🟢 online, 🟡 away), chuông thông báo 🔔(N).
• `highlight_peer(peer_id: str) -> None`
  - Làm nổi bật người đang được chọn trò chuyện.
"""
