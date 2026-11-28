#!/usr/bin/env python3
"""Bo ban ghi qmi-board-id=255 khoi board-2.bin (ath11k).

Nhanh main can ban ghi 255 vi ImmortalWrt khong co ban va ath11k 210 (doc
board_id tu DT). Cay zcop master co 210/211 nen firmware nhan dung 35/96 tu
DT -> ban ghi 255 thua. Du lieu BDF (zcop) giu nguyen tung byte.

Cach dung: board2-strip-255.py <vao> <ra>
"""
import struct
import sys

MAGIC = b"QCA-ATH11K-BOARD\0"


def pad4(n):
    return (n + 3) & ~3


def main():
    src, dst = sys.argv[1], sys.argv[2]
    buf = open(src, "rb").read()
    if not buf.startswith(MAGIC):
        sys.exit(f"LOI: {src} khong phai board-2.bin")
    head = pad4(len(MAGIC))
    out = bytearray(buf[:head])
    off, kept, dropped = head, [], []
    while off < len(buf):
        ie_id, ie_len = struct.unpack_from("<II", buf, off)
        body = buf[off + 8: off + 8 + ie_len]
        total = 8 + pad4(ie_len)
        names = []
        if ie_id == 0:  # ATH11K_BD_IE_BOARD
            o = 0
            while o < len(body):
                sid, slen = struct.unpack_from("<II", body, o)
                if sid == 0:  # ATH11K_BD_IE_BOARD_NAME
                    names.append(body[o + 8: o + 8 + slen].decode())
                o += 8 + pad4(slen)
        if any("qmi-board-id=255" in n for n in names):
            dropped += names
        else:
            kept += names
            out += buf[off: off + total]
        off += total
    if not dropped:
        sys.exit(f"LOI: {src} khong co ban ghi qmi-board-id=255")
    if not kept:
        sys.exit("LOI: khong con ban ghi nao")
    open(dst, "wb").write(out)
    print(f"{src}: giu {kept}, bo {dropped}")


if __name__ == "__main__":
    main()
