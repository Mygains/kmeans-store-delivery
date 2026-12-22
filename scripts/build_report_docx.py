"""Build report/实验报告.docx using only Python's standard library.

The project report is assembled as native WordprocessingML so the repository
does not need python-docx or any third-party runtime dependency. Images,
hyperlinks, tables, repeated table headers, styles, and page numbers are
stored as real OOXML structures.
"""

from __future__ import annotations

import re
import struct
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET
from xml.sax.saxutils import escape


ROOT = Path(__file__).resolve().parents[1]
REPORT_MD = ROOT / "report" / "实验报告.md"
REPORT_DOCX = ROOT / "report" / "实验报告.docx"

W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
WP = "http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing"
A = "http://schemas.openxmlformats.org/drawingml/2006/main"
PIC = "http://schemas.openxmlformats.org/drawingml/2006/picture"
REL = "http://schemas.openxmlformats.org/package/2006/relationships"
CT = "http://schemas.openxmlformats.org/package/2006/content-types"

ET.register_namespace("w", W)
ET.register_namespace("r", R)
ET.register_namespace("wp", WP)
ET.register_namespace("a", A)
ET.register_namespace("pic", PIC)

BODY_FONT = "Times New Roman"
EAST_ASIA_BODY = "宋体"
HEADING_FONT = "Times New Roman"
EAST_ASIA_HEADING = "黑体"
MONO_FONT = "Consolas"


def q(namespace: str, tag: str) -> str:
    return f"{{{namespace}}}{tag}"


def w_el(tag: str) -> ET.Element:
    return ET.Element(q(W, tag))


def sub(parent: ET.Element, namespace: str, tag: str, **attrs: str) -> ET.Element:
    return ET.SubElement(parent, q(namespace, tag), {q(W, key): value for key, value in attrs.items()})


def add_rpr(
    run: ET.Element,
    *,
    size: int = 24,
    bold: bool = False,
    italic: bool = False,
    color: str | None = None,
    mono: bool = False,
    underline: bool = False,
    stamp: bool = False,
) -> None:
    rpr = sub(run, W, "rPr")
    fonts = sub(
        rpr,
        W,
        "rFonts",
        ascii=MONO_FONT if mono else BODY_FONT,
        hAnsi=MONO_FONT if mono else BODY_FONT,
        eastAsia=EAST_ASIA_BODY,
        cs=MONO_FONT if mono else BODY_FONT,
    )
    if bold:
        sub(rpr, W, "b")
        sub(rpr, W, "bCs")
    if italic:
        sub(rpr, W, "i")
        sub(rpr, W, "iCs")
    if color:
        sub(rpr, W, "color", val=color)
    if underline:
        sub(rpr, W, "u", val="single")
    if mono or stamp:
        shd = sub(rpr, W, "shd", val="clear", color="auto", fill="F1F3F5")
        shd.set(q(W, "val"), "clear")
    sub(rpr, W, "sz", val=str(size))
    sub(rpr, W, "szCs", val=str(size))


def add_text_run(paragraph: ET.Element, text: str, **props) -> ET.Element:
    run = sub(paragraph, W, "r")
    add_rpr(run, **props)
    node = sub(run, W, "t")
    if text.startswith(" ") or text.endswith(" "):
        node.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
    node.text = text
    return run


class Package:
    def __init__(self) -> None:
        self.relationships: list[tuple[str, str, str, str | None]] = []
        self.media: list[tuple[str, bytes]] = []
        self.next_rid = 1
        self.next_image = 1
        self.next_docpr = 1

    def relate(self, rel_type: str, target: str, external: bool = False) -> str:
        rid = f"rId{self.next_rid}"
        self.next_rid += 1
        self.relationships.append(
            (rid, rel_type, target, "External" if external else None)
        )
        return rid

    def add_hyperlink(self, paragraph: ET.Element, url: str, text: str, size: int = 21) -> None:
        rid = self.relate(
            "http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink",
            url,
            external=True,
        )
        hyperlink = sub(paragraph, W, "hyperlink")
        hyperlink.set(q(R, "id"), rid)
        run = sub(hyperlink, W, "r")
        add_rpr(run, size=size, color="0563C1", underline=True)
        node = sub(run, W, "t")
        node.text = text

    def add_image(
        self,
        paragraph: ET.Element,
        image_path: Path,
        width_emu: int,
    ) -> None:
        data = image_path.read_bytes()
        if data[:8] != b"\x89PNG\r\n\x1a\n":
            raise ValueError(f"只支持 PNG 图片：{image_path}")
        pixel_width, pixel_height = struct.unpack(">II", data[16:24])
        height_emu = round(width_emu * pixel_height / pixel_width)
        name = f"image{self.next_image}.png"
        self.next_image += 1
        self.media.append((name, data))
        rid = self.relate(
            "http://schemas.openxmlformats.org/officeDocument/2006/relationships/image",
            f"media/{name}",
        )

        drawing_run = sub(paragraph, W, "r")
        drawing = sub(drawing_run, W, "drawing")
        inline = ET.SubElement(
            drawing,
            q(WP, "inline"),
            {
                "distT": "0",
                "distB": "0",
                "distL": "0",
                "distR": "0",
            },
        )
        ET.SubElement(
            inline,
            q(WP, "extent"),
            {"cx": str(width_emu), "cy": str(height_emu)},
        )
        ET.SubElement(
            inline,
            q(WP, "effectExtent"),
            {"l": "0", "t": "0", "r": "0", "b": "0"},
        )
        ET.SubElement(
            inline,
            q(WP, "docPr"),
            {"id": str(self.next_docpr), "name": f"实验截图 {self.next_docpr}"},
        )
        self.next_docpr += 1
        cnv = ET.SubElement(inline, q(WP, "cNvGraphicFramePr"))
        ET.SubElement(
            cnv,
            q(A, "graphicFrameLocks"),
            {"noChangeAspect": "1"},
        )
        graphic = ET.SubElement(inline, q(A, "graphic"))
        graphic_data = ET.SubElement(graphic, q(A, "graphicData"))
        graphic_data.set("uri", PIC)
        pic = ET.SubElement(graphic_data, q(PIC, "pic"))
        nv = ET.SubElement(pic, q(PIC, "nvPicPr"))
        ET.SubElement(nv, q(PIC, "cNvPr"), {"id": "0", "name": name})
        ET.SubElement(nv, q(PIC, "cNvPicPr"))
        blip_fill = ET.SubElement(pic, q(PIC, "blipFill"))
        blip = ET.SubElement(blip_fill, q(A, "blip"))
        blip.set(q(R, "embed"), rid)
        stretch = ET.SubElement(blip_fill, q(A, "stretch"))
        ET.SubElement(stretch, q(A, "fillRect"))
        sp_pr = ET.SubElement(pic, q(PIC, "spPr"))
        xfrm = ET.SubElement(sp_pr, q(A, "xfrm"))
        ET.SubElement(xfrm, q(A, "off"), {"x": "0", "y": "0"})
        ET.SubElement(xfrm, q(A, "ext"), {"cx": str(width_emu), "cy": str(height_emu)})
        prst = ET.SubElement(sp_pr, q(A, "prstGeom"), {"prst": "rect"})
        ET.SubElement(prst, q(A, "avLst"))


def make_paragraph(
    *,
    style: str | None = None,
    align: str | None = None,
    before: int | None = None,
    after: int | None = None,
    line: int | None = None,
    keep_next: bool = False,
    keep_together: bool = False,
    page_break_before: bool = False,
    left_indent: int | None = None,
    hanging: int | None = None,
    num_id: int | None = None,
) -> ET.Element:
    paragraph = w_el("p")
    ppr = sub(paragraph, W, "pPr")
    if style:
        sub(ppr, W, "pStyle", val=style)
    if keep_next:
        sub(ppr, W, "keepNext")
    if keep_together:
        sub(ppr, W, "keepLines")
    if page_break_before:
        sub(ppr, W, "pageBreakBefore")
    if num_id is not None:
        num_pr = sub(ppr, W, "numPr")
        sub(num_pr, W, "ilvl", val="0")
        sub(num_pr, W, "numId", val=str(num_id))
    spacing_attrs: dict[str, str] = {}
    if before is not None:
        spacing_attrs["before"] = str(before)
    if after is not None:
        spacing_attrs["after"] = str(after)
    if line is not None:
        spacing_attrs["line"] = str(line)
        spacing_attrs["lineRule"] = "auto"
    if spacing_attrs:
        sub(ppr, W, "spacing", **spacing_attrs)
    if align:
        sub(ppr, W, "jc", val=align)
    if left_indent is not None or hanging is not None:
        ind_attrs: dict[str, str] = {}
        if left_indent is not None:
            ind_attrs["left"] = str(left_indent)
        if hanging is not None:
            ind_attrs["hanging"] = str(hanging)
        sub(ppr, W, "ind", **ind_attrs)
    return paragraph


INLINE_PATTERN = re.compile(
    r"(\*\*.+?\*\*|\*[^*\n]+?\*|`[^`]+?`|\[[^\]]+\]\([^)]+\)|<https?://[^>]+>|https?://[^\s<，。；）)]+)"
)


def append_inline(package: Package, paragraph: ET.Element, text: str, size: int = 24) -> None:
    cursor = 0
    for match in INLINE_PATTERN.finditer(text):
        if match.start() > cursor:
            add_text_run(paragraph, text[cursor : match.start()], size=size)
        token = match.group(0)
        if token.startswith("**") and token.endswith("**"):
            add_text_run(paragraph, token[2:-2], size=size, bold=True)
        elif token.startswith("*") and token.endswith("*"):
            add_text_run(paragraph, token[1:-1], size=size, italic=True)
        elif token.startswith("`") and token.endswith("`"):
            add_text_run(paragraph, token[1:-1], size=max(size - 2, 17), mono=True)
        elif token.startswith("[") and "](" in token:
            found = re.match(r"\[([^\]]+)\]\(([^)]+)\)", token)
            if found:
                package.add_hyperlink(paragraph, found.group(2), found.group(1), size=size - 1)
        else:
            url = token[1:-1] if token.startswith("<") and token.endswith(">") else token
            trailing = ""
            while url and url[-1] in "，。；）),.":
                trailing = url[-1] + trailing
                url = url[:-1]
            package.add_hyperlink(paragraph, url, url, size=max(size - 2, 17))
            if trailing:
                add_text_run(paragraph, trailing, size=size)
        cursor = match.end()
    if cursor < len(text):
        add_text_run(paragraph, text[cursor:], size=size)


def add_body_paragraph(package: Package, body: ET.Element, text: str) -> None:
    paragraph = make_paragraph(after=120, line=320)
    append_inline(package, paragraph, text, size=24)
    body.append(paragraph)


def add_heading(body: ET.Element, text: str, level: int) -> None:
    style = "Heading1" if level == 1 else "Heading2"
    paragraph = make_paragraph(style=style, keep_next=True)
    add_text_run(
        paragraph,
        text,
        size=30 if level == 1 else 25,
        bold=True,
        color="000000",
    )
    for rpr in paragraph.findall(f".//{q(W, 'rPr')}"):
        fonts = rpr.find(q(W, "rFonts"))
        if fonts is not None:
            fonts.set(q(W, "ascii"), HEADING_FONT)
            fonts.set(q(W, "hAnsi"), HEADING_FONT)
            fonts.set(q(W, "eastAsia"), EAST_ASIA_HEADING)
    body.append(paragraph)


def add_code_block(body: ET.Element, lines: list[str]) -> None:
    paragraph = make_paragraph(
        before=70,
        after=150,
        line=250,
        keep_together=True,
        left_indent=260,
    )
    ppr = paragraph.find(q(W, "pPr"))
    if ppr is not None:
        shd = sub(ppr, W, "shd", val="clear", color="auto", fill="F5F7FA")
        shd.set(q(W, "val"), "clear")
        borders = sub(ppr, W, "pBdr")
        sub(borders, W, "left", val="single", sz="10", space="6", color="D9E0E7")
    for index, line in enumerate(lines):
        if index:
            run = sub(paragraph, W, "r")
            sub(run, W, "br")
        add_text_run(paragraph, line.replace("\t", "    "), size=17, mono=True)
    body.append(paragraph)


def add_caption(body: ET.Element, text: str) -> None:
    paragraph = make_paragraph(align="center", after=160, keep_together=True)
    add_text_run(paragraph, text.strip().strip("*"), size=19, italic=True, color="595959")
    body.append(paragraph)


def table_widths(columns: int) -> list[int]:
    if columns == 2:
        return [2800, 6200]
    if columns == 3:
        return [1700, 2600, 4700]
    if columns == 4:
        return [1700, 1900, 2300, 3100]
    if columns == 5:
        return [1000, 1500, 1600, 2600, 2300]
    if columns == 6:
        return [850, 1300, 1300, 2100, 1700, 1750]
    return [9000 // columns] * columns


def add_table(package: Package, body: ET.Element, lines: list[str]) -> None:
    rows: list[list[str]] = []
    for line in lines:
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if all(re.fullmatch(r":?-{3,}:?", cell.replace(" ", "")) for cell in cells):
            continue
        rows.append(cells)
    if not rows:
        return
    columns = max(len(row) for row in rows)
    widths = table_widths(columns)
    font_size = 18 if columns >= 5 else 20 if columns == 4 else 21

    table = w_el("tbl")
    tbl_pr = sub(table, W, "tblPr")
    sub(tbl_pr, W, "tblW", w="9000", type="dxa")
    sub(tbl_pr, W, "jc", val="center")
    sub(tbl_pr, W, "tblLayout", type="fixed")
    borders = sub(tbl_pr, W, "tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        sub(borders, W, edge, val="single", sz="4", space="0", color="D9D9D9")
    cell_mar = sub(tbl_pr, W, "tblCellMar")
    for edge, value in (("top", 70), ("left", 90), ("bottom", 70), ("right", 90)):
        sub(cell_mar, W, edge, w=str(value), type="dxa")
    grid = sub(table, W, "tblGrid")
    for width in widths[:columns]:
        sub(grid, W, "gridCol", w=str(width))

    for row_index, values in enumerate(rows):
        row = sub(table, W, "tr")
        tr_pr = sub(row, W, "trPr")
        sub(tr_pr, W, "cantSplit")
        if row_index == 0:
            sub(tr_pr, W, "tblHeader")
        for column_index in range(columns):
            cell = sub(row, W, "tc")
            tc_pr = sub(cell, W, "tcPr")
            sub(tc_pr, W, "tcW", w=str(widths[column_index]), type="dxa")
            fill = "DCE6F5" if row_index == 0 else "F7F9FC" if row_index % 2 == 0 else "FFFFFF"
            sub(tc_pr, W, "shd", val="clear", color="auto", fill=fill)
            sub(tc_pr, W, "vAlign", val="center")
            paragraph = make_paragraph(
                after=0,
                line=250,
                align="center" if row_index == 0 else ("right" if re.fullmatch(r"[\d.%+×—-]+", values[column_index]) else "left"),
                keep_next=row_index < len(rows) - 1,
            )
            value = values[column_index] if column_index < len(values) else ""
            if row_index == 0:
                add_text_run(paragraph, value.replace("**", ""), size=font_size, bold=True)
            else:
                append_inline(package, paragraph, value, size=font_size)
            cell.append(paragraph)
    body.append(table)
    spacer = make_paragraph(after=80, line=220)
    body.append(spacer)


def add_cover(package: Package, body: ET.Element) -> None:
    spacer = make_paragraph(after=1000)
    body.append(spacer)
    label = make_paragraph(align="center", after=160, keep_next=True)
    add_text_run(label, "《人工智能导论》课程实验报告", size=26, bold=True, color="595959")
    body.append(label)
    title = make_paragraph(
        style="Title",
        align="center",
        before=0,
        after=180,
        line=310,
        keep_next=True,
    )
    add_text_run(title, "基于 K-means 的\n连锁门店配送分区实验报告", size=38, bold=True)
    body.append(title)
    gap = make_paragraph(after=800)
    body.append(gap)

    info = [
        ("课程名称", "人工智能导论", False),
        ("实验名称", "机器学习——K-means 门店配送分区", False),
        ("姓名", "罗皓尹", False),
        ("学号", "25180101", False),
        ("班级", "________________", False),
        ("完成日期", "2026 年 12 月 22 日", False),
        ("GitHub 仓库", "https://github.com/Mygains/kmeans-store-delivery", True),
        ("在线实验", "https://mygains.github.io/kmeans-store-delivery/", True),
    ]
    table = w_el("tbl")
    tbl_pr = sub(table, W, "tblPr")
    sub(tbl_pr, W, "tblW", w="6800", type="dxa")
    sub(tbl_pr, W, "jc", val="center")
    grid = sub(table, W, "tblGrid")
    sub(grid, W, "gridCol", w="1800")
    sub(grid, W, "gridCol", w="5000")
    for label_text, value_text, is_link in info:
        row = sub(table, W, "tr")
        tr_pr = sub(row, W, "trPr")
        sub(tr_pr, W, "cantSplit")
        for column, (width, is_label) in enumerate(((1800, True), (5000, False))):
            cell = sub(row, W, "tc")
            tc_pr = sub(cell, W, "tcPr")
            sub(tc_pr, W, "tcW", w=str(width), type="dxa")
            sub(tc_pr, W, "vAlign", val="center")
            paragraph = make_paragraph(after=0, line=280)
            if is_label:
                add_text_run(paragraph, f"{label_text}：", size=22, bold=True)
            elif is_link:
                package.add_hyperlink(paragraph, value_text, value_text, size=18)
            else:
                add_text_run(paragraph, value_text, size=22)
            cell.append(paragraph)
    body.append(table)
    bottom = make_paragraph(align="center", before=1000, after=0)
    add_text_run(bottom, "课程教学实验 · 仿真数据 · 从零实现", size=19, color="595959")
    body.append(bottom)
    page_break = w_el("p")
    sub(sub(page_break, W, "r"), W, "br", type="page")
    body.append(page_break)


PAGE_BREAK_BEFORE = {
    "2. 实验场景与数据",
    "5. 实验过程与结果",
}


def build_document_body(package: Package) -> ET.Element:
    body = w_el("body")
    add_cover(package, body)
    lines = REPORT_MD.read_text(encoding="utf-8").splitlines()
    start = next(index for index, line in enumerate(lines) if line.strip() == "## 摘要")
    index = start
    while index < len(lines):
        line = lines[index].strip()
        if not line or line == "---":
            index += 1
            continue
        if line.startswith("```"):
            code: list[str] = []
            index += 1
            while index < len(lines) and not lines[index].strip().startswith("```"):
                code.append(lines[index].rstrip())
                index += 1
            index += 1
            add_code_block(body, code)
            continue
        if line.startswith("![") and "](" in line:
            match = re.match(r"!\[(.*?)\]\((.*?)\)", line)
            if match:
                image_path = (REPORT_MD.parent / match.group(2)).resolve()
                paragraph = make_paragraph(
                    align="center",
                    before=120,
                    after=40,
                    keep_next=True,
                    keep_together=True,
                )
                package.add_image(paragraph, image_path, width_emu=5_600_000)
                body.append(paragraph)
                index += 1
                while index < len(lines) and not lines[index].strip():
                    index += 1
                if index < len(lines) and lines[index].strip().startswith("*"):
                    add_caption(body, lines[index].strip())
                    index += 1
                continue
        if line.startswith("|"):
            table_lines: list[str] = []
            while index < len(lines) and lines[index].strip().startswith("|"):
                table_lines.append(lines[index].strip())
                index += 1
            add_table(package, body, table_lines)
            continue
        if line.startswith("### "):
            add_heading(body, line[4:], 2)
            index += 1
            continue
        if line.startswith("## "):
            heading = line[3:]
            if heading in PAGE_BREAK_BEFORE:
                page_break = make_paragraph(page_break_before=True)
                body.append(page_break)
            add_heading(body, heading, 1)
            index += 1
            continue
        if line.startswith("- "):
            paragraph = make_paragraph(
                style="ListBullet",
                after=60,
                line=300,
                left_indent=380,
                hanging=260,
                num_id=1,
            )
            append_inline(package, paragraph, line[2:], size=23)
            body.append(paragraph)
            index += 1
            continue
        numbered = re.match(r"^(\d+)\.\s+(.*)$", line)
        if numbered:
            paragraph = make_paragraph(
                after=70,
                line=310,
                left_indent=360,
                hanging=300,
            )
            add_text_run(paragraph, f"{numbered.group(1)}. ", size=23, bold=True)
            append_inline(package, paragraph, numbered.group(2), size=23)
            body.append(paragraph)
            index += 1
            continue
        paragraph_lines = [line]
        index += 1
        while index < len(lines):
            candidate = lines[index].strip()
            if (
                not candidate
                or candidate == "---"
                or candidate.startswith(("## ", "### ", "```", "|", "![", "- "))
                or re.match(r"^\d+\.\s+", candidate)
            ):
                break
            paragraph_lines.append(candidate)
            index += 1
        add_body_paragraph(package, body, " ".join(paragraph_lines))

    section = sub(body, W, "sectPr")
    footer_ref = sub(section, W, "footerReference", type="default")
    footer_ref.set(q(R, "id"), "rIdFooter")
    sub(section, W, "pgSz", w="11906", h="16838")
    sub(
        section,
        W,
        "pgMar",
        top="1440",
        right="1440",
        bottom="1440",
        left="1440",
        header="720",
        footer="760",
        gutter="0",
    )
    return body


STYLES_XML = f'''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:styles xmlns:w="{W}">
  <w:docDefaults>
    <w:rPrDefault><w:rPr>
      <w:rFonts w:ascii="{BODY_FONT}" w:hAnsi="{BODY_FONT}" w:eastAsia="{EAST_ASIA_BODY}" w:cs="{BODY_FONT}"/>
      <w:sz w:val="24"/><w:szCs w:val="24"/><w:lang w:val="en-US" w:eastAsia="zh-CN"/>
    </w:rPr></w:rPrDefault>
    <w:pPrDefault><w:pPr><w:spacing w:after="120" w:line="320" w:lineRule="auto"/></w:pPr></w:pPrDefault>
  </w:docDefaults>
  <w:style w:type="paragraph" w:default="1" w:styleId="Normal">
    <w:name w:val="Normal"/><w:qFormat/>
    <w:pPr><w:spacing w:after="120" w:line="320" w:lineRule="auto"/></w:pPr>
    <w:rPr><w:rFonts w:ascii="{BODY_FONT}" w:hAnsi="{BODY_FONT}" w:eastAsia="{EAST_ASIA_BODY}"/><w:sz w:val="24"/><w:szCs w:val="24"/></w:rPr>
  </w:style>
  <w:style w:type="paragraph" w:styleId="Title">
    <w:name w:val="Title"/><w:basedOn w:val="Normal"/><w:next w:val="Normal"/><w:qFormat/>
    <w:pPr><w:keepNext/><w:spacing w:before="0" w:after="180" w:line="310" w:lineRule="auto"/><w:jc w:val="center"/></w:pPr>
    <w:rPr><w:rFonts w:ascii="{HEADING_FONT}" w:hAnsi="{HEADING_FONT}" w:eastAsia="{EAST_ASIA_HEADING}"/><w:b/><w:color w:val="000000"/><w:sz w:val="38"/><w:szCs w:val="38"/></w:rPr>
  </w:style>
  <w:style w:type="paragraph" w:styleId="Heading1">
    <w:name w:val="heading 1"/><w:basedOn w:val="Normal"/><w:next w:val="Normal"/><w:qFormat/>
    <w:pPr><w:keepNext/><w:keepLines/><w:spacing w:before="260" w:after="120" w:line="300" w:lineRule="auto"/><w:outlineLvl w:val="0"/></w:pPr>
    <w:rPr><w:rFonts w:ascii="{HEADING_FONT}" w:hAnsi="{HEADING_FONT}" w:eastAsia="{EAST_ASIA_HEADING}"/><w:b/><w:color w:val="000000"/><w:sz w:val="30"/><w:szCs w:val="30"/></w:rPr>
  </w:style>
  <w:style w:type="paragraph" w:styleId="Heading2">
    <w:name w:val="heading 2"/><w:basedOn w:val="Normal"/><w:next w:val="Normal"/><w:qFormat/>
    <w:pPr><w:keepNext/><w:keepLines/><w:spacing w:before="180" w:after="80" w:line="290" w:lineRule="auto"/><w:outlineLvl w:val="1"/></w:pPr>
    <w:rPr><w:rFonts w:ascii="{HEADING_FONT}" w:hAnsi="{HEADING_FONT}" w:eastAsia="{EAST_ASIA_HEADING}"/><w:b/><w:color w:val="000000"/><w:sz w:val="25"/><w:szCs w:val="25"/></w:rPr>
  </w:style>
  <w:style w:type="paragraph" w:styleId="ListBullet">
    <w:name w:val="List Bullet"/><w:basedOn w:val="Normal"/><w:qFormat/>
    <w:pPr><w:spacing w:after="60" w:line="300" w:lineRule="auto"/><w:ind w:left="380" w:hanging="260"/></w:pPr>
    <w:rPr><w:sz w:val="23"/><w:szCs w:val="23"/></w:rPr>
  </w:style>
  <w:style w:type="table" w:default="1" w:styleId="TableNormal">
    <w:name w:val="Normal Table"/><w:tblPr><w:tblCellMar><w:top w:w="0" w:type="dxa"/><w:left w:w="108" w:type="dxa"/><w:bottom w:w="0" w:type="dxa"/><w:right w:w="108" w:type="dxa"/></w:tblCellMar></w:tblPr>
  </w:style>
</w:styles>'''


NUMBERING_XML = f'''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:numbering xmlns:w="{W}">
  <w:abstractNum w:abstractNumId="0">
    <w:multiLevelType w:val="singleLevel"/>
    <w:lvl w:ilvl="0"><w:start w:val="1"/><w:numFmt w:val="bullet"/><w:lvlText w:val="•"/><w:lvlJc w:val="left"/>
      <w:pPr><w:ind w:left="380" w:hanging="260"/></w:pPr><w:rPr><w:rFonts w:ascii="Arial" w:hAnsi="Arial"/></w:rPr>
    </w:lvl>
  </w:abstractNum>
  <w:num w:numId="1"><w:abstractNumId w:val="0"/></w:num>
</w:numbering>'''


SETTINGS_XML = f'''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:settings xmlns:w="{W}">
  <w:zoom w:percent="100"/>
  <w:defaultTabStop w:val="720"/>
  <w:characterSpacingControl w:val="doNotCompress"/>
  <w:compat><w:compatSetting w:name="compatibilityMode" w:uri="http://schemas.microsoft.com/office/word" w:val="15"/></w:compat>
</w:settings>'''


def footer_xml(label: str) -> str:
    return f'''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:ftr xmlns:w="{W}" xmlns:r="{R}">
  <w:p>
    <w:pPr><w:spacing w:before="0" w:after="0"/><w:jc w:val="left"/></w:pPr>
    <w:r><w:rPr><w:rFonts w:ascii="{BODY_FONT}" w:hAnsi="{BODY_FONT}" w:eastAsia="{EAST_ASIA_BODY}"/><w:color w:val="595959"/><w:sz w:val="18"/></w:rPr><w:t>{escape(label)}</w:t></w:r>
    <w:r><w:tab/></w:r>
    <w:fldSimple w:instr="PAGE"><w:r><w:rPr><w:sz w:val="18"/></w:rPr><w:t>1</w:t></w:r></w:fldSimple>
  </w:p>
</w:ftr>'''


def relationships_xml(package: Package) -> str:
    items = [
        (
            "rIdStyles",
            "http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles",
            "styles.xml",
            None,
        ),
        (
            "rIdSettings",
            "http://schemas.openxmlformats.org/officeDocument/2006/relationships/settings",
            "settings.xml",
            None,
        ),
        (
            "rIdNumbering",
            "http://schemas.openxmlformats.org/officeDocument/2006/relationships/numbering",
            "numbering.xml",
            None,
        ),
        (
            "rIdFooter",
            "http://schemas.openxmlformats.org/officeDocument/2006/relationships/footer",
            "footer1.xml",
            None,
        ),
        *package.relationships,
    ]
    rows = []
    for rid, rel_type, target, mode in items:
        mode_attr = f' TargetMode="{mode}"' if mode else ""
        rows.append(
            f'<Relationship Id="{rid}" Type="{rel_type}" Target="{escape(target)}"{mode_attr}/>'
        )
    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        f'<Relationships xmlns="{REL}">'
        + "".join(rows)
        + "</Relationships>"
    )


def content_types_xml() -> str:
    return f'''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="{CT}">
  <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
  <Default Extension="xml" ContentType="application/xml"/>
  <Default Extension="png" ContentType="image/png"/>
  <Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>
  <Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>
  <Override PartName="/word/settings.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.settings+xml"/>
  <Override PartName="/word/numbering.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.numbering+xml"/>
  <Override PartName="/word/footer1.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.footer+xml"/>
  <Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/>
  <Override PartName="/docProps/app.xml" ContentType="application/vnd.openxmlformats-officedocument.extended-properties+xml"/>
</Types>'''


def build() -> Path:
    package = Package()
    body = build_document_body(package)
    document = w_el("document")
    document.append(body)
    document_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        + ET.tostring(document, encoding="unicode")
    )

    root_rels = f'''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="{REL}">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>
  <Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/>
  <Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/extended-properties" Target="docProps/app.xml"/>
</Relationships>'''
    core_xml = '''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties"
 xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:dcterms="http://purl.org/dc/terms/"
 xmlns:dcmitype="http://purl.org/dc/dcmitype/" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">
  <dc:title>基于 K-means 的连锁门店配送分区实验报告</dc:title>
  <dc:subject>人工智能导论课程实验报告</dc:subject>
  <dc:creator>罗皓尹</dc:creator>
  <cp:lastModifiedBy>罗皓尹</cp:lastModifiedBy>
  <dc:description>从零实现 K-means 的门店配送分区实验</dc:description>
  <dc:language>zh-CN</dc:language>
  <dcterms:created xsi:type="dcterms:W3CDTF">2026-12-22T00:00:00Z</dcterms:created>
  <dcterms:modified xsi:type="dcterms:W3CDTF">2026-12-22T00:00:00Z</dcterms:modified>
</cp:coreProperties>'''
    app_xml = '''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/extended-properties"
 xmlns:vt="http://schemas.openxmlformats.org/officeDocument/2006/docPropsVTypes">
  <Application>K-Means Lab Report Builder</Application>
  <DocSecurity>0</DocSecurity>
  <ScaleCrop>false</ScaleCrop>
  <Company></Company>
  <LinksUpToDate>false</LinksUpToDate>
  <SharedDoc>false</SharedDoc>
  <HyperlinksChanged>false</HyperlinksChanged>
  <AppVersion>1.0</AppVersion>
</Properties>'''

    REPORT_DOCX.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(REPORT_DOCX, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("[Content_Types].xml", content_types_xml())
        archive.writestr("_rels/.rels", root_rels)
        archive.writestr("word/document.xml", document_xml)
        archive.writestr("word/styles.xml", STYLES_XML)
        archive.writestr("word/settings.xml", SETTINGS_XML)
        archive.writestr("word/numbering.xml", NUMBERING_XML)
        archive.writestr(
            "word/footer1.xml",
            footer_xml("基于 K-means 的连锁门店配送分区实验报告"),
        )
        archive.writestr("word/_rels/document.xml.rels", relationships_xml(package))
        archive.writestr("docProps/core.xml", core_xml)
        archive.writestr("docProps/app.xml", app_xml)
        for name, data in package.media:
            archive.writestr(f"word/media/{name}", data)
    return REPORT_DOCX


if __name__ == "__main__":
    output = build()
    print(f"Built {output}")
