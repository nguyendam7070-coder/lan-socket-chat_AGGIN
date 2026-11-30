# ui_gui/chat_view.py
import os
import threading
import time
import tkinter
import tkinter.font as tkfont
from tkinter import filedialog
from typing import Any, Callable, Dict, List, Optional
import customtkinter

try:
    from ui_gui.icon_loader import (
        load_icon,
        load_tinted_icon,
        create_avatar_with_status,
        create_play_icon,
        create_pause_icon,
    )
    from ui_gui.emoji_helper import (
        EMOTE_CATEGORIES,
        get_emoji_ctk_image,
        get_emoji_photo_image,
        has_emoji,
        normalize_emoji_text,
        split_text_and_emojis,
    )
    from ui_gui.emoji_entry import RichEmojiEntry
    from ui_gui.media_helper import (
        COMMON_EMOTES,
        add_play_overlay,
        close_audio_player,
        create_audio_player,
        cv2,
        detect_media_type,
        download_media_url,
        extract_video_thumbnail,
        format_size,
        get_audio_duration,
        is_pure_emote,
        load_gif_frames,
        load_image_preview,
        open_file_external,
        play_video_player,
        round_image_corners,
    )
except ImportError:
    from .icon_loader import (
        load_icon,
        load_tinted_icon,
        create_avatar_with_status,
        create_play_icon,
        create_pause_icon,
    )
    from .emoji_helper import (
        EMOTE_CATEGORIES,
        get_emoji_ctk_image,
        get_emoji_photo_image,
        has_emoji,
        normalize_emoji_text,
        split_text_and_emojis,
    )
    from .emoji_entry import RichEmojiEntry
    from .media_helper import (
        COMMON_EMOTES,
        add_play_overlay,
        close_audio_player,
        create_audio_player,
        cv2,
        detect_media_type,
        download_media_url,
        extract_video_thumbnail,
        format_size,
        get_audio_duration,
        is_pure_emote,
        load_gif_frames,
        load_image_preview,
        open_file_external,
        play_video_player,
        round_image_corners,
    )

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
                timestamp: Optional[str] = None,
                msg_type: str = "text",
                file_path: Optional[str] = None,
                file_size: int = 0
            ) -> None:
                """Khởi tạo lớp ChatMessage dự phòng khi chạy thử nghiệm độc lập module ChatView."""
                self.sender_name = sender_name
                self.text = text
                self.is_me = is_me
                self.timestamp = timestamp if timestamp is not None else time.strftime("%H:%M:%S")
                self.msg_type = msg_type
                self.file_path = file_path
                self.file_size = file_size


SLASH_COMMANDS = [
    ("/list", "/list", "Xem danh sách bạn bè đang online", False),
    ("/chat", "/chat <tên|STT>", "Bắt đầu trò chuyện với bạn bè", True),
    ("/send", "/send <đường_dẫn>", "Gửi tệp tin cho đối tác hiện tại", True),
    ("/leave", "/leave", "Rời khỏi phiên chat hiện tại", False),
    ("/status", "/status <online|away>", "Đổi trạng thái hiển thị", True),
    ("/help", "/help", "Xem hướng dẫn các câu lệnh", False),
    ("/quit", "/quit", "Ngắt kết nối và thoát chương trình", False),
]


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
        """Khởi tạo khung hiển thị lịch sử, ô nhập text và các nút gửi."""
        super().__init__(master, **kwargs)

        self.on_send_message = on_send_message
        self.on_send_file = on_send_file
        self.on_leave_chat = on_leave_chat

        self.partner_name: str = ""
        self.partner_id: str = ""
        self._cascade_job: Optional[str] = None
        self._last_sender_key: Optional[tuple] = None
        self._media_jobs: List[str] = []
        self._media_refs: List[Any] = []
        self._media_flags: List[Dict[str, Any]] = []
        self._rendered_messages: List[Dict[str, Any]] = []
        self._emote_popup: Optional[customtkinter.CTkToplevel] = None
        self._cmd_popup: Optional[customtkinter.CTkFrame] = None
        self._cmd_popup_query: Optional[str] = None
        self._cmd_popup_opened_at: float = 0.0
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
            "system_badge_bg": "#e2e8f0",
            "system_badge_text": "#334155"
        }

        self._header_avatar_img: Any = None
        self._leave_icon = load_icon("leave.png", (18, 18))
        self._attach_icon = load_icon("attach.png", (18, 18))
        self._emote_icon = load_icon("emote.png", (18, 18))
        self._send_icon = load_icon("send.png", (16, 16))
        self._bell_icon = load_icon("bell.png", (15, 15))
        self._error_icon = load_icon("error.png", (15, 15), auto_invert_dark=False)
        self._file_icon_me = load_tinted_icon("file.png", (22, 22), "#ffffff")
        self._file_icon_partner = load_icon("file.png", (22, 22))
        self._check_check_icon = load_icon("check-check.png", (13, 13))
        self._play_icon = load_icon("play.png", (14, 14)) or create_play_icon(14)
        self._pause_icon = load_icon("pause.png", (14, 14)) or create_pause_icon(14)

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
        self.file_btn.pack(side="left", padx=(8, 4), pady=8)

        # Nút chọn biểu tượng cảm xúc (Emote - bộ Twemoji tích hợp)
        self.emote_btn = customtkinter.CTkButton(
            self.input_frame,
            text="" if self._emote_icon else "😊",
            image=self._emote_icon,
            width=36,
            height=36,
            corner_radius=18,
            border_width=0,
            font=customtkinter.CTkFont(size=16),
            fg_color=self._current_theme.get("secondary_btn", "#e2e8f0"),
            hover_color=self._current_theme.get("secondary_btn_hover", "#cbd5e1"),
            text_color=self._current_theme.get("text_main", "#0f172a"),
            command=self._toggle_emote_picker
        )
        self.emote_btn.pack(side="left", padx=(0, 6), pady=8)

        # Ô nhập nội dung tin nhắn (bo góc tròn, hỗ trợ hiển thị trực tiếp emoji màu)
        self.msg_entry = RichEmojiEntry(
            self.input_frame,
            height=36,
            corner_radius=18,
            border_width=2,
            placeholder_text="Nhập tin nhắn... (Nhấn Enter để gửi)",
            fg_color=self._current_theme.get("input_bg", "#ffffff"),
            border_color=self._current_theme.get("input_border", "#cbd5e1"),
            text_color=self._current_theme.get("text_main", "#0f172a"),
            placeholder_text_color=self._current_theme.get("text_muted", "#64748b"),
            on_text_changed=self._update_command_popup,
            on_paste_media=self._handle_pasted_media,
        )
        self.msg_entry.pack(side="left", fill="x", expand=True, padx=4, pady=8)
        self.msg_entry.bind("<Return>", lambda event: self._handle_send_message())
        self.msg_entry.bind("<Escape>", lambda _event: self._close_command_popup())
        self.msg_entry.bind("<FocusOut>", self._on_entry_focus_out)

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

    def _close_emote_picker(self) -> None:
        """Đóng bảng chọn Emote nếu đang mở."""
        if self._emote_popup is not None and self._emote_popup.winfo_exists():
            try:
                self._emote_popup.destroy()
            except Exception:
                pass
        self._emote_popup = None

    def _toggle_emote_picker(self) -> None:
        """Mở hoặc đóng bảng chọn Emote Twemoji (có phân nhóm) phía trên thanh nhập."""
        if self._emote_popup is not None and self._emote_popup.winfo_exists():
            self._close_emote_picker()
            return

        popup = customtkinter.CTkToplevel(self)
        popup.title("Emote")
        popup.overrideredirect(True)
        popup.attributes("-topmost", True)
        self._emote_popup = popup

        bg = self._current_theme.get("card_bg", "#f8fafc")
        sec = self._current_theme.get("secondary_btn", "#e2e8f0")
        hover = self._current_theme.get("secondary_btn_hover", "#cbd5e1")
        active_tab_bg = self._current_theme.get("primary_btn", "#0084ff")
        text_c = self._current_theme.get("text_main", "#0f172a")

        panel = customtkinter.CTkFrame(
            popup,
            fg_color=bg,
            corner_radius=14,
            border_width=1,
            border_color=sec,
        )
        panel.pack(fill="both", expand=True)

        tab_bar = customtkinter.CTkFrame(panel, fg_color="transparent")
        tab_bar.pack(fill="x", padx=8, pady=(8, 4))

        grid_scroll = customtkinter.CTkScrollableFrame(
            panel,
            width=336,
            height=196,
            fg_color="transparent",
            corner_radius=8,
        )
        grid_scroll.pack(fill="both", expand=True, padx=6, pady=(0, 8))

        tab_buttons: Dict[str, customtkinter.CTkButton] = {}
        active_cat = {"name": EMOTE_CATEGORIES[0][0]}

        def _pick(em: str) -> None:
            """Chèn biểu tượng cảm xúc vừa chọn vào vị trí con trỏ trong ô nhập tin nhắn và giữ nguyên bảng chọn."""
            self.msg_entry.insert("insert", em)
            if popup.winfo_exists():
                popup.focus_set()

        def _render_category(cat_name: str) -> None:
            """Vẽ lại lưới các nút Twemoji theo nhóm danh mục (`cat_name`) đang được chọn."""
            active_cat["name"] = cat_name
            for name, tbtn in tab_buttons.items():
                selected = (name == cat_name)
                tbtn.configure(
                    fg_color=active_tab_bg if selected else "transparent",
                    text_color="#ffffff" if selected else text_c,
                    hover_color=active_tab_bg if selected else hover,
                )

            for child in grid_scroll.winfo_children():
                child.destroy()

            items = next((ems for cname, ems in EMOTE_CATEGORIES if cname == cat_name), COMMON_EMOTES)
            cols = 7
            for idx, em in enumerate(items):
                em_img = get_emoji_ctk_image(em, size=24)
                if em_img is not None:
                    self._media_refs.append(em_img)
                btn = customtkinter.CTkButton(
                    grid_scroll,
                    text="" if em_img is not None else em,
                    image=em_img,
                    width=38,
                    height=38,
                    corner_radius=8,
                    fg_color="transparent",
                    hover_color=hover,
                    text_color=text_c,
                    font=customtkinter.CTkFont(size=18),
                    command=lambda e=em: _pick(e),
                )
                btn.grid(row=idx // cols, column=idx % cols, padx=2, pady=2)

        tab_font = customtkinter.CTkFont(
            family="Segoe UI" if os.name == "nt" else None,
            size=12,
            weight="bold",
        )
        for cname, _ in EMOTE_CATEGORIES:
            tbtn = customtkinter.CTkButton(
                tab_bar,
                text=cname,
                height=28,
                width=78,
                corner_radius=8,
                font=tab_font,
                command=lambda n=cname: _render_category(n),
            )
            tbtn.pack(side="left", expand=True, fill="x", padx=2)
            tab_buttons[cname] = tbtn

        _render_category(EMOTE_CATEGORIES[0][0])

        popup.update_idletasks()
        x = max(10, self.emote_btn.winfo_rootx())
        y = max(10, self.emote_btn.winfo_rooty() - popup.winfo_reqheight() - 8)
        popup.geometry(f"+{x}+{y}")
        popup.bind("<Escape>", lambda _e: self._close_emote_picker())
        popup.bind("<Return>", lambda _e: (self._handle_send_message(), self._close_emote_picker()))
        popup.bind("<KP_Enter>", lambda _e: (self._handle_send_message(), self._close_emote_picker()))

        def _on_focus_out(_e: Any = None) -> None:
            """Đặt lịch kiểm tra đóng bảng chọn emote sau 140ms khi cửa sổ popup mất tiêu điểm."""
            def _check_close() -> None:
                """Đóng bảng chọn emote nếu người dùng đã click ra ngoài popup."""
                if not popup.winfo_exists():
                    return
                try:
                    focused = popup.focus_get()
                    if focused is not None and focused.winfo_toplevel() == popup:
                        return
                except Exception:
                    pass
                self._close_emote_picker()

            popup.after(140, _check_close)

        popup.bind("<FocusOut>", _on_focus_out)
        popup.focus_set()

    def _close_command_popup(self) -> None:
        """Đóng bảng gợi ý câu lệnh '/' nếu đang mở."""
        if self._cmd_popup is not None and self._cmd_popup.winfo_exists():
            try:
                self._cmd_popup.destroy()
            except Exception:
                pass
        self._cmd_popup = None
        self._cmd_popup_query = None

    def _on_entry_focus_out(self, _event: Any = None) -> None:
        """Đóng bảng gợi ý lệnh khi ô nhập mất focus (trừ trường hợp đang bấm vào chính bảng lệnh)."""
        def _check() -> None:
            """Kiểm tra tiêu điểm hiện tại sau 120ms; đóng popup gợi ý lệnh nếu focus đã rời khỏi ô nhập và popup."""
            if not self.winfo_exists() or self._cmd_popup is None or not self._cmd_popup.winfo_exists():
                return
            try:
                focused = self.focus_get()
            except Exception:
                focused = None
            if focused is not None and (
                focused == self.msg_entry._text
                or focused.winfo_toplevel() == self._cmd_popup
            ):
                return
            if focused is None and (time.monotonic() - self._cmd_popup_opened_at) < 0.35:
                return
            self._close_command_popup()

        self.after(120, _check)

    def _select_command_item(self, cmd_name: str, takes_args: bool) -> None:
        """Điền câu lệnh được chọn vào ô nhập (và chạy ngay nếu lệnh không cần tham số)."""
        self._close_command_popup()
        self.msg_entry.delete(0, "end")
        if takes_args:
            self.msg_entry.insert("end", f"{cmd_name} ")
            self.msg_entry.focus_set()
        else:
            if self.on_send_message:
                self.on_send_message(cmd_name)
            self.msg_entry.focus_set()

    def _update_command_popup(self, raw_text: str) -> None:
        """Hiện/lọc danh sách gợi ý câu lệnh khi người dùng gõ bắt đầu bằng '/'."""
        stripped = raw_text.lstrip()
        if not stripped.startswith("/") or " " in stripped or "\n" in stripped:
            self._close_command_popup()
            return

        query = stripped.lower()
        matches = [item for item in SLASH_COMMANDS if item[0].startswith(query)]
        if not matches:
            self._close_command_popup()
            return

        if self._cmd_popup is not None and self._cmd_popup.winfo_exists() and self._cmd_popup_query == query:
            return

        self._close_command_popup()
        self._cmd_popup_query = query
        self._cmd_popup_opened_at = time.monotonic()

        bg = self._current_theme.get("card_bg", "#f8fafc")
        sec = self._current_theme.get("secondary_btn", "#e2e8f0")
        hover = self._current_theme.get("secondary_btn_hover", "#cbd5e1")
        text_c = self._current_theme.get("text_main", "#0f172a")
        muted_c = self._current_theme.get("text_muted", "#64748b")
        accent = self._current_theme.get("primary_btn", "#0084ff")

        panel = customtkinter.CTkFrame(
            self,
            fg_color=bg,
            corner_radius=12,
            border_width=1,
            border_color=sec,
        )
        self._cmd_popup = panel

        font_family = "Segoe UI" if os.name == "nt" else None
        cmd_font = customtkinter.CTkFont(family=font_family, size=12, weight="bold")
        desc_font = customtkinter.CTkFont(family=font_family, size=11)

        for cmd_name, syntax, desc, takes_args in matches:
            row = customtkinter.CTkFrame(panel, fg_color="transparent", corner_radius=8, cursor="hand2")
            row.pack(fill="x", padx=6, pady=2)

            lbl_cmd = customtkinter.CTkLabel(
                row,
                text=syntax,
                font=cmd_font,
                text_color=accent,
                anchor="w",
                width=165,
                cursor="hand2",
            )
            lbl_cmd.pack(side="left", padx=(8, 6), pady=3)

            lbl_desc = customtkinter.CTkLabel(
                row,
                text=desc,
                font=desc_font,
                text_color=muted_c if text_c != muted_c else text_c,
                anchor="w",
                cursor="hand2",
            )
            lbl_desc.pack(side="left", fill="x", expand=True, padx=(0, 8), pady=3)

            def _enter(_e: Any, r: customtkinter.CTkFrame = row) -> None:
                """Tô màu nền hàng lệnh gợi ý khi rê chuột vào."""
                r.configure(fg_color=hover)

            def _leave(_e: Any, r: customtkinter.CTkFrame = row) -> None:
                """Trả nền hàng lệnh gợi ý về trong suốt khi chuột rời đi."""
                r.configure(fg_color="transparent")

            for w in (row, lbl_cmd, lbl_desc):
                w.bind("<Enter>", _enter)
                w.bind("<Leave>", _leave)
                w.bind("<Button-1>", lambda _e, cn=cmd_name, ta=takes_args: self._select_command_item(cn, ta))

        self.update_idletasks()
        scale = self._get_widget_scaling() if hasattr(self, "_get_widget_scaling") else 1.0
        px = max(8, int(self.msg_entry.winfo_x() / scale))
        py = max(10, int((self.input_frame.winfo_y() - 4) / scale))
        panel.place(x=px, y=py, anchor="sw")
        panel.lift()

    def _handle_send_message(self) -> None:
        """Lấy text từ ô nhập và chuyển tiếp cho callback xử lý gửi."""
        self._close_command_popup()
        text = normalize_emoji_text(self.msg_entry.get()).strip()
        if not text:
            return

        self.msg_entry.delete(0, "end")
        self._close_command_popup()
        if self.on_send_message:
            self.on_send_message(text)

    def _handle_leave_chat(self) -> None:
        """Gọi callback rời phiên chat hiện tại."""
        if self.on_leave_chat:
            self.on_leave_chat()

    def _handle_send_file(self) -> None:
        """Mở hộp thoại chọn tệp tin và gọi callback gửi tệp."""
        if os.name != "nt":
            file_path = filedialog.askopenfilename(title="Chọn file cần gửi qua mạng LAN")
            if file_path and self.on_send_file:
                self.on_send_file(file_path)
            return

        def _pick_win32() -> None:
            """Mở hộp thoại chọn file Win32 trên luồng nền."""
            import ctypes
            from ctypes import wintypes

            class OPENFILENAMEW(ctypes.Structure):
                _fields_ = [
                    ("lStructSize", wintypes.DWORD),
                    ("hwndOwner", wintypes.HWND),
                    ("hInstance", wintypes.HINSTANCE),
                    ("lpstrFilter", wintypes.LPCWSTR),
                    ("lpstrCustomFilter", wintypes.LPWSTR),
                    ("nMaxCustFilter", wintypes.DWORD),
                    ("nFilterIndex", wintypes.DWORD),
                    ("lpstrFile", wintypes.LPWSTR),
                    ("nMaxFile", wintypes.DWORD),
                    ("lpstrFileTitle", wintypes.LPWSTR),
                    ("nMaxFileTitle", wintypes.DWORD),
                    ("lpstrInitialDir", wintypes.LPCWSTR),
                    ("lpstrTitle", wintypes.LPCWSTR),
                    ("Flags", wintypes.DWORD),
                    ("nFileOffset", wintypes.WORD),
                    ("nFileExtension", wintypes.WORD),
                    ("lpstrDefExt", wintypes.LPCWSTR),
                    ("lCustData", wintypes.LPARAM),
                    ("lpfnHook", ctypes.c_void_p),
                    ("lpTemplateName", wintypes.LPCWSTR),
                    ("pvReserved", ctypes.c_void_p),
                    ("dwReserved", wintypes.DWORD),
                    ("FlagsEx", wintypes.DWORD),
                ]

            buf = ctypes.create_unicode_buffer(4096)
            ofn = OPENFILENAMEW()
            ofn.lStructSize = ctypes.sizeof(OPENFILENAMEW)
            ofn.lpstrFilter = "All Files (*.*)\0*.*\0"
            ofn.lpstrFile = ctypes.cast(buf, wintypes.LPWSTR)
            ofn.nMaxFile = 4096
            ofn.lpstrTitle = "Chọn file cần gửi qua mạng LAN"
            ofn.Flags = 0x00001000 | 0x00000800 | 0x00000008  # FILEMUSTEXIST | PATHMUSTEXIST | NOCHANGEDIR
            if ctypes.windll.comdlg32.GetOpenFileNameW(ctypes.byref(ofn)):
                selected = buf.value
                if selected and self.winfo_exists():
                    self.after(0, lambda p=selected: self.on_send_file(p) if self.on_send_file else None)

        threading.Thread(target=_pick_win32, daemon=True).start()

    def _handle_pasted_media(self, kind: str, value: str) -> None:
        """Xử lý gửi ảnh/GIF được dán từ Windows (Win + . -> GIF hoặc Clipboard)."""
        if not value or not self.on_send_file:
            return
        if kind == "file":
            self.on_send_file(value)
            return
        if kind == "url":
            def _worker() -> None:
                """Tải ảnh/GIF từ URL trong luồng nền rồi gọi callback gửi file trên luồng giao diện chính."""
                local_path = download_media_url(value)
                if local_path and self.winfo_exists():
                    self.after(0, lambda p=local_path: self.on_send_file(p) if self.on_send_file else None)

            threading.Thread(target=_worker, daemon=True).start()

    def set_partner_info(self, partner_name: str, partner_id: str, status: str = "online") -> None:
        """Đặt ảnh đại diện thu nhỏ và tên người đang trò chuyện lên phần đầu khung chat."""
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
        """Hiển thị toàn bộ lịch sử tin nhắn khi chuyển phòng chat."""
        if self._cascade_job is not None:
            self.after_cancel(self._cascade_job)
            self._cascade_job = None

        self.clear_chat()

        if not history:
            return

        max_initial = 60
        visible_history = history[-max_initial:] if len(history) > max_initial else history
        if len(history) > max_initial:
            self.add_message(
                "HỆ THỐNG",
                f"Đang hiển thị {max_initial}/{len(history)} tin nhắn gần nhất để giữ mượt giao diện.",
                is_me=False,
            )

        if not animated:
            if len(visible_history) <= 15:
                for msg in visible_history:
                    self.add_message(
                        msg.sender_name,
                        msg.text,
                        msg.is_me,
                        msg_type=getattr(msg, "msg_type", "text"),
                        file_path=getattr(msg, "file_path", None),
                        file_size=getattr(msg, "file_size", 0),
                        timestamp=getattr(msg, "timestamp", None),
                    )
                return

            def _render_batch(start_idx: int) -> None:
                if not self.winfo_exists():
                    return
                end_idx = min(start_idx + 15, len(visible_history))
                for msg in visible_history[start_idx:end_idx]:
                    self.add_message(
                        msg.sender_name,
                        msg.text,
                        msg.is_me,
                        msg_type=getattr(msg, "msg_type", "text"),
                        file_path=getattr(msg, "file_path", None),
                        file_size=getattr(msg, "file_size", 0),
                        timestamp=getattr(msg, "timestamp", None),
                    )
                if end_idx < len(visible_history):
                    self._cascade_job = self.after(1, _render_batch, end_idx)
                else:
                    self._cascade_job = None

            _render_batch(0)
            return

        def _render_step(index: int) -> None:
            """Hiển thị lần lượt từng tin nhắn lịch sử cách nhau 30ms để tạo hiệu ứng thác nước."""
            if index < len(history):
                msg = history[index]
                self.add_message(
                    msg.sender_name,
                    msg.text,
                    msg.is_me,
                    msg_type=getattr(msg, "msg_type", "text"),
                    file_path=getattr(msg, "file_path", None),
                    file_size=getattr(msg, "file_size", 0),
                    timestamp=getattr(msg, "timestamp", None),
                )
                self._cascade_job = self.after(30, lambda: _render_step(index + 1))
            else:
                self._cascade_job = None

        _render_step(0)

    def _open_image_modal(self, file_path: str) -> None:
        """Mở cửa sổ xem ảnh kích thước lớn khi bấm vào ảnh trong khung chat."""
        preview = load_image_preview(file_path, max_size=(820, 620))
        if preview is None:
            open_file_external(file_path)
            return
        win = customtkinter.CTkToplevel(self)
        win.title(os.path.basename(file_path))
        win.attributes("-topmost", True)
        lbl = customtkinter.CTkLabel(win, text="", image=preview)
        lbl.pack(padx=12, pady=(12, 6))
        self._media_refs.append(preview)
        btn = customtkinter.CTkButton(win, text="Mở bằng ứng dụng mặc định", command=lambda: open_file_external(file_path))
        btn.pack(pady=(0, 12))

    def _render_media_content(
        self,
        parent: customtkinter.CTkFrame,
        text: str,
        msg_type: str,
        file_path: Optional[str],
        file_size: int,
        text_color: str,
        is_me: bool,
    ) -> None:
        """Hiển thị nội dung chữ, emote, ảnh, GIF, video hoặc tệp đính kèm vào trong bong bóng chat."""
        clean_text = normalize_emoji_text(text)
        resolved_type = msg_type
        if resolved_type == "text" and is_pure_emote(clean_text):
            resolved_type = "emote"

        if resolved_type == "emote":
            parent.configure(fg_color="transparent")
            emote_row = customtkinter.CTkFrame(parent, fg_color="transparent")
            emote_row.pack(padx=4, pady=2)
            for seg, is_em in split_text_and_emojis(clean_text.strip()):
                if not is_em:
                    continue
                em_img = get_emoji_ctk_image(seg, size=42)
                if em_img is not None:
                    self._media_refs.append(em_img)
                    lbl = customtkinter.CTkLabel(
                        emote_row,
                        text="",
                        image=em_img,
                        fg_color="transparent",
                    )
                else:
                    lbl = customtkinter.CTkLabel(
                        emote_row,
                        text=seg,
                        font=customtkinter.CTkFont(size=36),
                        fg_color="transparent",
                    )
                lbl.pack(side="left", padx=2)
            return

        if resolved_type == "image" and file_path:
            img = load_image_preview(file_path, max_size=(260, 220))
            if img is not None:
                parent.configure(fg_color="transparent")
                self._media_refs.append(img)
                img_lbl = customtkinter.CTkLabel(
                    parent,
                    text="",
                    image=img,
                    fg_color="transparent",
                    cursor="hand2",
                )
                img_lbl.pack(padx=2, pady=2)
                img_lbl.bind("<Button-1>", lambda _e, fp=file_path: self._open_image_modal(fp))
                return

        if resolved_type == "gif" and file_path:
            frames, delays = load_gif_frames(file_path, max_size=(250, 210))
            if frames:
                parent.configure(fg_color="transparent")
                self._media_refs.extend(frames)
                gif_frame = customtkinter.CTkFrame(parent, fg_color="transparent")
                gif_frame.pack(padx=2, pady=2)

                gif_lbl = customtkinter.CTkLabel(
                    gif_frame,
                    text="",
                    image=frames[0],
                    fg_color="transparent",
                    cursor="hand2",
                )
                gif_lbl.pack(padx=0, pady=(0, 4))

                state: Dict[str, Any] = {"playing": True, "idx": 0, "job": None, "alive": True}
                self._media_flags.append(state)

                ctrl_bar = customtkinter.CTkFrame(
                    gif_frame,
                    fg_color=self._current_theme.get("card_bg", "#1e293b"),
                    corner_radius=12,
                    height=30,
                )
                ctrl_bar.pack(fill="x", padx=0, pady=0)

                ctrl_btn = customtkinter.CTkButton(
                    ctrl_bar,
                    text="",
                    image=self._pause_icon,
                    width=28,
                    height=24,
                    corner_radius=10,
                    fg_color=self._current_theme.get("secondary_btn", "#334155"),
                    hover_color=self._current_theme.get("secondary_btn_hover", "#475569"),
                    text_color=self._current_theme.get("text_main", "#ffffff"),
                )
                ctrl_btn.pack(side="left", padx=(4, 4), pady=3)

                gif_tag = customtkinter.CTkLabel(
                    ctrl_bar,
                    text="GIF",
                    font=customtkinter.CTkFont(size=10, weight="bold"),
                    text_color=self._current_theme.get("text_muted", "#94a3b8"),
                    fg_color="transparent",
                )
                gif_tag.pack(side="right", padx=(4, 10), pady=3)

                def _step() -> None:
                    """Chuyển sang khung hình GIF kế tiếp và hẹn giờ theo thời lượng delay của khung đó."""
                    if not state["alive"] or not state["playing"] or not gif_lbl.winfo_exists():
                        state["job"] = None
                        return
                    state["idx"] = (state["idx"] + 1) % len(frames)
                    gif_lbl.configure(image=frames[state["idx"]])
                    job = self.after(delays[state["idx"]], _step)
                    state["job"] = job
                    self._media_jobs.append(job)

                def _toggle(_e: Any = None) -> None:
                    """Chuyển đổi trạng thái phát hoặc tạm dừng GIF (hiển thị icon Play đè lên khi tạm dừng)."""
                    state["playing"] = not state["playing"]
                    if state["playing"]:
                        ctrl_btn.configure(image=self._pause_icon, text="")
                        gif_lbl.configure(image=frames[state["idx"]])
                        _step()
                    else:
                        ctrl_btn.configure(image=self._play_icon, text="")
                        if state["job"] is not None:
                            try:
                                self.after_cancel(state["job"])
                            except Exception:
                                pass
                            state["job"] = None
                        cur_pil = getattr(frames[state["idx"]], "_light_image", None)
                        if cur_pil is not None:
                            paused_pil = add_play_overlay(cur_pil)
                            ctk_p = customtkinter.CTkImage(
                                light_image=paused_pil,
                                dark_image=paused_pil,
                                size=paused_pil.size,
                            )
                            self._media_refs.append(ctk_p)
                            gif_lbl.configure(image=ctk_p)

                ctrl_btn.configure(command=_toggle)
                gif_lbl.bind("<Button-1>", _toggle)
                gif_lbl.bind("<Destroy>", lambda _e: state.update({"alive": False, "playing": False}))
                if len(frames) > 1:
                    job = self.after(delays[0], _step)
                    state["job"] = job
                    self._media_jobs.append(job)
                else:
                    ctrl_btn.configure(image=self._play_icon, text="", state="disabled")
                return

        if resolved_type == "video" and file_path:
            parent.configure(fg_color="transparent")
            thumb = extract_video_thumbnail(file_path, max_size=(280, 190), corner_radius=12, with_play_icon=True)
            vid_frame = customtkinter.CTkFrame(parent, fg_color="transparent")
            vid_frame.pack(padx=2, pady=2)

            if thumb is not None:
                self._media_refs.append(thumb)
                vid_lbl = customtkinter.CTkLabel(
                    vid_frame,
                    text="",
                    image=thumb,
                    fg_color="transparent",
                    cursor="hand2",
                )
                vid_lbl.pack(padx=0, pady=(0, 4))
            else:
                vid_lbl = customtkinter.CTkLabel(
                    vid_frame,
                    text=f"🎬  {os.path.basename(file_path)}",
                    wraplength=260,
                    justify="left",
                    text_color=self._current_theme.get("text_main", "#0f172a"),
                    font=customtkinter.CTkFont(size=12, weight="bold"),
                    fg_color="transparent",
                    cursor="hand2",
                )
                vid_lbl.pack(anchor="w", padx=4, pady=(4, 4))

            def _fmt_secs(sec: float) -> str:
                """Định dạng số giây thành chuỗi thời gian `phút:giây` (ví dụ `1:05`)."""
                s = max(0, int(sec))
                return f"{s // 60}:{s % 60:02d}"

            total_frames = 0
            fps_val = 25.0
            if cv2 is not None and os.path.isfile(file_path):
                try:
                    probe = cv2.VideoCapture(file_path)
                    fps_raw = float(probe.get(cv2.CAP_PROP_FPS) or 25.0)
                    fps_val = min(60.0, max(10.0, fps_raw)) if fps_raw > 0 else 25.0
                    total_frames = max(0, int(probe.get(cv2.CAP_PROP_FRAME_COUNT) or 0))
                    probe.release()
                except Exception:
                    total_frames = 0
                    fps_val = 25.0

            total_secs = (total_frames / fps_val) if total_frames > 0 else 0.0

            ctrl_bar = customtkinter.CTkFrame(
                vid_frame,
                fg_color=self._current_theme.get("card_bg", "#1e293b"),
                corner_radius=12,
                height=30,
            )
            ctrl_bar.pack(fill="x", padx=0, pady=0)

            state_v: Dict[str, Any] = {
                "playing": False,
                "cap": None,
                "job": None,
                "alive": True,
                "fps": fps_val,
                "total_frames": total_frames,
                "cur_frame": 0,
                "seeking": False,
                "mask_size": None,
                "mask": None,
                "last_pil": None,
                "thumb": thumb,
                "start_wall": 0.0,
                "start_frame": 0,
                "audio": None,
            }
            self._media_flags.append(state_v)

            play_btn = customtkinter.CTkButton(
                ctrl_bar,
                text="",
                image=self._play_icon,
                width=28,
                height=24,
                corner_radius=10,
                fg_color=self._current_theme.get("secondary_btn", "#334155"),
                hover_color=self._current_theme.get("secondary_btn_hover", "#475569"),
                text_color=self._current_theme.get("text_main", "#ffffff"),
            )
            play_btn.pack(side="left", padx=(4, 4), pady=3)

            seek_slider = customtkinter.CTkSlider(
                ctrl_bar,
                from_=0,
                to=max(1, total_frames - 1),
                width=145,
                height=14,
                button_length=10,
                progress_color=self._current_theme.get("primary_btn", "#0084ff"),
            )
            seek_slider.set(0)
            seek_slider.pack(side="left", fill="x", expand=True, padx=4, pady=3)

            time_lbl = customtkinter.CTkLabel(
                ctrl_bar,
                text=f"0:00 / {_fmt_secs(total_secs)}" if total_secs > 0 else "0:00",
                font=customtkinter.CTkFont(size=10),
                text_color=self._current_theme.get("text_muted", "#94a3b8"),
                fg_color="transparent",
            )
            time_lbl.pack(side="right", padx=(4, 8), pady=3)

            def _render_video_frame(frame_bgr: Any, overlay_play: bool = False) -> None:
                """Chuyển frame OpenCV BGR sang ảnh bo góc (tùy chọn phủ icon Play) và hiển thị lên khung video."""
                from PIL import Image as PILImage, ImageDraw as PILDraw

                rgb = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)
                pil_f = PILImage.fromarray(rgb)
                scale = min(280 / pil_f.width, 190 / pil_f.height, 1.0)
                sz = (max(1, int(pil_f.width * scale)), max(1, int(pil_f.height * scale)))
                pil_f = pil_f.resize(sz, PILImage.Resampling.BILINEAR).convert("RGBA")
                if state_v["mask_size"] != sz:
                    mask = PILImage.new("L", sz, 0)
                    r = min(12, sz[0] // 4, sz[1] // 4)
                    PILDraw.Draw(mask).rounded_rectangle((0, 0, sz[0] - 1, sz[1] - 1), radius=r, fill=255)
                    state_v["mask_size"] = sz
                    state_v["mask"] = mask
                pil_f.putalpha(state_v["mask"])
                state_v["last_pil"] = pil_f
                display_pil = add_play_overlay(pil_f) if overlay_play else pil_f
                ctk_f = customtkinter.CTkImage(light_image=display_pil, dark_image=display_pil, size=sz)
                state_v["current_img"] = ctk_f
                vid_lbl.configure(text="", image=ctk_f)

            def _update_time_ui(frame_idx: int) -> None:
                """Cập nhật nhãn thời gian phát và vị trí thanh trượt tua video theo chỉ số frame hiện tại."""
                cur_s = frame_idx / max(1.0, state_v["fps"])
                if total_secs > 0:
                    time_lbl.configure(text=f"{_fmt_secs(cur_s)} / {_fmt_secs(total_secs)}")
                    if not state_v["seeking"]:
                        seek_slider.set(min(frame_idx, max(1, total_frames - 1)))
                else:
                    time_lbl.configure(text=_fmt_secs(cur_s))

            def _cancel_video_job() -> None:
                """Hủy tác vụ hẹn giờ `after` đang chạy của trình phát video nội tuyến (nếu có)."""
                if state_v["job"] is not None:
                    try:
                        self.after_cancel(state_v["job"])
                    except Exception:
                        pass
                    state_v["job"] = None

            def _pause_video() -> None:
                """Tạm dừng phát video nội tuyến và phủ icon Play lên khung hình cuối vừa hiển thị."""
                state_v["playing"] = False
                _cancel_video_job()
                if state_v["audio"] is not None:
                    try:
                        state_v["audio"].set_pause(True)
                    except Exception:
                        pass
                play_btn.configure(image=self._play_icon, text="")
                if state_v["last_pil"] is not None and vid_lbl.winfo_exists():
                    paused_pil = add_play_overlay(state_v["last_pil"])
                    ctk_p = customtkinter.CTkImage(
                        light_image=paused_pil,
                        dark_image=paused_pil,
                        size=paused_pil.size,
                    )
                    state_v["current_img"] = ctk_p
                    vid_lbl.configure(text="", image=ctk_p)

            def _next_frame() -> None:
                """Đọc và đồng bộ frame video tiếp theo theo đồng hồ thực tế (`perf_counter`); hết video thì quay về đầu."""
                if not state_v["alive"] or not state_v["playing"] or not vid_lbl.winfo_exists():
                    state_v["job"] = None
                    return
                cap = state_v["cap"]
                if cap is None:
                    _pause_video()
                    return

                elapsed = time.perf_counter() - state_v["start_wall"]
                target_frame = state_v["start_frame"] + int(elapsed * state_v["fps"])
                ok = False
                frame = None
                while state_v["cur_frame"] <= target_frame:
                    ok, frame = cap.read()
                    if not ok:
                        break
                    state_v["cur_frame"] += 1

                if not ok or frame is None:
                    cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                    state_v["cur_frame"] = 0
                    state_v["playing"] = False
                    state_v["job"] = None
                    close_audio_player(state_v["audio"])
                    state_v["audio"] = None
                    play_btn.configure(image=self._play_icon, text="")
                    _update_time_ui(0)
                    if state_v["thumb"] is not None:
                        vid_lbl.configure(text="", image=state_v["thumb"])
                    return

                _render_video_frame(frame, overlay_play=False)
                _update_time_ui(state_v["cur_frame"])

                next_due = (state_v["cur_frame"] - state_v["start_frame"] + 1) / state_v["fps"]
                delay_ms = max(12, int((next_due - (time.perf_counter() - state_v["start_wall"])) * 1000))
                job = self.after(delay_ms, _next_frame)
                state_v["job"] = job
                self._media_jobs.append(job)

            def _toggle_video(_e: Any = None) -> None:
                """Bật phát hoặc tạm dừng video nội tuyến khi bấm vào khung hình hoặc nút Play/Pause."""
                if cv2 is None:
                    time_lbl.configure(text="Thiếu opencv")
                    return

                if state_v["playing"]:
                    _pause_video()
                    return

                if state_v["cap"] is None:
                    cap = cv2.VideoCapture(file_path)
                    if not cap.isOpened():
                        cap.release()
                        time_lbl.configure(text="Không đọc được video")
                        return
                    state_v["cap"] = cap
                    if state_v["cur_frame"] > 0:
                        cap.set(cv2.CAP_PROP_POS_FRAMES, state_v["cur_frame"])

                state_v["playing"] = True
                state_v["start_wall"] = time.perf_counter()
                state_v["start_frame"] = state_v["cur_frame"]
                if state_v["audio"] is None:
                    ap = create_audio_player(file_path, paused=False)
                    if ap is not None:
                        state_v["audio"] = ap
                        if state_v["cur_frame"] > 0:
                            try:
                                ap.seek(state_v["cur_frame"] / max(1.0, state_v["fps"]), relative=False, accurate=True)
                            except Exception:
                                pass
                else:
                    try:
                        state_v["audio"].set_pause(False)
                    except Exception:
                        pass
                play_btn.configure(image=self._pause_icon, text="")
                _next_frame()

            def _on_seek(val: float) -> None:
                """Tua VideoCapture tới chỉ số frame tương ứng trên thanh trượt và vẽ lại khung hình tại vị trí đó."""
                if cv2 is None or total_frames <= 0:
                    return
                target = max(0, min(int(val), total_frames - 1))
                state_v["seeking"] = True
                try:
                    if state_v["cap"] is None:
                        cap = cv2.VideoCapture(file_path)
                        if not cap.isOpened():
                            cap.release()
                            return
                        state_v["cap"] = cap
                    state_v["cap"].set(cv2.CAP_PROP_POS_FRAMES, target)
                    ok, frame = state_v["cap"].read()
                    state_v["cur_frame"] = target + (1 if ok else 0)
                    state_v["start_wall"] = time.perf_counter()
                    state_v["start_frame"] = state_v["cur_frame"]
                    if state_v["audio"] is not None:
                        try:
                            state_v["audio"].seek(target / max(1.0, state_v["fps"]), relative=False, accurate=True)
                        except Exception:
                            pass
                    if ok and frame is not None:
                        _render_video_frame(frame, overlay_play=not state_v["playing"])
                    _update_time_ui(target)
                finally:
                    state_v["seeking"] = False

            def _cleanup_video(_e: Any = None) -> None:
                """Hủy lịch phát và giải phóng tài nguyên `cv2.VideoCapture` cùng luồng âm thanh khi widget bị hủy."""
                state_v["alive"] = False
                state_v["playing"] = False
                _cancel_video_job()
                close_audio_player(state_v["audio"])
                state_v["audio"] = None
                if state_v["cap"] is not None:
                    try:
                        state_v["cap"].release()
                    except Exception:
                        pass
                    state_v["cap"] = None

            seek_slider.configure(command=_on_seek)
            play_btn.configure(command=_toggle_video)
            vid_lbl.bind("<Button-1>", _toggle_video)
            vid_lbl.bind("<Destroy>", _cleanup_video)
            return

        if resolved_type == "audio" and file_path:
            filename = os.path.basename(file_path)
            size_val = file_size or (os.path.getsize(file_path) if os.path.isfile(file_path) else 0)
            total_secs = get_audio_duration(file_path)

            def _fmt_aud_secs(sec: float) -> str:
                """Định dạng số giây thành chuỗi phút:giây."""
                s = max(0, int(sec))
                return f"{s // 60}:{s % 60:02d}"

            aud_wrap = customtkinter.CTkFrame(parent, fg_color="transparent")
            aud_wrap.pack(fill="x", padx=10, pady=(8, 8))

            title_lbl = customtkinter.CTkLabel(
                aud_wrap,
                text=f"🎵  {filename} ({format_size(size_val)})",
                wraplength=260,
                justify="left",
                text_color=text_color,
                font=customtkinter.CTkFont(family="Segoe UI" if os.name == "nt" else None, size=12, weight="bold"),
                fg_color="transparent",
            )
            title_lbl.pack(anchor="w", padx=2, pady=(0, 6))

            ctrl_bar = customtkinter.CTkFrame(
                aud_wrap,
                fg_color=self._current_theme.get("card_bg", "#1e293b"),
                corner_radius=12,
                height=34,
            )
            ctrl_bar.pack(fill="x", padx=0, pady=0)

            state_a: Dict[str, Any] = {
                "playing": False,
                "player": None,
                "job": None,
                "alive": True,
                "cur_sec": 0.0,
                "seeking": False,
            }
            self._media_flags.append(state_a)

            play_btn = customtkinter.CTkButton(
                ctrl_bar,
                text="",
                image=self._play_icon,
                width=28,
                height=24,
                corner_radius=10,
                fg_color=self._current_theme.get("secondary_btn", "#334155"),
                hover_color=self._current_theme.get("secondary_btn_hover", "#475569"),
                text_color=self._current_theme.get("text_main", "#ffffff"),
            )
            play_btn.pack(side="left", padx=(4, 4), pady=4)

            seek_slider = customtkinter.CTkSlider(
                ctrl_bar,
                from_=0,
                to=max(1.0, total_secs),
                width=145,
                height=14,
                button_length=10,
                progress_color=self._current_theme.get("primary_btn", "#0084ff"),
            )
            seek_slider.set(0)
            seek_slider.pack(side="left", fill="x", expand=True, padx=4, pady=4)

            time_lbl = customtkinter.CTkLabel(
                ctrl_bar,
                text=f"0:00 / {_fmt_aud_secs(total_secs)}" if total_secs > 0 else "0:00",
                font=customtkinter.CTkFont(size=10),
                text_color=self._current_theme.get("text_muted", "#94a3b8"),
                fg_color="transparent",
            )
            time_lbl.pack(side="right", padx=(4, 8), pady=4)

            def _cancel_aud_job() -> None:
                """Hủy bộ hẹn giờ cập nhật tiến độ âm thanh."""
                if state_a["job"] is not None:
                    try:
                        self.after_cancel(state_a["job"])
                    except Exception:
                        pass
                    state_a["job"] = None

            def _tick_audio() -> None:
                """Cập nhật thời gian phát âm thanh định kỳ và tự dừng khi hết bài."""
                if not state_a["alive"] or not state_a["playing"] or not aud_wrap.winfo_exists():
                    state_a["job"] = None
                    return
                ap = state_a["player"]
                if ap is None:
                    return
                try:
                    pts = float(ap.get_pts() or 0.0)
                except Exception:
                    pts = state_a["cur_sec"]
                state_a["cur_sec"] = pts
                if total_secs > 0:
                    time_lbl.configure(text=f"{_fmt_aud_secs(pts)} / {_fmt_aud_secs(total_secs)}")
                    if not state_a["seeking"]:
                        seek_slider.set(min(pts, total_secs))
                    if pts >= max(0.2, total_secs - 0.15):
                        state_a["playing"] = False
                        state_a["cur_sec"] = 0.0
                        close_audio_player(state_a["player"])
                        state_a["player"] = None
                        play_btn.configure(image=self._play_icon, text="")
                        seek_slider.set(0)
                        time_lbl.configure(text=f"0:00 / {_fmt_aud_secs(total_secs)}")
                        state_a["job"] = None
                        return
                else:
                    time_lbl.configure(text=_fmt_aud_secs(pts))
                job = self.after(200, _tick_audio)
                state_a["job"] = job
                self._media_jobs.append(job)

            def _toggle_audio(_e: Any = None) -> None:
                """Bật phát hoặc tạm dừng file âm thanh nội tuyến."""
                if state_a["playing"]:
                    state_a["playing"] = False
                    _cancel_aud_job()
                    if state_a["player"] is not None:
                        try:
                            state_a["player"].set_pause(True)
                        except Exception:
                            pass
                    play_btn.configure(image=self._play_icon, text="")
                    return

                if state_a["player"] is None:
                    ap = create_audio_player(file_path, paused=False)
                    if ap is None:
                        time_lbl.configure(text="Không phát được")
                        return
                    state_a["player"] = ap
                    if state_a["cur_sec"] > 0:
                        try:
                            ap.seek(state_a["cur_sec"], relative=False, accurate=True)
                        except Exception:
                            pass
                else:
                    try:
                        state_a["player"].set_pause(False)
                    except Exception:
                        pass
                state_a["playing"] = True
                play_btn.configure(image=self._pause_icon, text="")
                _tick_audio()

            def _on_aud_seek(val: float) -> None:
                """Tua vị trí phát âm thanh tới số giây trên thanh trượt."""
                target_s = max(0.0, float(val))
                state_a["seeking"] = True
                try:
                    state_a["cur_sec"] = target_s
                    if state_a["player"] is not None:
                        try:
                            state_a["player"].seek(target_s, relative=False, accurate=True)
                        except Exception:
                            pass
                    time_lbl.configure(
                        text=f"{_fmt_aud_secs(target_s)} / {_fmt_aud_secs(total_secs)}" if total_secs > 0 else _fmt_aud_secs(target_s)
                    )
                finally:
                    state_a["seeking"] = False

            def _cleanup_audio(_e: Any = None) -> None:
                """Giải phóng trình phát âm thanh khi widget bị hủy."""
                state_a["alive"] = False
                state_a["playing"] = False
                _cancel_aud_job()
                close_audio_player(state_a["player"])
                state_a["player"] = None

            seek_slider.configure(command=_on_aud_seek)
            play_btn.configure(command=_toggle_audio)
            aud_wrap.bind("<Destroy>", _cleanup_audio)
            return

        if resolved_type == "file" and file_path:
            filename = os.path.basename(file_path)
            size_val = file_size or (os.path.getsize(file_path) if os.path.isfile(file_path) else 0)
            file_icon = self._file_icon_me if is_me else self._file_icon_partner
            file_lbl = customtkinter.CTkLabel(
                parent,
                text=(f"  {filename}\n  {format_size(size_val)}" if file_icon else f"📄 {filename}\n{format_size(size_val)}"),
                image=file_icon,
                compound="left",
                wraplength=320,
                justify="left",
                text_color=text_color,
                font=customtkinter.CTkFont(family="Segoe UI" if os.name == "nt" else None, size=12, weight="bold"),
            )
            file_lbl.pack(anchor="w", padx=12, pady=(8, 4))

            open_btn = customtkinter.CTkButton(
                parent,
                text="Mở tệp tin",
                height=26,
                corner_radius=10,
                font=customtkinter.CTkFont(size=11, weight="bold"),
                fg_color=self._current_theme.get("secondary_btn", "#334155"),
                hover_color=self._current_theme.get("secondary_btn_hover", "#475569"),
                text_color=self._current_theme.get("text_main", "#ffffff"),
                command=lambda fp=file_path: open_file_external(fp),
            )
            open_btn.pack(fill="x", padx=10, pady=(0, 8))
            return

        if has_emoji(clean_text):
            bubble_bg = (
                self._current_theme.get("me_bubble_bg", "#0084ff")
                if is_me
                else self._current_theme.get("partner_bubble_bg", "#f1f5f9")
            )
            font_family = "Segoe UI" if os.name == "nt" else "TkDefaultFont"
            measure_font = tkfont.Font(family=font_family, size=11)
            parts = split_text_and_emojis(clean_text)

            max_line_px = 0
            cur_px = 0
            for seg, is_em in parts:
                if is_em:
                    cur_px += 22
                else:
                    for idx_line, sub in enumerate(seg.split("\n")):
                        if idx_line > 0:
                            max_line_px = max(max_line_px, cur_px)
                            cur_px = 0
                        cur_px += measure_font.measure(sub)
            max_line_px = max(max_line_px, cur_px)
            box_w = min(max(max_line_px + 14, 36), 400)

            box = tkinter.Frame(parent, width=box_w, height=22, bg=bubble_bg, bd=0, highlightthickness=0)
            box.pack_propagate(False)
            box.pack(anchor="w", padx=12, pady=8)

            msg_text = tkinter.Text(
                box,
                width=1,
                height=1,
                font=measure_font,
                wrap="word",
                bd=0,
                highlightthickness=0,
                relief="flat",
                bg=bubble_bg,
                fg=text_color,
                cursor="arrow",
                padx=0,
                pady=0,
            )
            msg_text.pack(fill="both", expand=True)

            for seg, is_em in parts:
                if is_em:
                    photo = get_emoji_photo_image(seg, size=18, master=msg_text)
                    if photo is not None:
                        self._media_refs.append(photo)
                        msg_text.image_create("end", image=photo, align="center", padx=1)
                    else:
                        msg_text.insert("end", seg)
                else:
                    msg_text.insert("end", seg)

            msg_text.configure(state="disabled")
            box.update_idletasks()
            yp = msg_text.count("1.0", "end", "ypixels")
            box_h = max(20, int(yp[0]) if yp else 22)
            box.configure(height=box_h)
            return

        msg_lbl = customtkinter.CTkLabel(
            parent,
            text=clean_text,
            wraplength=420,
            justify="left",
            text_color=text_color,
            font=customtkinter.CTkFont(size=12)
        )
        msg_lbl.pack(anchor="w", padx=12, pady=8)

    def add_message(
        self,
        sender_name: str,
        text: str,
        is_me: bool,
        msg_type: str = "text",
        file_path: Optional[str] = None,
        file_size: int = 0,
        timestamp: Optional[str] = None,
    ) -> None:
        """Thêm bong bóng chat (Bubble Card) phong cách Messenger / Zalo:"""
        row_frame = customtkinter.CTkFrame(self.history_scroll, fg_color="transparent")
        current_time = (timestamp[:5] if isinstance(timestamp, str) and len(timestamp) >= 5 else time.strftime("%H:%M"))
        self._rendered_messages.append(
            {
                "sender_name": sender_name,
                "text": text,
                "is_me": is_me,
                "msg_type": msg_type,
                "file_path": file_path,
                "file_size": file_size,
                "timestamp": current_time,
            }
        )
        time_color = self._current_theme.get(
            "text_muted",
            self._current_theme.get("partner_bubble_time", "#94a3b8")
        )

        # 1. Tin nhắn hệ thống (Căn giữa dạng badge thoáng, phông chữ hiện đại)
        if sender_name.upper() == "HỆ THỐNG":
            self._last_sender_key = None
            row_frame.pack(fill="x", padx=12, pady=8)

            badge_frame = customtkinter.CTkFrame(
                row_frame,
                fg_color=self._current_theme.get("system_badge_bg", "#263349"),
                border_width=1,
                border_color=self._current_theme.get("secondary_btn", "#334155"),
                corner_radius=12,
            )
            badge_frame.pack(anchor="center", pady=2)

            badge_text_color = self._current_theme.get("system_badge_text", "#cbd5e1")
            font_family = "Segoe UI" if os.name == "nt" else None
            is_error_notice = ("[lỗi]" in text.lower()) or ("thất bại" in text.lower()) or ("chập chờn" in text.lower())
            badge_icon = (self._error_icon or self._bell_icon) if is_error_notice else self._bell_icon
            fallback_symbol = "❌" if is_error_notice else "🔔"
            lines = [ln for ln in text.splitlines()] or [text]
            if len(lines) == 1:
                notice_lbl = customtkinter.CTkLabel(
                    badge_frame,
                    text=(f"  {lines[0]}" if badge_icon else f"{fallback_symbol} {lines[0]}"),
                    image=badge_icon,
                    compound="left",
                    wraplength=480,
                    justify="left",
                    text_color=badge_text_color,
                    font=customtkinter.CTkFont(family=font_family, size=12),
                )
                notice_lbl.pack(padx=16, pady=8)
            else:
                inner_notice = customtkinter.CTkFrame(badge_frame, fg_color="transparent")
                inner_notice.pack(padx=16, pady=10)
                for idx_ln, ln in enumerate(lines):
                    is_first = (idx_ln == 0)
                    ln_lbl = customtkinter.CTkLabel(
                        inner_notice,
                        text=(f"  {ln}" if (is_first and badge_icon) else (f"{fallback_symbol} {ln}" if is_first else ln)),
                        image=badge_icon if is_first else None,
                        compound="left",
                        wraplength=480,
                        justify="left",
                        anchor="w",
                        text_color=badge_text_color,
                        font=customtkinter.CTkFont(
                            family="Consolas" if (not is_first and os.name == "nt" and ln.lstrip().startswith("/")) else font_family,
                            size=12,
                            weight="bold" if is_first else "normal",
                        ),
                    )
                    ln_lbl.pack(anchor="w", pady=(0, 4 if idx_ln < len(lines) - 1 else 0))

        # 2. Tin nhắn của chính mình (Căn lề phải - tên & thời gian + icon check-check)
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

            self._render_media_content(
                bubble,
                text=text,
                msg_type=msg_type,
                file_path=file_path,
                file_size=file_size,
                text_color=self._current_theme.get("me_bubble_text", "#ffffff"),
                is_me=True,
            )

            meta_row = customtkinter.CTkFrame(container, fg_color="transparent")
            meta_row.pack(anchor="e", padx=(0, 6), pady=(2, 0))

            time_lbl = customtkinter.CTkLabel(
                meta_row,
                text=current_time,
                text_color=time_color,
                font=customtkinter.CTkFont(size=9)
            )
            time_lbl.pack(side="left")

            check_lbl = customtkinter.CTkLabel(
                meta_row,
                text="" if self._check_check_icon else "✓✓",
                image=self._check_check_icon,
                text_color=time_color,
                font=customtkinter.CTkFont(size=9),
            )
            check_lbl.pack(side="left", padx=(4, 0))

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

            self._render_media_content(
                bubble,
                text=text,
                msg_type=msg_type,
                file_path=file_path,
                file_size=file_size,
                text_color=self._current_theme.get("partner_bubble_text", "#f8fafc"),
                is_me=False,
            )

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
        """Tự động cuộn khung chat xuống đáy khi nội dung vượt quá chiều cao khung nhìn."""
        try:
            self.history_scroll.update_idletasks()
            canvas = self.history_scroll._parent_canvas
            bbox = canvas.bbox("all")
            if bbox:
                canvas.configure(scrollregion=bbox)
                content_h = max(0, bbox[3] - bbox[1])
            else:
                content_h = 0
            view_h = canvas.winfo_height()
            if content_h <= view_h or view_h <= 1:
                canvas.yview_moveto(0.0)
            else:
                canvas.yview_moveto(1.0)
        except Exception:
            pass

    def clear_chat(self) -> None:
        """Xóa trắng khung chat khi rời phòng hoặc làm mới cuộc trò chuyện."""
        if self._cascade_job is not None:
            self.after_cancel(self._cascade_job)
            self._cascade_job = None

        for state in self._media_flags:
            state["alive"] = False
            state["playing"] = False
        for job in self._media_jobs:
            try:
                self.after_cancel(job)
            except Exception:
                pass
        self._media_jobs.clear()
        self._media_flags.clear()
        self._media_refs.clear()
        self._rendered_messages.clear()

        self._last_sender_key = None
        for child in self.history_scroll.winfo_children():
            child.destroy()
        try:
            self.history_scroll.update_idletasks()
            canvas = self.history_scroll._parent_canvas
            canvas.configure(scrollregion=(0, 0, 0, 0))
            canvas.yview_moveto(0.0)
        except Exception:
            pass

    def apply_theme(self, theme: Dict[str, Any]) -> None:
        """Cập nhật toàn bộ màu sắc của ChatView theo bảng màu Theme."""
        prev_name = self._current_theme.get("name")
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
        self.emote_btn.configure(fg_color=sec_btn, hover_color=sec_hover, text_color=text_main)
        self.send_btn.configure(fg_color=sec_btn, hover_color=sec_hover, text_color=text_main)
        self.msg_entry.configure(
            fg_color=input_bg,
            border_color=input_border,
            text_color=text_main,
            placeholder_text_color=theme.get("text_muted", "#64748b"),
        )
        if prev_name != theme.get("name") and self._rendered_messages:
            saved = list(self._rendered_messages)
            self.clear_chat()
            for item in saved:
                self.add_message(**item)
