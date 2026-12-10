# -*- coding: utf-8 -*-
"""FocusExtractor GUI - portable Windows Spotlight wallpaper exporter.
Build: pyinstaller --onefile --windowed --name FocusExtractor FocusExtractorGUI.py
"""
import os
import re
import sys
import csv
import json
import time
import shutil
import hashlib
import tempfile
import datetime
import threading
import queue
import atexit
import ctypes
import webbrowser
import traceback
import urllib.request
import configparser
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext

try:
    from PIL import Image, ImageTk
except Exception:
    Image = None
    ImageTk = None

APP_VERSION = "1.1.2"
DEFAULT_GITHUB_URL = "https://github.com/iGenomed/FocusExtractor"
STATE_VERSION = 1
LANGS = ("zh-CN", "zh-TW", "en")
FONT = "Microsoft YaHei UI"


def T(zh, tw, en):
    return {"zh-CN": zh, "zh-TW": tw, "en": en}


TEXT = {
    "app_title": T("Windows 聚焦壁纸导出器", "Windows 聚焦桌布匯出器", "Windows Spotlight Wallpaper Exporter"),
    "intro": T("导出 Windows 聚焦锁屏壁纸，按分辨率分流；桌面聚焦 / Bing 单独保存。",
               "匯出 Windows 聚焦鎖屏桌布，依解析度分流；桌面聚焦 / Bing 單獨儲存。",
               "Export Spotlight lock-screen images by orientation; Desktop Spotlight / Bing saved separately."),
    "paths": T("路径设置（均可手工指定，留空则自动探测）", "路徑設定（均可手工指定，留空則自動偵測）",
               "Paths (manual override; empty = auto-detect)"),
    "lock_src": T("锁屏聚焦源", "鎖屏聚焦來源", "Lock-screen source"),
    "bing_src": T("桌面聚焦源 / Bing 源", "桌面聚焦來源 / Bing 來源", "Desktop Spotlight / Bing source"),
    "landscape": T("横图输出 Landscape", "橫圖輸出 Landscape", "Landscape output"),
    "portrait": T("竖图输出 Portrait", "豎圖輸出 Portrait", "Portrait output"),
    "bing_dir": T("Bing 输出（单一目录）", "Bing 輸出（單一目錄）", "Bing output (single folder)"),
    "temp_dir": T("临时缓冲（留空=系统临时）", "暫存緩衝（留空=系統暫存）", "Temp buffer (empty = system temp)"),
    "browse": T("浏览", "瀏覽", "Browse"),
    "autodetect": T("自动探测系统路径", "自動偵測系統路徑", "Auto-detect paths"),
    "auto_msg": T("锁屏聚焦源：%s\n桌面聚焦源：%s", "鎖屏聚焦來源：%s\n桌面聚焦來源：%s",
                  "Lock-screen source: %s\nDesktop Spotlight source: %s"),
    "not_found": T("未找到", "未找到", "not found"),
    "options": T("选项", "選項", "Options"),
    "min_w": T("最小宽度", "最小寬度", "Min width"),
    "min_h": T("最小高度", "最小高度", "Min height"),
    "min_kb": T("最小体积 KB", "最小體積 KB", "Min size KB"),
    "date_from": T("日期来源", "日期來源", "Date from"),
    "bing_mode": T("Bing 模式", "Bing 模式", "Bing mode"),
    "market": T("地区", "地區", "Market"),
    "days": T("天数", "天數", "Days"),
    "resolution": T("分辨率", "解析度", "Resolution"),
    "proxy": T("代理", "代理", "Proxy"),
    "retries": T("重试", "重試", "Retries"),
    "timeout": T("超时秒", "逾時秒", "Timeout s"),
    "temp_note": T("临时缓冲运行后强制清理，不留残留", "暫存緩衝執行後強制清理，不留殘留",
                   "Temp buffer is always removed after a run"),
    "proxy_note": T("代理留空=系统设置；direct=不使用代理", "代理留空=系統設定；direct=不使用代理",
                    "Proxy empty = system setting; direct = no proxy"),
    "opt_min_w_desc": T("过滤分辨率：只导出宽度不小于该值的图片（默认 800）。",
                        "篩選解析度：只匯出寬度不小於此值的圖片（預設 800）。",
                        "Resolution filter: keep images at least this wide (default 800)."),
    "opt_min_h_desc": T("过滤分辨率：只导出高度不小于该值的图片（默认 600）。",
                        "篩選解析度：只匯出高度不小於此值的圖片（預設 600）。",
                        "Resolution filter: keep images at least this tall (default 600)."),
    "opt_min_kb_desc": T("过滤体积：小于该大小的图片跳过，用于排除缩略图（默认 100 KB）。",
                         "篩選體積：小於此大小的圖片略過，用於排除縮圖（預設 100 KB）。",
                         "Size filter: skip files smaller than this, to exclude thumbnails (default 100 KB)."),
    "opt_date_from_desc": T("FileTime＝按文件修改日期命名；Today＝按运行当天日期命名。",
                            "FileTime＝依檔案修改日期命名；Today＝依執行當天日期命名。",
                            "FileTime = name by file modified date; Today = name by run date."),
    "opt_bing_mode_desc": T("Local＝只读本机缓存（不联网）；Api＝在线下载；Both＝先本机后在线。",
                            "Local＝只讀本機快取（不連網）；Api＝線上下載；Both＝先本機後線上。",
                            "Local = local cache only (offline); Api = online download; Both = local then online."),
    "opt_market_desc": T("Bing 在线接口地区代码，如 zh-CN、en-US；仅在 Api/Both 模式生效。",
                         "Bing 線上介面地區代碼，如 zh-CN、en-US；僅 Api/Both 模式生效。",
                         "Bing API market code, e.g. zh-CN, en-US; only used in Api/Both mode."),
    "opt_days_desc": T("Bing 在线接口回溯天数，1＝当天；仅在 Api/Both 模式生效。",
                       "Bing 線上介面回溯天數，1＝當天；僅 Api/Both 模式生效。",
                       "Bing API lookback days, 1 = today; only used in Api/Both mode."),
    "opt_resolution_desc": T("Bing 在线下载尺寸：1920x1080 / UHD / 1080x1920；仅在 Api/Both 模式生效。",
                             "Bing 線上下載尺寸：1920x1080 / UHD / 1080x1920；僅 Api/Both 模式生效。",
                             "Bing download size: 1920x1080 / UHD / 1080x1920; only used in Api/Both mode."),
    "opt_proxy_desc": T("留空＝使用系统代理；direct＝直连；也可填 http://127.0.0.1:7890。",
                        "留空＝使用系統代理；direct＝直連；亦可填 http://127.0.0.1:7890。",
                        "Empty = system proxy; direct = no proxy; or an URL such as http://127.0.0.1:7890."),
    "opt_retries_desc": T("网络请求失败时的最大尝试次数（含首次），默认 3。",
                          "網路請求失敗時的最大嘗試次數（含首次），預設 3。",
                          "Maximum attempts per network request, including the first (default 3)."),
    "opt_timeout_desc": T("单次网络请求的超时秒数，默认 20。",
                          "單次網路請求的逾時秒數，預設 20。",
                          "Timeout in seconds for a single network request (default 20)."),
    "btn_dry": T("空跑预览", "空跑預覽", "Dry run"),
    "btn_run": T("开始导出", "開始匯出", "Export"),
    "btn_scan": T("扫描缩略图", "掃描縮略圖", "Scan thumbnails"),
    "btn_save": T("保存配置", "儲存設定", "Save config"),
    "btn_load": T("加载配置", "載入設定", "Load config"),
    "btn_clear": T("清空日志", "清空日誌", "Clear log"),
    "btn_github": T("GitHub 项目页", "GitHub 專案頁", "GitHub page"),
    "btn_open_land": T("打开横图", "開啟橫圖", "Open Landscape"),
    "btn_open_port": T("开启竖图", "開啟豎圖", "Open Portrait"),
    "btn_open_bing": T("打开 Bing", "開啟 Bing", "Open Bing"),
    "btn_all": T("全选", "全選", "Select all"),
    "btn_none": T("全不选", "全不選", "Select none"),
    "preview": T("缩略图预览（点击首列勾选；未勾选的不导出）", "縮略圖預覽（點擊首欄勾選；未勾選的不匯出）",
                 "Thumbnail preview (click first column to check; unchecked items are skipped)"),
    "checked": T("☑", "☑", "[x]"),
    "unchecked": T("☐", "☐", "[ ]"),
    "col_thumb": T("缩略图", "縮略圖", "Thumb"),
    "col_src": T("来源", "來源", "Source"),
    "col_date": T("日期", "日期", "Date"),
    "col_res": T("分辨率", "解析度", "Resolution"),
    "col_target": T("目标文件", "目標檔案", "Target file"),
    "col_state": T("状态", "狀態", "State"),
    "state_new": T("新图", "新圖", "New"),
    "state_dup": T("重复", "重複", "Duplicate"),
    "menu_file": T("文件", "檔案", "File"),
    "menu_view": T("视图", "檢視", "View"),
    "menu_settings": T("设置", "設定", "Settings"),
    "menu_options": T("选项…", "選項…", "Options…"),
    "close": T("关闭", "關閉", "Close"),
    "menu_help": T("帮助", "說明", "Help"),
    "menu_exit": T("退出", "結束", "Exit"),
    "menu_dark": T("深色主题", "深色主題", "Dark theme"),
    "menu_lang": T("语言", "語言", "Language"),
    "menu_about": T("关于", "關於", "About"),
    "menu_github": T("GitHub 项目页", "GitHub 專案頁", "GitHub repository"),
    "menu_open_out": T("打开输出根目录", "開啟輸出根目錄", "Open output folder"),
    "ctx_wallpaper": T("设为桌面壁纸", "設為桌面桌布", "Set as desktop wallpaper"),
    "ctx_open_dir": T("打开所在文件夹", "開啟所在資料夾", "Open containing folder"),
    "ready": T("就绪", "就緒", "Ready"),
    "running": T("运行中", "執行中", "Running"),
    "running_dry": T("运行中（空跑）", "執行中（空跑）", "Running (dry)"),
    "done_dry": T("空跑完成（跳过重复 %d）", "空跑完成（略過重複 %d）", "Dry run done (%d duplicates skipped)"),
    "done": T("导出完成（跳过重复 %d）", "匯出完成（略過重複 %d）", "Export done (%d duplicates skipped)"),
    "error": T("出错", "錯誤", "Error"),
    "log_tab": T("日志", "日誌", "Log"),
    "view_list": T("列表", "清單", "List"),
    "view_thumb": T("缩略图", "縮略圖", "Thumbnails"),
    "log_title": T("FocusExtractor v%s  |  Tab 切换控件，Enter 触发按钮；列表右键可设壁纸。",
                   "FocusExtractor v%s  |  Tab 切換控制項，Enter 觸發按鈕；清單右鍵可設桌布。",
                   "FocusExtractor v%s  |  Tab to navigate, Enter to activate; right-click list to set wallpaper."),
    "log_start": T("[%s] START  lock=%s  bing=%s", "[%s] START  lock=%s  bing=%s", "[%s] START  lock=%s  bing=%s"),
    "log_scan": T("[%s] SCAN %s source=%s files=%d", "[%s] SCAN %s source=%s files=%d", "[%s] SCAN %s source=%s files=%d"),
    "log_missing": T("[%s] SKIP %s source not found", "[%s] SKIP %s source not found", "[%s] SKIP %s source not found"),
    "log_dup": T("[%s] SKIP DUPLICATE %s %s", "[%s] SKIP DUPLICATE %s %s", "[%s] SKIP DUPLICATE %s %s"),
    "log_write": T("[%s] WRITE %s %s", "[%s] WRITE %s %s", "[%s] WRITE %s %s"),
    "log_square": T("[%s] SKIP square %s", "[%s] SKIP square %s", "[%s] SKIP square %s"),
    "log_fail": T("[%s] FAIL %s : %s", "[%s] FAIL %s : %s", "[%s] FAIL %s : %s"),
    "log_done": T("[%s] DONE scanned=%d written=%d duplicate=%d rejected=%d failed=%d",
                  "[%s] DONE scanned=%d written=%d duplicate=%d rejected=%d failed=%d",
                  "[%s] DONE scanned=%d written=%d duplicate=%d rejected=%d failed=%d"),
    "log_index": T("[%s] INDEX %s entries=%d (persistent state)", "[%s] INDEX %s entries=%d (persistent state)",
                   "[%s] INDEX %s entries=%d (persistent state)"),
    "log_api_retry": T("[%s] API retry %d/%d : %s", "[%s] API retry %d/%d : %s", "[%s] API retry %d/%d : %s"),
    "log_api_fail": T("[%s] FAIL Bing API : %s", "[%s] FAIL Bing API : %s", "[%s] FAIL Bing API : %s"),
    "log_manifest": T("[%s] MANIFEST %s rows=%d", "[%s] MANIFEST %s rows=%d", "[%s] MANIFEST %s rows=%d"),
    "preview_done": T("扫描完成：%d 项（新图 %d，重复 %d）", "掃描完成：%d 項（新圖 %d，重複 %d）",
                      "Scan done: %d items (%d new, %d duplicates)"),
    "no_selection": T("已扫描缩略图但没有勾选任何项目。", "已掃描縮略圖但沒有勾選任何項目。",
                      "Thumbnails were scanned but no item is checked."),
    "wallpaper_ok": T("已设为桌面壁纸：%s", "已設為桌面桌布：%s", "Desktop wallpaper set: %s"),
    "wallpaper_fail": T("设置壁纸失败：%s", "設定桌布失敗：%s", "Failed to set wallpaper: %s"),
    "wallpaper_missing": T("该文件尚未导出，请先导出后再设为壁纸。", "該檔案尚未匯出，請先匯出後再設為桌布。",
                           "This file has not been exported yet. Export it first."),
    "open_fail": T("无法打开目录：%s", "無法開啟目錄：%s", "Cannot open folder: %s"),
    "config_saved": T("已保存到 %s", "已儲存到 %s", "Saved to %s"),
    "config_failed": T("保存失败", "儲存失敗", "Save failed"),
    "about_title": T("关于 FocusExtractor", "關於 FocusExtractor", "About FocusExtractor"),
    "about_body": T("FocusExtractor v%s\n\n导出 Windows 聚焦锁屏壁纸，按分辨率分流；桌面聚焦 / Bing 单独保存。\n\n"
                    "作者：iGenomed\n许可：MIT\n项目：%s\n\n"
                    "图片版权归原作者（Microsoft 及其内容合作伙伴）所有，仅供个人学习与备份使用。",
                    "FocusExtractor v%s\n\n匯出 Windows 聚焦鎖屏桌布，依解析度分流；桌面聚焦 / Bing 單獨儲存。\n\n"
                    "作者：iGenomed\n授權：MIT\n專案：%s\n\n"
                    "圖片著作權歸原作者（Microsoft 及其內容夥伴）所有，僅供個人學習與備份使用。",
                    "FocusExtractor v%s\n\nExport Spotlight lock-screen images by orientation; "
                    "Desktop Spotlight / Bing saved separately.\n\n"
                    "Author: iGenomed\nLicense: MIT\nProject: %s\n\n"
                    "Wallpaper images remain the property of Microsoft and its content partners. "
                    "For personal study and backup only."),
}


def tr(key, lang="zh-CN"):
    row = TEXT.get(key)
    if not row:
        return key
    return row.get(lang) or row.get("zh-CN") or key


_ACTIVE_BUFFERS = set()


def _cleanup_buffers():
    for path in list(_ACTIVE_BUFFERS):
        shutil.rmtree(path, ignore_errors=True)
        _ACTIVE_BUFFERS.discard(path)


atexit.register(_cleanup_buffers)


def app_dir():
    if getattr(sys, "frozen", False):
        return os.path.dirname(os.path.abspath(sys.executable))
    return os.path.dirname(os.path.abspath(__file__))


def resource_path(name):
    if getattr(sys, "frozen", False):
        return os.path.join(getattr(sys, "_MEIPASS", app_dir()), name)
    return os.path.join(app_dir(), name)


def enable_dpi_awareness():
    try:
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(2)
        except Exception:
            ctypes.windll.user32.SetProcessDPIAware()
    except Exception:
        pass


def center_on_parent(win, parent=None):
    """Center a Toplevel over its parent; geometry offsets are parent-relative."""
    try:
        win.update_idletasks()
        w, h = win.winfo_width(), win.winfo_height()
        sw, sh = win.winfo_screenwidth(), win.winfo_screenheight()
        if parent is not None and parent.winfo_exists():
            pw, ph = parent.winfo_width(), parent.winfo_height()
            x, y = (pw - w) // 2, (ph - h) // 2
            sx, sy = parent.winfo_rootx() + x, parent.winfo_rooty() + y
        else:
            x, y = (sw - w) // 2, (sh - h) // 2
            sx, sy = x, y
        if sx < 0:
            x -= sx
        if sy < 0:
            y -= sy
        if sx + w > sw:
            x -= sx + w - sw
        if sy + h > sh:
            y -= sy + h - sh
        win.geometry("+%d+%d" % (x, y))
    except Exception:
        pass


def now_text():
    return datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def resolve_path(value, base=None):
    if not value:
        return ""
    v = os.path.expandvars(value)
    if not os.path.isabs(v):
        v = os.path.join(base or app_dir(), v)
    return os.path.abspath(v)


def detect_cdm():
    local = os.environ.get("LOCALAPPDATA", "")
    for name in ("Microsoft.Windows.ContentDeliveryManager_cw5n1h2txyewy",
                 "Microsoft.Windows.ContentDeliveryManager_8wekyb3d8bbwe"):
        p = os.path.join(local, "Packages", name, "LocalState", "Assets")
        if os.path.isdir(p):
            return p
    return ""


def detect_iris():
    local = os.environ.get("LOCALAPPDATA", "")
    p = os.path.join(local, "Packages",
                     "MicrosoftWindows.Client.CBS_cw5n1h2txyewy",
                     "LocalCache", "Microsoft", "IrisService")
    return p if os.path.isdir(p) else ""


def image_info(path):
    with open(path, "rb") as f:
        b = f.read()
    if len(b) < 24:
        return None
    if b[0:3] == b"\xff\xd8\xff":
        sof = (0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7,
               0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF)
        i = 2
        while i < len(b) - 9:
            if b[i] != 0xFF:
                i += 1
                continue
            m = b[i + 1]
            if m in (0xD8, 0xD9) or 0xD0 <= m <= 0xD7:
                i += 2
                continue
            if m in sof:
                h = b[i + 5] * 256 + b[i + 6]
                w = b[i + 7] * 256 + b[i + 8]
                return ("jpg", w, h) if w > 0 and h > 0 else None
            ln = b[i + 2] * 256 + b[i + 3]
            if ln < 2:
                return None
            i += 2 + ln
        return None
    if b[0:4] == b"\x89PNG":
        w = int.from_bytes(b[16:20], "big")
        h = int.from_bytes(b[20:24], "big")
        return ("png", w, h) if w > 0 and h > 0 else None
    if b[0:4] == b"RIFF" and b[8:12] == b"WEBP":
        if len(b) >= 30 and b[12:16] == b"VP8X":
            w = 1 + b[24] + b[25] * 256 + b[26] * 65536
            h = 1 + b[27] + b[28] * 256 + b[29] * 65536
            return ("webp", w, h)
    return None


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def state_path():
    return os.path.join(app_dir(), "state.json")


def load_state():
    p = state_path()
    if os.path.isfile(p):
        try:
            with open(p, "r", encoding="utf-8") as f:
                data = json.load(f)
            if (isinstance(data, dict) and data.get("version") == STATE_VERSION
                    and isinstance(data.get("dirs"), dict)):
                return data
        except Exception:
            pass
    return {"version": STATE_VERSION, "dirs": {}}


def save_state(state):
    p = state_path()
    tmp = p + ".tmp"
    try:
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(state, f, ensure_ascii=False, indent=1)
        os.replace(tmp, p)
    except OSError:
        try:
            os.remove(tmp)
        except OSError:
            pass


def existing_hashes(directory, state=None):
    """Persistent index: hash a target file only when path/size/mtime change."""
    result = set()
    if not os.path.isdir(directory):
        return result
    key = os.path.normcase(os.path.abspath(directory))
    old = state["dirs"].get(key, {}) if state is not None else {}
    current = {}
    for root, _dirs, names in os.walk(directory):
        for name in names:
            p = os.path.join(root, name)
            try:
                st = os.stat(p)
            except OSError:
                continue
            rel = os.path.relpath(p, directory)
            sig = [int(st.st_size), int(st.st_mtime)]
            cached = old.get(rel)
            if cached and cached.get("sig") == sig and cached.get("sha"):
                digest = cached["sha"]
            else:
                try:
                    digest = sha256_file(p)
                except OSError:
                    continue
            current[rel] = {"sig": sig, "sha": digest}
            result.add(digest)
    if state is not None:
        state["dirs"][key] = current
    return result


def list_files(source):
    if not source or not os.path.isdir(source):
        return []
    result = []
    for root, _dirs, names in os.walk(source):
        for n in names:
            result.append(os.path.join(root, n))
    return result


def resolve_paths(cfg):
    base = app_dir()
    return {
        "lock": resolve_path(cfg.get("lock_src", ""), base) or detect_cdm(),
        "bing": resolve_path(cfg.get("bing_src", ""), base) or detect_iris(),
        "landscape": resolve_path(cfg.get("landscape", ""), base),
        "portrait": resolve_path(cfg.get("portrait", ""), base),
        "bing_dir": resolve_path(cfg.get("bing_dir", ""), base),
        "temp": resolve_path(cfg.get("temp_dir", ""), base) or None,
    }


def acceptable(path, cfg):
    try:
        if os.path.getsize(path) < cfg.get("min_bytes", 0) * 1024:
            return None
    except OSError:
        return None
    info = image_info(path)
    if info is None:
        return None
    _fmt, w, h = info
    if w < cfg.get("min_w", 0) or h < cfg.get("min_h", 0):
        return None
    return info


def item_date(path, cfg):
    if cfg.get("date_override"):
        try:
            return datetime.datetime.strptime(cfg["date_override"], "%Y%m%d")
        except ValueError:
            pass
    if cfg.get("date_from") == "Today":
        return datetime.datetime.now()
    return datetime.datetime.fromtimestamp(os.path.getmtime(path))


def dest_name(dt, tag, digest, fmt, w, h):
    return "%s_%s_%s_%dx%d.%s" % (dt.strftime("%Y%m%d"), tag, digest[:8], w, h, fmt)


def build_indexes(cfg, emit, lang):
    paths = resolve_paths(cfg)
    state = load_state()
    before = sum(len(v) for v in state["dirs"].values())
    hash_spot = existing_hashes(paths["landscape"], state) | existing_hashes(paths["portrait"], state)
    hash_bing = existing_hashes(paths["bing_dir"], state)
    save_state(state)
    after = sum(len(v) for v in state["dirs"].values())
    emit(tr("log_index", lang) % (now_text(), state_path(), after))
    return paths, state, hash_spot, hash_bing, before


def scan_preview(cfg, emit, lang="zh-CN"):
    """Read-only scan: build thumbnail/selection items for the GUI."""
    paths, _state, hash_spot, hash_bing, _before = build_indexes(cfg, emit, lang)
    items = []
    seen_spot = set(hash_spot)
    seen_bing = set(hash_bing)

    def collect(source, tag, split):
        files = list_files(source)
        emit(tr("log_scan", lang) % (now_text(), tag, source or "", len(files)))
        if not source or not os.path.isdir(source):
            emit(tr("log_missing", lang) % (now_text(), tag))
            return
        seen = seen_spot if split else seen_bing
        for path in files:
            info = acceptable(path, cfg)
            if info is None:
                continue
            fmt, w, h = info
            if split and w == h:
                continue
            try:
                digest = sha256_file(path)
            except OSError:
                continue
            duplicate = digest in seen
            seen.add(digest)
            dt = item_date(path, cfg)
            target_dir = (paths["landscape"] if w > h else paths["portrait"]) if split else paths["bing_dir"]
            items.append({
                "path": path, "tag": tag, "fmt": fmt, "w": w, "h": h,
                "sha": digest, "date": dt.strftime("%Y%m%d"),
                "duplicate": duplicate,
                "target": os.path.join(target_dir, dest_name(dt, tag, digest, fmt, w, h)),
            })

    collect(paths["lock"], "Lock", True)
    if cfg.get("bing_mode") in ("Local", "Both"):
        collect(paths["bing"], "Bing", False)
    return items


def fetch_bytes(url, cfg, emit, lang):
    proxy = (cfg.get("proxy") or "").strip()
    handlers = []
    if proxy and proxy.lower() != "direct":
        handlers.append(urllib.request.ProxyHandler({"http": proxy, "https": proxy}))
    elif proxy.lower() == "direct":
        handlers.append(urllib.request.ProxyHandler({}))
    opener = urllib.request.build_opener(*handlers)
    retries = max(1, int(cfg.get("retries", 1) or 1))
    timeout = max(1, int(cfg.get("timeout", 20) or 20))
    last = None
    for attempt in range(1, retries + 1):
        try:
            with opener.open(url, timeout=timeout) as resp:
                return resp.read()
        except Exception as e:
            last = e
            if attempt < retries:
                emit(tr("log_api_retry", lang) % (now_text(), attempt, retries, e))
                time.sleep(min(2 ** (attempt - 1), 8))
    raise last


def write_manifest(rows, emit, lang):
    if not rows:
        return ""
    out_dir = os.path.join(app_dir(), "Output")
    try:
        os.makedirs(out_dir, exist_ok=True)
        path = os.path.join(out_dir, "export_manifest_%s.csv" % datetime.datetime.now().strftime("%Y%m%d_%H%M%S"))
        header = ["exported_at", "source_tag", "source_file", "target_file",
                  "image_date", "sha256", "resolution", "format", "bytes"]
        with open(path, "w", encoding="utf-8-sig", newline="") as f:
            w = csv.writer(f)
            w.writerow(header)
            w.writerows(rows)
        emit(tr("log_manifest", lang) % (now_text(), path, len(rows)))
        return path
    except OSError as e:
        emit(tr("log_fail", lang) % (now_text(), "manifest", e))
        return ""


def run_export(cfg, emit, lang="zh-CN", selected=None):
    stats = {"scanned": 0, "written": 0, "duplicate": 0, "rejected": 0, "failed": 0}
    paths, _state, hash_spot, hash_bing, _before = build_indexes(cfg, emit, lang)
    emit(tr("log_start", lang) % (now_text(), paths["lock"], paths["bing"]))

    if paths["temp"]:
        try:
            os.makedirs(paths["temp"], exist_ok=True)
        except OSError as e:
            emit(tr("log_fail", lang) % (now_text(), paths["temp"], e))
            paths["temp"] = None
    buffer = tempfile.mkdtemp(prefix="FocusExtractor_", dir=paths["temp"])
    _ACTIVE_BUFFERS.add(buffer)
    for d in (paths["landscape"], paths["portrait"], paths["bing_dir"]):
        try:
            os.makedirs(d, exist_ok=True)
        except OSError as e:
            emit(tr("log_fail", lang) % (now_text(), d, e))

    manifest_rows = []

    def process(path, tag, target, seen, date_override=""):
        stats["scanned"] += 1
        try:
            info = acceptable(path, cfg)
            if info is None:
                stats["rejected"] += 1
                return
            fmt, w, h = info
            if tag != "Bing" or target != paths["bing_dir"]:
                if w == h:
                    stats["rejected"] += 1
                    emit(tr("log_square", lang) % (now_text(), os.path.basename(path)))
                    return
            digest = sha256_file(path)
            c = dict(cfg)
            c["date_override"] = date_override
            dt = item_date(path, c)
            name = dest_name(dt, tag, digest, fmt, w, h)
            dest = os.path.join(target, name)
            if digest in seen or os.path.exists(dest):
                seen.add(digest)
                stats["duplicate"] += 1
                emit(tr("log_dup", lang) % (now_text(), tag, digest[:8]))
                return
            if not cfg.get("dry_run"):
                shutil.copy2(path, dest)
                manifest_rows.append([now_text(), tag, path, dest, dt.strftime("%Y%m%d"),
                                      digest, "%dx%d" % (w, h), fmt, os.path.getsize(dest)])
            seen.add(digest)
            stats["written"] += 1
            emit(tr("log_write", lang) % (now_text(), tag, name))
        except Exception as e:
            stats["failed"] += 1
            emit(tr("log_fail", lang) % (now_text(), path, e))

    def process_dir(source, tag, split):
        files = list_files(source)
        emit(tr("log_scan", lang) % (now_text(), tag, source or "", len(files)))
        if not source or not os.path.isdir(source):
            emit(tr("log_missing", lang) % (now_text(), tag))
            return
        seen = hash_spot if split else hash_bing
        for f in files:
            tmp = os.path.join(buffer, hashlib.md5(
                (f + str(os.path.getmtime(f))).encode("utf-8", "replace")).hexdigest() + ".tmp")
            try:
                shutil.copy2(f, tmp)
                info = image_info(tmp)
                if info is None:
                    stats["rejected"] += 1
                    continue
                _fmt, w, h = info
                if split:
                    if w > h:
                        process(tmp, tag, paths["landscape"], seen)
                    elif h > w:
                        process(tmp, tag, paths["portrait"], seen)
                    else:
                        stats["rejected"] += 1
                else:
                    process(tmp, tag, paths["bing_dir"], seen)
            finally:
                if os.path.exists(tmp):
                    os.remove(tmp)

    if selected is not None:
        emit(tr("log_scan", lang) % (now_text(), "Selected", "preview", len(selected)))
        for item in selected:
            src = item.get("path")
            if not src or not os.path.isfile(src):
                stats["failed"] += 1
                emit(tr("log_fail", lang) % (now_text(), src or "?", "source missing"))
                continue
            tag = item.get("tag", "Lock")
            info = image_info(src)
            if not info:
                stats["rejected"] += 1
                continue
            _fmt, w, h = info
            target = paths["bing_dir"] if tag == "Bing" else (paths["landscape"] if w > h else paths["portrait"])
            process(src, tag, target, hash_bing if tag == "Bing" else hash_spot, item.get("date_override", ""))
    else:
        process_dir(paths["lock"], "Lock", True)
        if cfg.get("bing_mode") in ("Local", "Both"):
            process_dir(paths["bing"], "Bing", False)

    if selected is None and cfg.get("bing_mode") in ("Api", "Both"):
        try:
            for idx in range(int(cfg.get("bing_days", 1) or 1)):
                api = ("https://www.bing.com/HPImageArchive.aspx?format=js"
                       "&idx=%d&n=1&mkt=%s" % (idx, cfg.get("market", "zh-CN")))
                data = json.loads(fetch_bytes(api, cfg, emit, lang).decode("utf-8"))
                images = data.get("images", [])
                if not images:
                    continue
                img = images[0]
                url = "https://www.bing.com" + img["urlbase"] + "_" + cfg.get("resolution", "1920x1080") + ".jpg"
                tmp = os.path.join(buffer, "api_%d.jpg" % idx)
                with open(tmp, "wb") as f:
                    f.write(fetch_bytes(url, cfg, emit, lang))
                process(tmp, "Bing", paths["bing_dir"], hash_bing, img.get("startdate", ""))
                if os.path.exists(tmp):
                    os.remove(tmp)
        except Exception as e:
            stats["failed"] += 1
            emit(tr("log_api_fail", lang) % (now_text(), e))

    shutil.rmtree(buffer, ignore_errors=True)
    _ACTIVE_BUFFERS.discard(buffer)
    if not cfg.get("dry_run"):
        write_manifest(manifest_rows, emit, lang)
    emit(tr("log_done", lang) % (now_text(), stats["scanned"], stats["written"],
                                 stats["duplicate"], stats["rejected"], stats["failed"]))
    return stats


def write_config_preserving(path, updates):
    """Update known keys in place, preserving comments and unknown sections."""
    lines = []
    if os.path.isfile(path):
        try:
            with open(path, "r", encoding="utf-8", errors="replace") as f:
                lines = f.read().splitlines()
        except OSError:
            lines = []
    out = []
    seen_sections = set()
    seen_keys = set()
    section = ""
    key_map = {}
    for sec, kv in updates.items():
        key_map[sec] = {k.lower(): k for k in kv}
    i = 0
    while i < len(lines):
        line = lines[i]
        s = line.strip()
        if s.startswith("[") and s.endswith("]"):
            if section in updates:
                for k, v in updates[section].items():
                    if (section, k.lower()) not in seen_keys:
                        out.append("%s=%s" % (k, v))
                        seen_keys.add((section, k.lower()))
            section = s[1:-1].strip()
            seen_sections.add(section)
            out.append(line)
            i += 1
            continue
        m = re.match(r"^\s*([^;=#\s][^=]*?)\s*=", line)
        if m and section in updates:
            raw = m.group(1).strip().lower()
            if raw in key_map[section]:
                real = key_map[section][raw]
                out.append(line[:m.start(1)] + real + "=" + str(updates[section][real]))
                seen_keys.add((section, raw))
                i += 1
                continue
        out.append(line)
        i += 1
    if section in updates:
        for k, v in updates[section].items():
            if (section, k.lower()) not in seen_keys:
                out.append("%s=%s" % (k, v))
                seen_keys.add((section, k.lower()))
    for sec, kv in updates.items():
        if sec not in seen_sections:
            out.append("[%s]" % sec)
            for k, v in kv.items():
                out.append("%s=%s" % (k, v))
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(out) + "\n")


class App:
    def __init__(self, root):
        self.root = root
        self.lang = self._read_lang()
        self.view_mode = self._read_view()
        self.q = queue.Queue()
        self.running = False
        self.vars = {}
        self.preview_items = []
        self.tree_ids = {}
        self.thumbs = []
        self.menus = []
        self.dark_var = tk.BooleanVar(value=self._read_dark())
        self.lang_var = tk.StringVar(value=self.lang)
        self.root.title("%s v%s" % (tr("app_title", self.lang), APP_VERSION))
        self.root.geometry("1000x620")
        self.build_ui()
        self.load_config()
        self.apply_dpi_scaling()
        self.set_window_icon()
        self.apply_theme()
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)
        self.root.after(100, self.pump)

    def tr(self, key):
        return tr(key, self.lang)

    def _read_lang(self):
        cp = configparser.ConfigParser()
        try:
            cp.read(os.path.join(app_dir(), "config.ini"), encoding="utf-8")
            lang = cp.get("General", "Language", fallback="zh-CN")
            return lang if lang in LANGS else "zh-CN"
        except Exception:
            return "zh-CN"

    def _read_dark(self):
        cp = configparser.ConfigParser()
        try:
            cp.read(os.path.join(app_dir(), "config.ini"), encoding="utf-8")
            return cp.get("General", "Theme", fallback="Light") == "Dark"
        except Exception:
            return False

    def _read_view(self):
        cp = configparser.ConfigParser()
        try:
            cp.read(os.path.join(app_dir(), "config.ini"), encoding="utf-8")
            v = cp.get("General", "ViewMode", fallback="List")
            return "thumb" if v.lower() == "thumb" else "list"
        except Exception:
            return "list"

    def apply_dpi_scaling(self):
        try:
            dpi = self.root.winfo_fpixels("1i")
            self.root.tk.call("tk", "scaling", dpi / 72.0)
        except Exception:
            pass

    def set_window_icon(self):
        ico = resource_path("app.ico")
        if os.path.isfile(ico):
            try:
                self.root.iconbitmap(ico)
            except Exception:
                pass

    def apply_theme(self):
        style = ttk.Style()
        dark = self.dark_var.get()
        bg = "#1f1f1f" if dark else "#f4f4f4"
        fg = "#e6e6e6" if dark else "#1a1a1a"
        field = "#2b2b2b" if dark else "#ffffff"
        base = "#333333" if dark else "#e6e6e6"
        try:
            style.theme_use("clam")
        except Exception:
            pass
        style.configure(".", font=(FONT, 10), background=bg, foreground=fg,
                        fieldbackground=field, troughcolor=base)
        for name in ("TFrame", "TLabelFrame", "TLabel"):
            style.configure(name, background=bg, foreground=fg)
        style.configure("TButton", background=base, foreground=fg, bordercolor=base)
        style.map("TButton", background=[("active", "#454545" if dark else "#d6d6d6")])
        style.configure("TEntry", fieldbackground=field, foreground=fg, insertcolor=fg)
        style.configure("TCombobox", fieldbackground=field, foreground=fg,
                        selectbackground=base, arrowcolor=fg)
        style.map("TCombobox",
                  fieldbackground=[("readonly", field), ("disabled", field)],
                  foreground=[("readonly", fg), ("disabled", fg)])
        style.configure("TNotebook", background=bg, bordercolor=base)
        style.configure("TNotebook.Tab", background=base, foreground=fg,
                        lightcolor=base, bordercolor=base, padding=(10, 4))
        style.map("TNotebook.Tab",
                  background=[("selected", field), ("active", base)],
                  foreground=[("selected", fg), ("active", fg)],
                  lightcolor=[("selected", field)])
        style.configure("Treeview", background=field, fieldbackground=field, foreground=fg)
        style.configure("Treeview.Heading", background=base, foreground=fg)
        self.root.configure(bg=bg)
        if hasattr(self, "log_text"):
            self.log_text.configure(bg="#1a1a1a" if dark else "#ffffff",
                                    fg=fg, insertbackground=fg)
        if hasattr(self, "tree"):
            self.tree.tag_configure("dup", foreground="#8a8a8a")
        for menu in self.menus:
            try:
                menu.configure(background=base, foreground=fg,
                               activebackground="#454545" if dark else "#d6d6d6",
                               activeforeground=fg, selectcolor=base)
            except Exception:
                pass
        for key, b in getattr(self, "view_buttons", {}).items():
            try:
                b.configure(bg=base, fg=fg,
                            activebackground="#454545" if dark else "#d6d6d6",
                            relief="sunken" if key == self.view_mode else "raised")
            except Exception:
                pass
        if hasattr(self, "btn_run"):
            try:
                self.btn_run.configure(bg=bg)
            except Exception:
                pass
            self._rebuild_round_images()
            self._set_round_enabled(not self.running)

    def on_close(self):
        try:
            self.save_config(silent=True)
        except Exception:
            pass
        self.root.destroy()

    def _accent_color(self):
        return "#4c9aff" if self.dark_var.get() else "#1a73e8"

    def _accent_hover_color(self):
        return "#3d8bff" if self.dark_var.get() else "#1558b0"

    def _gray_color(self):
        return "#6a6a6a" if self.dark_var.get() else "#b8b8b8"

    def _round_image(self, text, color, size=92, scale=4):
        """Render the circle at 4x and downsample, so the edge is anti-aliased."""
        if not Image or not ImageTk:
            return None
        from PIL import ImageDraw, ImageFont
        s = size * scale
        img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)
        m = 3 * scale
        draw.ellipse((m, m, s - m, s - m), fill=color)
        font = None
        for path in ("C:/Windows/Fonts/msyhbd.ttc",
                     "C:/Windows/Fonts/msyh.ttc",
                     "C:/Windows/Fonts/arialbd.ttf"):
            try:
                font = ImageFont.truetype(path, 11 * scale)
                break
            except Exception:
                pass
        if font is None:
            font = ImageFont.load_default()
        try:
            box = draw.textbbox((0, 0), text, font=font)
            x = (s - (box[2] - box[0])) // 2 - box[0]
            y = (s - (box[3] - box[1])) // 2 - box[1]
        except Exception:
            x = y = s // 2
        draw.text((x, y), text, font=font, fill=(255, 255, 255, 255))
        resample = getattr(Image, "Resampling", Image).LANCZOS
        return ImageTk.PhotoImage(img.resize((size, size), resample))

    def _make_round_button(self, parent, text, command):
        size = 92
        canvas = tk.Canvas(parent, width=size, height=size, highlightthickness=0,
                           cursor="hand2", takefocus=1, bd=0)
        canvas.command = command
        canvas.disabled = False
        canvas.button_text = text
        images = {
            "normal": self._round_image(text, self._accent_color(), size),
            "hover": self._round_image(text, self._accent_hover_color(), size),
            "disabled": self._round_image(text, self._gray_color(), size),
        }
        canvas.images = images
        if images["normal"] is None:
            # Pillow unavailable: fall back to Tk primitives (jagged but functional)
            canvas.use_pixels = True
            canvas.create_oval(3, 3, size - 3, size - 3,
                               fill=self._accent_color(), outline="", tags="oval")
            canvas.create_text(size // 2, size // 2, text=text, fill="#ffffff",
                               font=(FONT, 11, "bold"), tags="label")
        else:
            canvas.use_pixels = False
            canvas.create_image(size // 2, size // 2,
                                image=images["normal"], tags="img")
        canvas.bind("<Button-1>", lambda e: self._round_click(canvas))
        canvas.bind("<Enter>", lambda e: self._round_hover(canvas, True))
        canvas.bind("<Leave>", lambda e: self._round_hover(canvas, False))
        canvas.bind("<Return>", lambda e: self._round_click(canvas))
        canvas.bind("<space>", lambda e: self._round_click(canvas))
        return canvas

    def _round_click(self, canvas):
        if not canvas.disabled:
            canvas.command()

    def _rebuild_round_images(self):
        canvas = getattr(self, "btn_run", None)
        if canvas is None or getattr(canvas, "use_pixels", False):
            return
        text = getattr(canvas, "button_text", "")
        size = 92
        canvas.images = {
            "normal": self._round_image(text, self._accent_color(), size),
            "hover": self._round_image(text, self._accent_hover_color(), size),
            "disabled": self._round_image(text, self._gray_color(), size),
        }
        canvas.itemconfigure("img",
                             image=canvas.images["disabled" if canvas.disabled else "normal"])

    def _round_hover(self, canvas, on):
        if canvas.disabled:
            return
        if getattr(canvas, "use_pixels", False):
            canvas.itemconfigure("oval",
                                 fill=self._accent_hover_color() if on else self._accent_color())
        else:
            canvas.itemconfigure("img",
                                 image=canvas.images["hover" if on else "normal"])

    def _set_round_enabled(self, enabled):
        canvas = getattr(self, "btn_run", None)
        if canvas is None:
            return
        canvas.disabled = not enabled
        if getattr(canvas, "use_pixels", False):
            canvas.itemconfigure("oval", fill=self._gray_color() if not enabled
                                 else self._accent_color())
        else:
            canvas.itemconfigure("img",
                                 image=canvas.images["disabled" if not enabled else "normal"])
        canvas.configure(cursor="arrow" if not enabled else "hand2")

    def build_ui(self):
        self.menus = []
        menubar = tk.Menu(self.root)
        self.menus.append(menubar)
        m_file = tk.Menu(menubar, tearoff=0)
        m_file.add_command(label=self.tr("btn_save"), command=self.save_config)
        m_file.add_command(label=self.tr("btn_load"), command=self.load_config)
        m_file.add_separator()
        m_file.add_command(label=self.tr("menu_exit"), command=self.on_close)
        menubar.add_cascade(label=self.tr("menu_file"), menu=m_file)

        m_view = tk.Menu(menubar, tearoff=0)
        m_view.add_command(label=self.tr("btn_scan"), command=self.scan)
        m_view.add_checkbutton(label=self.tr("menu_dark"), variable=self.dark_var,
                               command=self.apply_theme)
        m_view.add_command(label=self.tr("menu_open_out"), command=lambda: self.open_target("landscape"))
        menubar.add_cascade(label=self.tr("menu_view"), menu=m_view)

        m_lang = tk.Menu(menubar, tearoff=0)
        for code, label in (("zh-CN", "简体中文"), ("zh-TW", "繁體中文"), ("en", "English")):
            mark = "✓ " if code == self.lang else "   "
            m_lang.add_command(label=mark + label,
                               command=lambda c=code: self.set_language(c))
        m_set = tk.Menu(menubar, tearoff=0)
        m_set.add_command(label=self.tr("menu_options"), command=self.show_options)
        m_set.add_separator()
        m_set.add_cascade(label=self.tr("menu_lang"), menu=m_lang)
        menubar.add_cascade(label=self.tr("menu_settings"), menu=m_set)

        m_help = tk.Menu(menubar, tearoff=0)
        m_help.add_command(label=self.tr("menu_github"), command=self.open_github)
        m_help.add_command(label=self.tr("menu_about"), command=self.show_about)
        menubar.add_cascade(label=self.tr("menu_help"), menu=m_help)
        self.menus.extend([m_file, m_view, m_lang, m_set, m_help])
        self.root.config(menu=menubar)

        paths = ttk.LabelFrame(self.root, text=self.tr("paths"), padding=8)
        paths.pack(fill="x", padx=8, pady=4)
        rows = [("lock_src", "lock_src"), ("bing_src", "bing_src"),
                ("landscape", "landscape"), ("portrait", "portrait"),
                ("bing_dir", "bing_dir"), ("temp_dir", "temp_dir")]
        defaults = {"landscape": r".\Output\Landscape",
                    "portrait": r".\Output\Portrait",
                    "bing_dir": r".\Output\Bing"}
        for i, (key, label_key) in enumerate(rows):
            is_target = key in ("landscape", "portrait", "bing_dir")
            lab = ttk.Label(paths, text=self.tr(label_key), width=22)
            if is_target:
                lab.configure(cursor="hand2")
                lab.bind("<Button-1>", lambda e, k=key: self.open_target(k))
            lab.grid(row=i, column=0, sticky="w", pady=0)
            self.vars[key] = tk.StringVar(value=defaults.get(key, ""))
            ttk.Entry(paths, textvariable=self.vars[key], width=48).grid(row=i, column=1, sticky="ew", pady=0)
            ttk.Button(paths, text=self.tr("browse"), width=7,
                       command=lambda k=key: self.browse(k)).grid(row=i, column=2, padx=3)
        paths.columnconfigure(1, weight=1)
        ttk.Button(paths, text=self.tr("autodetect"), command=self.autodetect).grid(row=len(rows), column=1, sticky="w", pady=3)

        for key, value in self.option_defaults().items():
            self.vars[key] = tk.StringVar(value=value)
        self.vars["github_url"] = tk.StringVar(value=DEFAULT_GITHUB_URL)

        btns = ttk.Frame(self.root, padding=8)
        btns.pack(fill="x")
        left = ttk.Frame(btns)
        left.pack(side="left", fill="x", expand=True)
        buttons = (("btn_scan", self.scan), ("btn_dry", lambda: self.start(True)),
                   ("btn_all", self.select_all), ("btn_none", self.select_none),
                   ("btn_save", self.save_config), ("btn_load", self.load_config),
                   ("btn_clear", self.clear_log))
        for idx, (label_key, cmd) in enumerate(buttons):
            b = ttk.Button(left, text=self.tr(label_key), command=cmd, width=11)
            b.grid(row=idx // 4, column=idx % 4, sticky="w", padx=3, pady=1)
            if label_key == "btn_dry":
                self.btn_preview = b
            elif label_key == "btn_scan":
                self.btn_scan = b
        right = ttk.Frame(btns)
        right.pack(side="right", padx=(14, 48))
        self.btn_run = self._make_round_button(right, self.tr("btn_run"), lambda: self.start(False))
        self.btn_run.pack(side="top")
        self.status = ttk.Label(right, text=self.tr("ready"), anchor="center")
        self.status.pack(side="bottom", fill="x", pady=(4, 0))

        nb = ttk.Notebook(self.root)
        nb.pack(fill="both", expand=True, padx=8, pady=4)
        frame = ttk.Frame(nb, padding=6)
        nb.add(frame, text=self.tr("preview"))

        viewbar = ttk.Frame(frame)
        viewbar.pack(fill="x", pady=(0, 4))
        self.view_buttons = {}
        for mode, glyph, label in (("list", "≡", self.tr("view_list")),
                                   ("thumb", "▣", self.tr("view_thumb"))):
            b = tk.Button(viewbar, text=glyph, width=3, cursor="hand2",
                          command=lambda m=mode: self.set_view(m))
            b.pack(side="right", padx=2)
            self.view_buttons[mode] = b

        content = ttk.Frame(frame)
        content.pack(fill="both", expand=True)
        self.list_view = ttk.Frame(content)
        self.thumb_view = ttk.Frame(content)

        tree = ttk.Treeview(self.list_view, show="headings", height=6,
                            columns=("sel", "src", "date", "res", "target", "state"))
        for colname, heading, width in (("sel", "checked", 42), ("src", "col_src", 62),
                                        ("date", "col_date", 82), ("res", "col_res", 82),
                                        ("target", "col_target", 330), ("state", "col_state", 62)):
            tree.heading(colname, text=self.tr(heading))
            tree.column(colname, width=width, anchor="w", stretch=(colname == "target"))
        sb = ttk.Scrollbar(self.list_view, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=sb.set)
        tree.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        tree.bind("<Button-1>", self.on_tree_click)
        tree.bind("<Button-3>", self.on_tree_right_click)
        self.tree = tree

        self.thumb_canvas = tk.Canvas(self.thumb_view, highlightthickness=0)
        self.thumb_scroll = ttk.Scrollbar(self.thumb_view, orient="vertical",
                                          command=self.thumb_canvas.yview)
        self.thumb_canvas.configure(yscrollcommand=self.thumb_scroll.set)
        self.thumb_grid = ttk.Frame(self.thumb_canvas)
        self.thumb_canvas.create_window((0, 0), window=self.thumb_grid, anchor="nw")
        self.thumb_canvas.pack(side="left", fill="both", expand=True)
        self.thumb_scroll.pack(side="right", fill="y")
        self.thumb_canvas.bind_all("<MouseWheel>", self.on_mousewheel)
        self.thumb_labels = {}
        self.active_thumb = None
        # Build-time view setup must not write config before load_config() runs;
        # doing so overwrote saved paths with the empty default StringVars.
        self.set_view(getattr(self, "view_mode", "list"), persist=False)

        self.ctx = tk.Menu(self.root, tearoff=0)
        self.ctx.add_command(label=self.tr("ctx_wallpaper"), command=self.set_wallpaper)
        self.ctx.add_command(label=self.tr("ctx_open_dir"), command=self.open_selected_dir)
        self.menus.append(self.ctx)

        log_tab = ttk.Frame(nb, padding=6)
        nb.add(log_tab, text=self.tr("log_tab"))
        self.log_text = scrolledtext.ScrolledText(log_tab, height=6, wrap="none", font=(FONT, 10))
        self.log_text.pack(fill="both", expand=True)
        self.log_text.insert("end", (self.tr("log_title") % APP_VERSION) + "\n")

    def clear_log(self):
        if hasattr(self, "log_text"):
            self.log_text.delete("1.0", "end")

    def set_view(self, mode, persist=True):
        self.view_mode = mode
        if mode == "list":
            self.thumb_view.pack_forget()
            self.list_view.pack(fill="both", expand=True)
        else:
            self.list_view.pack_forget()
            self.thumb_view.pack(fill="both", expand=True)
        for key, b in self.view_buttons.items():
            b.configure(relief="sunken" if key == mode else "raised")
        self._refresh_thumb_selection()
        if persist:
            try:
                self.save_config(silent=True)
            except Exception:
                pass

    def on_mousewheel(self, event):
        if self.view_mode == "thumb":
            self.thumb_canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

    def _sync_thumb(self, idx):
        if idx not in self.thumb_labels:
            return
        lab = self.thumb_labels[idx]
        item = self.preview_items[idx]
        on = item.get("selected", False)
        lab.configure(highlightthickness=2,
                      highlightbackground=("#1a73e8" if on else "#777777"),
                      relief="solid" if on else "flat")

    def _refresh_thumb_selection(self):
        for idx in list(self.thumb_labels):
            self._sync_thumb(idx)

    def toggle_thumb(self, idx):
        item = self.preview_items[idx]
        item["selected"] = not item.get("selected", False)
        self._sync_thumb(idx)
        for iid, i in self.tree_ids.items():
            if i == idx:
                vals = list(self.tree.item(iid, "values"))
                vals[0] = self.tr("checked") if item["selected"] else self.tr("unchecked")
                self.tree.item(iid, values=vals)

    def on_thumb_right_click(self, event, idx):
        self.active_thumb = idx
        try:
            self.ctx.tk_popup(event.x_root, event.y_root)
        finally:
            self.ctx.grab_release()

    def select_all(self):
        self._select_all(True)

    def select_none(self):
        self._select_all(False)

    def _select_all(self, value):
        for item_id, idx in self.tree_ids.items():
            item = self.preview_items[idx]
            item["selected"] = value
            vals = list(self.tree.item(item_id, "values"))
            vals[0] = self.tr("checked") if value else self.tr("unchecked")
            self.tree.item(item_id, values=vals)
        self._refresh_thumb_selection()

    def on_tree_click(self, event):
        if self.tree.identify_column(event.x) != "#1":
            return
        item_id = self.tree.identify_row(event.y)
        if not item_id or item_id not in self.tree_ids:
            return
        idx = self.tree_ids[item_id]
        item = self.preview_items[idx]
        item["selected"] = not item.get("selected", False)
        vals = list(self.tree.item(item_id, "values"))
        vals[0] = self.tr("checked") if item["selected"] else self.tr("unchecked")
        self.tree.item(item_id, values=vals)
        return "break"

    def on_tree_right_click(self, event):
        item_id = self.tree.identify_row(event.y)
        if item_id:
            self.tree.selection_set(item_id)
            try:
                self.ctx.tk_popup(event.x_root, event.y_root)
            finally:
                self.ctx.grab_release()

    def _selected_item(self):
        if self.view_mode == "thumb" and self.active_thumb is not None:
            if self.active_thumb < len(self.preview_items):
                return self.preview_items[self.active_thumb]
        sel = self.tree.selection()
        if not sel or sel[0] not in self.tree_ids:
            return None
        return self.preview_items[self.tree_ids[sel[0]]]

    def set_wallpaper(self):
        item = self._selected_item()
        if not item:
            return
        path = item.get("target", "")
        if not os.path.isfile(path):
            messagebox.showinfo(self.tr("app_title"), self.tr("wallpaper_missing"))
            return
        try:
            ok = ctypes.windll.user32.SystemParametersInfoW(20, 0, ctypes.c_wchar_p(path), 3)
            if not ok:
                raise OSError(ctypes.get_last_error() or "SystemParametersInfoW returned 0")
            self.log_text.insert("end", self.tr("wallpaper_ok") % path + "\n")
        except Exception as e:
            messagebox.showerror(self.tr("error"), self.tr("wallpaper_fail") % e)

    def open_selected_dir(self):
        item = self._selected_item()
        if not item:
            return
        folder = os.path.dirname(item.get("target", ""))
        if folder and os.path.isdir(folder):
            os.startfile(folder)
        else:
            messagebox.showerror(self.tr("error"), self.tr("open_fail") % folder)

    def browse(self, key):
        initial = self.vars[key].get() or None
        d = filedialog.askdirectory(initialdir=initial, title=self.tr("browse"))
        if d:
            self.vars[key].set(os.path.normpath(d))
            # Persist immediately: users expect a chosen folder to survive restart
            # without clicking "Save config" or closing the window normally.
            try:
                self.save_config(silent=True)
            except Exception:
                pass

    def autodetect(self):
        c = detect_cdm()
        i = detect_iris()
        if c:
            self.vars["lock_src"].set(c)
        if i:
            self.vars["bing_src"].set(i)
        self.save_config(silent=True)
        messagebox.showinfo(self.tr("autodetect"), self.tr("auto_msg") % (
            c or self.tr("not_found"), i or self.tr("not_found")))

    def open_target(self, key):
        folder = resolve_path(self.vars[key].get(), app_dir())
        if not folder:
            return
        try:
            os.makedirs(folder, exist_ok=True)
            os.startfile(folder)
        except OSError as e:
            messagebox.showerror(self.tr("error"), self.tr("open_fail") % e)

    def open_github(self):
        url = self.vars.get("github_url", tk.StringVar(value=DEFAULT_GITHUB_URL)).get().strip()
        if url:
            webbrowser.open(url)

    def show_about(self):
        url = self.vars.get("github_url", tk.StringVar(value=DEFAULT_GITHUB_URL)).get()
        messagebox.showinfo(self.tr("about_title"), self.tr("about_body") % (APP_VERSION, url))

    @staticmethod
    def option_defaults():
        return {"min_w": "800", "min_h": "600", "min_kb": "100",
                "date_from": "FileTime", "bing_mode": "Local", "market": "zh-CN",
                "bing_days": "1", "resolution": "1920x1080", "proxy": "",
                "retries": "3", "timeout": "20"}

    def show_options(self):
        if getattr(self, "_opt_win", None) and tk.Toplevel.winfo_exists(self._opt_win):
            self._opt_win.lift()
            return
        win = tk.Toplevel(self.root)
        self._opt_win = win
        win.title(self.tr("menu_options"))
        win.transient(self.root)
        win.resizable(False, False)
        body = ttk.Frame(win, padding=12)
        body.pack(fill="both", expand=True)
        spec = [("min_w", "min_w", 7, "opt_min_w_desc"),
                ("min_h", "min_h", 7, "opt_min_h_desc"),
                ("min_kb", "min_kb", 8, "opt_min_kb_desc"),
                ("date_from", "date_from", 10, "opt_date_from_desc"),
                ("bing_mode", "bing_mode", 9, "opt_bing_mode_desc"),
                ("market", "market", 8, "opt_market_desc"),
                ("bing_days", "days", 5, "opt_days_desc"),
                ("resolution", "resolution", 11, "opt_resolution_desc"),
                ("proxy", "proxy", 14, "opt_proxy_desc"),
                ("retries", "retries", 5, "opt_retries_desc"),
                ("timeout", "timeout", 6, "opt_timeout_desc")]
        desc_labels = []
        for idx, (key, label_key, width, desc_key) in enumerate(spec):
            row, col = divmod(idx, 3)
            base = row * 3
            ttk.Label(body, text=self.tr(label_key)).grid(
                row=base, column=col, sticky="w", padx=4, pady=(6, 0))
            if key in ("date_from", "bing_mode"):
                values = ["FileTime", "Today"] if key == "date_from" else ["Local", "Api", "Both"]
                ttk.Combobox(body, textvariable=self.vars[key], values=values,
                             width=width, state="readonly").grid(row=base + 1, column=col, sticky="w", padx=4)
            else:
                ttk.Entry(body, textvariable=self.vars[key], width=width).grid(
                    row=base + 1, column=col, sticky="w", padx=4)
            desc = ttk.Label(body, text=self.tr(desc_key), font=(FONT, 8),
                             wraplength=235, justify="left",
                             foreground=("#9a9a9a" if self.dark_var.get() else "#555555"))
            desc.grid(row=base + 2, column=col, sticky="w", padx=4, pady=(2, 2))
            desc_labels.append(desc)
        self._opt_desc_labels = desc_labels
        ttk.Label(body, text=self.tr("temp_note")).grid(
            row=12, column=0, columnspan=3, sticky="w", padx=4, pady=(6, 0))
        btns = ttk.Frame(body)
        btns.grid(row=13, column=0, columnspan=3, pady=(10, 0))
        ttk.Button(btns, text=self.tr("btn_save"), command=self._save_options_close).pack(side="left", padx=4)
        ttk.Button(btns, text=self.tr("close"), command=win.destroy).pack(side="left", padx=4)
        win.protocol("WM_DELETE_WINDOW", win.destroy)
        win.bind("<Escape>", lambda e: win.destroy())
        if hasattr(self, "dark_var"):
            self._theme_option_window(win)
        center_on_parent(win, self.root)

    def _save_options_close(self):
        try:
            self.save_config(silent=True)
        except Exception:
            pass
        if getattr(self, "_opt_win", None):
            self._opt_win.destroy()

    def _theme_option_window(self, win):
        dark = self.dark_var.get()
        bg = "#1f1f1f" if dark else "#f4f4f4"
        fg = "#e6e6e6" if dark else "#1a1a1a"
        base = "#333333" if dark else "#e6e6e6"
        win.configure(bg=bg)
        for w in win.winfo_children():
            try:
                w.configure(bg=bg, fg=fg)
            except Exception:
                pass
        for lab in getattr(self, "_opt_desc_labels", []):
            try:
                lab.configure(foreground=("#9a9a9a" if dark else "#555555"))
            except Exception:
                pass

    def config_path(self):
        return os.path.join(app_dir(), "config.ini")

    def load_config(self):
        cp = configparser.ConfigParser()
        p = self.config_path()
        if not os.path.isfile(p):
            self.save_config(silent=True)
            return
        try:
            cp.read(p, encoding="utf-8")
        except Exception:
            return
        mapping = {
            "lock_src": ("Paths", "SpotlightSource"), "bing_src": ("Paths", "BingSource"),
            "landscape": ("Paths", "LandscapeDir"), "portrait": ("Paths", "PortraitDir"),
            "bing_dir": ("Paths", "BingDir"), "temp_dir": ("Paths", "TempDir"),
            "min_w": ("Options", "MinWidth"), "min_h": ("Options", "MinHeight"),
            "min_kb": ("Options", "MinBytes"), "date_from": ("Options", "DateFrom"),
            "bing_mode": ("Bing", "Mode"), "market": ("Bing", "Market"),
            "bing_days": ("Bing", "Days"), "resolution": ("Bing", "Resolution"),
            "proxy": ("Bing", "Proxy"), "retries": ("Bing", "Retry"),
            "timeout": ("Bing", "Timeout"), "github_url": ("General", "GithubUrl"),
        }
        for key, (sec, opt) in mapping.items():
            if cp.has_option(sec, opt) and key in self.vars:
                self.vars[key].set(cp.get(sec, opt))
        if cp.has_option("Options", "MinBytes"):
            try:
                self.vars["min_kb"].set(str(int(cp.get("Options", "MinBytes")) // 1024))
            except ValueError:
                pass

    def save_config(self, silent=False):
        cp = configparser.ConfigParser()
        cp["Paths"] = {
            "SpotlightSource": self.vars["lock_src"].get(),
            "DesktopSpotlightSource": self.vars["bing_src"].get(),
            "BingSource": self.vars["bing_src"].get(),
            "LandscapeDir": self.vars["landscape"].get(),
            "PortraitDir": self.vars["portrait"].get(),
            "BingDir": self.vars["bing_dir"].get(),
            "TempDir": self.vars["temp_dir"].get(),
        }
        cp["Options"] = {
            "MinWidth": self.vars["min_w"].get(), "MinHeight": self.vars["min_h"].get(),
            "MinBytes": str(int(self.vars["min_kb"].get() or 0) * 1024),
            "DateFrom": self.vars["date_from"].get(), "CleanTemp": "1", "KeepLogs": "10",
        }
        cp["Bing"] = {
            "Mode": self.vars["bing_mode"].get(), "Market": self.vars["market"].get(),
            "Days": self.vars["bing_days"].get(), "Resolution": self.vars["resolution"].get(),
            "Proxy": self.vars["proxy"].get(), "Retry": self.vars["retries"].get(),
            "Timeout": self.vars["timeout"].get(),
        }
        cp["General"] = {
            "GithubUrl": self.vars.get("github_url", tk.StringVar(value=DEFAULT_GITHUB_URL)).get(),
            "Language": self.lang,
            "Theme": "Dark" if self.dark_var.get() else "Light",
            "ViewMode": "Thumb" if self.view_mode == "thumb" else "List",
        }
        updates = {sec: dict(cp[sec]) for sec in cp.sections()}
        try:
            write_config_preserving(self.config_path(), updates)
            if not silent:
                messagebox.showinfo(self.tr("btn_save"), self.tr("config_saved") % self.config_path())
        except Exception as e:
            if not silent:
                messagebox.showerror(self.tr("config_failed"), str(e))

    def set_language(self, code):
        if code == self.lang or self.running:
            return
        # The menu is still active inside its own callback; after(0) could still
        # destroy the menubar mid-callback, so give Tcl a short window to return.
        self.root.after(120, lambda: self._apply_language(code))

    def _apply_language(self, code, retry=0):
        if code == self.lang:
            return
        old = self.lang
        history = self.log_text.get("1.0", "end") if hasattr(self, "log_text") else ""
        self.lang = code
        self.lang_var.set(code)
        try:
            self._opt_win = None
            for w in list(self.root.winfo_children()):
                try:
                    w.destroy()
                except Exception:
                    pass
            self.vars = {}
            self.preview_items = []
            self.tree_ids = {}
            self.thumbs = []
            self.root.title("%s v%s" % (self.tr("app_title"), APP_VERSION))
            self.build_ui()
            self.load_config()
            self.apply_dpi_scaling()
            self.set_window_icon()
            self.apply_theme()
            if history.strip():
                self.log_text.insert("end", history)
            # Commit only after a successful rebuild. Writing Language first made
            # a failed switch look correct only after the next launch.
            self.save_config(silent=True)
        except Exception as e:
            self.lang = old
            self.lang_var.set(old)
            if retry < 2:
                self.root.after(250, lambda: self._apply_language(code, retry + 1))
            else:
                try:
                    self.log_text.insert("end", "language switch failed: %s\n" % e)
                except Exception:
                    pass

    def build_cfg(self, dry):
        def gi(key, default):
            try:
                return int(self.vars[key].get())
            except (ValueError, KeyError):
                return default
        return {
            "lock_src": self.vars["lock_src"].get(), "bing_src": self.vars["bing_src"].get(),
            "landscape": self.vars["landscape"].get() or r".\Output\Landscape",
            "portrait": self.vars["portrait"].get() or r".\Output\Portrait",
            "bing_dir": self.vars["bing_dir"].get() or r".\Output\Bing",
            "temp_dir": self.vars["temp_dir"].get(),
            "min_w": gi("min_w", 800), "min_h": gi("min_h", 600), "min_bytes": gi("min_kb", 100),
            "date_from": self.vars["date_from"].get(), "bing_mode": self.vars["bing_mode"].get(),
            "market": self.vars["market"].get(), "bing_days": gi("bing_days", 1),
            "resolution": self.vars["resolution"].get(), "proxy": self.vars["proxy"].get(),
            "retries": gi("retries", 3), "timeout": gi("timeout", 20),
            "dry_run": dry,
        }

    def set_busy(self, busy, text=None):
        self.running = busy
        for b in (getattr(self, "btn_scan", None), getattr(self, "btn_preview", None)):
            if b is not None:
                b["state"] = "disabled" if busy else "normal"
        self._set_round_enabled(not busy)
        if text:
            self.status["text"] = text

    def scan(self):
        if self.running:
            return
        self.set_busy(True, self.tr("running"))
        threading.Thread(target=self.worker_scan, args=(self.build_cfg(True),), daemon=True).start()

    def worker_scan(self, cfg):
        try:
            items = scan_preview(cfg, self.q.put, self.lang)
            self.q.put(("SCAN_DONE", items))
        except Exception:
            _cleanup_buffers()
            self.q.put(("ERROR", traceback.format_exc()))

    def populate_preview(self, items):
        self.tree.delete(*self.tree.get_children())
        for w in list(self.thumb_grid.winfo_children()):
            w.destroy()
        self.preview_items = items
        self.tree_ids = {}
        self.thumbs = []
        self.thumb_labels = {}
        self.active_thumb = None
        new_count = 0
        for idx, item in enumerate(items):
            photo = None
            if Image and ImageTk:
                try:
                    im = Image.open(item["path"])
                    im.thumbnail((78, 52))
                    if im.mode not in ("RGB", "RGBA"):
                        im = im.convert("RGB")
                    photo = ImageTk.PhotoImage(im)
                    self.thumbs.append(photo)
                except Exception:
                    photo = None
            item["photo"] = photo
            selected = not item.get("duplicate", False)
            item["selected"] = selected
            if selected:
                new_count += 1
            iid = self.tree.insert("", "end", values=(
                self.tr("checked") if selected else self.tr("unchecked"),
                item["tag"], item["date"], "%dx%d" % (item["w"], item["h"]),
                os.path.basename(item["target"]),
                self.tr("state_dup") if item.get("duplicate") else self.tr("state_new")))
            self.tree_ids[iid] = idx
            if item.get("duplicate"):
                self.tree.item(iid, tags=("dup",))
            if photo is not None:
                lab = tk.Label(self.thumb_grid, image=photo, cursor="hand2", padx=2, pady=2)
                lab.grid(row=idx // 6, column=idx % 6, padx=4, pady=4)
                lab.bind("<Button-1>", lambda e, i=idx: self.toggle_thumb(i))
                lab.bind("<Button-3>", lambda e, i=idx: self.on_thumb_right_click(e, i))
                self.thumb_labels[idx] = lab
        self._refresh_thumb_selection()
        self.thumb_grid.update_idletasks()
        self.thumb_canvas.configure(scrollregion=self.thumb_canvas.bbox("all"))
        self.set_view(self.view_mode)
        self.log_text.insert("end", self.tr("preview_done") % (len(items), new_count, len(items) - new_count) + "\n")
        self.status["text"] = self.tr("ready")

    def start(self, dry):
        if self.running:
            return
        selected = None
        if not dry and self.preview_items:
            selected = [it for it in self.preview_items if it.get("selected")]
            if not selected:
                messagebox.showinfo(self.tr("app_title"), self.tr("no_selection"))
                return
        self.set_busy(True, self.tr("running_dry") if dry else self.tr("running"))
        cfg = self.build_cfg(dry)
        threading.Thread(target=self.worker, args=(cfg, selected), daemon=True).start()

    def worker(self, cfg, selected):
        try:
            stats = run_export(cfg, self.q.put, self.lang, selected)
            self.q.put(("DONE", stats, cfg["dry_run"]))
        except Exception:
            _cleanup_buffers()
            self.q.put(("ERROR", traceback.format_exc()))

    def pump(self):
        while True:
            try:
                item = self.q.get_nowait()
            except queue.Empty:
                break
            try:
                if isinstance(item, tuple) and item[0] == "SCAN_DONE":
                    self.populate_preview(item[1])
                    self.set_busy(False, self.tr("ready"))
                elif isinstance(item, tuple) and item[0] == "DONE":
                    _tag, stats, dry = item
                    self.log_text.insert("end", self.tr("done_dry" if dry else "done") % stats["duplicate"] + "\n")
                    self.status["text"] = self.tr("ready")
                    self.set_busy(False)
                elif isinstance(item, tuple) and item[0] == "ERROR":
                    self.log_text.insert("end", item[1] + "\n")
                    self.status["text"] = self.tr("error")
                    self.set_busy(False, self.tr("error"))
                else:
                    self.log_text.insert("end", str(item) + "\n")
            except Exception:
                # A UI-side exception must never leave the controls disabled
                # permanently or stop the queue pump.
                self.log_text.insert("end", "UI dispatch error:\n" + traceback.format_exc() + "\n")
                self.set_busy(False, self.tr("error"))
            self.log_text.see("end")
        self.root.after(100, self.pump)


def main():
    enable_dpi_awareness()
    root = tk.Tk()
    App(root)
    root.mainloop()


if __name__ == "__main__":
    main()
