# LiveTranslate Original First

适用于 [LiveTranslate v1.0.2](https://github.com/TheDeathDragon/LiveTranslate/tree/v1.0.2) 的 Windows 便携版补丁。历史悬浮窗按每条消息先显示原文，再在下方显示译文，保留字体、流式翻译和选词逻辑。独立字幕窗口的顺序仍可在原设置里配置。

本仓库提供补丁和测试。首次构建及下载模型需要联网，选用本地识别和翻译模型后，处理音频无需云端 API 密钥。模型、运行库和 Windows 可执行文件需另行获取或构建。

## 本地翻译启动保护

启动时只加载已选模型。未配置翻译模型、本地模型尚未就绪或启动失败时，悬浮窗只显示原文。这段时间的字幕不会补译。模型就绪后，新句子恢复流式翻译。切换模型时，排队的旧字幕不会转交给新模型。已发送的请求无法撤回。

内置本地翻译只连接本机的 127.0.0.1，禁用代理及 HTTP 重定向。请检查当前选中的模型，保存在设置里的云端模型仍可使用。本保护仅覆盖定制版的字幕翻译请求。原版、远程语音识别和手动开启的 OBS 局域网共享均不在此范围内。详见[启动问题修复记录](docs/history/2026-12-18-local-translation.md)。

## 调整历史悬浮窗

鼠标靠近窗口边缘、指针变成双向箭头后，按住左键拖动。拖左右边调整宽度，拖上下边调整高度，拖四角同时调整宽高。要移动整个窗口，拖动标题栏空白处即可。松开鼠标后，程序会保存位置和尺寸，下次启动时恢复。

最小尺寸为 264 × 96 个逻辑像素，可扩展到屏幕可用区域。宽度小于 360 或高度小于 136 时，底部状态栏会自动收起，放大后恢复。打开鼠标穿透时，边缘仍可拖动。独立字幕窗口沿用上游布局。

## 构建与验证

在 Windows x64 上准备 Git、uv 和 Python 3.12。解压[上游 v1.0.2 源码](https://github.com/TheDeathDragon/LiveTranslate/archive/refs/tags/v1.0.2.zip)，进入源码根目录，将 `$patch` 指向本仓库。以下命令使用 PowerShell 7，示例假设两个目录相邻。

```powershell
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $true
$patch = (Resolve-Path '..\LiveTranslate-OriginalFirst').Path
git apply --check "$patch\original-first.patch"
git apply "$patch\original-first.patch"
uv venv --python 3.12 .venv
$py = '.\.venv\Scripts\python.exe'
uv pip install --python $py -r requirements-min.txt
uv pip install --python $py --no-deps -r requirements-ui.txt
uv pip install --python $py -r packaging\requirements-build.txt
& $py packaging\make_icon.py .tmp\icon
& $py -m PyInstaller --clean packaging\livetranslate.spec
uv pip install --python $py pytest
& $py -m pytest -q "$patch\test_original_first.py" "$patch\test_local_guard.py" tests\test_overlay.py tests\test_stable_subtitles.py tests\test_local_model_switch.py
```

## 使用与恢复

解压[上游 v1.0.2 发布页](https://github.com/TheDeathDragon/LiveTranslate/releases/tag/v1.0.2)的 `LiveTranslate-stable-Portable.zip`。已有便携版的用户请先退出 LiveTranslate 并备份本机设置。将构建结果 `dist\LiveTranslate` 整个目录复制到便携版根目录下的空目录 `original-first`，保留官方 `current` 目录。补丁让两个版本共用根目录的 `data`，包括模型、设置和单实例锁。只运行其中一个版本。

将快捷方式指向 `original-first\LiveTranslate.exe`。使用主悬浮窗时关闭独立字幕窗口，将字幕更新设为「实时」。验证新消息先显示原文，随后在下方更新译文。

恢复时退出定制版，将快捷方式改回根目录的 `LiveTranslate.exe`。上游升级后需重新检查补丁并构建。模型、设置、日志和可执行文件均保留在本机。

## 离线英译中

下面的设置适合用耳机或扬声器观看英文直播。先按上面的方法启动定制版，首次向导中选择本地模型。

| 设置页面 | 建议选项 |
| --- | --- |
| 常用 | 说话语言选英语，翻译成中文。在「本地模型」中下载并选用 Hy-MT3 1.8B。 |
| 识别 | 系统声音选正在播放音频的设备，麦克风选「禁用」。 |
| 识别 | 有合适的 NVIDIA 显卡时，选择 Whisper、CUDA 加速和 `large-v3-turbo`。若使用 CPU，可先试 Sherpa 的 SenseVoice int8。 |
| 识别 | 开启「边说边识别」，识别间隔设为 1 秒，确认方式选「两次一致」。 |
| 翻译 | 字幕更新选「实时」，让英文先显示，中文翻译随后逐步补上。 |

可以用本地英文视频验证。播放几句后，主悬浮窗中应能看到多条上英下中的记录。识别间隔不等于整句翻译耗时，语速和停顿也会影响字幕出现的时间。

**隐私提示**　系统声音可能包含其他应用的音频。可在「系统」中关闭「自动保存字幕记录」，但此版本的本地运行日志仍可能包含原文和译文。请勿公开 `data` 目录。

上游代码的授权见 [LICENSE.upstream](LICENSE.upstream)。
