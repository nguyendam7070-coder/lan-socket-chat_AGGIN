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
    from ui_gui.icon_loader import create_avatar_with_status, load_icon
except ImportError:
    from .icon_loader import create_avatar_with_status, load_icon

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
                """Khởi tạo lớp Peer dự phòng khi chạy thử nghiệm độc lập module giao diện."""
                self.name = name
                self.ip = ip
                self.tcp_port = int(tcp_port)
                self.status = status
                self.last_seen = last_seen

            @property
            def peer_id(self) -> str:
                """Trả về chuỗi định danh `ip:tcp_port` cho lớp Peer dự phòng."""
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
        self.peer_buttons: Dict[str, Any] = {}
        self._peer_items: Dict[str, Dict[str, Any]] = {}
        self._current_theme: Optional[Dict[str, Any]] = None
        self._bell_icon = load_icon("bell.png", (13, 13))

        self.grid_columnconfigure(0, weight=1)

    def _get_peer_colors(self, is_active: bool) -> tuple:
        """Trả về bộ ba màu (nền thẻ, màu hover, màu chữ) tùy theo thẻ peer có đang được chọn hay không và theo theme."""
        if self._current_theme:
            btn_fg = self._current_theme.get("active_peer", "#dbeafe") if is_active else "transparent"
            hover_color = self._current_theme.get("active_peer_hover", "#bfdbfe") if is_active else self._current_theme.get("normal_peer_hover", "#e2e8f0")
            text_color = self._current_theme.get("text_main", "#0f172a")
        else:
            btn_fg = ("#1f538d", "#2471a3") if is_active else "transparent"
            hover_color = ("#14375e", "#1b4f72") if is_active else ("gray85", "gray25")
            text_color = "#0f172a"
        return btn_fg, hover_color, text_color

    def render_peers(
        self,
        peers: List[Peer],
        unread_counts: Dict[str, int],
        current_partner_id: Optional[str] = None
    ) -> None:
        """
        Vẽ lại các nút bấm tương ứng với từng bạn bè:
        - Tên và IP:Port.
        - Chấm trạng thái: online (xanh), away (vàng).
        - Chuông thông báo tin chưa đọc: 🔔(N).
        """
        if current_partner_id is not None:
            self.current_partner_id = current_partner_id

        # Xóa các widget cũ trước khi render lại
        for widget in self.winfo_children():
            widget.destroy()
        self.peer_buttons.clear()
        self._peer_items.clear()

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

        for peer in peers:
            pid = peer.peer_id
            is_active = (pid == self.current_partner_id)

            status_lower = peer.status.lower() if peer.status else "online"

            unread = unread_counts.get(pid, 0)

            status_text = "" if status_lower == "online" else f" [{status_lower}]"
            info_text = f"{peer.name}{status_text}\n{pid}"

            btn_fg, _, text_color = self._get_peer_colors(is_active)

            card = customtkinter.CTkFrame(
                self,
                fg_color=btn_fg,
                corner_radius=8,
                height=56,
                cursor="hand2"
            )
            card.pack(fill="x", padx=4, pady=6)
            card.pack_propagate(False)

            avatar_img = create_avatar_with_status(
                name=peer.name,
                status=status_lower,
                size=38,
                dot_size=12,
            )
            avatar_label = customtkinter.CTkLabel(
                card,
                text="",
                image=avatar_img,
                fg_color="transparent",
                cursor="hand2"
            )
            avatar_label.pack(side="left", padx=(10, 10))

            info_label = customtkinter.CTkLabel(
                card,
                text=info_text,
                text_color=text_color,
                anchor="w",
                justify="left",
                font=customtkinter.CTkFont(size=12, weight="bold" if is_active else "normal"),
                fg_color="transparent",
                cursor="hand2"
            )
            info_label.pack(side="left", fill="both", expand=True, padx=(0, 6), pady=4)

            bind_widgets = [card, avatar_label, info_label]
            if unread > 0:
                unread_label = customtkinter.CTkLabel(
                    card,
                    text=f" {unread}" if self._bell_icon else f"🔔 {unread}",
                    image=self._bell_icon,
                    compound="left",
                    text_color=text_color,
                    font=customtkinter.CTkFont(size=11, weight="bold"),
                    fg_color="transparent",
                    cursor="hand2",
                )
                unread_label.pack(side="right", padx=(0, 10))
                bind_widgets.append(unread_label)

            def _on_enter(_e: Any, p_id: str = pid) -> None:
                """Đổi màu nền thẻ peer sang màu hover khi con trỏ chuột di vào."""
                item = self._peer_items.get(p_id)
                if item:
                    _, hover_c, _ = self._get_peer_colors(p_id == self.current_partner_id)
                    item["card"].configure(fg_color=hover_c)

            def _on_leave(_e: Any, p_id: str = pid) -> None:
                """Khôi phục màu nền thẻ peer khi con trỏ chuột rời khỏi thẻ."""
                item = self._peer_items.get(p_id)
                if item:
                    fg_c, _, _ = self._get_peer_colors(p_id == self.current_partner_id)
                    item["card"].configure(fg_color=fg_c)

            for w in bind_widgets:
                w.bind("<Button-1>", lambda _e, p_id=pid: self._on_peer_click(p_id))
                w.bind("<Enter>", _on_enter)
                w.bind("<Leave>", _on_leave)

            self.peer_buttons[pid] = card
            self._peer_items[pid] = {
                "card": card,
                "avatar_label": avatar_label,
                "avatar_img": avatar_img,
                "info_label": info_label,
            }

    def highlight_peer(self, peer_id: str) -> None:
        """
        Làm nổi bật người đang được chọn trò chuyện và đưa các nút khác về trạng thái thường.
        """
        self.current_partner_id = peer_id

        for pid, item in self._peer_items.items():
            is_active = (pid == peer_id)
            fg_c, _, text_c = self._get_peer_colors(is_active)
            item["card"].configure(fg_color=fg_c)
            item["info_label"].configure(
                text_color=text_c,
                font=customtkinter.CTkFont(size=12, weight="bold" if is_active else "normal")
            )

    def apply_theme(self, theme: Dict[str, Any]) -> None:
        """
        Cập nhật toàn bộ màu sắc của danh sách bạn bè theo bảng màu Theme.
        """
        self._current_theme = theme
        self.configure(fg_color=theme.get("sidebar_bg", "#ffffff"))

        for pid, item in self._peer_items.items():
            is_active = (pid == self.current_partner_id)
            fg_c, _, text_c = self._get_peer_colors(is_active)
            item["card"].configure(fg_color=fg_c)
            item["info_label"].configure(text_color=text_c)

    def _on_peer_click(self, peer_id: str) -> None:
        """Xử lý sự kiện khi người dùng click vào một bạn bè trong danh sách."""
        self.highlight_peer(peer_id)
        if self.on_peer_selected:
            self.on_peer_selected(peer_id)
