"""
Module: ui_gui/peer_list_view.py
Mục đích: Widget hiển thị danh sách bạn bè trực tuyến bên cột trái cửa sổ GUI.
Bổ sung: Hỗ trợ đổi Theme động (apply_theme).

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
• `apply_theme(theme: Dict[str, Any]) -> None`
  - Cập nhật màu sắc các nút bấm và khung danh sách theo Theme.
"""

from typing import Any, Callable, Dict, List, Optional
import customtkinter

try:
    from core_common.models import Peer
except ImportError:
    try:
        from ..core_common.models import Peer
    except ImportError:
        # Fallback định nghĩa cấu trúc dữ liệu nếu chạy test độc lập
        class Peer:  # type: ignore
            def __init__(
                self,
                name: str = "",
                ip: str = "",
                tcp_port: int = 0,
                status: str = "online",
                last_seen: Optional[float] = None
            ) -> None:
                self.name = name
                self.ip = ip
                self.tcp_port = int(tcp_port)
                self.status = status
                self.last_seen = last_seen

            @property
            def peer_id(self) -> str:
                return f"{self.ip}:{self.tcp_port}"


class PeerListView(customtkinter.CTkScrollableFrame):
    """
    Widget dạng danh sách cuộn hiển thị danh sách các Peer trong mạng LAN.
    Mỗi Peer được biểu diễn bằng một nút bấm có biểu tượng trạng thái và số tin chưa đọc.
    """

    def __init__(
        self,
        master: Any,
        on_peer_selected: Callable[[str], None],
        **kwargs
    ) -> None:
        """
        Khởi tạo khung cuộn danh sách bạn bè.
        """
        super().__init__(master, **kwargs)

        self.on_peer_selected = on_peer_selected
        self.current_partner_id: Optional[str] = None
        self.peer_buttons: Dict[str, customtkinter.CTkButton] = {}
        self._current_theme: Optional[Dict[str, Any]] = None

        self.grid_columnconfigure(0, weight=1)

    def render_peers(
        self,
        peers: List[Peer],
        unread_counts: Dict[str, int],
        current_partner_id: Optional[str] = None
    ) -> None:
        """
        Vẽ lại các nút bấm tương ứng với từng bạn bè:
        - Tên và IP:Port.
        - Chấm trạng thái: 🟢 online, 🟡 away.
        - Chuông thông báo tin chưa đọc: 🔔(N).
        """
        if current_partner_id is not None:
            self.current_partner_id = current_partner_id

        # Xóa các widget cũ trước khi render lại
        for widget in self.winfo_children():
            widget.destroy()
        self.peer_buttons.clear()

        muted_color = "gray60"
        if self._current_theme:
            muted_color = self._current_theme.get("text_muted", "gray60")

        if not peers:
            empty_label = customtkinter.CTkLabel(
                self,
                text="Chưa phát hiện bạn bè nào\ntrong mạng LAN...",
                font=customtkinter.CTkFont(size=12, slant="italic"),
                text_color=muted_color
            )
            empty_label.pack(pady=20, padx=10)
            return

        for index, peer in enumerate(peers):
            pid = peer.peer_id
            is_active = (pid == self.current_partner_id)

            status_lower = peer.status.lower() if peer.status else "online"
            status_dot = "🟢" if status_lower == "online" else "🟡"

            unread = unread_counts.get(pid, 0)
            unread_tag = f"  🔔({unread})" if unread > 0 else ""

            button_text = f"{status_dot} {peer.name} [{status_lower}]\n   {pid}{unread_tag}"

            # Lấy màu sắc từ theme hiện tại nếu có
            if self._current_theme:
                btn_fg = self._current_theme.get("active_peer", "#1f538d") if is_active else self._current_theme.get("normal_peer", "#383838")
                hover_color = self._current_theme.get("active_peer_hover", "#14375e") if is_active else self._current_theme.get("normal_peer_hover", "#454545")
                text_color = self._current_theme.get("text_main", "#ffffff")
            else:
                btn_fg = ("#1f538d", "#2471a3") if is_active else ("gray85", "gray25")
                hover_color = ("#14375e", "#1b4f72") if is_active else ("gray75", "gray35")
                text_color = "#ffffff"

            btn = customtkinter.CTkButton(
                self,
                text=button_text,
                text_color=text_color,
                anchor="w",
                font=customtkinter.CTkFont(size=12, weight="bold" if is_active else "normal"),
                fg_color=btn_fg,
                hover_color=hover_color,
                height=48,
                corner_radius=6,
                command=lambda p_id=pid: self._on_peer_click(p_id)
            )
            btn.pack(fill="x", padx=4, pady=3)
            self.peer_buttons[pid] = btn

    def highlight_peer(self, peer_id: str) -> None:
        """
        Làm nổi bật người đang được chọn trò chuyện và đưa các nút khác về trạng thái thường.
        """
        self.current_partner_id = peer_id

        if self._current_theme:
            active_fg = self._current_theme.get("active_peer", "#1f538d")
            active_hover = self._current_theme.get("active_peer_hover", "#14375e")
            normal_fg = self._current_theme.get("normal_peer", "#383838")
            normal_hover = self._current_theme.get("normal_peer_hover", "#454545")
        else:
            active_fg = ("#1f538d", "#2471a3")
            active_hover = ("#14375e", "#1b4f72")
            normal_fg = ("gray85", "gray25")
            normal_hover = ("gray75", "gray35")

        for pid, btn in self.peer_buttons.items():
            if pid == peer_id:
                btn.configure(
                    fg_color=active_fg,
                    hover_color=active_hover,
                    font=customtkinter.CTkFont(size=12, weight="bold")
                )
            else:
                btn.configure(
                    fg_color=normal_fg,
                    hover_color=normal_hover,
                    font=customtkinter.CTkFont(size=12, weight="normal")
                )

    def apply_theme(self, theme: Dict[str, Any]) -> None:
        """
        Cập nhật toàn bộ màu sắc của danh sách bạn bè theo bảng màu Theme.
        """
        self._current_theme = theme
        card_bg = theme.get("sidebar_bg", "#2b2b2b")
        self.configure(fg_color=theme.get("textbox_bg", "#1f1f1f"))

        active_fg = theme.get("active_peer", "#1f538d")
        active_hover = theme.get("active_peer_hover", "#14375e")
        normal_fg = theme.get("normal_peer", "#383838")
        normal_hover = theme.get("normal_peer_hover", "#454545")
        text_color = theme.get("text_main", "#ffffff")

        for pid, btn in self.peer_buttons.items():
            is_active = (pid == self.current_partner_id)
            btn.configure(
                fg_color=active_fg if is_active else normal_fg,
                hover_color=active_hover if is_active else normal_hover,
                text_color=text_color
            )

    def _on_peer_click(self, peer_id: str) -> None:
        """Xử lý sự kiện khi người dùng click vào một bạn bè trong danh sách."""
        self.highlight_peer(peer_id)
        if self.on_peer_selected:
            self.on_peer_selected(peer_id)
