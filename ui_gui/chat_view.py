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
from tkinter import filedialog
from typing import Any, Callable, Dict, List, Optional
import customtkinter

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
        **kwargs
    ) -> None:
        """
        Khởi tạo khung hiển thị lịch sử, ô nhập text và các nút gửi.
        """
        super().__init__(master, **kwargs)

        self.on_send_message = on_send_message
        self.on_send_file = on_send_file

        self.partner_name: str = ""
        self.partner_id: str = ""
        self._cascade_job: Optional[str] = None
        self._current_theme: Dict[str, Any] = {
            "card_bg": "#233148",
            "textbox_bg": "#121a29",
            "input_bg": "#1b263b",
            "input_border": "#3b82f6",
            "primary_btn": "#0078fe",
            "primary_btn_hover": "#005ecb",
            "text_main": "#ffffff",
            "me_bubble_bg": "#0078fe",
            "me_bubble_text": "#ffffff",
            "me_bubble_time": "#bfdbfe",
            "partner_bubble_bg": "#2b394e",
            "partner_bubble_text": "#f8fafc",
            "partner_bubble_name": "#38bdf8",
            "partner_bubble_time": "#94a3b8",
            "system_badge_bg": "#1e293b",
            "system_badge_text": "#fbbf24"
        }

        # Thiết lập bố cục lưới (Grid Layout)
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=0)  # Header
        self.grid_rowconfigure(1, weight=1)  # Khung chat bong bóng (co giãn)
        self.grid_rowconfigure(2, weight=0)  # Khung nhập liệu

        self._build_header()
        self._build_history_view()
        self._build_input_bar()

    def _build_header(self) -> None:
        """Tạo thanh tiêu đề chứa thông tin người đang trò chuyện."""
        self.header_frame = customtkinter.CTkFrame(self, height=44, corner_radius=8)
        self.header_frame.grid(row=0, column=0, sticky="ew", padx=8, pady=(8, 4))

        self.header_label = customtkinter.CTkLabel(
            self.header_frame,
            text="💬 Chưa chọn phòng trò chuyện",
            font=customtkinter.CTkFont(size=13, weight="bold")
        )
        self.header_label.pack(side="left", padx=12, pady=8)

    def _build_history_view(self) -> None:
        """Tạo khung hiển thị nội dung chat dạng CTkScrollableFrame cho Bong bóng chat."""
        self.history_scroll = customtkinter.CTkScrollableFrame(
            self,
            corner_radius=8,
            fg_color=self._current_theme.get("textbox_bg", "#121a29")
        )
        self.history_scroll.grid(row=1, column=0, sticky="nsew", padx=8, pady=4)
        self.history_scroll.grid_columnconfigure(0, weight=1)

    def _build_input_bar(self) -> None:
        """Tạo thanh điều khiển nhập tin nhắn và các nút chức năng."""
        self.input_frame = customtkinter.CTkFrame(self, height=50, corner_radius=8)
        self.input_frame.grid(row=2, column=0, sticky="ew", padx=8, pady=(4, 8))

        # Nút đính kèm / gửi file
        self.file_btn = customtkinter.CTkButton(
            self.input_frame,
            text="📎 File",
            width=70,
            command=self._handle_send_file
        )
        self.file_btn.pack(side="left", padx=(8, 4), pady=8)

        # Ô nhập nội dung tin nhắn
        self.msg_entry = customtkinter.CTkEntry(
            self.input_frame,
            placeholder_text="Nhập tin nhắn... (Nhấn Enter để gửi)"
        )
        self.msg_entry.pack(side="left", fill="x", expand=True, padx=4, pady=8)
        self.msg_entry.bind("<Return>", lambda event: self._handle_send_message())

        # Nút gửi tin nhắn
        self.send_btn = customtkinter.CTkButton(
            self.input_frame,
            text="Gửi 📤",
            width=70,
            command=self._handle_send_message
        )
        self.send_btn.pack(side="right", padx=(4, 8), pady=8)

    def _handle_send_message(self) -> None:
        """Lấy text từ ô nhập và chuyển tiếp cho callback xử lý gửi."""
        text = self.msg_entry.get().strip()
        if not text:
            return

        if self.on_send_message:
            self.on_send_message(text)

        self.msg_entry.delete(0, "end")

    def _handle_send_file(self) -> None:
        """Mở hộp thoại chọn tệp tin và gọi callback gửi tệp."""
        file_path = filedialog.askopenfilename(title="Chọn file cần gửi qua mạng LAN")
        if file_path and self.on_send_file:
            self.on_send_file(file_path)

    def set_partner_info(self, partner_name: str, partner_id: str) -> None:
        """
        Đặt thông tin người đang trò chuyện cùng lên tiêu đề khung chat.
        """
        self.partner_name = partner_name
        self.partner_id = partner_id

        if partner_name or partner_id:
            info_text = f"💬 Đang trò chuyện với: {partner_name} ({partner_id})"
        else:
            info_text = "💬 Chưa chọn phòng trò chuyện"

        self.header_label.configure(text=info_text)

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
        row_frame.pack(fill="x", padx=10, pady=4)

        current_time = time.strftime("%H:%M")

        # 1. Tin nhắn hệ thống (Căn giữa dạng badge)
        if sender_name.upper() == "HỆ THỐNG":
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

        # 2. Tin nhắn của chính mình (Căn lề phải - Messenger Style)
        elif is_me:
            bubble = customtkinter.CTkFrame(
                row_frame,
                fg_color=self._current_theme.get("me_bubble_bg", "#0078fe"),
                corner_radius=14
            )
            bubble.pack(side="right", anchor="e", padx=(70, 4))

            msg_lbl = customtkinter.CTkLabel(
                bubble,
                text=text,
                wraplength=420,
                justify="left",
                text_color=self._current_theme.get("me_bubble_text", "#ffffff"),
                font=customtkinter.CTkFont(size=12)
            )
            msg_lbl.pack(anchor="w", padx=12, pady=(7, 1))

            time_lbl = customtkinter.CTkLabel(
                bubble,
                text=current_time,
                text_color=self._current_theme.get("me_bubble_time", "#bfdbfe"),
                font=customtkinter.CTkFont(size=9)
            )
            time_lbl.pack(anchor="e", padx=10, pady=(0, 4))

        # 3. Tin nhắn của đối tác (Căn lề trái - Zalo/Messenger Style)
        else:
            bubble = customtkinter.CTkFrame(
                row_frame,
                fg_color=self._current_theme.get("partner_bubble_bg", "#2b394e"),
                corner_radius=14
            )
            bubble.pack(side="left", anchor="w", padx=(4, 70))

            sender_lbl = customtkinter.CTkLabel(
                bubble,
                text=sender_name,
                text_color=self._current_theme.get("partner_bubble_name", "#38bdf8"),
                font=customtkinter.CTkFont(size=11, weight="bold")
            )
            sender_lbl.pack(anchor="w", padx=12, pady=(6, 1))

            msg_lbl = customtkinter.CTkLabel(
                bubble,
                text=text,
                wraplength=420,
                justify="left",
                text_color=self._current_theme.get("partner_bubble_text", "#f8fafc"),
                font=customtkinter.CTkFont(size=12)
            )
            msg_lbl.pack(anchor="w", padx=12, pady=(0, 2))

            time_lbl = customtkinter.CTkLabel(
                bubble,
                text=current_time,
                text_color=self._current_theme.get("partner_bubble_time", "#94a3b8"),
                font=customtkinter.CTkFont(size=9)
            )
            time_lbl.pack(anchor="e", padx=10, pady=(0, 4))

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

        for child in self.history_scroll.winfo_children():
            child.destroy()

    def apply_theme(self, theme: Dict[str, Any]) -> None:
        """
        Cập nhật toàn bộ màu sắc của ChatView theo bảng màu Theme.
        """
        self._current_theme = theme

        card_bg = theme.get("card_bg", "#233148")
        textbox_bg = theme.get("textbox_bg", "#121a29")
        input_bg = theme.get("input_bg", "#1b263b")
        input_border = theme.get("input_border", "#3b82f6")
        primary_btn = theme.get("primary_btn", "#0078fe")
        primary_hover = theme.get("primary_btn_hover", "#005ecb")
        text_main = theme.get("text_main", "#ffffff")

        self.header_frame.configure(fg_color=card_bg)
        self.header_label.configure(text_color=text_main)

        self.history_scroll.configure(fg_color=textbox_bg)

        self.input_frame.configure(fg_color=card_bg)
        self.file_btn.configure(fg_color=primary_btn, hover_color=primary_hover)
        self.send_btn.configure(fg_color=primary_btn, hover_color=primary_hover)
        self.msg_entry.configure(fg_color=input_bg, border_color=input_border, text_color=text_main)
