# Quy tắc dự án wf810df-fw

## Mục tiêu
- Firmware **ImmortalWrt biên dịch từ mã nguồn chính hãng** cho **WF810DF bản CV2 (vỏ vuông)** — Qualcomm IPQ5018 + QCN6102, switch Motorcomm YT9215S.
- Không dùng cho CV1 (vỏ tròn, khác PHY).
- Nền thiết bị lấy từ **`zcop/immortalwrt` nhánh `wf810df-25.12`** (LAN và Wi-Fi đã bring-up, xác nhận trên thread VOZ). Không fork nguyên cây nguồn.
- NSS: **đã có hướng làm** (cập nhật 28/11/2026, ghi chú cũ "chỉ có ở QSDK 5.4" đã lỗi thời). zcop/immortalwrt master (`61c3505`, release `v26-ipq50xx-20261127-nss-beta-r6`) chạy NSS trên kernel 6.18.60, firmware 12.2, kiểm chứng trên Xiaomi CR881x (IPQ5018 + YT9215S) và Redmi AX3000. Làm ở **nhánh `nss`** (xem mục *Nhánh nss* bên dưới); `main` vẫn không có NSS.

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

## Nhánh `nss` (thử nghiệm, 28/11/2026) — KHÔNG merge vào `main`
- Build từ **cây zcop/immortalwrt master ghim commit** (`zcop_ref`, mặc định `61c3505670f6e0c48ca8fd1a00026744617f6aa6`), không phải tag ImmortalWrt. Workflow riêng `.github/workflows/build-wf810df-nss.yml`, chỉ chạy trên nhánh `nss` (kích hoạt bằng commit sửa `nss/BUILD_TRIGGER`, vì nút Run workflow chỉ có cho workflow trên `main`), ra **pre-release** `wf810df-nss-*`. Không dùng Pages, không đụng kho kmod của `main`.
- Toàn bộ phần riêng nằm trong `nss/`: `device/` (DTS `ipq5018-wf810df.dts` bản kernel 6.18 + `ipq5018-wf810df-nss.dts`, bản vá `hack-6.18/990`, `991`), `scripts/add-device-nss.py`, `scripts/board2-strip-255.py`, `config/wf810df-nss.seed`, `files/` (board-2.bin không có bản ghi 255), `README.md`. `files/` gốc vẫn được chép trước rồi `nss/files/` ghi đè.
- Thiết bị `wf810df_nss` (và `wf810df` thường, chỉ để DTS NSS `#include`). `SUPPORTED_DEVICES` giữ đủ mã cũ để sysupgrade từ `main` không bị từ chối — **sysupgrade/factory CHƯA KIỂM CHỨNG**, sản phẩm chính là initramfs.
- Sơ đồ phần cứng (khác CR881x — **không chép nguyên DTS CR881x**): GMAC0 → GE PHY → thẳng cổng WAN; GMAC1 → UNIPHY0 → port 8 YT9215S (2500base-x, conduit duy nhất) → lan1–3. Không `reset-gpios` cho mdio1, không `dac-preset`, không ghi đè `/memory` (U-Boot đặt 512 MiB).
- **Hồ sơ bộ nhớ theo RAM 512 MiB**: `NSS_MEM_PROFILE_MEDIUM`, `ATH11K_MEM_PROFILE_512M`, không `ATH11K_NSS_MEM_PROFILE_256M`/`SMALLBUFFERS`; vùng NSS 16 MiB @ 0x40000000; `coherent_pool=2M`. Bước 7 chặn nếu lỡ chọn hồ sơ 256 MiB của CR881x.
- Driver switch là bản "enhanced" của zcop (`motorcomm,yt9215-enhanced`, `yt921x_driver.ko`), không phải backport 830 của `main`.
  - `990`: tuỳ chọn DT `motorcomm,skip-hw-reset` cho driver enhanced (giữ quy tắc không reset cứng).
  - `992`: khi có `skip-hw-reset`, khối ACL QinQ có thể đã bật sẵn → xoá rồi chạy tiếp (b1 trên máy thật lỗi `-16`, mất lan1–3, 07/12/2026). Bước 10 kiểm tra 992.
  - `991`: mở QinQ (NSS cần để biết gói từ cổng LAN nào) cho sơ đồ 1 conduit WF810DF; bản gốc chỉ nhận 2 conduit CR881x. **Chưa kiểm chứng.**
  - `add-device-nss.py` mở menu `DSA_YT921X_EXPERIMENTAL_QINQ` cho `wf810df_nss` và sửa bản vá qca-ssdk `0016` để chế độ `qcom,ssdk-no-hardware` nhận `fpt,wf810df`/`fpt,ax3000cv2`.
- `board-2.bin` **không có** bản ghi `qmi-board-id=255` (cây zcop có bản vá ath11k 210/211 đọc board_id từ DT); BDF zcop giữ nguyên. Quy tắc 255 ở trên chỉ áp dụng cho `main`.
- **Không đồng bộ vermagic** được với ImmortalWrt chính hãng → các quy tắc vermagic/kho kmod/`CONFIG_ALL_KMODS` ở trên **không áp dụng** cho nhánh này; mọi gói cần kmod (tailscale/kmod-tun, wireguard, sqm/cake, …) phải nằm trong `nss/config/wf810df-nss.seed`.
- Bước 10 của workflow NSS (DTB đúng máy + NSS + skip-hw-reset + không dac-preset, bản vá 990/991 có trong kernel, `experimental_qinq=1`, `nss_offload=1`, qca-ssdk nhận WF810DF, board-2.bin 35/96 không có 255, metadata sysupgrade) **không được nới lỏng**.
- Chỉ đưa gì từ nhánh này sang `main` khi đã chạy initramfs trên máy vọc: NSS lên, 3 LAN lên link, Wi-Fi 5 GHz STA chạy, đo được RAM trống và tốc độ.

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
