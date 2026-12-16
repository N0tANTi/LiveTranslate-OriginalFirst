# LiveTranslate Original First

适用于 [LiveTranslate v1.0.2](https://github.com/TheDeathDragon/LiveTranslate/tree/v1.0.2) 的 Windows 便携版补丁。历史悬浮窗按每条消息先显示原文，再在下方显示译文，保留字体、流式翻译和选词逻辑。独立字幕窗口的顺序仍可在原设置里配置。

## 构建与验证

在 Windows x64 上准备 Git、uv 和 Python 3.12。解压上游 v1.0.2 源码，进入源码根目录，将 `$patch` 指向本仓库。以下命令使用 PowerShell 7，示例假设两个目录相邻。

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
& $py -m pytest -q "$patch\test_original_first.py" tests\test_overlay.py tests\test_stable_subtitles.py
```

## 使用与恢复

退出正在运行的 LiveTranslate，备份本机设置。将构建结果 `dist\LiveTranslate` 整个目录复制到便携版根目录下的空目录 `original-first`，保留官方 `current` 目录。补丁让两个版本共用根目录的 `data`，包括模型、设置和单实例锁。只运行其中一个版本。

将快捷方式指向 `original-first\LiveTranslate.exe`。使用主悬浮窗时关闭独立字幕窗口，将字幕更新设为「实时」。验证新消息先显示原文，随后在下方更新译文。

恢复时退出定制版，将快捷方式改回根目录的 `LiveTranslate.exe`。上游升级后需重新检查补丁并构建。模型、设置、日志和可执行文件均保留在本机。

上游代码的授权见 [LICENSE.upstream](LICENSE.upstream)。
