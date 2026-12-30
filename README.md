# Lecture 02 – Communication & Naming Lab (RPC / DNS & Chord Mini-DHT)

## Thông tin chung

| Mục | Thông tin |
| :--- | :--- |
| **Trường / Khoa** | Khoa Công nghệ Thông tin 2, Học viện Công nghệ Bưu chính Viễn thông – Phân viện Thành phố Hồ Chí Minh (PTITHCM) |
| **Môn học phần** | `INT1405` – Hệ thống Phân tán (Distributed Systems) |
| **Sinh viên thực hiện** | Võ Nguyễn Bảo Hưng |
| **Mã sinh viên (MSSV)** | `N23DCCN092` |
| **Email sinh viên** | `n23dccn092@student.ptithcm.edu.vn` |

---

## Mô tả bài tập

- **Chương / Bài giảng:** Chương 2 (Lecture 02 – Distributed Communication and Naming)
- **Nhóm bài tập:** Group 1 – Attendance Labs
- **Tên bài tập:** Communication & Naming Lab (RPC / DNS) + Mini-DHT Registry (Slide 38)
- **Ngôn ngữ / Stack:** Python 3 (TCP Sockets, thư viện chuẩn)
- **Yêu cầu kỹ thuật cốt lõi:** Configure a basic RPC client-server stub or test DNS hierarchical zone and record resolution (kèm cài đặt Mini-DHT Chord theo Slide 38).
- **Sản phẩm bàn giao (Deliverables):** RPC stub or DNS zone config, query trace output, short verification summary (kèm `node.py`, `client.py`, `test.py`).
- **Tiêu chí đánh giá (Rubric – 10 điểm):**
  - **RPC Stub / DNS Zone Configuration (40%):** Correctly configured RPC marshaling stub or DNS resource records (`A`, `NS`, `CNAME`).
  - **Resolution & Query Trace Verification (40%):** Demonstrated iterative/recursive resolution or end-to-end RPC call trace.
  - **Short Lab Summary (20%):** Concise explanation of naming/communication behavior observed.

---

## Hướng dẫn cài đặt và thực thi

1. **Cài đặt:** Yêu cầu **Python 3.10+** (dùng hoàn toàn thư viện chuẩn).
2. **Chạy Phần A – RPC Marshaling Stub & DNS Hierarchical Zone:**
   - Mở terminal 1 chạy RPC Server:
     ```bash
     python lect2/rpc_dns_lab.py rpc-server
     ```
   - Mở terminal 2 gọi thủ tục từ xa qua RPC Client Stub:
     ```bash
     python lect2/rpc_dns_lab.py rpc-client add 15 27
     python lect2/rpc_dns_lab.py rpc-client multiply 6 7
     python lect2/rpc_dns_lab.py rpc-client divide 10 4
     ```
   - Truy vấn phân giải tên miền DNS (Iterative & Recursive):
     ```bash
     python lect2/rpc_dns_lab.py dns-query www.ptithcm.edu.vn --mode iterative
     python lect2/rpc_dns_lab.py dns-query www.ptithcm.edu.vn --mode recursive
     ```
3. **Chạy Phần B – Mini-DHT Chord (theo Slide 38):**
   - Khởi chạy các node DHT trên các terminal riêng và thao tác bằng `client.py`:
     ```bash
     python lect2/node.py 4 4001
     python lect2/node.py 12 4002 4001
     python lect2/node.py 28 4003 4001
     python lect2/node.py 44 4004 4001
     python lect2/client.py register 4001 alice 127.0.0.1 4002
     python lect2/client.py lookup 4001 alice
     python lect2/client.py send 4001 alice bob "Hello Chord"
     ```

---

## Ảnh chụp màn hình kết quả chạy chương trình

**Phần A – RPC Marshaling Stub (`rpc-server` & `rpc-client`) + DNS Hierarchical Resolution (`dns-query`):**

![RPC Server Lecture 02](screenshots/rpc_server.png)

![RPC Client & DNS Query Lecture 02](screenshots/rpc_client_dns.png)

**Phần B – Chord Mini-DHT (`node.py` & `client.py`):**

![DHT Node 4 Lecture 02](screenshots/dht_node4.png)

![DHT Node 12 Lecture 02](screenshots/dht_node12.png)

![DHT Client CLI Lecture 02](screenshots/dht_client.png)

---

## Báo cáo kỹ thuật & Kết quả thực nghiệm chi tiết

**Môn học:** Các Hệ Thống Phân Tán (Distributed Systems)  
**Tài liệu tham khảo:** `Lect02_Distributed_Communication_and_Naming.pdf` (Slide 30, 32, 38) & Rubric Group 1 (RPC / DNS)  
**Mã nguồn:** [rpc_dns_lab.py](rpc_dns_lab.py) ([rpc_dns_trace.log](rpc_dns_trace.log)), [node.py](node.py), [client.py](client.py), [test.py](test.py)

---

## Phần A: RPC Client–Server Marshaling Stub & DNS Hierarchical Zone (Theo Rubric Excel)

### A.1. Cấu hình RPC Marshaling Stub (`rpc_dns_lab.py`)
- **Contract / IDL (`RPC_IDL`):** Khai báo rõ 3 thủ tục từ xa `add(int, int) -> int`, `multiply(int, int) -> int`, `divide(float, float) -> float`.
- **Wire Framing (`marshal_frame` / `unmarshal_frame`):** Đóng gói thông điệp JSON kèm tiền tố độ dài 4 byte big-endian (`struct.pack("!I", len)`) truyền qua TCP socket.
- **Client Stub (`CalculatorClientStub`):** Ẩn chi tiết socket/tuần tự hóa sau các phương thức cục bộ (`stub.add(15, 27)`), gán `call_id` tuần tự và ném ngoại lệ cục bộ khi server báo lỗi.
- **Server Skeleton (`CalculatorServerSkeleton`):** Giải gói khung truyền, kiểm tra kiểu tham số theo `RPC_IDL`, gọi `CalculatorServiceImpl` và đóng gói kết quả/lỗi trả về.

### A.2. Cấu hình DNS Hierarchical Zone (`A`, `NS`, `CNAME`)
Ba vùng phân cấp được cấu hình trong `DNS_ZONES`:
- **Root Zone (`.`):** `vn. NS tld-vn-ns`, `com. NS tld-com-ns`.
- **TLD Zone (`vn.`):** `ptithcm.edu.vn. NS auth-ptithcm-ns`.
- **Authoritative Zone (`ptithcm.edu.vn.`):**
  - `www.ptithcm.edu.vn. CNAME web01.ptithcm.edu.vn.` (`TTL=300`)
  - `web01.ptithcm.edu.vn. A 103.200.23.10` (`TTL=300`)
  - `api.ptithcm.edu.vn. A 103.200.23.25` (`TTL=300`)

### A.3. Trace kiểm chứng thực tế (`python lect2/rpc_dns_lab.py`)

```text
[RPC_CLIENT_STUB] Marshaled add(15, 27) (50B frame) -> 127.0.0.1:49675
[RPC_SERVER_STUB] Unmarshaled call_id=1 -> add(15, 27)
[RPC_SERVER_STUB] Executed add(15, 27) = 42 -> Marshaling response
[RPC_CLIENT_STUB] Unmarshaled reply call_id=1 -> 42
[RPC_CLIENT_STUB] Marshaled divide(10, 0) (52B frame) -> 127.0.0.1:49675
[RPC_SERVER_STUB] Error in divide(10, 0): Division by zero is not allowed
[RPC_CLIENT_STUB] Caught expected remote error: RPC Error (call_id=4): Division by zero is not allowed
[RPC_CLIENT_STUB] Caught expected IDL validation error: RPC Error (call_id=5): Arg 0 type mismatch for add

--- Iterative DNS Query: www.ptithcm.edu.vn. ---
  [Step 1] LocalResolver -> root-ns (. ): query 'www.ptithcm.edu.vn.' => REFERRAL (NS vn. -> tld-vn-ns (.vn))
  [Step 2] LocalResolver -> tld-vn-ns (.vn): query 'www.ptithcm.edu.vn.' => REFERRAL (NS ptithcm.edu.vn. -> auth-ptithcm-ns (ptithcm.edu.vn))
  [Step 3] LocalResolver -> auth-ptithcm-ns (ptithcm.edu.vn): query 'www.ptithcm.edu.vn.' => CNAME (www.ptithcm.edu.vn. -> web01.ptithcm.edu.vn., TTL=300)
  [Step 4] LocalResolver -> auth-ptithcm-ns (ptithcm.edu.vn): query 'web01.ptithcm.edu.vn.' => ANSWER (A 103.200.23.10, TTL=300)

--- Recursive DNS Query: www.ptithcm.edu.vn. ---
  [root-ns (. )] Delegating 'www.ptithcm.edu.vn.' -> tld-vn-ns (.vn) (NS vn.)
    [tld-vn-ns (.vn)] Delegating 'www.ptithcm.edu.vn.' -> auth-ptithcm-ns (ptithcm.edu.vn) (NS ptithcm.edu.vn.)
      [auth-ptithcm-ns (ptithcm.edu.vn)] CNAME 'www.ptithcm.edu.vn.' -> 'web01.ptithcm.edu.vn.' (recursing)
        [auth-ptithcm-ns (ptithcm.edu.vn)] ANSWER for 'web01.ptithcm.edu.vn.' -> A 103.200.23.10
    [tld-vn-ns (.vn)] Returning upstream answer '103.200.23.10' for 'www.ptithcm.edu.vn.'
  [root-ns (. )] Returning upstream answer '103.200.23.10' for 'www.ptithcm.edu.vn.'
```

**Tóm tắt ngắn:** RPC Stub tạo tính trong suốt truy cập (*access transparency*) nhờ tách biệt logic ứng dụng khỏi tuần tự hóa/TCP; phân giải DNS lặp (*iterative*) đẩy tải điều phối về Local Resolver (giảm tải Root/TLD), trong khi phân giải đệ quy (*recursive*) chuyển tiếp theo chuỗi và cho phép cache kết quả trên các tầng trung gian.

---

## Phần B: Mini-DHT Registry & Messaging Client (Theo Slide 38)

## 1. Mục tiêu

Xây dựng hệ thống **Mini-DHT Registry & Messaging Client** để minh họa giao tiếp tầng truyền vận bằng socket, định danh phẳng (*Flat Naming*), định tuyến phân tán logarit theo mô hình **Chord DHT**, và khả năng chịu lỗi (*Fault Tolerance*):

- **TCP Sockets:** Các node giao tiếp trực tiếp với nhau và với client qua TCP socket (`socket` chuẩn của Python, không phụ thuộc thư viện ngoài).
- **Finger Table $O(\log N)$:** Áp dụng vòng định danh Chord kích thước $2^m$ với $m = 6$ (không gian ID $0 \dots 63$, khớp ví dụ Slide 32) để phân giải tên theo độ phức tạp $O(\log N)$.
- **Flat Naming & Fault Tolerance:** Tách biệt tên định danh phẳng (ví dụ: `alice`, cố định) khỏi địa chỉ vật lý (`host:port`, có thể thay đổi). Client vẫn tìm và nhắn tin tới node đích khi node đổi IP/port hoặc khi một node DHT trung gian/quản lý key bị sập.

---

## 2. Kiến trúc cài đặt

| Thành phần | File | Vai trò |
| :--- | :--- | :--- |
| DHT Node | `node.py` | Lớp `ChordNode`: TCP server đa luồng sử dụng giao thức JSON-line; tính ID băm `hash_id()` (`SHA-1 mod 64`) và kiểm tra cung tròn `in_range()`; duy trì bảng `fingers` ($m = 6$); định tuyến `_route()` lan truyền danh sách `dead` và thử lại khi peer sập (`timeout = 0.3s`); sao lưu 1 bản `REPLICA` sang `successor`; nhận tin nhắn `MSG`. |
| CLI Client | `client.py` | Công cụ dòng lệnh hỗ trợ 4 thao tác qua TCP socket (`rpc()`): `register`, `lookup`, `send`, và `fingers`. |
| Kiểm thử tự động | `test.py` | Dựng vòng 4 node (`ID: 4, 12, 28, 44` trên các port `4001–4004`) để kiểm chứng Finger Table, cập nhật địa chỉ khi đổi port và khả năng khôi phục khi node quản lý key bị sập. |

### Thiết kế chính
- **Flat Naming:** Tên `name` được ánh xạ về `keyId = sha1(name)[0] % 64`. Node có ID là `successor(keyId)` chịu trách nhiệm lưu `name -> { host, port }`.
- **Finger Table $O(\log N)$:** Mỗi node `id` giữ $m = 6$ mục với công thức `finger[i] = successor((id + 2^i) mod 64)` ($i = 0 \dots 5$). Khi định tuyến, node chọn `finger[i]` xa nhất nằm trong khoảng `(id, keyId)` để giảm ít nhất một nửa không gian tìm kiếm sau mỗi bước nhảy.
- **Chịu lỗi (Replication + Fallback):** Khi `REGISTER`, node `owner` sao lưu thêm 1 bản `REPLICA` sang `successor` kế tiếp. Nếu kết nối tới `nextHop` lỗi/timeout (`0.3s`), node gửi ghi nhận node đó vào danh sách `dead`, dựng lại Finger Table cục bộ và đính kèm `dead` vào gói tin gửi sang `successor` để đảm bảo `successor` nhận quyền tiếp quản vùng key ngay lập tức.

---

## 3. Kết quả thực nghiệm & Kiểm thử

### Bảng Finger Table của Node 4 (vòng 4 node: `4, 12, 28, 44`)

| Chỉ số `i` | Giá trị bắt đầu `(4 + 2^i) mod 64` | Node kế tiếp (`finger[i]`) |
| :---: | :---: | :---: |
| 0 | 5 | Node 12 |
| 1 | 6 | Node 12 |
| 2 | 8 | Node 12 |
| 3 | 12 | Node 12 |
| 4 | 20 | **Node 28** |
| 5 | 36 | **Node 44** |

### Kết quả kiểm thử các kịch bản (`key("alice") = 18`, `owner` ban đầu: Node 28, `successor`: Node 44)

| Kịch bản | Thao tác thực hiện | Kết quả quan sát thực tế |
| :--- | :--- | :--- |
| **1. Finger Table $O(\log N)$** | Truy vấn `FINGERS` tại Node 4 | `finger[4] = 28`, `finger[5] = 44` — nhảy cóc trực tiếp qua Node 12 đúng theo công thức Chord. |
| **2. Đăng ký & gửi tin lần 1** | `REGISTER` `alice -> 127.0.0.1:4002`, sau đó `LOOKUP` và `MSG` từ bootstrap Node 4 | `LOOKUP` đi qua `hops = [4, 12, 28]`, trả về `port 4002`, Node 12 nhận tin thành công. |
| **3. Đổi địa chỉ (IP/port)** | `REGISTER` lại cùng tên phẳng `alice -> 127.0.0.1:4004`, rồi `LOOKUP` và `MSG` | Client không cần biết trước port mới; truy vấn qua `[4, 12, 28]` trả về `port 4004`, Node 44 nhận tin thành công. |
| **4. Sập node quản lý key** | Tắt Node 28 (`owner` của `key = 18`), sau đó `LOOKUP` `"alice"` từ Node 4 | Node 4 phát hiện Node 28 không phản hồi sau `0.3s`, gắn `dead = [28]` và định tuyến theo `hops = [4, 44]`; Node 44 tiếp quản vùng key và trả về bản `REPLICA` (`port 4004`) thành công. |

> **Ghi chú xử lý sự cố trong thực nghiệm:** Trên Windows, `socket.create_connection()` vào một port localhost vừa đóng có thể chờ tới ~2s trước khi báo lỗi thay vì từ chối ngay. Vì vậy, kết nối liên node trong `_route()` dùng `timeout = 0.3s` (nhỏ hơn `timeout = 3.0s` của client) và đính kèm danh sách `dead` vào gói tin để `successor` cập nhật ngay cấu trúc vòng tròn thay vì định tuyến ngược lại node đã sập.

---

## 4. Trả lời câu hỏi Review Diagnostics (Slide 38)

1. **Tại sao client stub và server stub trong RPC phải biên dịch từ cùng một đặc tả (IDL)?**  
   Để hai bên thống nhất tuyệt đối về tên thủ tục, số lượng/kiểu tham số và cách tuần tự hóa dữ liệu (marshaling/unmarshaling, thứ tự byte, kích thước kiểu). Nếu client và server dùng đặc tả khác nhau, dữ liệu giải mã sẽ bị sai lệch hoặc gây lỗi thực thi.
2. **Trong điều kiện mạng nào MOM (Message-Oriented Middleware) vượt trội hơn RPC?**  
   Khi mạng không ổn định, độ trễ cao, đứt kết nối tạm thời, hoặc khi bên gửi và bên nhận không trực tuyến cùng lúc. Nhờ mô hình giao tiếp bất đồng bộ và hàng đợi lưu trữ bền vững (*persistent queue*), MOM tách rời bên gửi và bên nhận cả về thời gian lẫn không gian (*temporal & spatial decoupling*).
3. **Tại sao định tuyến Chord DHT có độ phức tạp $O(\log N)$ thay vì $O(N)$?**  
   Vì mỗi mục `finger[i]` trỏ tới nút quản lý khoảng cách lũy thừa $2^i$ trên vòng tròn định danh. Ở mỗi bước chuyển tiếp, gói tin được đưa tới nút xa nhất nhưng chưa vượt quá `keyId`, giúp giảm ít nhất một nửa khoảng cách còn lại tới đích sau mỗi hop, nên số bước nhảy tối đa tỉ lệ theo $\log_2 N$ thay vì duyệt tuần tự $O(N)$ nút.

---

## 5. Hạn chế & Kết luận

### Hạn chế hiện tại
- **Đồng bộ thành viên lúc `JOIN`:** Các node dùng `JOIN` / `SYNC_PEERS` để đồng bộ toàn bộ danh sách peer ($O(N)$ metadata) thay vì chạy hai tiến trình nền định kỳ `stabilize()` và `fix_fingers()` như thiết kế Chord đầy đủ khi mạng có hàng nghìn node vào/ra liên tục.
- **Ngưỡng chịu lỗi:** Với cơ chế sao lưu 1 bản `REPLICA` sang `successor` kế tiếp, hệ thống chịu được tối đa **1 node sập liên tiếp** trên cùng một cặp `primary–successor` (nếu cả 2 node này sập đồng thời thì dữ liệu vùng key đó sẽ mất).

### Kết luận
Hệ thống mini-DHT đã hoàn thành đầy đủ yêu cầu của Lab 02: giao tiếp TCP socket thuần, định tuyến vòng tròn $O(\log N)$ qua Finger Table, tách biệt định danh phẳng khỏi địa chỉ vật lý khi node thay đổi endpoint, và duy trì khả năng phân giải khi xảy ra sự cố sập node.
