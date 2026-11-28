#!/usr/bin/env python3
"""
Them WF810DF (thuong + NSS) vao cay zcop/immortalwrt master (kernel 6.18).

Cach dung:  python3 nss/scripts/add-device-nss.py <thu-muc-cay-zcop>

- Chep nss/device/ vao cay nguon (DTS + ban va driver switch enhanced).
- Sua cac file chung bang cach CHEN them, khong ghi de ca file.
- Chay lai nhieu lan van an toan.
- Khong tim thay moc de chen thi DUNG NGAY (exit 1).
"""
import os
import re
import shutil
import sys

BOARDS = ["fpt,ax3000cv2", "fpt,wf810df"]      # board_name co the la 1 trong 2
CASE = "|\\\n\t".join(BOARDS)
NSS_SYM = "TARGET_qualcommax_ipq50xx_DEVICE_wf810df_nss"


def die(msg):
    print(f"LOI: {msg}")
    sys.exit(1)


def read(path):
    if not os.path.isfile(path):
        die(f"khong thay file {path}")
    with open(path) as f:
        return f.read()


def write(path, text):
    with open(path, "w") as f:
        f.write(text)


def replace_once(path, t, old, new, what):
    if t.count(old) != 1:
        die(f"{path}: moc '{what}' xuat hien {t.count(old)} lan (can dung 1)")
    return t.replace(old, new, 1)


def main():
    if len(sys.argv) != 2:
        die("can 1 tham so: thu muc cay zcop/immortalwrt")
    src = os.path.abspath(sys.argv[1])
    nss = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    q = os.path.join(src, "target/linux/qualcommax")

    # 0. Cay dung loai: kernel 6.18 + driver YT921x enhanced + nss-dp ipq5018
    for need in ("target/linux/qualcommax/config-6.18",
                 "target/linux/generic/files/drivers/net/dsa/yt921x_chip.c",
                 "target/linux/qualcommax/dts/ipq5018-cr881x-nss.dts",
                 "package/kernel/qca-nss-dp/src/nss_dp_ipq5018.c",
                 "package/kernel/mac80211/patches/ath11k/"
                 "210-wifi-ath11k-support-reading-board-id-from-devicetree.patch"):
        if not os.path.exists(os.path.join(src, need)):
            die(f"cay nguon thieu {need} - khong phai zcop master?")

    # 1. Chep DTS + ban va
    dev = os.path.join(nss, "device")
    for root, _, files in os.walk(dev):
        for name in files:
            s = os.path.join(root, name)
            d = os.path.join(src, os.path.relpath(s, dev))
            os.makedirs(os.path.dirname(d), exist_ok=True)
            shutil.copy2(s, d)
            print(f"chep  {os.path.relpath(d, src)}")

    # 2. Khai bao image. Board data Wi-Fi nam o files/ nen khong dung ipq-wifi.
    #    SUPPORTED_DEVICES gom ca ma cu de sysupgrade tu ban main/michioxd khong
    #    bi tu choi (CHUA KIEM CHUNG sysupgrade cho ban NSS).
    p = os.path.join(q, "image/ipq50xx.mk")
    t = read(p)
    if "define Device/wf810df\n" not in t:
        for need in ("define Device/FitImage", "define Device/UbiFit"):
            if need not in read(os.path.join(q, "image/Makefile")):
                die(f"image/Makefile thieu {need}")
        sup = "wf810df fpt,wf810df fpt_ax3000cv2 fpt,ax3000cv2 actiontec,wf810df"
        t = t.rstrip("\n") + f"""

define Device/wf810df
	$(call Device/FitImage)
	$(call Device/UbiFit)
	DEVICE_DTS := ipq5018-wf810df
	DEVICE_DTS_CONFIG := config@mp03.3-c3
	DEVICE_MODEL := WF810DF
	SUPPORTED_DEVICES := {sup}
	SOC := ipq5018
	BLOCKSIZE := 128k
	PAGESIZE := 2048
	NAND_SIZE := 256m
	UBINIZE_OPTS := -E 5
	DEVICE_PACKAGES := ath11k-firmware-ipq5018-qcn6122 \\
		-ath11k-firmware-ipq5018 kmod-dsa-yt921x
endef
TARGET_DEVICES += wf810df

define Device/wf810df_nss
	$(call Device/wf810df)
	DEVICE_VARIANT := NSS
	DEVICE_DTS := ipq5018-wf810df-nss
	SUPPORTED_DEVICES := {sup}
	DEVICE_PACKAGES += kmod-qca-nss-dp kmod-qca-nss-drv \\
		kmod-qca-nss-ecm kmod-qca-mcs kmod-qca-nss-drv-pppoe kmod-qca-nss-qinq \\
		nss-firmware-ipq50xx
endef
TARGET_DEVICES += wf810df_nss
"""
        write(p, t)
        print("sua   image/ipq50xx.mk")

    # 3. Cong mang: lan1-3 (qua switch, conduit eth1) + wan (GMAC0 rieng)
    b = os.path.join(q, "ipq50xx/base-files")
    p = os.path.join(b, "etc/board.d/02_network")
    t = read(p)
    if BOARDS[0] not in t:
        m = re.search(r"^\tesac\n\}", t, flags=re.M)
        if not m:
            die(f"{p}: khong tim thay moc esac")
        block = f'\t{CASE})\n\t\tucidef_set_interfaces_lan_wan "lan1 lan2 lan3" "wan"\n\t\t;;\n'
        t = t[: m.start()] + block + t[m.start():]
        write(p, t)
        print("sua   board.d/02_network")

    # 4. Hieu chuan Wi-Fi tu 0:ART: 2.4 GHz 0x1000, 5 GHz 0x26800 (giong main).
    p = os.path.join(b, "etc/hotplug.d/firmware/11-ath11k-caldata")
    t = read(p)
    if BOARDS[0] not in t:
        blocks = {
            r'"ath11k/IPQ5018/hw1\.0/cal-ahb-c000000\.wifi\.bin"\)\n\tcase "\$board" in\n':
                f'\t{CASE})\n\t\tcaldata_extract "0:ART" 0x1000 0x20000\n'
                f'\t\tlabel_mac=$(mtd_get_mac_ascii 0:APPSBLENV ethaddr)\n'
                f'\t\tath11k_patch_mac $label_mac 0\n\t\tath11k_set_macflag\n\t\t;;\n',
            r'"ath11k/QCN6122/hw1\.0/cal-ahb-b00a040\.wifi\.bin"\)\n\tcase "\$board" in\n':
                f'\t{CASE})\n\t\tcaldata_extract "0:ART" 0x26800 0x20000\n'
                f'\t\tlabel_mac=$(mtd_get_mac_ascii 0:APPSBLENV ethaddr)\n'
                f'\t\tath11k_patch_mac $(macaddr_add $label_mac 2) 0\n\t\tath11k_set_macflag\n\t\t;;\n',
        }
        for anchor, block in blocks.items():
            m = re.search(anchor, t)
            if not m:
                die(f"{p}: khong tim thay moc {anchor}")
            t = t[: m.end()] + block + t[m.end():]
        write(p, t)
        print("sua   hotplug.d/firmware/11-ath11k-caldata")

    # 5. sysupgrade: dung chung kieu voi zyxel,scr50axe (UBI "rootfs")
    p = os.path.join(b, "lib/upgrade/platform.sh")
    t = read(p)
    if BOARDS[0] not in t:
        t = replace_once(p, t, "\tzyxel,scr50axe)\n\t\tCI_UBIPART=\"rootfs\"",
                         f"\tzyxel,scr50axe|\\\n\t{CASE})\n\t\tCI_UBIPART=\"rootfs\"",
                         "zyxel,scr50axe")
        write(p, t)
        print("sua   lib/upgrade/platform.sh")

    # 6. fw_printenv/fw_setenv: 0:APPSBLENV, 0x40000, sector 0x20000
    p = os.path.join(src, "package/boot/uboot-tools/uboot-envtools/files/qualcommax_ipq50xx")
    t = read(p)
    if BOARDS[0] not in t:
        t = replace_once(p, t, "glinet,gl-b3000|\\\n",
                         "|\\\n".join(BOARDS) + "|\\\nglinet,gl-b3000|\\\n",
                         "glinet,gl-b3000")
        write(p, t)
        print("sua   uboot-envtools/qualcommax_ipq50xx")

    # 7. QinQ cho YT921x (NSS can de biet goi den tu cong LAN nao): menu chi
    #    mo cho CR881x -> mo them cho wf810df_nss, mac dinh bat.
    p = os.path.join(src, "package/kernel/linux/modules/netdevices.mk")
    t = read(p)
    if NSS_SYM not in t:
        old = ("      depends on TARGET_qualcommax_ipq50xx_DEVICE_xiaomi_cr881x || "
               "TARGET_qualcommax_ipq50xx_DEVICE_xiaomi_cr881x_nss\n")
        if t.count(old) != 2:
            die(f"{p}: menu DSA_YT921X_EXPERIMENTAL_* da doi, can xem lai")
        t = t.replace(old, old.rstrip("\n") + f" || {NSS_SYM}\n")
        old = "      default y if TARGET_qualcommax_ipq50xx_DEVICE_xiaomi_cr881x_nss\n"
        t = replace_once(p, t, old, old + f"      default y if {NSS_SYM}\n",
                         "default y cr881x_nss")
        write(p, t)
        print("sua   netdevices.mk (QinQ YT921x cho wf810df_nss)")

    # 8. qca-ssdk "no hardware": ban va 0016 cua zcop chi nhan xiaomi,cr881x.
    #    Thieu buoc nay, SSDK se dung toi phan cung khong con thuoc no -> treo.
    p = os.path.join(src, "package/kernel/qca-ssdk/patches/"
                     "0016-cr881x-native-upstream-hardware-ownership.patch")
    t = read(p)
    if "fpt,wf810df" not in t:
        old = '+\tif (of_machine_is_compatible("xiaomi,cr881x") &&\n'
        new = ('+\tif ((of_machine_is_compatible("xiaomi,cr881x") ||\n'
               '+\t     of_machine_is_compatible("fpt,wf810df") ||\n'
               '+\t     of_machine_is_compatible("fpt,ax3000cv2")) &&\n')
        t = replace_once(p, t, old, new, "of_machine_is_compatible cr881x")
        # Hunk dai them 2 dong
        t = replace_once(p, t, "@@ -2446,6 +2448,15 @@", "@@ -2446,6 +2448,17 @@",
                         "hunk regi_init")
        hunks = re.findall(r"^@@ -(\d+),(\d+) \+(\d+),(\d+) @@", t, flags=re.M)
        # Cac hunk sau hunk regi_init: dich them 2 dong o phia moi
        out, seen = [], False
        for line in t.split("\n"):
            m = re.match(r"^@@ -(\d+),(\d+) \+(\d+),(\d+) @@(.*)$", line)
            if m:
                if seen:
                    line = (f"@@ -{m.group(1)},{m.group(2)} "
                            f"+{int(m.group(3)) + 2},{m.group(4)} @@{m.group(5)}")
                if m.group(1) == "2446":
                    seen = True
            out.append(line)
        write(p, "\n".join(out))
        print(f"sua   qca-ssdk 0016 (nhan fpt,wf810df; {len(hunks)} hunk)")

    print("XONG: da them WF810DF (thuong + NSS) vao", src)


if __name__ == "__main__":
    main()
