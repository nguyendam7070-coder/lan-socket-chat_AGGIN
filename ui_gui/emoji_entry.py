"""
Module: ui_gui/emoji_entry.py
Mục đích: Ô nhập tin nhắn một dòng hỗ trợ hiển thị trực tiếp emoji màu (Twemoji + Win + .)
bên trong văn bản, chống lỗi ký tự lạ / surrogate của Tkinter 8.6 trên Windows.
"""

import os
import tkinter
from typing import Any, Callable, Dict, List, Optional, Tuple
import customtkinter

try:
    from ui_gui.emoji_helper import (
        get_emoji_photo_image,
        has_emoji,
        normalize_emoji_text,
        split_text_and_emojis,
    )
    from ui_gui.media_helper import check_text_is_gif_url, extract_clipboard_media
except ImportError:
    from .emoji_helper import (
        get_emoji_photo_image,
        has_emoji,
        normalize_emoji_text,
        split_text_and_emojis,
    )
    from .media_helper import check_text_is_gif_url, extract_clipboard_media


def _utf16_len(s: str) -> int:
    """Độ dài chỉ mục cột theo quy ước UTF-16 nội bộ của Tkinter Text."""
    return sum(2 if ord(ch) >= 0x10000 else 1 for ch in s)


class RichEmojiEntry(customtkinter.CTkFrame):
    """
    Widget nhập tin nhắn một dòng (tương thích API cơ bản của CTkEntry)
    hỗ trợ nhúng ảnh emoji màu trực tiếp cho cả bảng emote Twemoji và Win + .
    """

    def __init__(
        self,
        master: Any,
        height: int = 36,
        corner_radius: int = 18,
        border_width: int = 2,
        placeholder_text: str = "",
        emoji_size: int = 18,
        fg_color: str = "#ffffff",
        border_color: str = "#cbd5e1",
        text_color: str = "#0f172a",
        placeholder_text_color: str = "#94a3b8",
        on_text_changed: Optional[Callable[[str], None]] = None,
        on_paste_media: Optional[Callable[[str, str], None]] = None,
        **kwargs,
    ) -> None:
        """Khởi tạo ô nhập 1 dòng bọc `tkinter.Text` kèm placeholder, callback thay đổi chữ và dán media."""
        super().__init__(
            master,
            height=height,
            corner_radius=corner_radius,
            border_width=border_width,
            fg_color=fg_color,
            border_color=border_color,
            **kwargs,
        )
        self.pack_propagate(False)
        self.grid_propagate(False)

        self._placeholder_text = placeholder_text
        self._emoji_size = emoji_size
        self._input_bg = fg_color
        self._text_color = text_color
        self._placeholder_color = placeholder_text_color
        self._on_text_changed = on_text_changed
        self._on_paste_media = on_paste_media
        self._last_notified_text: str = ""
        self._has_focus = False
        self._image_map: Dict[str, str] = {}
        self._image_refs: List[Any] = []
        self._sync_job: Optional[str] = None
        self._return_callbacks: List[Callable[[Any], Any]] = []

        font_family = "Segoe UI" if os.name == "nt" else "TkDefaultFont"
        self._text = tkinter.Text(
            self,
            height=1,
            wrap="none",
            bd=0,
            highlightthickness=0,
            relief="flat",
            undo=True,
            font=(font_family, 11),
            bg=self._input_bg,
            fg=self._text_color,
            insertbackground=self._text_color,
            selectbackground="#3b82f6",
            selectforeground="#ffffff",
            padx=2,
            pady=0,
        )
        self._text.pack(fill="x", expand=True, padx=14, pady=0)
        self._text.lift()

        self._placeholder_label = tkinter.Label(
            self,
            text=self._placeholder_text,
            font=(font_family, 10),
            bg=self._input_bg,
            fg=self._placeholder_color,
            anchor="w",
            cursor="xterm",
            takefocus=0,
            bd=0,
        )
        self._placeholder_label.bind("<Button-1>", self._focus_input)
        self._canvas.bind("<Button-1>", self._focus_input)
        super().bind("<Button-1>", self._focus_input)

        self._text.bind("<Return>", self._on_return_key)
        self._text.bind("<KP_Enter>", self._on_return_key)
        self._text.bind("<KeyRelease>", self._on_key_release, add=True)
        self._text.bind("<<Modified>>", self._on_text_modified, add=True)
        self._text.bind("<FocusIn>", self._on_focus_in, add=True)
        self._text.bind("<FocusOut>", self._on_focus_out, add=True)
        self._text.bind("<<Paste>>", self._on_paste)
        self._text.bind("<<Copy>>", self._on_copy)
        self._text.bind("<<Cut>>", self._on_cut)

        self._update_placeholder()
        try:
            self._text.edit_modified(False)
        except Exception:
            pass

    def _is_empty(self) -> bool:
        """Kiểm tra ô nhập hiện tại có đang trống hoàn toàn (không có ký tự lẫn ảnh emoji) hay không."""
        return len(self._text.dump("1.0", "end-1c", text=True, image=True)) == 0

    def _focus_input(self, _event: Any = None) -> str:
        """Đưa con trỏ nhập liệu vào widget `tkinter.Text` bên trong và ẩn nhãn placeholder."""
        self._has_focus = True
        self._placeholder_label.place_forget()
        self._text.focus_set()
        return "break"

    def _on_focus_in(self, _event: Any = None) -> None:
        """Xử lý sự kiện focus vào ô nhập để cập nhật trạng thái ẩn placeholder."""
        self._has_focus = True
        self._update_placeholder()

    def _on_focus_out(self, _event: Any = None) -> None:
        """Xử lý sự kiện mất focus khỏi ô nhập để hiện lại placeholder nếu đang trống."""
        self._has_focus = False
        self._update_placeholder()

    def _update_placeholder(self) -> None:
        """Hiện hoặc ẩn nhãn placeholder dựa theo ô nhập có đang trống và có focus hay không."""
        if self._placeholder_text and self._is_empty() and not self._has_focus:
            self._placeholder_label.place(in_=self._text, x=3, rely=0.5, anchor="w")
        else:
            self._placeholder_label.place_forget()

    def _on_return_key(self, event: Any) -> str:
        """Chặn xuống dòng mặc định của `Text`, gọi các callback đã đăng ký với phím Enter."""
        for cb in list(self._return_callbacks):
            cb(event)
        return "break"

    def _on_key_release(self, event: Any = None) -> None:
        """Lên lịch đồng bộ emoji sau khi nhả phím (bỏ qua các phím điều hướng/điều khiển)."""
        if event is not None and getattr(event, "keysym", "") in (
            "Escape", "Return", "KP_Enter", "Up", "Down", "Left", "Right",
            "Shift_L", "Shift_R", "Control_L", "Control_R", "Alt_L", "Alt_R", "Tab",
        ):
            return
        self._schedule_sync()

    def _on_text_modified(self, _event: Any = None) -> None:
        """Bắt sự kiện nội dung `Text` thay đổi (như gõ IME hoặc dán) để lên lịch đồng bộ emoji."""
        try:
            if self._text.edit_modified():
                self._text.edit_modified(False)
                self._schedule_sync()
        except Exception:
            pass

    def _on_paste(self, _event: Any = None) -> str:
        """Xử lý sự kiện Ctrl+V: ưu tiên dán ảnh/GIF từ Clipboard hoặc URL GIF, nếu là chữ thì chuẩn hóa emoji và chèn tại chỗ."""
        if self._on_paste_media is not None:
            media = extract_clipboard_media()
            if media is not None:
                self._on_paste_media(media[0], media[1])
                return "break"
        try:
            clip = self.clipboard_get()
        except Exception:
            return "break"
        raw_clip = str(clip)
        if self._on_paste_media is not None:
            gif_url = check_text_is_gif_url(raw_clip)
            if gif_url:
                self._on_paste_media("url", gif_url)
                return "break"
        clean = normalize_emoji_text(raw_clip).replace("\r\n", " ").replace("\n", " ")
        try:
            if self._text.tag_ranges("sel"):
                self._text.delete("sel.first", "sel.last")
        except Exception:
            pass
        self._text.insert("insert", clean)
        self._sync_emojis()
        return "break"

    def _get_range_text(self, start: str, end: str) -> str:
        """Duyệt khoảng `[start, end]` ghép cả chữ thường và ký tự Unicode của các ảnh emoji đang nhúng."""
        parts: List[str] = []
        for kind, val, _ in self._text.dump(start, end, text=True, image=True):
            if kind == "text":
                parts.append(val)
            elif kind == "image":
                parts.append(self._image_map.get(val, ""))
        return normalize_emoji_text("".join(parts)).replace("\n", "")

    def _on_copy(self, _event: Any = None) -> str:
        """Sao chép đoạn đang bôi đen (kèm emoji Unicode gốc) vào clipboard."""
        if not self._text.tag_ranges("sel"):
            return "break"
        selected = self._get_range_text("sel.first", "sel.last")
        self.clipboard_clear()
        self.clipboard_append(selected)
        return "break"

    def _on_cut(self, _event: Any = None) -> str:
        """Cắt đoạn đang bôi đen đưa vào clipboard, xóa khỏi ô nhập và thông báo sự kiện đổi nội dung."""
        if not self._text.tag_ranges("sel"):
            return "break"
        selected = self._get_range_text("sel.first", "sel.last")
        self.clipboard_clear()
        self.clipboard_append(selected)
        self._text.delete("sel.first", "sel.last")
        self._update_placeholder()
        try:
            self._text.edit_modified(False)
        except Exception:
            pass
        if self._on_text_changed is not None:
            cur = self.get()
            if cur != self._last_notified_text:
                self._last_notified_text = cur
                try:
                    self._on_text_changed(cur)
                except Exception:
                    pass
        return "break"

    def _schedule_sync(self) -> None:
        """Hủy lịch cũ (nếu có) và đặt lịch chạy `_sync_emojis` ở chu kỳ rảnh tiếp theo của Tkinter."""
        if self._sync_job is not None:
            try:
                self.after_cancel(self._sync_job)
            except Exception:
                pass
        self._sync_job = self.after_idle(self._sync_emojis)

    def _sync_emojis(self) -> None:
        """Chuyển cặp surrogate/ký tự emoji trong `Text` thành ảnh màu Twemoji nội tuyến mà vẫn giữ vị trí con trỏ và tiếng Việt."""
        self._sync_job = None
        if not self.winfo_exists():
            return

        # Giữ lại 1 tick nếu vừa nhận nửa đầu của cặp surrogate từ Windows IME
        raw_all = self._text.get("1.0", "end-1c")
        if raw_all and 0xD800 <= ord(raw_all[-1]) <= 0xDBFF:
            self._sync_job = self.after(15, self._sync_emojis)
            return

        text_chunks = self._text.dump("1.0", "end-1c", text=True)
        for _kind, chunk_str, start_idx in reversed(text_chunks):
            clean_chunk = normalize_emoji_text(chunk_str)
            if "\n" in clean_chunk:
                clean_chunk = clean_chunk.replace("\r", "").replace("\n", " ")

            has_em = has_emoji(clean_chunk)
            if not has_em and clean_chunk == chunk_str:
                continue

            line_str, col_str = start_idx.split(".")
            line_num = int(line_str)
            base_col = int(col_str)

            # Nếu chỉ bị chuẩn hóa (vd surrogate -> unicode hoặc bỏ \n) mà không có emoji
            if not has_em:
                end_idx = f"{line_num}.{base_col + _utf16_len(chunk_str)}"
                was_at_end = self._text.compare("insert", "==", end_idx)
                self._text.delete(start_idx, end_idx)
                self._text.insert(start_idx, clean_chunk)
                if was_at_end:
                    self._text.mark_set("insert", f"{line_num}.{base_col + _utf16_len(clean_chunk)}")
                continue

            # Nếu toàn chunk có emoji: chỉ thay thế từng đoạn emoji tại chỗ để giữ nguyên chữ Việt đang gõ
            parts = split_text_and_emojis(clean_chunk)
            # Nếu chunk có surrogate cũ làm lệch độ dài với clean_chunk, thay thế toàn chunk
            if clean_chunk != chunk_str:
                end_idx = f"{line_num}.{base_col + _utf16_len(chunk_str)}"
                was_after = self._text.compare("insert", ">=", start_idx) and self._text.compare("insert", "<=", end_idx)
                self._text.delete(start_idx, end_idx)
                cur = start_idx
                for seg, is_em in parts:
                    if is_em:
                        photo = get_emoji_photo_image(seg, size=self._emoji_size, master=self._text)
                        if photo is not None:
                            img_name = self._text.image_create(cur, image=photo, align="center", padx=1)
                            self._image_map[img_name] = seg
                            self._image_refs.append(photo)
                            cur = f"{cur}+1c"
                        else:
                            self._text.insert(cur, seg)
                            cur = f"{cur}+{_utf16_len(seg)}c"
                    else:
                        self._text.insert(cur, seg)
                        cur = f"{cur}+{_utf16_len(seg)}c"
                if was_after:
                    self._text.mark_set("insert", cur)
                continue

            # Tính offset cột cho từng cụm emoji trong clean_chunk và thay ngược từ cuối lên đầu
            spans: List[Tuple[int, int, str]] = []
            rel_col = 0
            for seg, is_em in parts:
                seg_u16 = _utf16_len(seg)
                if is_em:
                    spans.append((base_col + rel_col, base_col + rel_col + seg_u16, seg))
                rel_col += seg_u16

            for s_col, e_col, em_str in reversed(spans):
                photo = get_emoji_photo_image(em_str, size=self._emoji_size, master=self._text)
                if photo is None:
                    continue
                s_idx = f"{line_num}.{s_col}"
                e_idx = f"{line_num}.{e_col}"
                cursor_in_span = self._text.compare("insert", ">=", s_idx) and self._text.compare("insert", "<=", e_idx)
                self._text.delete(s_idx, e_idx)
                img_name = self._text.image_create(s_idx, image=photo, align="center", padx=1)
                self._image_map[img_name] = em_str
                self._image_refs.append(photo)
                if cursor_in_span:
                    self._text.mark_set("insert", f"{line_num}.{s_col + 1}")

        self._update_placeholder()
        self._text.see("insert")
        try:
            self._text.edit_modified(False)
        except Exception:
            pass
        if self._on_text_changed is not None:
            cur = self.get()
            if cur != self._last_notified_text:
                self._last_notified_text = cur
                try:
                    self._on_text_changed(cur)
                except Exception:
                    pass

    def get(self) -> str:
        """Lấy toàn bộ nội dung văn bản (kèm ký tự Unicode của các emoji đang hiển thị)."""
        return self._get_range_text("1.0", "end-1c")

    def insert(self, index: Any, string: str) -> None:
        """Chèn văn bản/emoji vào vị trí chỉ định (hỗ trợ 'end', 'insert', hoặc số nguyên)."""
        clean = normalize_emoji_text(string).replace("\r\n", " ").replace("\n", " ")
        if index in ("end", tkinter.END):
            tk_idx = "end-1c"
        elif index == "insert":
            tk_idx = "insert"
        elif isinstance(index, int):
            tk_idx = f"1.{index}"
        else:
            tk_idx = str(index)
        self._text.insert(tk_idx, clean)
        self._sync_emojis()

    def delete(self, first_index: Any, last_index: Any = None) -> None:
        """Xóa nội dung trong ô nhập (hỗ trợ delete(0, 'end'))."""
        if self._sync_job is not None:
            try:
                self.after_cancel(self._sync_job)
            except Exception:
                pass
            self._sync_job = None
        if first_index == 0 and last_index in ("end", tkinter.END):
            self._text.delete("1.0", "end")
            self._image_map.clear()
            self._image_refs.clear()
        else:
            s = "1.0" if first_index == 0 else str(first_index)
            e = "end" if last_index in ("end", tkinter.END) else (str(last_index) if last_index is not None else None)
            self._text.delete(s, e)
        self._update_placeholder()
        try:
            self._text.edit_modified(False)
        except Exception:
            pass
        if self._on_text_changed is not None:
            cur = self.get()
            if cur != self._last_notified_text:
                self._last_notified_text = cur
                try:
                    self._on_text_changed(cur)
                except Exception:
                    pass

    def focus(self) -> None:
        """Chuyển tiêu điểm bàn phím vào vùng nhập liệu `tkinter.Text` bên trong."""
        self._text.focus()

    def focus_set(self) -> None:
        """Đặt tiêu điểm bàn phím cho vùng nhập liệu `tkinter.Text`."""
        self._text.focus_set()

    def focus_force(self) -> None:
        """Ép chuyển tiêu điểm bàn phím ngay lập tức vào vùng nhập liệu `tkinter.Text`."""
        self._text.focus_force()

    def bind(self, sequence: Optional[str] = None, command: Any = None, add: Any = True) -> Any:
        """Gắn sự kiện bàn phím/chuột: tách riêng phím Enter vào danh sách callback, các sự kiện khác gắn vào `Text`."""
        if sequence in ("<Return>", "<KP_Enter>") and callable(command):
            self._return_callbacks.append(command)
            return None
        return self._text.bind(sequence, command, add=add)

    def configure(self, require_redraw: bool = False, **kwargs) -> None:
        """Cập nhật màu nền, màu chữ, màu/nội dung placeholder đồng bộ giữa khung viền ngoài và widget `Text`."""
        if "fg_color" in kwargs:
            fg = kwargs["fg_color"]
            if fg and fg != "transparent":
                self._input_bg = fg
                self._text.configure(bg=fg)
                self._placeholder_label.configure(bg=fg)
        if "text_color" in kwargs:
            tc = kwargs.pop("text_color")
            if tc:
                self._text_color = tc
                self._text.configure(fg=tc, insertbackground=tc)
        if "placeholder_text_color" in kwargs:
            ptc = kwargs.pop("placeholder_text_color")
            if ptc:
                self._placeholder_color = ptc
                self._placeholder_label.configure(fg=ptc)
        if "placeholder_text" in kwargs:
            self._placeholder_text = kwargs.pop("placeholder_text")
            self._placeholder_label.configure(text=self._placeholder_text)
            self._update_placeholder()
        try:
            self._text.edit_modified(False)
        except Exception:
            pass
        super().configure(require_redraw=require_redraw, **kwargs)
