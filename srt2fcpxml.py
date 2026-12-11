#!/usr/bin/env python3
"""Dependency-free local SRT to FCPXML converter.

Produces editable Basic Title clips using the same FCPXML structure and styling
as GanymedeNil/srt2fcpxml v2.0.1.
"""

from __future__ import annotations

import argparse
import html
import re
from dataclasses import dataclass
from pathlib import Path


SUPPORTED_RATES = {
    "23.98": (1001, 24000),
    "24": (1, 24),
    "25": (1, 25),
    "29.97": (1001, 30000),
    "30": (1, 30),
    "50": (1, 50),
    "59.94": (1001, 60000),
    "60": (1, 60),
}


@dataclass
class Cue:
    start_ms: int
    end_ms: int
    text: str


TIME_RE = re.compile(
    r"^\s*(\d{1,3}):(\d{2}):(\d{2})[,.](\d{3})\s*-->\s*"
    r"(\d{1,3}):(\d{2}):(\d{2})[,.](\d{3})(?:\s+.*)?$"
)


def milliseconds(parts: tuple[str, str, str, str]) -> int:
    hours, minutes, seconds, millis = map(int, parts)
    return ((hours * 60 + minutes) * 60 + seconds) * 1000 + millis


def decode_srt(raw: bytes) -> str:
    """Decode subtitle bytes, tolerating legacy encodings and minor corruption.

    Whisper output and subtitles exported from older Windows tools are often
    GBK/GB18030, and hand-edited files occasionally contain a truncated UTF-8
    sequence. Raising UnicodeDecodeError on those would lose the whole file, so
    fall back progressively instead.
    """
    if raw.startswith(b"\xef\xbb\xbf"):
        return raw.decode("utf-8-sig", errors="replace")
    if raw.startswith((b"\xff\xfe", b"\xfe\xff")):
        return raw.decode("utf-16", errors="replace")
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        pass
    relaxed = raw.decode("utf-8", errors="replace")
    # A handful of broken bytes still means the file is UTF-8; only give up on it
    # when replacements are more than ~0.5% of the text.
    if relaxed.count("\ufffd") <= max(1, len(relaxed) // 200):
        return relaxed
    for encoding in ("gb18030", "big5"):
        try:
            return raw.decode(encoding)
        except UnicodeDecodeError:
            continue
    return relaxed


def parse_srt(path: Path) -> list[Cue]:
    content = decode_srt(path.read_bytes()).replace("\r\n", "\n").replace("\r", "\n")
    cues: list[Cue] = []
    lines = content.split("\n")
    index = 0
    while index < len(lines):
        line = lines[index].strip()
        match = TIME_RE.match(line)
        if not match and line.isdigit() and index + 1 < len(lines):
            index += 1
            match = TIME_RE.match(lines[index].strip())
        if not match:
            index += 1
            continue
        start_ms = milliseconds(match.groups()[:4])
        end_ms = milliseconds(match.groups()[4:])
        index += 1
        text_lines: list[str] = []
        while index < len(lines) and lines[index].strip() != "":
            text_lines.append(lines[index])
            index += 1
        text = "\n".join(text_lines).strip()
        if text and end_ms > start_ms:
            cues.append(Cue(start_ms, end_ms, text))
        index += 1
    if not cues:
        raise ValueError("没有找到有效的 SRT 字幕段落")
    return cues


def frame_count(milliseconds_value: int, numerator: int, denominator: int) -> int:
    # One frame is numerator/denominator seconds.
    return round(milliseconds_value * denominator / (1000 * numerator))


def fcpxml_time(milliseconds_value: int, numerator: int, denominator: int) -> str:
    frames = frame_count(milliseconds_value, numerator, denominator)
    if numerator == 1:
        return f"{frames}/{denominator}s"
    return f"{frames * numerator}/{denominator}s"


def make_fcpxml(cues: list[Cue], project_name: str, rate: str, width: int, height: int) -> str:
    numerator, denominator = SUPPORTED_RATES[rate]
    frame_duration = f"{numerator}/{denominator}s"
    rate_label = rate.replace(".", "")
    duration = fcpxml_time(max(c.end_ms for c in cues), numerator, denominator)
    escaped_project = html.escape(project_name, quote=True)
    title_nodes: list[str] = []

    for number, cue in enumerate(cues, 1):
        offset = fcpxml_time(cue.start_ms, numerator, denominator)
        cue_duration = fcpxml_time(cue.end_ms - cue.start_ms, numerator, denominator)
        escaped_text = html.escape(cue.text, quote=False)
        escaped_name = html.escape(f"{number}. {cue.text.replace(chr(10), ' ')}", quote=True)
        title_nodes.append(
            f'''                        <title name="{escaped_name}" lane="1" offset="{offset}" ref="r2" duration="{cue_duration}" start="0s">
                            <param name="Position" key="9999/999166631/999166633/1/100/101" value="0 -450"/>
                            <param name="Alignment" key="9999/999166631/999166633/2/354/999169573/401" value="1 (Center)"/>
                            <param name="Flatten" key="9999/999166631/999166633/2/351" value="1"/>
                            <text>
                                <text-style ref="ts{number}">{escaped_text}</text-style>
                            </text>
                            <text-style-def id="ts{number}">
                                <text-style font="PingFang SC" fontSize="52" fontFace="Semibold" fontColor="0.999993 1 1 1" bold="1" shadowColor="0 0 0 0.75" shadowOffset="5 315" alignment="center"/>
                            </text-style-def>
                        </title>'''
        )

    titles = "\n".join(title_nodes)
    return f'''<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE fcpxml>
<fcpxml version="1.7">
    <resources>
        <format id="r1" name="FFVideoFormat{width}x{height}p{rate_label}" frameDuration="{frame_duration}" width="{width}" height="{height}" colorSpace="1-1-1 (Rec. 709)"/>
        <effect id="r2" name="Basic Title" uid=".../Titles.localized/Bumper:Opener.localized/Basic Title.localized/Basic Title.moti"/>
    </resources>
    <library>
        <event name="{escaped_project}">
            <project name="{escaped_project}">
                <sequence duration="{duration}" format="r1" tcStart="0s" tcFormat="NDF" audioLayout="stereo" audioRate="48k">
                    <spine>
                        <gap name="空隙" offset="0s" duration="{duration}" start="0s">
{titles}
                        </gap>
                    </spine>
                </sequence>
            </project>
        </event>
    </library>
</fcpxml>
'''


def main() -> None:
    parser = argparse.ArgumentParser(description="本地将 SRT 转为 Final Cut Pro FCPXML 标题")
    parser.add_argument("-srt", required=True, help="SRT 文件路径")
    parser.add_argument("-fd", default="25", choices=SUPPORTED_RATES, help="项目帧率")
    parser.add_argument("-width", type=int, default=1920)
    parser.add_argument("-height", type=int, default=1080)
    args = parser.parse_args()

    input_path = Path(args.srt).expanduser().resolve()
    cues = parse_srt(input_path)
    output_path = input_path.with_suffix(".fcpxml")
    output_path.write_text(
        make_fcpxml(cues, input_path.stem, args.fd, args.width, args.height),
        encoding="utf-8",
    )
    print(output_path)


if __name__ == "__main__":
    main()
