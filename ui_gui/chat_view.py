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

import os
import time
import tkinter
from tkinter import filedialog
from typing import Any, Callable, Dict, List, Optional
import customtkinter

try:
    from ui_gui.icon_loader import load_icon, create_avatar_with_status
    from ui_gui.media_helper import (
        COMMON_EMOTES,
        cv2,
        detect_media_type,
        extract_video_thumbnail,
        format_size,
        is_pure_emote,
        load_gif_frames,
        load_image_preview,
        open_file_external,
        play_video_player,
    )
except ImportError:
    from .icon_loader import load_icon, create_avatar_with_status
    from .media_helper import (
        COMMON_EMOTES,
        cv2,
        detect_media_type,
        extract_video_thumbnail,
        format_size,
        is_pure_emote,
        load_gif_frames,
        load_image_preview,
        open_file_external,
        play_video_player,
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
                self.sender_name = sender_name
                self.text = text
                self.is_me = is_me
                self.timestamp = timestamp if timestamp is not None else time.strftime("%H:%M:%S")
                self.msg_type = msg_type
                self.file_path = file_path
                self.file_size = file_size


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
        self._media_jobs: List[str] = []
        self._media_refs: List[Any] = []
        self._media_flags: List[Dict[str, Any]] = []
        self._emote_popup: Optional[customtkinter.CTkToplevel] = None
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
        self.file_btn.pack(side="left", padx=(8, 4), pady=8)

        # Nút chọn biểu tượng cảm xúc (Emote)
        self.emote_btn = customtkinter.CTkButton(
            self.input_frame,
            text="😊",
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

    def _open_windows_emoji_picker(self) -> None:
        """Kích hoạt bảng Emoji gốc của Windows (tương đương tổ hợp phím Win + .)."""
        try:
            import ctypes
            user32 = ctypes.windll.user32
            vk_lwin = 0x5B
            vk_period = 0xBE
            keyeventf_keyup = 0x0002
            user32.keybd_event(vk_lwin, 0, 0, 0)
            user32.keybd_event(vk_period, 0, 0, 0)
            user32.keybd_event(vk_period, 0, keyeventf_keyup, 0)
            user32.keybd_event(vk_lwin, 0, keyeventf_keyup, 0)
        except Exception:
            self._toggle_emote_picker_fallback()

    def _toggle_emote_picker(self) -> None:
        """Mở bảng chọn Emoji gốc của Windows (Win + .) hoặc bảng dự phòng trên hệ điều hành khác."""
        self.msg_entry.focus_set()
        if os.name == "nt":
            self.after(30, self._open_windows_emoji_picker)
            return
        self._toggle_emote_picker_fallback()

    def _toggle_emote_picker_fallback(self) -> None:
        """Mở hoặc đóng bảng chọn Emote dự phòng phía trên thanh nhập."""
        if self._emote_popup is not None and self._emote_popup.winfo_exists():
            self._emote_popup.destroy()
            self._emote_popup = None
            return

        popup = customtkinter.CTkToplevel(self)
        popup.title("Emote")
        popup.overrideredirect(True)
        popup.attributes("-topmost", True)
        self._emote_popup = popup

        bg = self._current_theme.get("card_bg", "#1e293b")
        sec = self._current_theme.get("secondary_btn", "#334155")
        hover = self._current_theme.get("secondary_btn_hover", "#475569")
        text_c = self._current_theme.get("text_main", "#ffffff")

        panel = customtkinter.CTkFrame(popup, fg_color=bg, corner_radius=12, border_width=1, border_color=sec)
        panel.pack(fill="both", expand=True)

        def _pick(em: str) -> None:
            cur = self.msg_entry.get().strip()
            if not cur and self.on_send_message:
                self.on_send_message(em)
            else:
                self.msg_entry.insert("end", em)
                self.msg_entry.focus()
            if popup.winfo_exists():
                popup.destroy()
            self._emote_popup = None

        cols = 6
        for idx, em in enumerate(COMMON_EMOTES):
            btn = customtkinter.CTkButton(
                panel,
                text=em,
                width=36,
                height=34,
                corner_radius=8,
                fg_color="transparent",
                hover_color=hover,
                text_color=text_c,
                font=customtkinter.CTkFont(size=18),
                command=lambda e=em: _pick(e)
            )
            btn.grid(row=idx // cols, column=idx % cols, padx=3, pady=3)

        popup.update_idletasks()
        x = self.emote_btn.winfo_rootx()
        y = self.emote_btn.winfo_rooty() - popup.winfo_reqheight() - 6
        popup.geometry(f"+{x}+{max(10, y)}")
        popup.bind("<FocusOut>", lambda _e: popup.after(120, lambda: popup.destroy() if popup.winfo_exists() else None))
        popup.focus_set()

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
                self.add_message(
                    msg.sender_name,
                    msg.text,
                    msg.is_me,
                    msg_type=getattr(msg, "msg_type", "text"),
                    file_path=getattr(msg, "file_path", None),
                    file_size=getattr(msg, "file_size", 0),
                )
            return

        def _render_step(index: int) -> None:
            if index < len(history):
                msg = history[index]
                self.add_message(
                    msg.sender_name,
                    msg.text,
                    msg.is_me,
                    msg_type=getattr(msg, "msg_type", "text"),
                    file_path=getattr(msg, "file_path", None),
                    file_size=getattr(msg, "file_size", 0),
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
        resolved_type = msg_type
        if resolved_type == "text" and is_pure_emote(text):
            resolved_type = "emote"

        if resolved_type == "emote":
            parent.configure(fg_color="transparent")
            emote_lbl = customtkinter.CTkLabel(
                parent,
                text=text.strip(),
                font=customtkinter.CTkFont(size=36),
                fg_color="transparent",
            )
            emote_lbl.pack(padx=4, pady=2)
            return

        if resolved_type == "image" and file_path:
            img = load_image_preview(file_path, max_size=(250, 210))
            if img is not None:
                self._media_refs.append(img)
                img_lbl = customtkinter.CTkLabel(parent, text="", image=img, cursor="hand2")
                img_lbl.pack(padx=6, pady=6)
                img_lbl.bind("<Button-1>", lambda _e, fp=file_path: self._open_image_modal(fp))
                return

        if resolved_type == "gif" and file_path:
            frames, delays = load_gif_frames(file_path, max_size=(250, 200))
            if frames:
                self._media_refs.extend(frames)
                gif_lbl = customtkinter.CTkLabel(parent, text="", image=frames[0], cursor="hand2")
                gif_lbl.pack(padx=6, pady=(6, 4))

                state: Dict[str, Any] = {"playing": True, "idx": 0, "job": None, "alive": True}
                self._media_flags.append(state)

                ctrl_btn = customtkinter.CTkButton(
                    parent,
                    text="⏸ Tạm dừng GIF",
                    height=26,
                    corner_radius=10,
                    font=customtkinter.CTkFont(size=11, weight="bold"),
                    fg_color=self._current_theme.get("secondary_btn", "#334155"),
                    hover_color=self._current_theme.get("secondary_btn_hover", "#475569"),
                    text_color=self._current_theme.get("text_main", "#ffffff"),
                )
                ctrl_btn.pack(fill="x", padx=8, pady=(0, 6))

                def _step() -> None:
                    if not state["alive"] or not state["playing"] or not gif_lbl.winfo_exists():
                        state["job"] = None
                        return
                    state["idx"] = (state["idx"] + 1) % len(frames)
                    gif_lbl.configure(image=frames[state["idx"]])
                    job = self.after(delays[state["idx"]], _step)
                    state["job"] = job
                    self._media_jobs.append(job)

                def _toggle(_e: Any = None) -> None:
                    state["playing"] = not state["playing"]
                    if state["playing"]:
                        ctrl_btn.configure(text="⏸ Tạm dừng GIF")
                        _step()
                    else:
                        ctrl_btn.configure(text="▶ Phát GIF")
                        if state["job"] is not None:
                            try:
                                self.after_cancel(state["job"])
                            except Exception:
                                pass
                            state["job"] = None

                ctrl_btn.configure(command=_toggle)
                gif_lbl.bind("<Button-1>", _toggle)
                gif_lbl.bind("<Destroy>", lambda _e: state.update({"alive": False, "playing": False}))
                if len(frames) > 1:
                    job = self.after(delays[0], _step)
                    state["job"] = job
                    self._media_jobs.append(job)
                else:
                    ctrl_btn.configure(text="GIF", state="disabled")
                return

        if resolved_type == "video" and file_path:
            thumb = extract_video_thumbnail(file_path, max_size=(250, 165))
            if thumb is not None:
                self._media_refs.append(thumb)
                vid_lbl = customtkinter.CTkLabel(parent, text="", image=thumb, cursor="hand2")
                vid_lbl.pack(padx=6, pady=(6, 4))
            else:
                vid_lbl = customtkinter.CTkLabel(
                    parent,
                    text=f"🎬  {os.path.basename(file_path)}",
                    wraplength=240,
                    justify="left",
                    text_color=text_color,
                    font=customtkinter.CTkFont(size=12, weight="bold"),
                    cursor="hand2",
                )
                vid_lbl.pack(anchor="w", padx=12, pady=(8, 4))

            size_val = file_size or (os.path.getsize(file_path) if os.path.isfile(file_path) else 0)
            info_lbl = customtkinter.CTkLabel(
                parent,
                text=f"🎬 {os.path.basename(file_path)} ({format_size(size_val)})",
                wraplength=240,
                justify="left",
                text_color=text_color,
                font=customtkinter.CTkFont(size=11),
            )
            info_lbl.pack(anchor="w", padx=10, pady=(0, 4))

            btn_row = customtkinter.CTkFrame(parent, fg_color="transparent")
            btn_row.pack(fill="x", padx=8, pady=(0, 6))

            state_v: Dict[str, Any] = {"playing": False, "cap": None, "job": None, "alive": True}
            self._media_flags.append(state_v)

            play_btn = customtkinter.CTkButton(
                btn_row,
                text="▶ Phát Video",
                height=26,
                corner_radius=10,
                font=customtkinter.CTkFont(size=11, weight="bold"),
                fg_color=self._current_theme.get("secondary_btn", "#334155"),
                hover_color=self._current_theme.get("secondary_btn_hover", "#475569"),
                text_color=self._current_theme.get("text_main", "#ffffff"),
            )
            play_btn.pack(side="left", fill="x", expand=True, padx=(0, 4))

            ext_btn = customtkinter.CTkButton(
                btn_row,
                text="↗",
                width=30,
                height=26,
                corner_radius=10,
                font=customtkinter.CTkFont(size=12, weight="bold"),
                fg_color=self._current_theme.get("secondary_btn", "#334155"),
                hover_color=self._current_theme.get("secondary_btn_hover", "#475569"),
                text_color=self._current_theme.get("text_main", "#ffffff"),
                command=lambda fp=file_path: open_file_external(fp),
            )
            ext_btn.pack(side="right")

            def _toggle_video(_e: Any = None) -> None:
                if cv2 is None:
                    play_video_player(file_path)
                    return

                from PIL import Image as PILImage
                state_v["playing"] = not state_v["playing"]
                if not state_v["playing"]:
                    play_btn.configure(text="▶ Phát Video")
                    if state_v["job"] is not None:
                        try:
                            self.after_cancel(state_v["job"])
                        except Exception:
                            pass
                        state_v["job"] = None
                    return

                if state_v["cap"] is None:
                    state_v["cap"] = cv2.VideoCapture(file_path)
                play_btn.configure(text="⏸ Tạm dừng")

                def _next_frame() -> None:
                    if not state_v["alive"] or not state_v["playing"] or not vid_lbl.winfo_exists():
                        return
                    cap = state_v["cap"]
                    ok, frame = cap.read()
                    if not ok:
                        cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                        state_v["playing"] = False
                        play_btn.configure(text="▶ Phát Video")
                        return
                    rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                    pil_f = PILImage.fromarray(rgb)
                    scale = min(250 / pil_f.width, 165 / pil_f.height, 1.0)
                    sz = (max(1, int(pil_f.width * scale)), max(1, int(pil_f.height * scale)))
                    pil_f = pil_f.resize(sz, PILImage.Resampling.BILINEAR)
                    ctk_f = customtkinter.CTkImage(light_image=pil_f, dark_image=pil_f, size=sz)
                    state_v["current_img"] = ctk_f
                    vid_lbl.configure(text="", image=ctk_f)
                    job = self.after(33, _next_frame)
                    state_v["job"] = job
                    self._media_jobs.append(job)

                _next_frame()

            def _cleanup_video(_e: Any = None) -> None:
                state_v["alive"] = False
                state_v["playing"] = False
                if state_v["cap"] is not None:
                    try:
                        state_v["cap"].release()
                    except Exception:
                        pass
                    state_v["cap"] = None

            play_btn.configure(command=_toggle_video)
            vid_lbl.bind("<Button-1>", _toggle_video)
            vid_lbl.bind("<Destroy>", _cleanup_video)
            return

        if resolved_type == "file" and file_path:
            filename = os.path.basename(file_path)
            size_val = file_size or (os.path.getsize(file_path) if os.path.isfile(file_path) else 0)
            file_lbl = customtkinter.CTkLabel(
                parent,
                text=f"📄 {filename}\n{format_size(size_val)}",
                wraplength=320,
                justify="left",
                text_color=text_color,
                font=customtkinter.CTkFont(size=12, weight="bold"),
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

        msg_lbl = customtkinter.CTkLabel(
            parent,
            text=text,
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
    ) -> None:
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

            self._render_media_content(
                bubble,
                text=text,
                msg_type=msg_type,
                file_path=file_path,
                file_size=file_size,
                text_color=self._current_theme.get("me_bubble_text", "#ffffff"),
                is_me=True,
            )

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
        self.emote_btn.configure(fg_color=sec_btn, hover_color=sec_hover, text_color=text_main)
        self.send_btn.configure(fg_color=sec_btn, hover_color=sec_hover, text_color=text_main)
        self.msg_entry.configure(fg_color=input_bg, border_color=input_border, text_color=text_main)
