# FocusExtractor

Windows 聚焦壁纸导出器 v1.1.2。把 Windows 10/11 锁屏「Windows 聚焦」缓存中的原始图片导出为真实图片文件，按分辨率分入 `Landscape` / `Portrait`；桌面聚焦（Bing）图片单独保存到独立目录。

单文件 GUI 可执行程序，无需安装 Python，无需管理员权限，可放 U 盘携带。

![FocusExtractor 主界面](docs/screenshot.png)

## 功能

- 自动探测锁屏聚焦缓存；五个路径（两个源、三个目标）全部支持手工指定，选定目录后立即写回 `config.ini`，重开即生效。
- **缩略图预览与勾选导出**：先扫描生成预览。默认「列表」模式，只显示勾选框与文字信息；点击右上角「▣」切换到「缩略图」模式，只显示小图，选中项以蓝色边框标识，无其他列表信息。两种模式勾选状态实时同步，重复项默认不勾选。
- **三个目标目录快捷打开**：直接点击「横图输出 Landscape」「竖图输出 Portrait」「Bing 输出」文字区域即打开当前指定目录（隐藏按钮，无额外图标）；菜单「视图 → 打开输出根目录」可打开 `Output`。
- **持久哈希索引**：`state.json` 记录目标目录中每个文件的大小、修改时间与 SHA256，仅对新增或变化的文件重新哈希，目标目录很大时启动明显加快。该文件只存索引（键为目标目录的绝对路径），不保存任何用户配置；路径配置一律在 `config.ini`。
- **导出清单 CSV**：每次真实导出在 `Output\export_manifest_YYYYMMDD_HHMMSS.csv` 记录导出时间、来源标签、源文件、目标文件、图片日期、完整 SHA256、分辨率、格式与字节数（UTF-8 BOM，Excel 可直接打开）。
- **深色主题**：菜单「视图 → 深色主题」切换，随配置保存。
- **右键设为桌面壁纸**：在缩略图列表右键，可设为桌面壁纸或打开所在文件夹。
- **Bing API 增强**：可配置代理（`direct` 表示禁用代理）、重试次数与超时秒数；失败按指数退避重试并写日志。
- **菜单栏**：文件（保存/加载配置、退出）、视图（扫描、主题、输出目录）、设置（选项…、语言，当前语言前带 ✓）、帮助（GitHub 项目页、关于）。程序简介并入「关于」对话框；最小尺寸、Bing 模式、代理等非常用设置收进「设置 → 选项…」弹窗，主界面只保留路径与操作，窗口更紧凑。
- 按真实文件头识别 JPEG / PNG / WebP，解析宽高后分流；正方形与低于阈值的图标、缩略图跳过。
- 目标目录递归扫描，按整文件 SHA256 去重；内容相同即跳过，日志记录 `SKIP DUPLICATE`。
- 命名格式 `yyyymmdd_Source_Hash8_WidthxHeight.ext`，可追溯、天然去重。
- 中间缓冲强制清理：正常完成、导出出错、窗口关闭三条路径均无残留。
- DPI 感知声明，高分屏下字体不因位图拉伸而模糊。
- **主操作突出**：「开始导出」是右侧唯一的圆形强调按钮，4 倍超采样抗锯齿渲染、悬停高亮、运行中置灰，可用 Tab/Enter 触发；次要按钮集中在左侧。
- **选项弹窗**：相对主窗口居中显示，11 个设置项逐项附简要说明，避免用户不知道如何选。首次运行即可切换语言，无需重启。

## 下载与运行

从 Releases 下载 `FocusExtractor.exe`（以及可选的 `SHA256SUMS.txt`），双击运行。首次运行会在 exe 同目录生成默认 `config.ini`。

校验文件完整性的 Windows 命令：

```bat
certutil -hashfile FocusExtractor.exe SHA256
```

或在 PowerShell 中：

```powershell
Get-FileHash .\FocusExtractor.exe -Algorithm SHA256
```

`config.ini` 不是运行必需文件；若要预设路径后分发给他人，把它与 exe 一起打包即可。若从旧版升级，建议删除旧的 `state.json` 让索引重建一次。

## 图源

| 图源 | 位置 | 去向 |
|---|---|---|
| 锁屏聚焦（CDM） | `%LOCALAPPDATA%\Packages\Microsoft.Windows.ContentDeliveryManager_*\LocalState\Assets` | `Landscape` / `Portrait` |
| 桌面聚焦（IrisService） | `%LOCALAPPDATA%\Packages\MicrosoftWindows.Client.CBS_cw5n1h2txyewy\LocalCache\Microsoft\IrisService` | `Bing` 单一目录 |
| Bing 在线接口 | `https://www.bing.com/HPImageArchive.aspx`（`Bing.Mode=Api` 时启用） | `Bing` 单一目录 |

桌面聚焦未启用时 IrisService 目录不存在，程序会明确告警并跳过，`Bing` 目录为空属预期行为。Bing 官方接口默认只返回横版 1920×1080；把 `Resolution` 改为 `UHD` 或 `1080x1920` 可得到 4K 或竖版，但竖版属于同一素材的适配裁切。

## 配置

```ini
[Paths]
SpotlightSource=           ; 留空自动探测
BingSource=                ; 留空自动探测
LandscapeDir=.\Output\Landscape
PortraitDir=.\Output\Portrait
BingDir=.\Output\Bing
TempDir=                   ; 留空使用系统临时目录

[Options]
MinWidth=800
MinHeight=600
MinBytes=100000
DateFrom=FileTime          ; FileTime / Today
CleanTemp=1                ; 已废弃，缓冲一律强制清理

[Bing]
Mode=Local                 ; Local / Api / Both
Market=zh-CN
Days=1
Resolution=1920x1080       ; 1920x1080 / UHD / 1080x1920
Proxy=                     ; 留空=系统设置；direct=不使用代理
Retry=3
Timeout=20

[General]
GithubUrl=https://github.com/iGenomed/FocusExtractor
Language=zh-CN             ; zh-CN / zh-TW / en
Theme=Light                ; Light / Dark
```

## 从源码构建

```bat
py -3.15 -m venv .venv
.venv\Scripts\pip install pyinstaller pillow
.venv\Scripts\python make_icon.py
winget download --id UPX.UPX --accept-package-agreements --accept-source-agreements
.venv\Scripts\pyinstaller --onefile --windowed --name FocusExtractor ^
  --icon app.ico --add-data "app.ico;." ^
  --upx-dir "<解压出的 upx.exe 所在目录>" FocusExtractorGUI.py
```

打包器版本：PyInstaller 6.22.3；Python 3.15 + tkinter 9.0；UPX 5.3.1。UPX 仅用于压缩，不随程序分发。

## 版权与免责声明

本工具仅做本地文件复制与重命名，不下载、不破解、不绕过任何版权保护机制。壁纸图片版权归原作者（Microsoft 及其内容合作伙伴）所有，仅供个人学习、研究与备份使用。请勿将导出的图片用于商业用途或再分发。

## 已知限制

- WebP 仅支持 VP8X 容器，VP8 / VP8L 跳过（锁屏聚焦缓存通常为 JPEG）。
- 对源目录全程只读，不删除、不修改系统缓存，不含重置聚焦缓存的系统级操作。
- 单文件 exe 由 PyInstaller 在 `%TEMP%\_MEIxxxx` 解压运行；正常关闭窗口会自动清理，用任务管理器强制结束进程可能残留该目录，需手工删除。
- 缩略图预览只覆盖本地源；`Api` 模式在线图片不进入预览列表。
- `state.json` 以「路径 + 大小 + 修改时间」判定缓存命中；若外部程序原地替换文件且保持三者不变，哈希可能沿用旧值。
- exe 图标内嵌于文件资源（app.ico，含 16–256px 七种尺寸）。反复覆盖打包后，Windows 资源管理器可能仍显示旧版默认图标，这是系统图标缓存未刷新所致，不影响程序本身：重启资源管理器或注销后重登即恢复；程序启动时也会主动通知Shell刷新关联。窗口标题栏图标始终实时读取内嵌图标。

## 许可

MIT，见 [LICENSE](LICENSE)。
