# 🗺️ LỘ TRÌNH PHÁT TRIỂN & BẢN ĐỒ TIẾN TRÌNH DỰ ÁN (PIPELINE ROADMAP)
**Dự án:** LAN Chat & File Sharing (Python Native Socket - TCP & UDP)  
**Tài liệu này gồm 3 phần:**
1. **Sơ đồ Kỹ thuật Kiến trúc & Luồng hoạt động hệ thống** (Architecture & Technical Workflow).
2. **Sơ đồ Roadmap phát triển theo mức độ ưu tiên từ trước đến sau** (Priority Milestones Roadmap).
3. **Bảng phân công nhiệm vụ theo Tier & Mức độ ưu tiên** (Tier Assignment Matrix).

---

## 🔍 PHẦN 1: ĐÁNH GIÁ CÀI ĐẶT PLUGIN & MÔI TRƯỜNG

1. **Về Antigravity / IDE Plugins:**
   - **Không cần cài thêm plugin ngoài.** Dự án sử dụng hoàn toàn Native Socket API và thư viện chuẩn của Python.
   - Tiện ích mở rộng khuyến nghị trên VS Code: **Python** (Microsoft) để debug đa luồng và chọn môi trường `.venv`.
2. **Về Thư viện Python (`pip`):**
   - Thư viện ngoài duy nhất cần cài đặt:
     ```powershell
     .\.venv\Scripts\python.exe -m pip install customtkinter
     ```
3. **Về Phần mềm Kiểm thử & Đo kiểm:**
   - Cài đặt **Wireshark** trên Windows để bắt gói tin UDP Broadcast cổng `9999` và bắt tay 3 bước TCP (`SYN, SYN-ACK, ACK`) phục vụ báo cáo kỹ thuật.

---

## 📐 PHẦN 2: SƠ ĐỒ KỸ THUẬT KIẾN TRÚC & LUỒNG DỮ LIỆU (SYSTEM ARCHITECTURE)

Sơ đồ thể hiện sự phối hợp kỹ thuật giữa các tầng giao thức, các luồng (Thread Model) và các module chuyên biệt:

```mermaid
graph TD
    %% Styling
    classDef common fill:#2d3748,stroke:#cbd5e0,stroke-width:2px,color:#fff;
    classDef network fill:#1e3a8a,stroke:#3b82f6,stroke-width:2px,color:#fff;
    classDef logic fill:#065f46,stroke:#10b981,stroke-width:2px,color:#fff;
    classDef ui fill:#7c2d12,stroke:#f97316,stroke-width:2px,color:#fff;
    classDef hardware fill:#4c1d95,stroke:#a855f7,stroke-width:2px,color:#fff;

    subgraph TANG_GIAO_DIEN ["🖥️ TẦNG GIAO DIỆN (UI LAYER)"]
        GUI["🎨 Giao diện Đồ họa<br><code>ui_gui/</code><br>(CustomTkinter Dark Mode)"]:::ui
        CLI["📟 Giao diện Dòng lệnh<br><code>ui_cli/</code><br>(Console Redraw ANSI)"]:::ui
        CMD["⚡ Bộ Xử lý Lệnh<br><code>command_handler/</code><br>(Router 7 câu lệnh /)"]:::ui
    end

    subgraph TANG_LOGIC ["🧠 TẦNG ĐIỀU PHỐI VÀ QUẢN LÝ PHIÊN (CORE LOGIC LAYER)"]
        SESS["👥 Quản lý Phiên Chat<br><code>chat_management/session_manager.py</code>"]:::logic
        HIST["📜 Lưu Lịch sử Chat<br><code>chat_management/message_store.py</code>"]:::logic
        UNREAD["🔔 Bộ đếm Chưa đọc<br><code>chat_management/unread_tracker.py</code>"]:::logic
        TRACKER["⏱️ Quản lý Bạn bè & Timeout 10s<br><code>peer_discovery/peer_tracker.py</code>"]:::logic
        MOCK["🧪 Chế độ Giả lập<br><code>mock_testing/mock_controller.py</code>"]:::logic
    end

    subgraph TANG_MANG ["🌐 TẦNG MẠNG VÀ VẬN CHUYỂN (NETWORK TRANSPORT LAYER)"]
        UDP_B["📡 UDP Broadcaster<br>(Phát HELLO mỗi 3s)"]:::network
        UDP_L["👂 UDP Listener<br>(Nghe Port 9999)"]:::network
        TCP_S["🚪 TCP Acceptor Server<br>(Chờ bạn kết nối tới)"]:::network
        TCP_R["📥 TCP Receiver Loop<br>(Đọc tin nhắn từng peer)"]:::network
        FILE_TX["📤 File Sender Thread<br>(Gửi file luồng riêng %)"]:::network
        FILE_RX["💾 File Receiver<br>(Lưu chunk 64KB & .part)"]:::network
        FRAMING["📦 Đóng khung Gói tin<br><code>network_framing/</code><br>(recv_exact & recv_until_pipe)"]:::network
    end

    subgraph NEN_TANG_DUNG_CHUNG ["🧱 NỀN TẢNG DÙNG CHUNG (CORE COMMON)"]
        MODELS["📋 Models: Peer, ChatMessage<br><code>core_common/models.py</code>"]:::common
        CONST["⚙️ Constants: UDP_PORT=9999, TIMEOUT=10s<br><code>core_common/constants.py</code>"]:::common
        UTILS["🛠️ Utils: Lấy IP LAN, Format Dung lượng<br><code>core_common/utils.py</code>"]:::common
    end

    subgraph DUNG_LUONG_VAT_LY ["💾 LƯU TRỮ VẬT LÝ"]
        DISK["📁 Thư mục: downloads/<br>(Lưu trữ file nhận an toàn)"]:::hardware
    end

    %% Tương tác
    GUI <--> CMD
    CLI <--> CMD
    CMD <--> SESS
    SESS <--> HIST
    SESS <--> UNREAD
    SESS <--> TCP_S
    SESS <--> TCP_R
    SESS <--> FILE_TX
    TRACKER <--> UDP_L
    UDP_B -. Phát quảng bá ra LAN .-> UDP_L
    TCP_R --> FRAMING
    TCP_S --> FRAMING
    FILE_TX --> FRAMING
    FILE_RX --> FRAMING
    FILE_RX --> DISK
    
    MODELS -. Cung cấp dữ liệu .- SESS
    MODELS -. Cung cấp dữ liệu .- TRACKER
    CONST -. Cung cấp tham số .- UDP_B
    CONST -. Cung cấp tham số .- UDP_L
    CONST -. Cung cấp tham số .- TRACKER
```

---

## 🗺️ PHẦN 3: SƠ ĐỒ ROADMAP ƯU TIÊN PHÁT TRIỂN (PRIORITY ROADMAP)

Lộ trình được sắp xếp theo **5 Tầng ưu tiên (Tier 1 $\rightarrow$ Tier 5)** từ cấp thiết nhất đến hoàn thiện mỹ thuật và bảo vệ đồ án:

```mermaid
flowchart TD
    %% Nodes
    T1["🔴 TIER 1: CORE FOUNDATION & PROTOCOL FRAMING<br><b>(Ưu tiên số 1 - Nền tảng cốt lõi & Chống dính gói)</b><br>• core_common/ (Constants, Models, IP Utils)<br>• network_framing/ (recv_exact, Header Packing)"]
    
    T2["🟠 TIER 2: DISCOVERY & BASIC NETWORK ENGINE<br><b>(Ưu tiên số 2 - Tự tìm bạn & Vận chuyển TCP)</b><br>• peer_discovery/ (UDP Broadcaster 3s, Listener 9999, Timeout 10s)<br>• tcp_transport/ (TCP Server Acceptor, TCP Client Connector)"]
    
    T3["🟡 TIER 3: CHAT SESSION & COMMAND ROUTER<br><b>(Ưu tiên số 3 - Phiên chat, Unread & Xử lý 7 lệnh)</b><br>• chat_management/ (Session Manager, Message Store, Unread Counter)<br>• command_handler/ (Router 7 câu lệnh /, Help, Status, Leave)"]
    
    T4["🟢 TIER 4: ASYNC FILE TRANSFER & UI INTERFACES<br><b>(Ưu tiên số 4 - Truyền File & Hai chế độ giao diện)</b><br>• file_transfer/ (FileSenderThread riêng %, FileReceiver .part)<br>• ui_gui/ (CustomTkinter Dark Mode, Progress Bar)<br>• ui_cli/ (Console ANSI Redraw \r\033[K)"]
    
    T5["🔵 TIER 5: FAULT TOLERANCE, VERIFICATION & WIRESHARK<br><b>(Ưu tiên số 5 - Kiểm thử chịu lỗi, Wireshark & Báo cáo)</b><br>• mock_testing/ (Mock Mode bạn ảo test độc lập)<br>• Error Handling (Xóa file dở dang, crash protection)<br>• Wireshark Capture & Live Demo 10 phút"]

    %% Flow
    T1 -->|Bước đệm dữ liệu & giao thức| T2
    T2 -->|Kết nối socket thông suốt| T3
    T3 -->|Bộ điều phối logic hoàn chỉnh| T4
    T4 -->|Sản phẩm chạy ổn định| T5

    %% Styling
    style T1 fill:#fee2e2,stroke:#ef4444,stroke-width:3px,color:#991b1b
    style T2 fill:#ffedd5,stroke:#f97316,stroke-width:3px,color:#9a3412
    style T3 fill:#fef9c3,stroke:#eab308,stroke-width:3px,color:#854d0e
    style T4 fill:#dcfce7,stroke:#22c55e,stroke-width:3px,color:#166534
    style T5 fill:#dbeafe,stroke:#3b82f6,stroke-width:3px,color:#1e40af
```

---

## 📊 PHẦN 4: BẢNG PHÂN CÔNG TIER DỰA THEO ROADMAP

Bảng ma trận phân bổ công việc theo mức độ ưu tiên, chỉ định rõ **Thư mục**, **File `.py` tương ứng**, **Tier ưu tiên**, **Tiêu chí hoàn thành (DoD)** và **Thành viên phụ trách chính** (theo mô hình phối hợp A - B - C):

| Tier | Mức độ Ưu tiên | Thư mục tính năng | Các file `.py` bên trong | Nhiệm vụ chính & Tiêu chí nghiệm thu (DoD) | Thành viên phụ trách |
| :---: | :---: | :--- | :--- | :--- | :---: |
| **Tier 1** | **P1 - Tối quan trọng** *(Làm đầu tiên)* | `core_common/` | • `constants.py`<br>• `models.py`<br>• `utils.py` | • Định nghĩa hằng số: Cổng UDP 9999, Timeout 10s, Chunk 64KB.<br>• Class `Peer`, `ChatMessage`.<br>• Hàm quét IP mạng LAN cục bộ. | **Khánh** *(Dùng chung)* |
| **Tier 1** | **P1 - Tối quan trọng** *(Làm đầu tiên)* | `network_framing/` | • `protocol_packer.py`<br>• `protocol_parser.py`<br>• `socket_reader.py` | • Đóng gói header `PEER`, `MSG`, `FILE`, `BYE`.<br>• Viết hàm `recv_exact` và `recv_until_pipe` đọc chính xác byte, chống dính/xé gói tin 100%. | **👤Nguyên** *(Mạng & Giao thức)* |
| **Tier 2** | **P2 - Thiết yếu** *(Giai đoạn kết nối)* | `peer_discovery/` | • `udp_broadcaster.py`<br>• `udp_listener.py`<br>• `peer_tracker.py` | • Mở socket UDP phát gói `HELLO` chu kỳ 3s.<br>• Lắng nghe cổng 9999, lọc bỏ gói của chính mình.<br>• Quét vòng lặp tự xóa bạn bè quá 10s không online. | **👤 Bạn Nguyên** *(UDP)*<br>+ **👤 Mạnh** *(Tracker)* |
| **Tier 2** | **P2 - Thiết yếu** *(Giai đoạn kết nối)* | `tcp_transport/` | • `tcp_server.py`<br>• `tcp_client.py`<br>• `tcp_connection_handler.py` | • Khởi tạo TCP Acceptor server lắng nghe cổng riêng.<br>• Tạo luồng TCP Receiver đón nhận dữ liệu từng bạn.<br>• TCP Client kết nối chủ động có timeout 3.0s. | **👤 Khánh** *(Mạng & Giao thức)* |
| **Tier 3** | **P3 - Nòng cốt** *(Xử lý nghiệp vụ)* | `chat_management/` | • `session_manager.py`<br>• `message_store.py`<br>• `unread_tracker.py` | • Điều phối phiên chat hiện tại (`current_partner`).<br>• Lưu lịch sử chat bảo vệ bằng `threading.RLock`.<br>• Tự tăng biến đếm `unread` khi có người thứ 3 nhắn tới; reset biến đếm khi chuyển phòng chat. | **👤 Mạnh** *(Logic & Quản lý phiên)* |
| **Tier 3** | **P3 - Nòng cốt** *(Xử lý nghiệp vụ)* | `command_handler/` | • `command_router.py`<br>• `command_actions.py` | • Bóc tách chuỗi nhập từ bàn phím.<br>• Xử lý đúng 7 lệnh chuẩn: `/list`, `/chat`, `/send`, `/leave`, `/status`, `/help`, `/quit`. | **👤 Nguyên** *(GUI/CLI)*<br>+ **👤 Khánh** *(Action)* |
| **Tier 4** | **P4 - Nâng cao** *(Trải nghiệm & File)* | `file_transfer/` | • `file_sender.py`<br>• `file_receiver.py` | • Tạo luồng riêng `FileSenderThread` gửi file khối 64KB không làm đơ khung chat.<br>• Tính phần trăm tiến độ `0% ... 100%`.<br>• Lưu file tạm `.part` vào `downloads/` và đổi tên khi đủ byte. | **👤 Mạnh(có thể add thêm người nếu cần support)** *(Sender & Receiver)* |
| **Tier 4** | **P4 - Nâng cao** *(Trải nghiệm & File)* | `ui_gui/` | • `main_window.py`<br>• `peer_list_view.py`<br>• `chat_view.py`<br>• `progress_bar_widget.py` | • Cửa sổ Dark Mode bằng CustomTkinter.<br>• Cột danh sách Online: chấm xanh `🟢`, vàng `🟡`, chuông `🔔(unread)`.<br>• Thanh `CTkProgressBar` cập nhật tiến trình nhận/gửi file. | **👤 Khánh** *(Giao diện GUI/CLI)* |
| **Tier 4** | **P4 - Nâng cao** *(Trải nghiệm & File)* | `ui_cli/` | • `console_app.py`<br>• `ansi_display.py` | • Đọc ký tự không chặn qua `msvcrt.getwch()`.<br>• Sử dụng mã ANSI `\r\033[K` xóa dòng, in tin nhắn mới và khôi phục dòng đang gõ dở không bị vỡ chữ. | **👤 Nguyên** *(Giao diện GUI/CLI)* |
| **Tier 5** | **P5 - Kiểm thử & Bảo vệ** *(Hoàn thiện)* | `mock_testing/` | • `mock_controller.py` | • Giả lập 3 người bạn ảo (Minh, Lan, Huy) tự chat phản hồi để kiểm thử GUI/CLI độc lập không cần mạng LAN. | **👤 Mạnh** *(Phục vụ test UI)* |
| **Tier 5** | **P5 - Kiểm thử & Bảo vệ** *(Hoàn thiện)* | `main.py` + `docs/` | • `main.py`<br>• Báo cáo kỹ thuật (5–10 trang)<br>• Ảnh chụp Wireshark | • Điểm khởi chạy chính nhận tham số (`--name`, `--port`, `--cli`, `--mock`).<br>• Tự động dọn dẹp file `.part` khi đứt kết nối.<br>• Chụp 2 ảnh Wireshark (UDP 9999 & TCP Handshake).<br>• Tổng duyệt Live Demo 10 phút trên 2 máy tính. | **Cả nhóm A - B - C** |

---

## 🗂️ TỔNG HỢP CÂY THƯ MỤC DỰ KIẾN (CHỜ PHÊ DUYỆT)

```text
lan-socket-chat_AGGIN/
│
├── core_common/                     # [Tier 1] Cấu hình hằng số & Model dữ liệu dùng chung
│   ├── __init__.py
│   ├── constants.py
│   ├── models.py
│   └── utils.py
│
├── network_framing/                 # [Tier 1] Đóng gói & đọc byte chính xác (recv_exact)
│   ├── __init__.py
│   ├── protocol_packer.py
│   ├── protocol_parser.py
│   └── socket_reader.py
│
├── peer_discovery/                  # [Tier 2] Tìm bạn & Điểm danh UDP cổng 9999
│   ├── __init__.py
│   ├── udp_broadcaster.py
│   ├── udp_listener.py
│   └── peer_tracker.py
│
├── tcp_transport/                   # [Tier 2] Mở server TCP và xử lý luồng kết nối
│   ├── __init__.py
│   ├── tcp_server.py
│   ├── tcp_client.py
│   └── tcp_connection_handler.py
│
├── chat_management/                 # [Tier 3] Quản lý phiên chat, lịch sử & đếm unread
│   ├── __init__.py
│   ├── session_manager.py
│   ├── message_store.py
│   └── unread_tracker.py
│
├── command_handler/                 # [Tier 3] Điều phối 7 câu lệnh / và tin nhắn thường
│   ├── __init__.py
│   ├── command_router.py
│   └── command_actions.py
│
├── file_transfer/                   # [Tier 4] Truyền nhận file đa luồng tính %
│   ├── __init__.py
│   ├── file_sender.py
│   └── file_receiver.py
│
├── ui_gui/                          # [Tier 4] Giao diện đồ họa CustomTkinter Dark Mode
│   ├── __init__.py
│   ├── main_window.py
│   ├── peer_list_view.py
│   ├── chat_view.py
│   └── progress_bar_widget.py
│
├── ui_cli/                          # [Tier 4] Giao diện Console CLI mã ANSI chống vỡ dòng
│   ├── __init__.py
│   ├── console_app.py
│   └── ansi_display.py
│
├── mock_testing/                    # [Tier 5] Dữ liệu giả lập test UI độc lập
│   ├── __init__.py
│   └── mock_controller.py
│
├── downloads/                       # Thư mục lưu trữ file nhận được
├── docs/                            # Tài liệu hướng dẫn & báo cáo
└── main.py                          # Điểm chạy chương trình tổng thể
```

---

> ⚠️ **LƯU Ý:**  
> Toàn bộ các thư mục và file `.py` liệt kê ở trên hiện tại **CHƯA ĐƯỢC TẠO** trên máy tính. Bạn vui lòng xem xét sơ đồ kiến trúc, thứ tự ưu tiên các Tier và bảng phân công trong tài liệu này. Khi bạn đồng ý duyệt phương án, tôi sẽ tiến hành tạo các thư mục và file theo đúng thiết kế!
