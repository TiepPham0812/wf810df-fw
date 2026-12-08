# Quy tắc dự án wf810df-fw

## Mục tiêu
- Firmware **ImmortalWrt biên dịch từ mã nguồn chính hãng** cho **WF810DF bản CV2 (vỏ vuông)** — Qualcomm IPQ5018 + QCN6102, switch Motorcomm YT9215S.
- Không dùng cho CV1 (vỏ tròn, khác PHY).
- Nền thiết bị lấy từ **`zcop/immortalwrt` nhánh `wf810df-25.12`** (LAN và Wi-Fi đã bring-up, xác nhận trên thread VOZ). Không fork nguyên cây nguồn.
- NSS chưa có (chỉ có ở hướng kernel QSDK 5.4, không ghép được).

## Cấu trúc
- `device/` — chép thẳng vào cây nguồn:
  - DTS `ipq5018-wf810df.dts` (switch qua MDIO1, `motorcomm,skip-hw-reset`, cổng CPU `sgmii` cố định 1000 Mbps)
  - `backport-6.12/830-01`, `830-02`: driver YT921x (backport v6.19)
  - `hack-6.12/940`: dùng SGMII thay REVSGMII; `941`: tuỳ chọn DT bỏ qua reset cứng
  - `qualcommax/patches-6.12/0199`: chống treo IPQ5018 do CMN PLL
- `scripts/add-device.py` — thêm gói `kmod-dsa-yt921x`, khai báo image `wf810df`, chèn thiết bị vào 02_network, caldata, platform.sh, uboot-env. Chỉ chèn thêm; không tìm thấy mốc thì dừng.
- `files/` — chép vào firmware: `board-2.bin` Wi-Fi (từ zcop), múi giờ VN.
- `config/wf810df.seed` — cấu hình gói.
- `.github/workflows/build-wf810df.yml` — tải ImmortalWrt theo tag, ghép thiết bị, build (2–4 giờ).

## Những điểm đã có bằng chứng — KHÔNG đổi lại
- **Không reset cứng switch** và **không dùng `2500base-x`** cho cổng CPU: reset xoá thanh ghi U-Boot đã cấu hình → LAN mất link; 2500base-x không chạy với qca-ssdk hiện tại (xem mô tả bản vá 940, thread VOZ trang 2).
  - **Ngoại lệ đang thử (nhánh `hw-michioxd`, 30/10/2026):** ppptran (michioxd/openwrt-wf810df `d98eb99`, đã chạy trên máy thật) làm được 2.5G nhờ vá qca-ssdk (soft reset UNIPHY cho SGMII+, bỏ `uniphy1_ahb_rst`). Nhánh này giữ **bỏ qua reset cứng**, chỉ đổi đường CPU sang `2500base-x` + SGMII+ + bản vá 942 (chốt link SERDES), 943 (fixed-link 2500), `qca-ssdk` 9001 (PKG_RELEASE 101 để `apk upgrade` không thay bằng bản chính hãng). **Chưa kiểm chứng trên máy của chủ repo — chỉ merge vào `main` khi đã chạy thử initramfs và sysupgrade trên máy vọc, 3 cổng LAN lên link.** Không đổi cấu hình kernel → vẫn đồng bộ vermagic.
- **3 cổng LAN cần driver PHY riêng** (nhánh `lan-phy-fix`, 07/12/2026): b10 trên máy chủ repo (đã rút điện) có đường CPU 2.5G lên ở cả hai đầu nhưng lan1–3 `NO-CARRIER`, PHY chạy `Generic PHY` và chỉ quảng bá 10baseT; chủ repo nhớ b8 cũng không có LAN. Sửa theo ppptran: `backport-6.12/831` (driver PHY YT861x `0x01e04281`, chuỗi khởi tạo của hãng, tắt ngủ) + `motorcomm,auto-sleep-disabled` trong DTS + gói `kmod-phy-motorcomm`; `hack-6.12/944` (bật và giữ `AN_LINK_EN` cho cổng trong, rút cắm dây không chết cổng); 943 cập nhật bản 29/10 (giữ tốc độ 2500 sau khi đọc trạng thái); `qca-ssdk 9002` (bỏ thông báo link của PHY không thuộc SSDK, sửa lỗi `incorrect port 0`). Bước 10 kiểm tra cả bốn. b11 trên máy thật (08/12/2026): PHY đã chạy driver `YT861x`, hết lỗi `incorrect port 0`, nhưng vẫn chỉ quảng bá 10baseT, không link → thêm `hack-6.12/945` (hiệu chuẩn YT9215 của hãng + bật bit đánh thức PHY `0x8002c` trước khi đăng ký bus MDIO trong, theo 992 của ppptran; vẫn **không** reset cứng). **Chưa kiểm chứng trên máy chủ repo.**
- Hiệu chuẩn 5 GHz (QCN6122) ở offset **`0x26800`** trong `0:ART` (không phải `0x4C000` của bản michioxd).
- Board name có thể là `fpt,wf810df` hoặc `fpt,ax3000cv2` — mọi khối `case` phải có cả hai.
- **Tên hiển thị chỉ là `WF810DF`** (DTS `model`, `DEVICE_MODEL`, banner, tiêu đề README/Release; chủ repo yêu cầu 15/10/2026, tránh phiền phức). Không đưa lại tên thương mại vào phần hiển thị. **Giữ nguyên** mã định danh nội bộ (`compatible`, `SUPPORTED_DEVICES`, board name `fpt,*`): đổi sẽ làm sysupgrade từ bản cũ bị từ chối và caldata/02_network không nhận máy.
- `qualcommax/patches-6.12/0199-...keep-the-CMN-block-bus-clocks-enabled`: chống treo/boot-loop IPQ5018 khi driver CMN PLL tắt clock bus sau probe (Stanislaw Pal, đã gửi upstream; ImmortalWrt 25.12 chỉ có cho kernel 6.18). **Giữ lại** cho tới khi ImmortalWrt tự có bản vá này cho 6.12 — khi đó xoá bản của mình để tránh trùng.
- `board-2.bin` (IPQ5018 và QCN6122) phải có thêm bản ghi **`qmi-board-id=255`** (cùng dữ liệu với 35 / 96). ImmortalWrt không có bản vá ath11k `210-...reading-board-id-from-devicetree` của zcop nên firmware báo board-id 255; thiếu bản ghi này thì cả hai radio không lên (đã thấy trên máy thật với bản b2, 08/10/2026). Bước 10 của workflow kiểm tra điều này.
- Giữ **BDF của zcop** trong `board-2.bin` (byte định danh 0x44/0x6e), không thay bằng BDF gốc FPT của michioxd (0x60/0x7d, `variant=FPT-AX3000CV2`): đã thử cả hai trên máy thật ngày 08/10/2026, chủ repo chọn zcop. Caldata vẫn lấy từ `0:ART` của máy (đã đối chiếu header khớp FPT).
- **Tailscale nằm sẵn trong firmware** (`kmod-tun`, `tailscale`, `luci-app-tailscale-community` trong `config/wf810df.seed`): kernel tự build nên `kmod-tun` từ kho chính hãng không khớp, `apk add tailscale` trên máy bị lỗi (08/10/2026). Bước 10 kiểm tra 3 gói này. Gói nào khác cũng cần kmod thì làm tương tự: đưa vào seed, không cài từ kho.
- **Không đặt `qcom,dac-preset-short-cable` cho `&ge_phy`**: tuỳ chọn này giảm biên độ DAC cho PHY nối dây ngắn với switch trên mạch; ở máy này GE PHY ra thẳng cổng WAN RJ45 → WAN chỉ lên 100 Mbps (thấy trên máy thật, 10/2026). Bước 10 chặn nếu DTB còn thuộc tính này.
- **Kho kmod riêng trên GitHub Pages** (bước 6b, 14a–c): firmware có `customfeeds.list` trỏ tới `https://<owner>.github.io/<repo>/packages/packages.adb`, nên `apk add kmod-xxx` chạy thẳng. Khoá ký lấy từ secret `APK_SIGN_KEY` để mọi bản build dùng chung một khoá; không được đưa khoá riêng vào repo.
- `99-wf810df-vn` **không ghi đè tên máy** nếu đã khác mặc định (vd `WF810DF-2`), và tắt dòng kho `video` trong `distfeeds.list` (ImmortalWrt không có kho này, 404).
- Packet steering bật sẵn (`files/etc/uci-defaults/99-wf810df-vn`) vì IPQ5018 chỉ có 1 hàng đợi RX.
- NAND GD5F2GM7RE: 2 Gbit = 256 MB, trang 2048, khối 128 KB — khớp `PAGESIZE`/`BLOCKSIZE`.
- **Gói lấy từ bản NR3053** (diepkhoa/sdmc-nr3053-repo, 13/10/2026): SQM (`sqm-scripts`, `kmod-sched-cake`, `luci-app-sqm`), WireGuard (`kmod-wireguard`, `wireguard-tools`, `luci-proto-wireguard`), `luci-app-filemanager` nằm sẵn trong seed; bước 7 và bước 10 kiểm tra. **Không** lấy DTS/`filogic.mk`/bl2/fip/mt76 của NR3053 (MediaTek MT7981, khác hẳn IPQ5018), không lấy đoạn ghi đè `distfeeds.list` trỏ `mediatek/filogic`, không lấy `irqbalance` (IPQ5018 1 hàng đợi RX, đã dùng packet steering).
- **ccache** (bước 7b/9b): khôi phục/lưu `iw/.ccache` bằng actions/cache, khoá theo `iw_ref`, lưu cả khi build lỗi. Chỉ cache `.ccache`, không cache `staging_dir`/toolchain (dễ lệch khi đổi `iw_ref`). Build lỗi lạ sau khi đổi phiên bản → xoá cache trong tab Actions → Caches rồi chạy lại.
- **Đồng bộ kernel với ImmortalWrt chính hãng** (14/10/2026): cấu hình kernel của 810 = bản chính hãng qualcommax/ipq50xx + đúng 2 dòng `CONFIG_NET_DSA_YT921X=m`, `CONFIG_NET_DSA_TAG_YT921X=m` (đã tái lập: bỏ 2 dòng này ra được đúng vermagic chính hãng `6dc88cd2…` của v25.12.2). `add-device.py` bước 8 sửa `include/kernel-defaults.mk` để vermagic bỏ qua 2 dòng đó → kernel package trùng bản chính hãng → router cài kmod thẳng từ `downloads.immortalwrt.org/.../kmods/<kver>-<rel>-<vermagic>/`. An toàn nhị phân vì các bản vá chỉ thêm module + 1 giá trị enum cuối `dsa_tag_protocol`, `MODVERSIONS`/`MODULE_SIG` tắt.
  - Bước 4b lấy vermagic chính hãng từ thư mục `kmods/`; bước 7 tính trước bằng `scripts/vermagic.sh` (không cần toolchain) và **dừng nếu lệch**; bước 10 kiểm tra tên `kernel-*.apk`, dòng kho chính hãng trong `customfeeds.list`, YT921x vẫn là module. **Không nới lỏng.**
  - Hệ quả: `CONFIG_DEVEL=y` và `CONFIG_ALL_KMODS=y` bắt buộc giữ (bản chính hãng bật cả hai; thiếu DEVEL thì mất `CONFIG_USB_TEST=m` → lệch). Không thêm `CONFIG_KERNEL_*` vào seed, không thêm kmod không có trong ImmortalWrt (ngoài YT921x) — muốn đổi cấu hình kernel thì phải bỏ đồng bộ, khi đó kmod chính hãng không cài được nữa.
  - Chỉ dùng tag phát hành (`vX.Y.Z`) làm `iw_ref`: nhánh không có kho kmod chính hãng tương ứng.
- Không thêm biến thể `ath11k-smallbuffers`: PR OpenWrt #21495 chưa merge, còn lỗi Kconfig, và máy có 512 MB RAM nên không cần.

## Quy tắc quan trọng
- Bước 10 của workflow là kiểm tra an toàn (đủ 3 file ảnh, DTB đúng máy, kernel có YT921x, đủ driver Wi-Fi và `kmod-dsa-yt921x`, không có `default-settings-chn`). **Không được nới lỏng hay xoá để build qua.**
- Không đổi layout NAND (`rootfs` tại `0xd00000`, dài `0xf300000`), tên phân vùng `0:ART`, `0:APPSBLENV`, hay `DEVICE_DTS_CONFIG` khi chưa có bằng chứng từ máy thật.
- Không thêm `default-settings-chn`.
- Không push thẳng vào nhánh chính, không tự merge PR.

## Khi sửa lỗi build
- Lỗi mạng/mirror/timeout/hết dung lượng runner → báo cáo, đề nghị chạy lại, không sửa code.
- Bản vá kernel không áp được khi lên phiên bản ImmortalWrt mới → kiểm tra trước xem ImmortalWrt đã tự có driver YT921x chưa (khi đó bỏ bản vá trùng); nếu chưa thì chỉ sửa phần xung đột tối thiểu, ghi rõ trong PR.
- Gói bổ sung không tồn tại → báo tên gói, không tự thay bằng gói khác.

## Ngôn ngữ
- Trả lời, mô tả Issue/PR bằng tiếng Việt.
