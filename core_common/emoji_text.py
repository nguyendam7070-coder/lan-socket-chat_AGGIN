"""
Module: core_common/emoji_text.py
Mục đích: Xử lý văn bản chứa emoji thuần Python (không phụ thuộc GUI):
- Chuẩn hóa cặp UTF-16 surrogate từ Windows (Win + .)
- Tách cụm emoji (ZWJ, skin-tone, cờ, keycap)
- Nhận diện tin nhắn thuần emote và định dạng preview tin nhắn chưa đọc
"""

from typing import List, Optional, Tuple

_BMP_EMOJI_SET = {
    0x231A, 0x231B, 0x2328, 0x23CF,
    0x2614, 0x2615, 0x2648, 0x2649, 0x264A, 0x264B, 0x264C, 0x264D,
    0x264E, 0x264F, 0x2650, 0x2651, 0x2652, 0x2653, 0x267F, 0x2693,
    0x26A1, 0x26AA, 0x26AB, 0x26BD, 0x26BE, 0x26C4, 0x26C5, 0x26CE,
    0x26D4, 0x26EA, 0x26F2, 0x26F3, 0x26F5, 0x26FA, 0x26FD,
    0x2705, 0x270A, 0x270B, 0x2728, 0x274C, 0x274E, 0x2753, 0x2754,
    0x2755, 0x2757, 0x2795, 0x2796, 0x2797, 0x27B0, 0x27BF,
    0x2B1B, 0x2B1C, 0x2B50, 0x2B55,
}

_BMP_VS16_SET = {
    0x00A9, 0x00AE, 0x203C, 0x2049, 0x2122, 0x2139, 0x24C2, 0x3030,
    0x303D, 0x3297, 0x3299,
}


def normalize_emoji_text(text: str) -> str:
    """
    Ghép các cặp UTF-16 surrogate (vd: '\\ud83d\\ude00' từ Windows Win + . trên Tk 8.6)
    thành ký tự Unicode chuẩn và thay thế surrogate lỗi để encode UTF-8 luôn an toàn.
    """
    if not text:
        return ""
    if any(0xD800 <= ord(ch) <= 0xDFFF for ch in text):
        try:
            return text.encode("utf-16", "surrogatepass").decode("utf-16", "replace")
        except Exception:
            return text.encode("utf-8", "replace").decode("utf-8", "replace")
    return text


def _is_emoji_base(cp: int, next_cp: Optional[int] = None) -> bool:
    """Kiểm tra codepoint có phải gốc của một ký tự emoji hay không."""
    if 0x1F000 <= cp <= 0x1FAFF:
        return True
    if 0x2600 <= cp <= 0x27BF:
        if next_cp == 0xFE0E:
            return False
        return (cp in _BMP_EMOJI_SET) or (next_cp in (0xFE0F, 0x200D)) or (0x2600 <= cp <= 0x27BF)
    if 0x23E9 <= cp <= 0x23FA or cp in _BMP_EMOJI_SET:
        return next_cp != 0xFE0E
    if (
        cp in _BMP_VS16_SET
        or 0x2194 <= cp <= 0x21AA
        or 0x2300 <= cp <= 0x23FF
        or 0x25AA <= cp <= 0x25FE
        or 0x2934 <= cp <= 0x2935
        or 0x2B00 <= cp <= 0x2BFF
    ):
        return next_cp in (0xFE0F, 0x200D)
    return False


def _consume_emoji_cluster(text: str, i: int) -> Optional[int]:
    """Nếu tại vị trí i bắt đầu một cụm emoji hoàn chỉnh, trả về chỉ số kết thúc; ngược lại None."""
    n = len(text)
    if i >= n:
        return None
    cp = ord(text[i])
    next_cp = ord(text[i + 1]) if i + 1 < n else None

    if 0x1F1E6 <= cp <= 0x1F1FF and next_cp is not None and 0x1F1E6 <= next_cp <= 0x1F1FF:
        return i + 2

    if text[i] in "0123456789#*":
        j = i + 1
        if j < n and ord(text[j]) == 0xFE0F:
            j += 1
        if j < n and ord(text[j]) == 0x20E3:
            return j + 1
        return None

    if not _is_emoji_base(cp, next_cp):
        return None

    j = i + 1
    while j < n:
        c = ord(text[j])
        if c == 0xFE0F or (0x1F3FB <= c <= 0x1F3FF) or c == 0x20E3:
            j += 1
            continue
        if 0xE0020 <= c <= 0xE007F:
            j += 1
            continue
        if c == 0x200D and j + 1 < n:
            j += 1
            nc = ord(text[j])
            nc_next = ord(text[j + 1]) if j + 1 < n else None
            if _is_emoji_base(nc, nc_next) or 0x1F1E6 <= nc <= 0x1F1FF or 0x2600 <= nc <= 0x27BF:
                j += 1
                continue
            return j - 1
        break
    return j


def split_text_and_emojis(text: str) -> List[Tuple[str, bool]]:
    """
    Tách chuỗi thành danh sách (đoạn_chuỗi, is_emoji).
    Ví dụ: 'Chào 😀!' -> [('Chào ', False), ('😀', True), ('!', False)]
    """
    clean = normalize_emoji_text(text)
    if not clean:
        return []

    parts: List[Tuple[str, bool]] = []
    text_buf: List[str] = []
    i = 0
    n = len(clean)

    while i < n:
        end = _consume_emoji_cluster(clean, i)
        if end is not None:
            if text_buf:
                parts.append(("".join(text_buf), False))
                text_buf.clear()
            parts.append((clean[i:end], True))
            i = end
        else:
            text_buf.append(clean[i])
            i += 1

    if text_buf:
        parts.append(("".join(text_buf), False))
    return parts


def has_emoji(text: str) -> bool:
    """Trả về True nếu chuỗi có chứa ít nhất một biểu tượng cảm xúc."""
    return any(is_em for _, is_em in split_text_and_emojis(text))


def is_pure_emote(text: str) -> bool:
    """
    Kiểm tra chuỗi có phải tin nhắn chỉ gồm biểu tượng cảm xúc (1..6 emote, không có chữ thường).
    """
    clean = normalize_emoji_text(text).strip()
    if not clean:
        return False
    parts = split_text_and_emojis(clean)
    emote_count = 0
    for seg, is_em in parts:
        if is_em:
            emote_count += 1
        elif not seg.isspace():
            return False
    return 1 <= emote_count <= 6


def format_unread_preview(text: str, max_len: int = 36) -> str:
    """
    Định dạng nội dung xem trước cho thông báo tin nhắn chưa đọc:
    - Nếu chỉ là emote -> '[emote]'
    - Nếu quá dài -> cắt lấy một phần hợp lệ (không cắt giữa cụm emoji) rồi thêm '...'
    """
    clean = normalize_emoji_text(text)
    parts = split_text_and_emojis(clean.strip())
    if parts and any(is_em for _, is_em in parts) and all(is_em or seg.isspace() for seg, is_em in parts):
        return "[emote]"

    single_line = " ".join(clean.split())
    if len(single_line) <= max_len:
        return single_line

    buf: List[str] = []
    cur_len = 0
    for seg, is_em in split_text_and_emojis(single_line):
        if is_em:
            if cur_len + len(seg) > max_len and cur_len > 0:
                break
            buf.append("[emote]" if len(seg) > max_len else seg)
            cur_len += len(seg)
            if cur_len >= max_len:
                break
        else:
            remaining = max_len - cur_len
            if remaining <= 0:
                break
            if len(seg) <= remaining:
                buf.append(seg)
                cur_len += len(seg)
            else:
                buf.append(seg[:remaining])
                break

    truncated = "".join(buf).rstrip()
    return f"{truncated}..."
