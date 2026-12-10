FocusExtractor 绿色便携版 使用说明

一、运行（主入口）
  双击 FocusExtractor.exe（当前版本 1.1.2）。单文件程序，无需安装、无需管理员权限。
  窗口支持鼠标点击与键盘 Tab / Enter：可浏览选择各文件夹、自动探测系统路径、
  扫描缩略图并勾选导出、空跑预览、开始导出、保存/加载配置，运行日志在「日志」标签页实时显示。
  三个目标目录（横图 / 竖图 / Bing）的文字区域是隐藏按钮：点击文字即打开当前指定目录，
  外观与普通标签一致，鼠标移上去变为手型，无额外 open_* 按钮。
  关闭窗口时自动把五个路径写回 config.ini，下次启动直接沿用，无需重新探测或手工选择。
  菜单栏：文件（保存/加载配置、退出）、视图（扫描缩略图、深色主题、打开输出根目录）、
  设置（简体中文 / 繁體中文 / English）、帮助（GitHub 项目页、关于）。
  缩略图列表右键可「设为桌面壁纸」或「打开所在文件夹」。
  窗口图标与 exe 图标统一为 app.ico；高分屏已声明 DPI 感知，字体不会因位图拉伸而模糊。
  Start-Export.bat 与 FocusExtractor.ps1 是早期命令行版本，保留仅供参考，不是主入口。
  整个目录可复制到任意位置（包括 U 盘），配置与输出默认都相对于 exe 所在目录。

  config.ini 是否随 exe 一起分发：不是运行必需。单独分发 exe 时，首次运行会自动生成
  默认 config.ini；若要预设路径给朋友复用，把 config.ini 与 exe 一起打包即可。
  README.md 与 .gitignore 是 GitHub 仓库用文件，普通用户可不携带。

二、目录结构（首次运行后生成）
  FocusExtractor\
    FocusExtractor.exe    单文件 GUI 程序（主入口，v1.1.2，UPX 压缩）
    FocusExtractorGUI.py  GUI 源码（可用于重新构建）
    app.ico               窗口与 exe 共用的统一图标
    make_icon.py          图标生成脚本（需 Pillow）
    README.md             GitHub 仓库说明
    .gitignore            GitHub 忽略规则
    config.ini            配置文件（关闭窗口自动保存，也可手工编辑，注释会保留）
    state.json            持久哈希索引（首次扫描后生成，加速后续启动）
    docs\screenshot.png   界面截图
    LICENSE               MIT 许可
    Start-Export.bat      早期命令行启动器（参考）
    FocusExtractor.ps1    早期命令行逻辑（参考）
    Output\
      Landscape\          锁屏聚焦横图（1920x1080 等）
      Portrait\           锁屏聚焦竖图（1080x1920 等）
      Bing\               桌面聚焦 / Bing 图，单一目录，横竖混排
    Logs\                 运行日志，自动保留最近 10 份
    build\ dist\          PyInstaller 构建中间产物，可删除
  临时缓冲默认在系统 %TEMP%\FocusExtractor_<随机>，运行结束强制删除；
  正常关闭窗口、导出出错、异常退出三条路径都会清理，不保留可选项。

三、图源与路径
  1) 锁屏聚焦（Export 到 Landscape / Portrait）
     %LOCALAPPDATA%\Packages\Microsoft.Windows.ContentDeliveryManager_cw5n1h2txyewy\LocalState\Assets
     源文件无扩展名，其中混有横图、竖图、图标和缩略图。
  2) 桌面聚焦 / Bing（Export 到 Bing 单一目录）
     %LOCALAPPDATA%\Packages\MicrosoftWindows.Client.CBS_cw5n1h2txyewy\LocalCache\Microsoft\IrisService
     Windows 11 路径。若本机未开启桌面聚焦，该目录可能不存在，程序会明确告警并跳过，
     Bing 目录因此为空，属预期行为而非故障。本机实测：BackgroundType=3 但 IrisService 目录不存在，
     当前壁纸指向系统内置 image_0.jpg，即桌面聚焦未实际下载图片。
     系统内置回退图位于 C:\Windows\SystemApps\MicrosoftWindows.Client.CBS_cw5n1h2txyewy\DesktopSpotlight\Assets\Images
     它不是下载图片，默认不导出；如需导出，在 config.ini 中把 BingSource 指向该目录。
  3) 当前生效壁纸（仅参考，不导出）
     注册表 HKCU\Control Panel\Desktop\WallPaper
     %APPDATA%\Microsoft\Windows\Themes\TranscodedWallpaper

四、命名与去重
  文件名格式：yyyymmdd_Source_Hash8_WidthxHeight.ext
  例：20261208_Lock_07f55c88_1080x1920.jpg
  Source: Lock=锁屏聚焦，Bing=桌面聚焦/Bing。
  Hash8 为内容 SHA256 前 8 位；扩展名按真实文件头判定（jpg / png / webp）。
  重复校验：运行前递归扫描 Landscape / Portrait / Bing 三个目标目录（含子目录），
  对已有文件逐一计算整文件 SHA256 建立索引；新文件只要内容与其中任意一份相同即跳过，
  与文件名、日期、扩展名无关。每次跳过在日志中输出 SKIP DUPLICATE <来源> <哈希前8位>，
  状态栏显示"跳过重复 N"，汇总行给出 duplicate 计数。
  持久索引：state.json 记录目标目录中每个文件的大小、修改时间与 SHA256，
  只对新增或变化的文件重新哈希；从旧版升级时删除 state.json 可强制全量重建。
  导出清单：每次真实导出在 Output\export_manifest_YYYYMMDD_HHMMSS.csv 写入
  导出时间、来源标签、源文件、目标文件、图片日期、完整 SHA256、分辨率、格式与字节数。

五、配置要点（config.ini）
  [Paths] 下所有路径支持绝对路径、相对路径（相对本目录）与环境变量。
  源路径留空表示自动探测。目标路径可改到任意盘符。
  [Options]
    MinWidth / MinHeight / MinBytes：过滤阈值，默认 800 / 600 / 100000。
    DateFrom：FileTime=用文件修改时间，Today=用运行当天日期。
    CleanTemp：此项已废弃，程序忽略其值，临时缓冲一律强制清理。
  [Bing]
    Mode=Local 为当前选定模式，只从本地桌面聚焦缓存提取。
    若本机无桌面聚焦缓存，可改为 Api（在线下载）或 Both（本地优先、API 补齐）。
    Api 模式使用 Bing 官方接口，Market 默认 zh-CN，Days 为获取天数（0 起算），
    Resolution 可选 1920x1080 / UHD / 1080x1920；竖版为同源适配裁切，不是独立素材。
    Proxy 留空=使用系统代理，direct=不使用代理，也可填 http://host:port。
    Retry 为每次请求的最大尝试次数，Timeout 为超时秒数；失败按指数退避重试并写日志。
  [General]
    Language 可选 zh-CN / zh-TW / en；Theme 可选 Light / Dark。

六、限制
  WebP 仅支持 VP8X 容器；VP8 / VP8L 会被判为非图片并跳过（锁屏聚焦缓存通常为 JPEG，不受影响）。
  正方形图片跳过。
  低于阈值的图标与缩略图跳过。
  脚本对源目录全程只读，不删除、不修改系统缓存。
  单文件 exe 由 PyInstaller 在 %TEMP%\_MEIxxxx 解压运行；正常关闭窗口会自动清理该目录，
  若用任务管理器强制结束进程则可能残留（实测每个约 24 MB），需手工删除。
  旧脚本 Focus Renew .bat 会删除缓存并重新注册系统包，属于系统级操作，本工具不包含该行为。

七、版权与免责声明
  本工具只做本地文件复制与重命名，不下载、不破解、不绕过任何版权保护机制。
  壁纸图片版权归原作者（Microsoft 及其内容合作伙伴）所有，仅供个人学习与备份使用，
  不得用于商业用途或再分发。本程序代码采用 MIT 许可，见 LICENSE。
