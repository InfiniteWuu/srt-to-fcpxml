#!/usr/bin/env bash
# 从源码重建 SRT转FCPXML.app（Automator droplet 等价外壳 + Python 转换器）
set -euo pipefail
cd "$(dirname "$0")"

APP_NAME="SRT转FCPXML"
APP="$APP_NAME.app"
BUNDLE_ID="local.srt-to-fcpxml"

if ! command -v osacompile >/dev/null 2>&1; then
  echo "错误：找不到 osacompile，需要 macOS 自带的 AppleScript 工具。" >&2
  exit 1
fi

rm -rf "$APP"
osacompile -o "$APP" main.applescript

# 转换器随包分发，AppleScript 通过 `path to resource` 定位它
cp srt2fcpxml.py "$APP/Contents/Resources/srt2fcpxml.py"
chmod +x "$APP/Contents/Resources/srt2fcpxml.py"

PLIST="$APP/Contents/Info.plist"
# droplet 默认名字是 "applet"，改成可读名称
/usr/libexec/PlistBuddy -c "Set :CFBundleName $APP_NAME" "$PLIST"
/usr/libexec/PlistBuddy -c "Add :CFBundleIdentifier string $BUNDLE_ID" "$PLIST" 2>/dev/null \
  || /usr/libexec/PlistBuddy -c "Set :CFBundleIdentifier $BUNDLE_ID" "$PLIST"

# 只把 .srt 关联到这个应用，而不是 droplet 默认的“所有文件”
/usr/libexec/PlistBuddy -c "Set :CFBundleDocumentTypes:0:CFBundleTypeExtensions:0 srt" "$PLIST" 2>/dev/null || true
/usr/libexec/PlistBuddy -c "Set :CFBundleDocumentTypes:0:CFBundleTypeRole Editor" "$PLIST" 2>/dev/null || true
/usr/libexec/PlistBuddy -c "Delete :CFBundleDocumentTypes:0:CFBundleTypeOSTypes" "$PLIST" 2>/dev/null || true

# 去掉 osacompile 写入的一堆无关隐私用途说明，它们在“系统设置”里会显示成奇怪的权限请求
for key in NSHomeKitUsageDescription NSAppleMusicUsageDescription NSCalendarsUsageDescription \
           NSSiriUsageDescription NSCameraUsageDescription NSMicrophoneUsageDescription \
           NSAppleEventsUsageDescription NSRemindersUsageDescription NSContactsUsageDescription \
           NSPhotoLibraryUsageDescription NSSystemAdministrationUsageDescription \
           NSDesktopFolderUsageDescription NSDocumentsFolderUsageDescription \
           NSDownloadsFolderUsageDescription; do
  /usr/libexec/PlistBuddy -c "Delete :$key" "$PLIST" 2>/dev/null || true
done

# 只保留必要的文件访问说明
/usr/libexec/PlistBuddy -c "Add :NSDocumentsFolderUsageDescription string 需要读取你选择的 SRT 文件并在同目录写入 FCPXML。" "$PLIST" 2>/dev/null || true

codesign --force --deep -s - "$APP" 2>/dev/null || echo "提示：临时签名失败，应用仍可直接运行。"

echo "已生成：$(pwd)/$APP"
echo "可直接运行：open \"$APP_NAME.app\"    或把 .srt 文件拖到图标上"
