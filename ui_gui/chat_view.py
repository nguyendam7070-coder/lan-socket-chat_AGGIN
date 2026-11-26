"""
Module: ui_gui/chat_view.py
Mục đích: Widget hiển thị lịch sử trò chuyện phong cách Messenger/Zalo (tin nhắn trái/phải),
ô nhập tin nhắn kèm các nút bấm gửi, animation thác nước và hỗ trợ Theme.

Thư viện cần dùng (Imports):
- `customtkinter`, `tkinter.filedialog`, `typing`, `core_common.models`

Tên Hàm / Tên Lớp & Quy ước Tham số chuẩn:
Class `ChatView(customtkinter.CTkFrame)`:
• `__init__(master: Any, on_send_message: Callable[[str], None], on_send_file: Callable[[str], None], **kwargs)`
  - Khởi tạo khung hiển thị lịch sử bong bóng chat, ô nhập text và các nút gửi.
• `set_partner_info(partner_name: str, partner_id: str) -> None`
  - Đặt thông tin người đang trò chuyện cùng lên tiêu đề khung chat.
• `display_history(history: List[ChatMessage], animated: bool = True) -> None`
  - Hiển thị toàn bộ lịch sử tin nhắn khi chuyển phòng chat (có animation cascade).
• `add_message(sender_name: str, text: str, is_me: bool) -> None`
  - Thêm bong bóng chat (Bubble Card): bên phải cho mình, bên trái cho đối phương.
• `clear_chat() -> None`
  - Xóa trắng khung chat khi rời phòng.
• `apply_theme(theme: Dict[str, Any]) -> None`
  - Cập nhật màu sắc toàn bộ khung chat và bong bóng theo Theme.
"""

import time
import tkinter
from tkinter import filedialog
from typing import Any, Callable, Dict, List, Optional
import customtkinter

try:
    from ui_gui.icon_loader import load_icon, create_avatar_with_status
except ImportError:
    from .icon_loader import load_icon, create_avatar_with_status

try:
    from core_common.models import ChatMessage
except ImportError:
    try:
        from ..core_common.models import ChatMessage
    except ImportError:
        # Fallback định nghĩa cấu trúc dữ liệu nếu chạy test độc lập
        class ChatMessage:  # type: ignore
            def __init__(
                self,
                sender_name: str,
                text: str,
                is_me: bool = False,
                timestamp: Optional[str] = None
            ) -> None:
                self.sender_name = sender_name
                self.text = text
                self.is_me = is_me
                self.timestamp = timestamp if timestamp is not None else time.strftime("%H:%M:%S")


class ChatView(customtkinter.CTkFrame):
    """
    Widget giao diện chat chính phong cách Messenger / Zalo:
    - Tiêu đề hiển thị thông tin đối phương (Partner Header)
    - Khung lịch sử tin nhắn dạng cuộn (CTkScrollableFrame) với bong bóng chat trái/phải
    - Thanh điều khiển nhập liệu và gửi tệp tin
    - Tương thích 100% Theme và Cascade Animation
    """

    def __init__(
        self,
        master: Any,
        on_send_message: Callable[[str], None],
        on_send_file: Callable[[str], None],
        on_leave_chat: Optional[Callable[[], None]] = None,
        **kwargs
    ) -> None:
        """
        Khởi tạo khung hiển thị lịch sử, ô nhập text và các nút gửi.
        """
        super().__init__(master, **kwargs)

        self.on_send_message = on_send_message
        self.on_send_file = on_send_file
        self.on_leave_chat = on_leave_chat

        self.partner_name: str = ""
        self.partner_id: str = ""
        self._cascade_job: Optional[str] = None
        self._last_sender_key: Optional[tuple] = None
        self._current_theme: Dict[str, Any] = {
            "card_bg": "#f1f5f9",
            "textbox_bg": "#ffffff",
            "input_bg": "#ffffff",
            "input_border": "#cbd5e1",
            "primary_btn": "#0084ff",
            "primary_btn_hover": "#006bcf",
            "secondary_btn": "#e2e8f0",
            "secondary_btn_hover": "#cbd5e1",
            "text_main": "#0f172a",
            "text_muted": "#64748b",
            "me_bubble_bg": "#0084ff",
            "me_bubble_text": "#ffffff",
            "me_bubble_time": "#dbeafe",
            "partner_bubble_bg": "#f1f5f9",
            "partner_bubble_text": "#0f172a",
            "partner_bubble_name": "#0284c7",
            "partner_bubble_time": "#64748b",
            "system_badge_bg": "#e0f2fe",
            "system_badge_text": "#0369a1"
        }

        self._header_avatar_img: Any = None
        self._leave_icon = load_icon("leave.png", (18, 18))
        self._attach_icon = load_icon("attach.png", (18, 18))
        self._send_icon = load_icon("send.png", (16, 16))

        # Thiết lập bố cục lưới (Grid Layout)
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)  # Khung chat gộp chung (Header + Lịch sử)
        self.grid_rowconfigure(1, weight=0)  # Khung nhập liệu

        self._build_chat_container()
        self._build_input_bar()

    def _build_chat_container(self) -> None:
        """Tạo khung chat không viền, phần tin nhắn đậm hơn nền ngoài và không có đường kẻ ngang dưới tên."""
        outer_bg = self._current_theme.get("sidebar_bg", "#ffffff")
        chat_bg = self._current_theme.get("textbox_bg", "#f1f5f9")

        self.chat_container = customtkinter.CTkFrame(
            self,
            corner_radius=0,
            fg_color=chat_bg
        )
        self.chat_container.grid(row=0, column=0, sticky="nsew", padx=0, pady=0)
        self.chat_container.grid_columnconfigure(0, weight=1)
        self.chat_container.grid_rowconfigure(0, weight=0)
        self.chat_container.grid_rowconfigure(1, weight=1)

        # Tiêu đề phía trên khung chat: nền trùng nền ngoài, ngăn bằng đường mảnh trùng màu khung chat
        self.header_frame = customtkinter.CTkFrame(
            self.chat_container,
            height=48,
            corner_radius=0,
            fg_color=outer_bg
        )
        self.header_frame.grid(row=0, column=0, sticky="ew", padx=0, pady=0)

        self.header_side_line = tkinter.Frame(
            self.header_frame,
            width=1,
            bd=0,
            highlightthickness=0,
            bg=chat_bg
        )
        self.header_side_line.pack(side="left", fill="y")

        # Nút rời chat nằm bên trái avatar người đang trò chuyện
        self.leave_btn = customtkinter.CTkButton(
            self.header_frame,
            text="" if self._leave_icon else "←",
            image=self._leave_icon,
            width=32,
            height=32,
            corner_radius=8,
            fg_color="transparent",
            hover_color=self._current_theme.get("secondary_btn", "#e2e8f0"),
            text_color=self._current_theme.get("text_main", "#0f172a"),
            command=self._handle_leave_chat
        )
        self.leave_btn.pack(side="left", padx=(8, 4), pady=8)

        self.header_avatar_label = customtkinter.CTkLabel(
            self.header_frame,
            text="",
            fg_color="transparent"
        )

        self.header_label = customtkinter.CTkLabel(
            self.header_frame,
            text="Chưa chọn phòng trò chuyện",
            font=customtkinter.CTkFont(size=14, weight="bold"),
            fg_color="transparent"
        )
        self.header_label.pack(side="left", padx=12, pady=10)

        # Khung hiển thị nội dung chat dạng CTkScrollableFrame (màu đậm hơn nền ngoài)
        self.history_scroll = customtkinter.CTkScrollableFrame(
            self.chat_container,
            corner_radius=0,
            fg_color=chat_bg
        )
        self.history_scroll.grid(row=1, column=0, sticky="nsew", padx=0, pady=0)
        self.history_scroll.grid_columnconfigure(0, weight=1)

    def _build_input_bar(self) -> None:
        """Tạo thanh điều khiển nhập tin nhắn và các nút chức năng."""
        self.input_frame = customtkinter.CTkFrame(
            self,
            height=50,
            corner_radius=0,
            fg_color=self._current_theme.get("sidebar_bg", "#ffffff")
        )
        self.input_frame.grid(row=1, column=0, sticky="ew", padx=0, pady=0)

        # Nút đính kèm / gửi file (hình tròn)
        self.file_btn = customtkinter.CTkButton(
            self.input_frame,
            text="" if self._attach_icon else "+",
            image=self._attach_icon,
            width=36,
            height=36,
            corner_radius=18,
            border_width=0,
            fg_color=self._current_theme.get("secondary_btn", "#e2e8f0"),
            hover_color=self._current_theme.get("secondary_btn_hover", "#cbd5e1"),
            text_color=self._current_theme.get("text_main", "#0f172a"),
            command=self._handle_send_file
        )
        self.file_btn.pack(side="left", padx=(8, 6), pady=8)

        # Ô nhập nội dung tin nhắn (bo góc tròn)
        self.msg_entry = customtkinter.CTkEntry(
            self.input_frame,
            height=36,
            corner_radius=18,
            placeholder_text="Nhập tin nhắn... (Nhấn Enter để gửi)"
        )
        self.msg_entry.pack(side="left", fill="x", expand=True, padx=4, pady=8)
        self.msg_entry.bind("<Return>", lambda event: self._handle_send_message())

        # Nút gửi tin nhắn
        self.send_btn = customtkinter.CTkButton(
            self.input_frame,
            text="Gửi",
            image=self._send_icon,
            compound="right",
            width=78,
            height=36,
            corner_radius=18,
            fg_color=self._current_theme.get("secondary_btn", "#e2e8f0"),
            hover_color=self._current_theme.get("secondary_btn_hover", "#cbd5e1"),
            text_color=self._current_theme.get("text_main", "#0f172a"),
            command=self._handle_send_message
        )
        self.send_btn.pack(side="right", padx=(6, 8), pady=8)

    def _handle_send_message(self) -> None:
        """Lấy text từ ô nhập và chuyển tiếp cho callback xử lý gửi."""
        text = self.msg_entry.get().strip()
        if not text:
            return

        if self.on_send_message:
            self.on_send_message(text)

        self.msg_entry.delete(0, "end")

    def _handle_leave_chat(self) -> None:
        """Gọi callback rời phiên chat hiện tại."""
        if self.on_leave_chat:
            self.on_leave_chat()

    def _handle_send_file(self) -> None:
        """Mở hộp thoại chọn tệp tin và gọi callback gửi tệp."""
        file_path = filedialog.askopenfilename(title="Chọn file cần gửi qua mạng LAN")
        if file_path and self.on_send_file:
            self.on_send_file(file_path)

    def set_partner_info(self, partner_name: str, partner_id: str, status: str = "online") -> None:
        """
        Đặt ảnh đại diện thu nhỏ và tên người đang trò chuyện lên phần đầu khung chat.
        """
        self.partner_name = partner_name
        self.partner_id = partner_id

        if partner_name or partner_id:
            display_name = partner_name or partner_id
            self._header_avatar_img = create_avatar_with_status(
                name=display_name,
                status=status,
                size=28,
                dot_size=10,
            )
            self.header_avatar_label.configure(image=self._header_avatar_img)
            self.header_label.pack_forget()
            self.header_avatar_label.pack(side="left", padx=(12, 8), pady=8)
            self.header_label.configure(text=display_name)
            self.header_label.pack(side="left", padx=(0, 12), pady=8)
        else:
            self.header_avatar_label.pack_forget()
            self.header_label.configure(text="Chưa chọn phòng trò chuyện")

    def display_history(self, history: List[ChatMessage], animated: bool = True) -> None:
        """
        Hiển thị toàn bộ lịch sử tin nhắn khi chuyển phòng chat.
        Hỗ trợ animation thác nước (Cascade / Staggered).
        """
        if self._cascade_job is not None:
            self.after_cancel(self._cascade_job)
            self._cascade_job = None

        self.clear_chat()

        if not history:
            return

        if not animated:
            for msg in history:
                self.add_message(msg.sender_name, msg.text, msg.is_me)
            return

        def _render_step(index: int) -> None:
            if index < len(history):
                msg = history[index]
                self.add_message(msg.sender_name, msg.text, msg.is_me)
                self._cascade_job = self.after(30, lambda: _render_step(index + 1))
            else:
                self._cascade_job = None

        _render_step(0)

    def add_message(self, sender_name: str, text: str, is_me: bool) -> None:
        """
        Thêm bong bóng chat (Bubble Card) phong cách Messenger / Zalo:
        - `is_me = True`: Căn phải (Right), nền xanh/gradient, giờ gửi góc phải.
        - `is_me = False`: Căn trái (Left), nền tương phản, tên đối phương phía trên.
        - `sender_name == 'HỆ THỐNG'`: Căn giữa (Center Badge).
        """
        row_frame = customtkinter.CTkFrame(self.history_scroll, fg_color="transparent")
        current_time = time.strftime("%H:%M")
        time_color = self._current_theme.get(
            "text_muted",
            self._current_theme.get("partner_bubble_time", "#94a3b8")
        )

        # 1. Tin nhắn hệ thống (Căn giữa dạng badge)
        if sender_name.upper() == "HỆ THỐNG":
            self._last_sender_key = None
            row_frame.pack(fill="x", padx=10, pady=4)

            badge_frame = customtkinter.CTkFrame(
                row_frame,
                fg_color=self._current_theme.get("system_badge_bg", "#1e293b"),
                corner_radius=10
            )
            badge_frame.pack(anchor="center", pady=2)

            notice_lbl = customtkinter.CTkLabel(
                badge_frame,
                text=f"🔔 {text}",
                text_color=self._current_theme.get("system_badge_text", "#fbbf24"),
                font=customtkinter.CTkFont(size=11, weight="bold")
            )
            notice_lbl.pack(padx=14, pady=4)

        # 2. Tin nhắn của chính mình (Căn lề phải - tên & thời gian ở ngoài khung)
        elif is_me:
            is_consecutive = (self._last_sender_key == (True, sender_name))
            self._last_sender_key = (True, sender_name)
            row_frame.pack(fill="x", padx=10, pady=(1 if is_consecutive else 5, 2))

            container = customtkinter.CTkFrame(row_frame, fg_color="transparent")
            container.pack(side="right", anchor="e", padx=(70, 4))

            if not is_consecutive:
                sender_lbl = customtkinter.CTkLabel(
                    container,
                    text=sender_name,
                    text_color=self._current_theme.get("partner_bubble_name", "#38bdf8"),
                    font=customtkinter.CTkFont(size=11, weight="bold")
                )
                sender_lbl.pack(anchor="e", padx=(0, 6), pady=(0, 2))

            bubble = customtkinter.CTkFrame(
                container,
                fg_color=self._current_theme.get("me_bubble_bg", "#0078fe"),
                corner_radius=16
            )
            bubble.pack(anchor="e")

            msg_lbl = customtkinter.CTkLabel(
                bubble,
                text=text,
                wraplength=420,
                justify="left",
                text_color=self._current_theme.get("me_bubble_text", "#ffffff"),
                font=customtkinter.CTkFont(size=12)
            )
            msg_lbl.pack(anchor="w", padx=12, pady=8)

            time_lbl = customtkinter.CTkLabel(
                container,
                text=current_time,
                text_color=time_color,
                font=customtkinter.CTkFont(size=9)
            )
            time_lbl.pack(anchor="e", padx=(0, 6), pady=(2, 0))

        # 3. Tin nhắn của đối tác (Căn lề trái - tên & thời gian ở ngoài khung)
        else:
            is_consecutive = (self._last_sender_key == (False, sender_name))
            self._last_sender_key = (False, sender_name)
            row_frame.pack(fill="x", padx=10, pady=(1 if is_consecutive else 5, 2))

            container = customtkinter.CTkFrame(row_frame, fg_color="transparent")
            container.pack(side="left", anchor="w", padx=(4, 70))

            if not is_consecutive:
                sender_lbl = customtkinter.CTkLabel(
                    container,
                    text=sender_name,
                    text_color=self._current_theme.get("partner_bubble_name", "#38bdf8"),
                    font=customtkinter.CTkFont(size=11, weight="bold")
                )
                sender_lbl.pack(anchor="w", padx=(6, 0), pady=(0, 2))

            bubble = customtkinter.CTkFrame(
                container,
                fg_color=self._current_theme.get("partner_bubble_bg", "#2b394e"),
                corner_radius=16
            )
            bubble.pack(anchor="w")

            msg_lbl = customtkinter.CTkLabel(
                bubble,
                text=text,
                wraplength=420,
                justify="left",
                text_color=self._current_theme.get("partner_bubble_text", "#f8fafc"),
                font=customtkinter.CTkFont(size=12)
            )
            msg_lbl.pack(anchor="w", padx=12, pady=8)

            time_lbl = customtkinter.CTkLabel(
                container,
                text=current_time,
                text_color=time_color,
                font=customtkinter.CTkFont(size=9)
            )
            time_lbl.pack(anchor="w", padx=(6, 0), pady=(2, 0))

        # Cuộn mượt xuống cuối khung chat
        self.after(15, self._scroll_to_bottom)

    def _scroll_to_bottom(self) -> None:
        """Tự động cuộn khung chat xuống đáy."""
        try:
            self.history_scroll._parent_canvas.yview_moveto(1.0)
        except Exception:
            pass

    def clear_chat(self) -> None:
        """
        Xóa trắng khung chat khi rời phòng hoặc làm mới cuộc trò chuyện.
        """
        if self._cascade_job is not None:
            self.after_cancel(self._cascade_job)
            self._cascade_job = None

        self._last_sender_key = None
        for child in self.history_scroll.winfo_children():
            child.destroy()

    def apply_theme(self, theme: Dict[str, Any]) -> None:
        """
        Cập nhật toàn bộ màu sắc của ChatView theo bảng màu Theme.
        """
        self._current_theme = theme

        sidebar_bg = theme.get("sidebar_bg", "#ffffff")
        textbox_bg = theme.get("textbox_bg", "#f1f5f9")
        input_bg = theme.get("input_bg", "#ffffff")
        input_border = theme.get("input_border", "#cbd5e1")
        sec_btn = theme.get("secondary_btn", "#e2e8f0")
        sec_hover = theme.get("secondary_btn_hover", "#cbd5e1")
        text_main = theme.get("text_main", "#0f172a")

        self.configure(fg_color=sidebar_bg)
        self.chat_container.configure(fg_color=textbox_bg)
        self.header_frame.configure(fg_color=sidebar_bg)
        self.header_side_line.configure(bg=textbox_bg)
        self.leave_btn.configure(hover_color=sec_btn, text_color=text_main)
        self.header_label.configure(text_color=text_main)

        self.history_scroll.configure(fg_color=textbox_bg)

        self.input_frame.configure(fg_color=sidebar_bg)
        self.file_btn.configure(fg_color=sec_btn, hover_color=sec_hover, text_color=text_main)
        self.send_btn.configure(fg_color=sec_btn, hover_color=sec_hover, text_color=text_main)
        self.msg_entry.configure(fg_color=input_bg, border_color=input_border, text_color=text_main)
