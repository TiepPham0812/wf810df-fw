# WF810DF + NSS (nhánh `nss`, THỬ NGHIỆM)

NSS = bộ xử lý gói tin phần cứng trong IPQ5018 (lõi UBI32), chuyển gói tin thay CPU ARM.
Nhánh này build firmware WF810DF **có NSS** từ cây **zcop/immortalwrt master**
(kernel 6.18.60, NSS qosmio, firmware NSS 12.2), không phải từ tag ImmortalWrt chính hãng như `main`.

> ⚠️ **Chưa chạy trên WF810DF lần nào.** Chỉ thử **initramfs** (chạy trong RAM) trên máy vọc.
> `sysupgrade.bin` / `factory.ubi` được build kèm nhưng **CHƯA KIỂM CHỨNG** — không nạp lên router đang dùng.

## Nguồn và mức độ chắc chắn

| Thành phần | Nguồn | Đã kiểm chứng ở đâu |
|---|---|---|
| NSS trên IPQ5018 + YT9215S | zcop/immortalwrt `61c3505` (release `v26-ipq50xx-20261127-nss-beta-r6`) | Xiaomi CR881x, Redmi AX3000 (máy của zcop) |
| DTS NSS | theo mẫu `ipq5018-cr881x-nss.dts` | CR881x |
| Phần cứng WF810DF (phân vùng, caldata, LED, nút, MAC) | DTS nhánh `main` | WF810DF (bản main) |
| Bản vá 990, 991, 992, sửa qca-ssdk 0016 | viết cho nhánh này | b1 trên máy thật: SSDK "no hardware" OK, WAN qua nss-dp lên 1G; switch lỗi -16 → thêm 992 |

## WF810DF khác CR881x ở đâu (lý do không chép nguyên)

| | CR881x | WF810DF |
|---|---|---|
| RAM | 256 MiB | **512 MiB** |
| WAN | GE PHY → port 4 của switch (2 conduit) | GE PHY → **thẳng cổng WAN RJ45** (không qua switch) |
| LAN | port 0–2, conduit port 8 (2.5G) | port 0–2, conduit port 8 (2.5G) — giống |
| `dac-preset-short-cable` | có (dây ngắn tới switch) | **không** (WAN chỉ lên 100M nếu đặt) |
| Reset switch | GPIO 39 + reset thanh ghi | **bỏ qua** (`motorcomm,skip-hw-reset`) |

Hệ quả phải sửa:
- **QinQ của driver YT921x chỉ nhận đúng sơ đồ 2 conduit của CR881x** → bản vá `991` mở thêm sơ đồ 1 conduit của WF810DF (3 luật ACL, đều từ port 8). Không có QinQ thì NSS không biết gói đến từ lan1/lan2/lan3.
- **Driver "enhanced" luôn reset cứng switch** → bản vá `990` thêm tuỳ chọn DT `motorcomm,skip-hw-reset` (như bản vá 941 của `main`).
- **Bỏ qua reset thì khối ACL dành cho QinQ có thể đã bị bật sẵn** (U-Boot hoặc kernel lần trước để lại) → driver trả `-EBUSY` (-16), switch không probe, mất lan1–3 (thấy trên máy thật với bản b1, 07/12/2026). Bản vá `992`: chỉ khi có `skip-hw-reset` thì xoá khối đó rồi chạy tiếp, và in rõ bước nào lỗi.
- **qca-ssdk chế độ "no hardware" chỉ nhận `xiaomi,cr881x`** → `add-device-nss.py` sửa bản vá `0016` cho nhận cả `fpt,wf810df`, `fpt,ax3000cv2`. Thiếu bước này SSDK đụng phần cứng không còn thuộc nó.
- WAN ra thẳng GMAC0 nên **không cần QinQ cho WAN** — đường WAN đơn giản hơn CR881x.

## Hồ sơ bộ nhớ (đã chọn theo RAM 512 MiB)

| Tuỳ chọn | CR881x (256 MiB) | WF810DF |
|---|---|---|
| `NSS_MEM_PROFILE` | LOW | **MEDIUM** (mặc định của qosmio cho ipq50xx) |
| `ATH11K_MEM_PROFILE` | 256M + `NSS_MEM_PROFILE_256M` + smallbuffers | **512M**, không smallbuffers |
| Vùng nhớ firmware NSS | 16 MiB @ 0x40000000 | giữ nguyên |
| `coherent_pool` | 512K | **2M** (như bản main) |
| `ath11k-fw-memory-mode` | 1 | 1 (như bản main) |

Tổ hợp MEDIUM + 512M **chưa ai thử trên phần cứng có NSS Wi-Fi của zcop** (họ chỉ có máy 256 MiB). Nếu Wi-Fi lỗi bộ nhớ thì thử lại với 256M (xem mục cuối).

## Những điểm giữ nguyên từ `main`

Không reset cứng switch · caldata 5 GHz `0x26800`, 2.4 GHz `0x1000` trong `0:ART` · BDF của zcop ·
không `dac-preset-short-cable` · board name `fpt,wf810df` + `fpt,ax3000cv2` · tên hiển thị chỉ `WF810DF` ·
layout NAND, `DEVICE_DTS_CONFIG` · Tailscale/WireGuard/SQM/filemanager nằm sẵn · không `default-settings-chn`.

Khác `main`:
- `board-2.bin` **bỏ bản ghi `qmi-board-id=255`**: cây zcop có bản vá ath11k 210/211 đọc `qcom,board_id` từ DT (0x23 = 35, 0x60 = 96). Dữ liệu BDF giữ nguyên từng byte (`nss/scripts/board2-strip-255.py`).
- **Không còn đồng bộ vermagic** với ImmortalWrt chính hãng, không có kho kmod GitHub Pages → **mọi gói cần kmod phải đưa vào seed** (`nss/config/wf810df-nss.seed`) hoặc ô `extra_packages` khi build.

## Cách build

GitHub chỉ hiện nút *Run workflow* cho workflow có trên `main`, mà nhánh này không đụng `main`, nên có 2 cách chạy:
- **Sửa file `nss/BUILD_TRIGGER`** trên nhánh `nss` (đổi một chữ rồi Commit) → tự build với `zcop_ref` mặc định `61c3505…` (bản beta-r6).
- Hoặc `gh workflow run build-wf810df-nss.yml --ref nss -f zcop_ref=<commit 40 ký tự>` để chọn commit zcop khác.
- Bước 7 dừng sớm (khoảng 10 phút) nếu thiếu gói hoặc chọn sai hồ sơ bộ nhớ; bước 10 kiểm tra DTB, bản vá, QinQ, `nss_offload`, board-2.bin.
- Kết quả là **pre-release** `wf810df-nss-<commit>-b<số>`.

## Cách thử trên máy vọc (initramfs)

1. Từ U-Boot (như bản main):
   ```
   tftpboot 0x44000000 immortalwrt-qualcommax-ipq50xx-wf810df_nss-initramfs-uImage.itb
   bootm 0x44000000
   ```
   Initramfs dùng IP LAN mặc định của firmware (thường `192.168.1.1`), **không giữ** IP `192.168.2.1` của máy vọc.
2. Kiểm tra theo thứ tự (gửi lại toàn bộ kết quả):
   ```sh
   # a. Switch + 3 cổng LAN (phải thấy "Skipping switch hard reset" và không có lỗi QinQ)
   dmesg | grep -iE "yt921|qinq|conduit"
   for p in lan1 lan2 lan3 wan; do echo -n "$p: "; cat /sys/class/net/$p/operstate; done
   ethtool eth1 | grep -E "Speed|Link"          # mong đợi 2500Mb/s, Link detected: yes

   # b. NSS lên
   dmesg | grep -iE "nss|ssdk|ecm" | head -50
   lsmod | grep -iE "qca_nss|ecm|qinq"
   ls /sys/kernel/debug/qca-nss-drv/stats/ 2>/dev/null

   # c. Bộ đếm NSS tăng khi có tải (chạy speedtest/iperf3 qua router rồi xem lại)
   cat /sys/kernel/debug/qca-nss-drv/stats/ipv4 2>/dev/null | head -30
   ls /sys/kernel/debug/ecm/ 2>/dev/null; cat /sys/kernel/debug/ecm/ecm_db/connection_count_simple 2>/dev/null
   top -bn1 | head -15                           # CPU gần rảnh khi đang tải = NSS đang chạy

   # d. Wi-Fi 5 GHz chế độ thu (STA): cấu hình trong LuCI → Network → Wireless → Scan, rồi
   dmesg | grep -iE "ath11k" | tail -30
   iw dev

   # e. RAM còn trống
   free -m; grep -E "MemAvailable|MemFree" /proc/meminfo
   ```
   Đường dẫn debugfs của NSS/ECM có thể khác giữa các phiên bản — nếu lệnh `cat` không ra gì thì gửi kết quả `ls`.
3. Đo tốc độ WAN→LAN (speedtest hoặc `iperf3`, đã có sẵn) và so với mốc **462 Mbps** của bản hiện tại.

## Nếu lỗi — nên xem gì trước

| Triệu chứng | Nghi ngờ đầu tiên |
|---|---|
| `probe with driver yt921x-enhanced failed with error -16` | Khối ACL QinQ bị chiếm sẵn — cần bản có vá `992` (từ b2). Có dòng `QinQ ACL block … clearing` là vá đã chạy |
| 3 LAN không lên, `eth1` không link | UNIPHY refclk 50 MHz (lấy theo CR881x, chưa kiểm chứng cho WF810DF) hoặc QinQ (lọc `qinq` trong `dmesg`) |
| Kernel treo/khởi động lại khi nạp NSS | qca-ssdk chưa vào chế độ "no hardware" (lọc `SSDK` trong `dmesg`) |
| WAN chỉ 100M | kiểm tra lại DTB không có `dac-preset-short-cable` |
| Wi-Fi không lên / lỗi cấp phát bộ nhớ | thử `nss_offload=0` trong `/etc/modules.d/ath11k` rồi khởi động lại; báo lại để thử hồ sơ 256M |

## Lưu ý vận hành

- **SQM (cake) không tác động lên luồng đã được NSS tăng tốc** (gói đi thẳng phần cứng, bỏ qua qdisc Linux). Cần chống nghẽn thì dùng `nss-wan-qos` (có sẵn) hoặc tắt tăng tốc cho luồng đó.
- Gói `qca-nss-qinq` tự tắt flow offloading phần mềm/phần cứng của firewall (để ECM quản lý).
- Feed `packages`/`luci` của zcop không ghim commit → cùng `zcop_ref` nhưng build vào ngày khác có thể ra phiên bản gói khác.
