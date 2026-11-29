"""
Module: ui_cli/console_app.py
Mục đích: Ứng dụng dòng lệnh độc lập chạy với cờ `--cli`.

Thư viện cần dùng (Imports):
- `sys`, `msvcrt`, `threading`, `logging`, `typing`, `command_handler`, `ui_cli.ansi_display`

Tên Hàm / Tên Lớp & Quy ước Tham số chuẩn:
• `run_cli(my_name: str, my_port: int, controller: Any) -> None`
  - Khởi chạy giao diện dòng lệnh: đăng ký callback in tin nhắn, chạy luồng đọc bàn phím và giữ tiến trình.
• `_keyboard_listener_loop(controller: Any, input_buffer: List[str], print_lock: threading.Lock) -> None`
  - Vòng lặp đọc phím qua msvcrt.getwch() (trên Windows) vào input_buffer; khi nhấn Enter gửi sang command_router.py.
"""

import logging
import sys
import threading
from typing import Any, Callable, List, Optional

try:
    import msvcrt  # Chỉ khả dụng trên Windows
except ImportError:  # pragma: no cover
    msvcrt = None  # type: ignore

try:
    from command_handler import command_router
except ImportError:
    try:
        from ..command_handler import command_router
    except ImportError:
        command_router = None  # type: ignore

try:
    from ui_cli.ansi_display import (
        clear_current_line,
        enable_windows_ansi,
        print_message_clean,
        redraw_prompt,
    )
except ImportError:
    from .ansi_display import (
        clear_current_line,
        enable_windows_ansi,
        print_message_clean,
        redraw_prompt,
    )

logger = logging.getLogger(__name__)
PROMPT = "> "


def _dispatch_input(
    raw_input: str,
    controller: Any,
    print_notice: Callable[[str], None],
) -> bool:
    """
    Chuyển tiếp chuỗi người dùng vừa nhập sang command_router hoặc controller.
    Trả về False nếu người dùng yêu cầu thoát (/quit), ngược lại trả về True.
    """
    text = raw_input.strip()
    if not text:
        return True

    if command_router is not None and hasattr(command_router, "route_input"):
        actions_handler = getattr(controller, "actions_handler", controller)
        session_manager = getattr(controller, "session_manager", controller)
        should_continue = command_router.route_input(
            text, actions_handler, session_manager, print_notice
        )
        return bool(should_continue)

    # Fallback khi command_router chưa được cài đặt chi tiết
    if text.lower() in ("/quit", "/exit"):
        if controller and hasattr(controller, "shutdown"):
            controller.shutdown()
        elif controller and hasattr(controller, "stop"):
            controller.stop()
        print_notice("[HỆ THỐNG] Đang thoát ứng dụng...")
        return False

    if text.lower() == "/help":
        print_notice(
            "Các lệnh hỗ trợ: /list | /chat <tên|STT> | /send <file> | "
            "/leave | /status <online|away> | /help | /quit"
        )
        return True

    if controller is not None:
        if hasattr(controller, "handle_cli_input"):
            res = controller.handle_cli_input(text, print_notice)
            return True if res is None else bool(res)
        if text.startswith("/") and hasattr(controller, "execute_command"):
            res = controller.execute_command(text, print_notice)
            return True if res is None else bool(res)
        if not text.startswith("/") and hasattr(controller, "send_chat_message"):
            controller.send_chat_message(text)
            return True

    print_notice(f"[BẠN] {text}")
    return True


def _keyboard_listener_loop(
    controller: Any,
    input_buffer: List[str],
    print_lock: threading.Lock,
    stop_event: Optional[threading.Event] = None,
) -> None:
    """
    Vòng lặp đọc phím qua msvcrt.getwch() (trên Windows) vào input_buffer;
    khi nhấn Enter gửi sang command_router.py.
    """

    def _safe_print(msg: str) -> None:
        """Xóa dòng đang nhập, in thông báo mới rồi vẽ lại dòng nhắc `> ` kèm nội dung người dùng đang gõ dở."""
        with print_lock:
            current = "".join(input_buffer)
            clear_current_line()
            sys.stdout.write(f"{msg}\n")
            redraw_prompt(current, prompt=PROMPT)

    with print_lock:
        redraw_prompt("".join(input_buffer), prompt=PROMPT)

    if msvcrt is None:
        # Fallback cho hệ điều hành không phải Windows
        while stop_event is None or not stop_event.is_set():
            try:
                line = sys.stdin.readline()
            except Exception:
                break
            if not line:
                break
            if not _dispatch_input(line, controller, _safe_print):
                if stop_event is not None:
                    stop_event.set()
                break
        return

    while stop_event is None or not stop_event.is_set():
        try:
            ch = msvcrt.getwch()
        except Exception as exc:
            logger.debug("Lỗi đọc bàn phím console: %s", exc)
            break

        # Bỏ qua phím chức năng mở rộng (mũi tên, F1-F12...) để tránh rác ký tự
        if ch in ("\x00", "\xe0"):
            try:
                msvcrt.getwch()
            except Exception:
                pass
            continue

        # Ctrl+C -> thoát an toàn
        if ch == "\x03":
            with print_lock:
                clear_current_line()
                sys.stdout.write("\n[HỆ THỐNG] Đã ngắt phiên làm việc (Ctrl+C).\n")
                sys.stdout.flush()
            if controller and hasattr(controller, "shutdown"):
                controller.shutdown()
            if stop_event is not None:
                stop_event.set()
            break

        # Enter -> xử lý lệnh hoặc gửi tin nhắn
        if ch in ("\r", "\n"):
            with print_lock:
                raw_input = "".join(input_buffer)
                input_buffer.clear()
                clear_current_line()
                if raw_input.strip():
                    sys.stdout.write(f"{PROMPT}{raw_input}\n")
                sys.stdout.flush()

            should_continue = _dispatch_input(raw_input, controller, _safe_print)
            if not should_continue:
                if stop_event is not None:
                    stop_event.set()
                break

            with print_lock:
                redraw_prompt("", prompt=PROMPT)
            continue

        # Backspace -> xóa ký tự cuối trong bộ đệm
        if ch in ("\x08", "\x7f"):
            with print_lock:
                if input_buffer:
                    input_buffer.pop()
                redraw_prompt("".join(input_buffer), prompt=PROMPT)
            continue

        # Ký tự in được thông thường
        if ch.isprintable():
            with print_lock:
                input_buffer.append(ch)
                redraw_prompt("".join(input_buffer), prompt=PROMPT)


def run_cli(my_name: str, my_port: int, controller: Any) -> None:
    """
    Khởi chạy giao diện dòng lệnh: đăng ký callback in tin nhắn,
    chạy luồng đọc bàn phím và giữ tiến trình.
    """
    enable_windows_ansi()

    input_buffer: List[str] = []
    print_lock = threading.Lock()
    stop_event = threading.Event()

    def _cli_print(text: str) -> None:
        """Hàm callback in tin nhắn/thông báo an toàn ra màn hình CLI mà không làm vỡ dòng đang gõ."""
        print_message_clean(text, "".join(input_buffer), print_lock, prompt=PROMPT)

    # Đăng ký các hàm hiển thị CLI vào controller nếu hỗ trợ
    if controller is not None:
        if hasattr(controller, "register_ui_callbacks"):
            controller.register_ui_callbacks(
                on_message=_cli_print,
                on_notice=_cli_print,
            )
        else:
            if hasattr(controller, "set_print_callback"):
                controller.set_print_callback(_cli_print)
            if hasattr(controller, "on_message_callback"):
                controller.on_message_callback = _cli_print
            if hasattr(controller, "on_notice_callback"):
                controller.on_notice_callback = _cli_print

    with print_lock:
        sys.stdout.write("=" * 56 + "\n")
        sys.stdout.write(f"  LANMESS CLI - Người dùng: {my_name} | Cổng TCP: {my_port}\n")
        sys.stdout.write("  Gõ /help để xem danh sách lệnh, /quit để thoát.\n")
        sys.stdout.write("=" * 56 + "\n")
        sys.stdout.flush()

    keyboard_thread = threading.Thread(
        target=_keyboard_listener_loop,
        args=(controller, input_buffer, print_lock, stop_event),
        name="CLI-KeyboardListener",
        daemon=True,
    )
    keyboard_thread.start()

    try:
        while not stop_event.is_set():
            keyboard_thread.join(timeout=0.2)
            if not keyboard_thread.is_alive():
                break
    except KeyboardInterrupt:
        stop_event.set()
        with print_lock:
            clear_current_line()
            sys.stdout.write("\n[HỆ THỐNG] Đã thoát CLI.\n")
            sys.stdout.flush()
        if controller and hasattr(controller, "shutdown"):
            controller.shutdown()
