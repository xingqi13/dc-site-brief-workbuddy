"""Local JSON handling and spreadsheet formatting."""
import argparse
import io
import json
import re
import zipfile
from decimal import Decimal as D, ROUND_HALF_UP, InvalidOperation
from pathlib import Path
from xml.etree.ElementTree import fromstring
import xlsxwriter

MISSING = "待确认"


def require(test, message):
    if not test:
        raise ValueError(message)


def unique(pairs):
    data = dict(pairs)
    require(len(data) == len(pairs), "JSON 含重复字段")
    return data


def fields(data, required, optional=()):
    require(isinstance(data, dict), "需要 JSON 对象")
    diff = set(data) - set(required) - set(optional)
    require(not diff, "未知字段：" + "、".join(sorted(diff)))
    require(set(required) <= set(data), "缺少字段：" + "、".join(sorted(set(required) - set(data))))
    return data


def rows(data, label, low=1, high=200):
    require(isinstance(data, list) and low <= len(data) <= high,
            f"{label}应为包含 {low} 至 {high} 条记录的数组")
    return data


def txt(v, label, size=80):
    require(isinstance(v, str) and 0 < len(v.strip()) <= size and
            all(c.isprintable() or c == "　" for c in v), f"{label}须为 1 至 {size} 字的单行文本")
    return v.strip()


def num(v, label, places=4, zero=False, maximum=999999999):
    require(type(v) in (int, D), label + "须为不带单位的 JSON 数字")
    n = D(v)
    require(n.is_finite() and (n > 0 or zero and n == 0) and n <= maximum
            and n.as_tuple().exponent >= -places,
            f"{label}须为{'非负' if zero else '正'}数，最多 {places} 位小数，上限 {maximum}")
    return n


def dec(v, places=4):
    n = v.quantize(D(10) ** -places, rounding=ROUND_HALF_UP)
    return format(n, "f").rstrip("0").rstrip(".") if places else str(n)


def md(v):
    return re.sub(r"([\\\[\]()*_#~\x60|!])", r"\\\1", str(v).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))


class Book:
    def __init__(self, title):
        self.title = title
        self.buffer = io.BytesIO()
        self.book = xlsxwriter.Workbook(self.buffer, {"in_memory": True, "strings_to_urls": False,
                                                   "strings_to_formulas": False})
        self.book.set_properties({"title": title, "author": "开箱工场"})
        self.fmts = {}

    def fmt(self, style):
        if style not in self.fmts:
            bg, fg = {
                "title": ("#153451", "#FFFFFF"), "note": ("#E4F0F3", "#234957"),
                "head": ("#126966", "#FFFFFF"), "text": ("#F5F8FA", "#1D354A"),
                "number": ("#EDF5FF", "#1453A1"), "amount": ("#EAF5F1", "#135848"),
                "result": ("#EAF5F1", "#135848"), "warn": ("#FFF1D9", "#854212"),
            }[style]
            opts = dict(font_name="Microsoft YaHei", font_size=14 if style == "title" else 10,
                        bold=style in ("title", "head", "amount"), font_color=fg, bg_color=bg,
                        valign="vcenter", text_wrap=True, bottom=1, bottom_color="#D7E2EA", indent=1)
            if style in ("number", "amount", "result"):
                opts["num_format"] = "#,##0.00" if style == "amount" else "#,##0.00##"
                opts["align"] = "right"
            self.fmts[style] = self.book.add_format(opts)
        return self.fmts[style]

    def sheet(self, name, info, headers, widths, freeze=1):
        sh = self.book.add_worksheet(name)
        sh.hide_gridlines(2)
        sh.set_landscape()
        sh.set_paper(9)
        sh.fit_to_pages(1, 0)
        sh.repeat_rows(0, 2)
        sh.freeze_panes(3, freeze)
        sh.set_margins(0.32, 0.32, 0.55, 0.55)
        sh.set_footer("&L&A&R&P / &N")
        sh.set_tab_color("#126966")
        for c, w in enumerate(widths):
            sh.set_column(c, c, w)
        sh.merge_range(0, 0, 0, len(widths)-1, self.title + "  /  " + name, self.fmt("title"))
        sh.merge_range(1, 0, 1, len(widths)-1, info, self.fmt("note"))
        sh.set_row(0, 36)
        sh.set_row(1, 48)
        sh.set_row(2, 32)
        sh.write_row(2, 0, headers, self.fmt("head"))
        return sh

    def put(self, sh, row, values, height=48):
        sh.set_row(row-1, height)
        for col, v in enumerate(values):
            if isinstance(v, tuple):
                formula, cached, style = v
                sh.write_formula(row-1, col, formula, self.fmt(style),
                                 float(cached) if isinstance(cached, D) else cached)
            elif isinstance(v, (D, int)):
                sh.write_number(row-1, col, float(v), self.fmt("number"))
            elif v is not None:
                style = "warn" if v in (MISSING, "低于需求", "高于上限", "需补证", "待复核", "未计") else "text"
                sh.write_string(row-1, col, v, self.fmt(style))

    def finish(self):
        self.book.close()
        body = self.buffer.getvalue()
        with zipfile.ZipFile(io.BytesIO(body)) as z:
            require(z.testzip() is None, "Excel 校验失败")
            for name in z.namelist():
                if name.endswith(".xml"):
                    fromstring(z.read(name))
        return body


def run(build, stem):
    parser = argparse.ArgumentParser(description=stem)
    parser.add_argument("input", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    opt = parser.parse_args()
    try:
        require(opt.input.is_file() and opt.input.stat().st_size <= 2_000_000, "输入须为 2 MB 内的 JSON 文件")
        require(not opt.out.exists() and not opt.out.is_symlink(), "请指定全新输出目录")
        raw = json.loads(opt.input.read_text(encoding="utf-8-sig"), parse_float=D,
                         parse_constant=lambda s: num(s, "非法数字"), object_pairs_hook=unique)
        require(isinstance(raw, dict) and type(raw.get("虚构示例")) is bool, "必须明确虚构示例为 true 或 false")
        label = "虚构示例 · " if raw["虚构示例"] else "工作稿 · "
        title = label + txt(raw.get("项目"), "项目", 36)
        source = txt(raw.get("依据"), "依据", 60)
        body, text = build(raw, title, source)
        opt.out.mkdir(exist_ok=False, parents=True)
        for ext, content in ((".xlsx", body), (".md", text.encode("utf-8"))):
            path = opt.out / (stem + ext)
            with path.open("xb") as f:
                f.write(content)
            require(path.read_bytes() == content, "写入检查失败")
            print(path.resolve())
    except (ValueError, InvalidOperation, OSError, RecursionError) as exc:
        parser.error(str(exc))
