# SRT 转 FCPXML

把 SRT 字幕转成 Final Cut Pro 的 FCPXML，在时间线上生成**可编辑的基础字幕（Basic Title）**，而不是烧录进画面。

因为 FCP 没有原生的字幕导入，手工对轴很费时间。这个工具把 SRT 的每条字幕按时间码摆上轨道，字号、字体、位置统一预设好，进 FCP 后可以直接改文字和样式。

## 两种用法

**拖放使用（图形界面）**

把 `.srt` 文件拖到 `SRT转FCPXML.app` 图标上，或双击 app 后选择文件。会弹出帧率选择框，选完即在**原 SRT 所在目录**生成同名 `.fcpxml`。

可以选择多个字幕文件一次处理，失败的会单独列出原因。

**命令行使用**

```bash
python3 srt2fcpxml.py -srt 字幕.srt -fd 25
python3 srt2fcpxml.py -srt 字幕.srt -fd 29.97 -width 3840 -height 2160
```

| 参数 | 默认 | 说明 |
|---|---|---|
| `-srt` | 必填 | 输入 SRT 路径 |
| `-fd` | `25` | 项目帧率 |
| `-width` / `-height` | `1920` / `1080` | 序列分辨率 |

支持的帧率：`23.98`、`24`、`25`、`29.97`、`30`、`50`、`59.94`、`60`。非整数帧率按 `1001/24000`、`1001/30000`、`1001/60000` 的精确有理数换算，不会累计漂移。

## 输出规格

生成的 `.fcpxml` 是 FCPXML 1.7，导入后在事件库里生成一个同名的项目和事件：

- 每条字幕是一个 `Basic Title` 片段，位于 `lane 1`
- 字体 `PingFang SC` Semibold，52pt，白色，带 5×315 偏移的黑色阴影
- 字幕居中偏下（`Position` 值 `0 -450`，对应 1080p 序列）
- 片段名带序号，如 `1. 第一句字幕`，便于在时间线上定位

## 编码兼容

SRT 文件的实际编码很杂，这个工具会按顺序尝试：UTF-8（含 BOM）→ UTF-16（有 BOM）→ 容错 UTF-8 → GB18030 → Big5。

两种情况值得说明：

- **GBK / GB18030 字幕**（老版本 Windows 工具导出）可直接读，不会乱码
- **少量字节损坏的 UTF-8** 文件也能处理。这类文件在 whisper 输出或手工编辑后偶尔出现，严格解码会直接抛异常；这里会保留能解码的部分继续转换

## 安装

**下载现成的 app**

从 [Releases](../../releases) 下载 `SRT-to-FCPXML.zip`，解压后把 app 拖进「应用程序」。

这个 app 用的是临时（adhoc）签名，没有经过 Apple 公证，首次打开会被 Gatekeeper 拦下。在图标上**右键 → 打开**，确认一次即可，之后正常双击。或者命令行解除隔离：

```bash
xattr -dr com.apple.quarantine "/Applications/SRT转FCPXML.app"
```

**从源码构建**

需要 macOS 自带的 `osacompile`（系统自带，无需安装）：

```bash
./build.sh
```

会在当前目录生成 `SRT转FCPXML.app`，结构与原版一致：Automator droplet 外壳 + 随包的 Python 转换器。

## 依赖

命令行与 app 内部都调用 `/usr/bin/python3`。macOS 12 之后系统不再预装 Python，需要装一次 Xcode Command Line Tools：

```bash
xcode-select --install
```

装完 `python3 --version` 能输出即可。转换器本身**没有任何第三方依赖**，只用标准库。

## 在 FCP 中使用

1. 文件 → 导入 → XML，选择生成的 `.fcpxml`
2. 事件库里出现同名项目和事件
3. 打开项目，字幕已经在时间线上，逐条改文字或整体调样式
4. 需要批量改字体时，选中全部字幕片段统一改

如果导入后字幕位置偏了，说明序列分辨率和生成时不一致，用对应的 `-width` / `-height` 重新生成即可。

## 已知限制

- 只处理 SRT，不支持 ASS / VTT / SCC
- 字幕样式是固定的一套预设，没有做成可配置
- 生成的 FCPXML 依赖本机存在 `Basic Title` 效果（FCP 自带，正常安装都有）
- 不处理 SRT 里的斜体、颜色等内联标记，会当作纯文本保留
- 大批量字幕（数千条）会让 FCP 导入变慢，属于 FCP 自身表现

## 来源说明

这个仓库是从一个已有的 `SRT转FCPXML.app` 里还原出来的：Python 转换器取自 app 包内的 `Contents/Resources/`，Automator 外壳通过 `osadecompile` 反编译得到 AppleScript 源码。还原后做了两处调整：

1. 统一脚本文件名为 `srt2fcpxml.py`
2. 修掉硬编码 UTF-8 解码导致的崩溃，加入编码回退（见上文「编码兼容」）

FCPXML 的结构与样式参考 [GanymedeNil/srt2fcpxml](https://github.com/GanymedeNil/srt2fcpxml) v2.0.1，但这里是独立的纯 Python 实现，不依赖该项目。

## 许可

MIT，见 [LICENSE](LICENSE)。
