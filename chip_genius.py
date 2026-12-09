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
        "name": "Phison Electronics",
        "default_tool": "Phison MPALL / Phison ST-Tool / Phison Format & Restore",
        "chips": {
            "2251-07": "Phison MPALL v3.72.0B / v5.03.0A (или ST-Tool v3.71+)",
            "2251-09": "Phison ST-Tool v3.80+ / UPtool v2.093",
            "2251-67": "Phison MPALL v3.63.0C / UPtool v2.070",
            "2251-68": "Phison MPALL v3.72.0B / UPtool v2.092",
            "2251-70": "Phison ST-Tool v3.78+ / Phison Format & Restore v3.21",
            "2307": "Phison ST-Tool v3.71 / Phison MPALL v5.03.0A",
            "2309": "Phison ST-Tool v3.81+ / Phison Format & Restore",
        },
    },
    "090C": {
        "name": "Silicon Motion (SMI)",
        "default_tool": "SMI MPTool / Dyna Mass Storage Production Tool",
        "chips": {
            "SM3255": "SMI MPTool V2.03.58 / V2.5.27",
            "SM3257": "SMI MPTool V2.5.42 / V2.5.54 (Star_SM3257ENAA/ENLT)",
            "SM3267": "SMI MPTool V2.5.62+ / Dyna MPTool",
            "SM3268": "SMI MPTool Q0118 / S0418+",
            "SM3281": "SMI MPTool U0518 / V1227+",
        },
    },
    "058F": {
        "name": "Alcor Micro",
        "default_tool": "AlcorMP (14.x / 17.x / 19.x) / AlcorDSMP",
        "chips": {
            "AU6989": "AlcorMP UFD v14.08.12 / v16.11.01",
            "AU6998": "AlcorMP UFD v15.09.15 / AlcorDSMP",
        },
    },
    "1F75": {
        "name": "Innostor Technology",
        "default_tool": "Innostor MPTool (903 / 916 / 917 / 918)",
        "chips": {},
    },
    "1E3D": {
        "name": "Chipsbank Microelectronics",
        "default_tool": "Chipsbank APTool / CBM209X UMPTool",
        "chips": {},
    },
    "0BDA": {
        "name": "Realtek (USB-NVMe/SATA Bridge)",
        "default_tool": "Realtek UMPtool / RTL9210 Firmware Updater",
        "chips": {},
    },
    "152D": {
        "name": "JMicron (USB-NVMe/SATA Bridge)",
        "default_tool": "JMicron JMS583/JMS578 FW Update Tool",
        "chips": {},
    },
    "174C": {
        "name": "ASMedia (USB-NVMe Bridge)",
        "default_tool": "ASMedia ASM2362/ASM2364 MPTool",
        "chips": {},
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
        "058F:1234": "Alcor Flash Disk (Boot/ISP Mode)",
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
    return ctypes.windll.shell32.IsUserAnAdmin()
  except Exception:
    return False


def send_raw_cdb(handle, cdb_bytes, transfer_len=512, timeout=5):
  kernel32 = ctypes.windll.kernel32
  data_buffer = ctypes.create_string_buffer(transfer_len)

  sptwb = SCSI_PASS_THROUGH_DIRECT_WITH_BUFFER()
  sptwb.spt.Length = ctypes.sizeof(SCSI_PASS_THROUGH_DIRECT)
  sptwb.spt.CdbLength = len(cdb_bytes)
  sptwb.spt.SenseInfoLength = 32
  sptwb.spt.DataIn = SCSI_IOCTL_DATA_IN
  sptwb.spt.DataTransferLength = transfer_len
  sptwb.spt.TimeOutValue = timeout
  sptwb.spt.DataBuffer = ctypes.addressof(data_buffer)
  sptwb.spt.SenseInfoOffset = (
      SCSI_PASS_THROUGH_DIRECT_WITH_BUFFER.ucSenseBuf.offset
  )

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
  return {
      "fid_hex": fid_hex,
      "maker": maker_name,
      "cell_type": cell_str,
  }


def recommend_mptool(vid, detected_chip_str):
  vendor_entry = MPTOOLS_DB.get(vid)
  if not vendor_entry:
    return "Определите контроллер по VID/PID на сайте usbdev.ru или flashboot.ru"

  chip_upper = (detected_chip_str or "").upper()
  for chip_key, tool_name in vendor_entry.get("chips", {}).items():
    if chip_key in chip_upper:
      return tool_name

  return vendor_entry["default_tool"]


def query_lowlevel_device(physical_drive_path, vid, pid, nand_db):
  if not physical_drive_path:
    return {
        "error": "Физический диск не привязан (возможно, это не накопитель)."
    }

  kernel32 = ctypes.windll.kernel32
  kernel32.CreateFileW.restype = wintypes.HANDLE

  handle = kernel32.CreateFileW(
      physical_drive_path,
      GENERIC_READ | GENERIC_WRITE,
      FILE_SHARE_READ | FILE_SHARE_WRITE,
      None,
      OPEN_EXISTING,
      0,
      None,
  )

  if handle == INVALID_HANDLE_VALUE or handle == 0xFFFFFFFFFFFFFFFF:
    return {
        "error": f"Нет доступа к {physical_drive_path} (Код: {ctypes.GetLastError()}). Запустите от имени Администратора."
    }

  try:
    inq_raw = send_raw_cdb(handle, [0x12, 0x00, 0x00, 0x00, 96, 0x00], 96)
    if not inq_raw:
      return {"error": "Контроллер не ответил на стандартный SCSI INQUIRY."}

    removable = bool((inq_raw[1] >> 7) & 1)
    scsi_version = inq_raw[2]
    vendor_id = inq_raw[8:16].decode("ascii", errors="replace").strip()
    product_id = inq_raw[16:32].decode("ascii", errors="replace").strip()
    product_rev = inq_raw[32:36].decode("ascii", errors="replace").strip()
    vs_bytes = inq_raw[36:56]

    result = {
        "scsi_vendor": vendor_id,
        "scsi_product": product_id,
        "scsi_rev": product_rev,
        "removable": "Да (Removable)" if removable else "Нет (Fixed / Bridge)",
        "scsi_version": f"SPC-{scsi_version}",
        "vendor_specific_ascii": "".join(
            chr(b) if 32 <= b <= 126 else "." for b in vs_bytes
        ),
        "vendor_specific_hex": " ".join(f"{b:02X}" for b in vs_bytes[:16]),
        "detected_controller": None,
        "flash_info": None,
        "vendor_probe": None,
    }

    if vid == "13FE" or "PHISON" in vendor_id.upper():
      phison_raw = send_raw_cdb(
          handle, [0x06, 0x05, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x01], 512
      )
      if phison_raw:
        chip_id_word = (
            (phison_raw[0x90] << 8) | phison_raw[0x91]
            if len(phison_raw) > 0x92
            else 0
        )
        chip_ascii_search = re.search(
            rb"(PS2251-[0-9A-Z]{2}|2251-[0-9A-Z]{2}|230[0-9])", phison_raw
        )

        if chip_ascii_search:
          ctrl_name = chip_ascii_search.group(1).decode("ascii")
          if not ctrl_name.startswith("PS"):
            ctrl_name = "PS" + ctrl_name
        elif chip_id_word != 0:
