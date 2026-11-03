# ==============================================================================
# FILE CHẠY CHÍNH CỦA DỰ ÁN: lanchat.py
# ==============================================================================
# CÁCH CHẠY TRÊN VS CODE TERMINAL:
#   1. Mở giao diện đồ họa CustomTkinter (Mặc định):
#      .\.venv\Scripts\python.exe lanchat.py --name Quan --port 5001
#
#   2. Mở giao diện dòng lệnh Console (Chuẩn mẫu Mục 4.2 & 4.3 của thầy):
#      .\.venv\Scripts\python.exe lanchat.py --name Quan --port 5001 --cli
#
#   3. Mở giao diện với dữ liệu bạn bè giả lập (Dành cho bạn C test UI):
#      .\.venv\Scripts\python.exe lanchat.py --name Quan --port 5001 --mock
# ==============================================================================

import argparse
from member_b_logic import ChatController
from member_c_gui import LanChatGUI, ConsoleCLI, MockController


def main():
    parser = argparse.ArgumentParser(
        description="LAN Chat & File Sharing (TCP & UDP Socket Project)"
    )
    parser.add_argument(
        "--name",
        type=str,
        default="Quan",
        help="Tên hiển thị của bạn trên mạng LAN (Ví dụ: Quan, Minh, Huy)",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=5000,
        help="Cổng TCP lắng nghe của riêng bạn (Ví dụ: 5000, 5001, 5002)",
    )
    parser.add_argument(
        "--cli",
        action="store_true",
        help="Chạy ở chế độ màn hình đen Console thay vì cửa sổ GUI CustomTkinter",
    )
    parser.add_argument(
        "--mock",
        action="store_true",
        help="Chạy GUI với 3 người bạn ảo (Minh, Lan, Huy) để test giao diện nhanh",
    )
    args = parser.parse_args()

    # Hàm tạo Controller (Dùng MockController nếu có cờ --mock, ngược lại dùng ChatController thật)
    if args.mock:
        def factory(ui_callbacks):
            return MockController(ui_callbacks=ui_callbacks)
    else:
        def factory(ui_callbacks):
            return ChatController(
                my_name=args.name,
                my_tcp_port=args.port,
                ui_callbacks=ui_callbacks,
            )

    # Khởi chạy chế độ Console (--cli) hoặc cửa sổ đồ họa CustomTkinter (mặc định)
    if args.cli:
        cli_app = ConsoleCLI(
            my_name=args.name,
            my_tcp_port=args.port,
            controller_factory=factory,
        )
        cli_app.run()
    else:
        gui_app = LanChatGUI(
            my_name=args.name,
            my_tcp_port=args.port,
            controller_factory=factory,
        )
        gui_app.mainloop()


if __name__ == "__main__":
    main()
