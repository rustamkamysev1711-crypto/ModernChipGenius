import ctypes
from ctypes import wintypes
import json
import os
import re
import sys
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, scrolledtext, ttk
import urllib.request
import wmi

try:
    ctypes.windll.shcore.SetProcessDpiAwareness(1)
except Exception:
    pass


def get_app_dir():
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))


DB_FILENAME = os.path.join(get_app_dir(), "usb_ids.json")
USB_IDS_URL = "http://linux-usb.org"

MPTOOLS_DB = {
    "13FE": {
        "default": "Phison MPALL / Phison ST-Tool / Phison Format & Restore",
        "2251-07": "Phison MPALL v3.72.0B / v5.03.0A (или ST-Tool v3.71+)",
        "2251-09": "Phison ST-Tool v3.80+ / UPtool v2.093",
        "2251-67": "Phison MPALL v3.63.0C / UPtool v2.070",
        "2251-68": "Phison MPALL v3.72.0B / UPtool v2.092",
        "2251-70": "Phison ST-Tool v3.78+ / Phison Format & Restore v3.21",
        "2307": "Phison ST-Tool v3.71 / Phison MPALL v5.03.0A",
        "2309": "Phison ST-Tool v3.81+ / Phison Format & Restore",
    },
    "090C": {
        "default": "SMI MPTool / Dyna Mass Storage Production Tool",
        "SM3255": "SMI MPTool V2.03.58 / V2.5.27",
        "SM3257": "SMI MPTool V2.5.42 / V2.5.54 (Star_SM3257ENAA/ENLT)",
        "SM3267": "SMI MPTool V2.5.62+ / Dyna MPTool",
        "SM3268": "SMI MPTool Q0118 / S0418+",
        "SM3281": "SMI MPTool U0518 / V1227+",
    },
    "058F": {
        "default": "AlcorMP (14.x / 17.x / 19.x) / AlcorDSMP",
    },
    "1F75": {
        "default": "Innostor MPTool (903 / 916 / 917 / 918)",
    },
    "1E3D": {
        "default": "Chipsbank APTool / CBM209X UMPTool",
    },
    "0BDA": {
        "default": "Realtek UMPtool / RTL9210 Firmware Updater",
    },
    "152D": {
        "default": "JMicron JMS583/JMS578 FW Update Tool",
    },
    "174C": {
        "default": "ASMedia ASM2362/ASM2364 MPTool",
    },
}

DEFAULT_DATABASE = {
    "vendors": {
        "058F": "Alcor Micro Corp.",
        "090C": "Silicon Motion, Inc. (SMI)",
        "13FE": "Phison Electronics Corp.",
        "0951": "Kingston Technology",
        "0781": "SanDisk Corp.",
        "048D": "Integrated Technology Express, Inc. (ITE)",
        "152D": "JMicron Technology Corp.",
        "0BDA": "Realtek Semiconductor Corp.",
        "174C": "ASMedia Technology Inc.",
        "1F75": "Innostor Technology Corporation",
        "1E3D": "Chipsbank Microelectronics Co., Ltd",
    },
    "controllers": {
        "13FE:5200": "Phison PS2251-67 / PS2251-68 / PS2251-07",
        "13FE:5500": "Phison PS2251-07 / PS2251-09 (USB 3.0)",
        "13FE:6300": "Phison PS2251-17 / PS2317 (USB 3.2)",
        "13FE:3E00": "Phison PS2251-61 / PS2251-67",
        "13FE:4100": "Phison PS2251-67 / PS2251-68",
        "090C:1000": "Silicon Motion SM3257 / SM3267 / SM3281",
        "090C:3000": "Silicon Motion SM3255AA / SM3257ENLT (ISP/Boot Mode)",
        "058F:6387": "Alcor AU6989SN / AU6998SN",
        "0BDA:9210": "Realtek RTL9210 / RTL9210B (USB 3.2 to NVMe/SATA Bridge)",
        "152D:0583": "JMicron JMS583 (USB 3.1 Gen2 to NVMe Bridge)",
        "174C:2362": "ASMedia ASM2362 (USB 3.1 Gen2 to NVMe Bridge)",
    },
    "nand_vendors": {
        "98": "Kioxia (Toshiba)",
        "45": "SanDisk / Western Digital",
        "2C": "Micron Technology",
        "89": "Intel",
        "AD": "SK Hynix",
        "EC": "Samsung",
        "9B": "YMTC (Yangtze Memory)",
        "01": "Spansion / Cypress",
        "C2": "Macronix",
    },
}

GENERIC_READ = 0x80000000
GENERIC_WRITE = 0x40000000
FILE_SHARE_READ = 0x00000001
FILE_SHARE_WRITE = 0x00000002
OPEN_EXISTING = 3
INVALID_HANDLE_VALUE = -1
IOCTL_SCSI_PASS_THROUGH_DIRECT = 0x4D014
SCSI_IOCTL_DATA_IN = 1


class SCSI_PASS_THROUGH_DIRECT(ctypes.Structure):
    _fields_ = [
        ("Length", wintypes.USHORT),
        ("ScsiStatus", ctypes.c_ubyte),
        ("PathId", ctypes.c_ubyte),
        ("TargetId", ctypes.c_ubyte),
        ("Lun", ctypes.c_ubyte),
        ("CdbLength", ctypes.c_ubyte),
        ("SenseInfoLength", ctypes.c_ubyte),
        ("DataIn", ctypes.c_ubyte),
        ("DataTransferLength", wintypes.ULONG),
        ("TimeOutValue", wintypes.ULONG),
        ("DataBuffer", ctypes.c_void_p),
        ("SenseInfoOffset", wintypes.ULONG),
        ("Cdb", ctypes.c_ubyte * 16),
    ]


class SCSI_PASS_THROUGH_DIRECT_WITH_BUFFER(ctypes.Structure):
    _fields_ = [
        ("spt", SCSI_PASS_THROUGH_DIRECT),
        ("Filler", wintypes.ULONG),
        ("ucSenseBuf", ctypes.c_ubyte * 32),
    ]


def is_admin():
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return False


def send_raw_cdb(handle, cdb_bytes, transfer_len=512):
    kernel32 = ctypes.windll.kernel32
    data_buffer = ctypes.create_string_buffer(transfer_len)
    sptwb = SCSI_PASS_THROUGH_DIRECT_WITH_BUFFER()
    sptwb.spt.Length = ctypes.sizeof(SCSI_PASS_THROUGH_DIRECT)
    sptwb.spt.CdbLength = len(cdb_bytes)
    sptwb.spt.SenseInfoLength = 32
    sptwb.spt.DataIn = SCSI_IOCTL_DATA_IN
    sptwb.spt.DataTransferLength = transfer_len
    sptwb.spt.TimeOutValue = 5
    sptwb.spt.DataBuffer = ctypes.addressof(data_buffer)
    sptwb.spt.SenseInfoOffset = SCSI_PASS_THROUGH_DIRECT_WITH_BUFFER.ucSenseBuf.offset

    for i, b in enumerate(cdb_bytes[:16]):
        sptwb.spt.Cdb[i] = b

    bytes_returned = wintypes.DWORD(0)
    status = kernel32.DeviceIoControl(
        handle,
        IOCTL_SCSI_PASS_THROUGH_DIRECT,
        ctypes.byref(sptwb),
        ctypes.sizeof(sptwb),
        ctypes.byref(sptwb),
        ctypes.sizeof(sptwb),
        ctypes.byref(bytes_returned),
        None,
    )
    if not status or sptwb.spt.ScsiStatus != 0:
        return None
    return data_buffer.raw


def decode_flash_id(fid_bytes, nand_db):
    if not fid_bytes or all(b == 0x00 or b == 0xFF for b in fid_bytes[:4]):
        return None
    maker_hex = f"{fid_bytes[0]:02X}"
    maker_name = nand_db.get(maker_hex, f"Unknown ({maker_hex}h)")
    cell_byte = fid_bytes[2] if len(fid_bytes) > 2 else 0
    cell_bits = (cell_byte >> 2) & 0x03
    cell_types = {0: "SLC", 1: "MLC", 2: "TLC (3D/2D)", 3: "QLC / 3D NAND"}
    cell_str = cell_types.get(cell_bits, "NAND")
    fid_hex = " ".join(f"{b:02X}" for b in fid_bytes[:6])
    return {"fid_hex": fid_hex, "maker": maker_name, "cell_type": cell_str}


def recommend_mptool(vid, chip_str):
    entry = MPTOOLS_DB.get(vid)
    if not entry:
        return "Ищите утилиту по VID/PID на usbdev.ru или flashboot.ru"
    upper_chip = (chip_str or "").upper()
    for k, v in entry.items():
        if k != "default" and k in upper_chip:
            return v
    return entry["default"]


def query_lowlevel(drive_path, vid, nand_db):
    if not drive_path:
        return {"error": "Диск не привязан."}
    if not is_admin():
        return {"error": "Запустите программу от имени Администратора для чтения Flash ID и памяти NAND."}
    kernel32 = ctypes.windll.kernel32
    kernel32.CreateFileW.restype = wintypes.HANDLE
    handle = kernel32.CreateFileW(
        drive_path,
        GENERIC_READ | GENERIC_WRITE,
        FILE_SHARE_READ | FILE_SHARE_WRITE,
        None,
        OPEN_EXISTING,
        0,
        None,
    )
    if handle == INVALID_HANDLE_VALUE or handle == 0xFFFFFFFFFFFFFFFF:
        return {"error": f"Нет доступа к {drive_path} (Код: {ctypes.GetLastError()})."}
    try:
        inq = send_raw_cdb(handle, [0x12, 0x00, 0x00, 0x00, 96, 0x00], 96)
        if not inq:
            return {"error": "Устройство не ответило на SCSI INQUIRY."}
        v_id = inq[8:16].decode("ascii", errors="replace").strip()
        p_id = inq[16:32].decode("ascii", errors="replace").strip()
        p_rev = inq[32:36].decode("ascii", errors="replace").strip()
        vs_bytes = inq[36:56]
        res = {
            "scsi_vendor": v_id,
            "scsi_product": p_id,
            "scsi_rev": p_rev,
            "vs_ascii": "".join(chr(b) if 32 <= b <= 126 else "." for b in vs_bytes),
            "chip": None,
            "flash": None,
            "fw": None,
            "dump": None,
        }
        if vid == "13FE" or "PHISON" in v_id.upper():
            raw = send_raw_cdb(handle, [0x06, 0x05, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x01], 512)
            if raw:
                m = re.search(rb"(PS2251-[0-9A-Z]{2}|2251-[0-9A-Z]{2}|230[0-9])", raw)
                chip_name = m.group(1).decode("ascii") if m else f"Phison (Rev: {p_rev})"
                if not chip_name.startswith("PS") and chip_name.startswith("22"):
                    chip_name = "PS" + chip_name
                mode = "Boot Mode" if (len(raw) > 0xA0 and raw[0xA0] in (0x01, 0xA5)) else "Normal Mode"
                res["chip"] = f"{chip_name} [{mode}]"
                res["flash"] = decode_flash_id(raw[0:8], nand_db) or decode_flash_id(raw[0x10:0x18], nand_db)
                res["fw"] = f"{raw[0x94]:02X}.{raw[0x95]:02X}.{raw[0x96]:02X}" if len(raw) > 0x96 else p_rev
                res["dump"] = " ".join(f"{b:02X}" for b in raw[:32])
        elif vid == "090C":
            raw = send_raw_cdb(handle, [0xF0, 0x20, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x01], 512)
            if raw:
                m = re.search(rb"(SM32[0-9A-Z]{2,6})", raw)
                res["chip"] = m.group(1).decode("ascii") if m else f"SMI (Rev: {p_rev})"
                res["flash"] = decode_flash_id(raw[0:8], nand_db)
                res["dump"] = " ".join(f"{b:02X}" for b in raw[:32])
        elif vid == "058F":
            raw = send_raw_cdb(handle, [0x06, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x01, 0x00, 0x00, 0x00], 512)
            if raw:
                res["chip"] = f"Alcor AU6989/AU6998 (Rev: {p_rev})"
                res["flash"] = decode_flash_id(raw[0:8], nand_db)
                res["dump"] = " ".join(f"{b:02X}" for b in raw[:32])
        return res
    finally:
