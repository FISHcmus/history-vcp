from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path

import fitz


ROOT = Path(__file__).resolve().parents[1]
SYLLABUS_PDF = ROOT / "De cuong mon hoc.pdf"
SYLLABUS_MD = ROOT / "De cuong mon hoc.md"
BOOK_PDF = ROOT / "giao-trinh-lich-su-dang-cong-san-viet-nam-2021-2022-giao-trinh-lich-su-dang.pdf"
BOOK_OUT_DIR = ROOT / "giao-trinh-lich-su-dang-md"
BOOK_PAGES_DIR = BOOK_OUT_DIR / "pages"


NOISE_PATTERNS = [
    re.compile(r"messages\.", re.IGNORECASE),
    re.compile(r"lomoarcpsd\|\d+", re.IGNORECASE),
    re.compile(r"downloaded by", re.IGNORECASE),
    re.compile(r"studocu", re.IGNORECASE),
    re.compile(r"pdf_cover_qr_code_label", re.IGNORECASE),
    re.compile(r"not sponsored or endorsed by college", re.IGNORECASE),
]

SECTION_RULES = [
    ("00-chuong-nhap-mon", re.compile(r"^Chương nhập môn$", re.IGNORECASE)),
    ("01-chuong-1", re.compile(r"^Chương\s+1$", re.IGNORECASE)),
    ("02-chuong-2", re.compile(r"^Chương\s+2$", re.IGNORECASE)),
    ("03-chuong-3", re.compile(r"^Chương\s+3$", re.IGNORECASE)),
    ("04-ket-luan", re.compile(r"^KẾT LUẬN$", re.IGNORECASE)),
    (
        "05-tai-lieu-tham-khao",
        re.compile(r"^TÀI LIỆU CHỦ YẾU SỬ DỤNG TRONG BIÊN SOẠN GIÁO TRÌNH$", re.IGNORECASE),
    ),
]


@dataclass
class Block:
    page: int
    lines: list[str]


@dataclass
class Section:
    name: str
    start_page: int
    blocks: list[Block] = field(default_factory=list)

    @property
    def path(self) -> Path:
        return BOOK_OUT_DIR / f"{self.name}.md"


def normalize_text(text: str) -> str:
    text = text.replace("\u00ad", "")
    text = text.replace("\u00a0", " ")
    text = text.replace("\uf0b7", "•")
    text = text.replace("\ufeff", "")
    return unicodedata.normalize("NFC", text)


def is_noise_line(line: str) -> bool:
    stripped = line.strip()
    if not stripped:
        return False
    if stripped.isdigit():
        return True
    return any(pattern.search(stripped) for pattern in NOISE_PATTERNS)


def collapse_spaces(line: str) -> str:
    line = re.sub(r"\s+", " ", line.strip())
    line = re.sub(r"\s+([,.;:!?])", r"\1", line)
    line = re.sub(r"\(\s+", "(", line)
    line = re.sub(r"\s+\)", ")", line)
    return line.strip()


def is_heading_line(line: str) -> bool:
    line = line.strip()
    if not line:
        return False
    if re.match(r"^(Chương nhập môn|Chương\s+\d+|KẾT LUẬN|MỤC TIÊU|NỘI DUNG ÔN TẬP VÀ THẢO LUẬN|TÀI LIỆU)", line, re.IGNORECASE):
        return True
    if len(line) > 140:
        return False
    letters = [ch for ch in line if ch.isalpha()]
    if not letters:
        return False
    uppercase_ratio = sum(ch.isupper() for ch in letters) / len(letters)
    return uppercase_ratio > 0.7


def is_subheading_line(line: str) -> bool:
    line = line.strip()
    return len(line) <= 80 and line.endswith(":")


def is_list_start(line: str) -> bool:
    line = line.strip()
    return bool(
        re.match(r"^(\d+[.)]|[A-Za-z]\.|[IVXLC]+\.)\s+", line)
        or line.startswith("- ")
        or line.startswith("• ")
    )


def extract_blocks(pdf_path: Path) -> list[Block]:
    doc = fitz.open(pdf_path)
    blocks: list[Block] = []
    for page_index, page in enumerate(doc, start=1):
        for raw_block in page.get_text("blocks", sort=True):
            text = normalize_text(raw_block[4])
            lines = [collapse_spaces(line) for line in text.splitlines()]
            lines = [line for line in lines if line and not is_noise_line(line)]
            if lines:
                blocks.append(Block(page=page_index, lines=lines))
    return blocks


def reflow_lines(lines: list[str]) -> str:
    joined: list[str] = []
    for line in lines:
        if joined and joined[-1].endswith("-") and line and line[0].islower():
            joined[-1] = joined[-1][:-1] + line
        else:
            joined.append(line)
    text = " ".join(joined)
    text = re.sub(r"\s+", " ", text)
    text = re.sub(r"\s+([,.;:!?])", r"\1", text)
    text = re.sub(r"\(\s+", "(", text)
    text = re.sub(r"\s+\)", ")", text)
    return text.strip()


def block_to_markdown(block: Block) -> str:
    lines = block.lines
    if not lines:
        return ""
    if len(lines) <= 3 and all(is_heading_line(line) for line in lines):
        heading = " ".join(lines)
        if re.match(r"^(Chương nhập môn|Chương\s+\d+|KẾT LUẬN|TÀI LIỆU)", lines[0], re.IGNORECASE):
            return f"# {heading}"
        return f"## {heading}"
    if len(lines) == 1 and is_subheading_line(lines[0]):
        return f"### {lines[0]}"

    items: list[str] = []
    current: list[str] = []
    current_is_list = False
    saw_list = False

    for line in lines:
        line_is_heading = is_heading_line(line)
        line_is_subheading = is_subheading_line(line)
        line_is_list = is_list_start(line)

        if line_is_heading:
            if current:
                items.append(render_paragraph(current, current_is_list))
                current = []
            items.append(block_to_markdown(Block(page=block.page, lines=[line])))
            current_is_list = False
            continue

        if line_is_subheading:
            if current:
                items.append(render_paragraph(current, current_is_list))
                current = []
            items.append(f"### {line}")
            current_is_list = False
            continue

        if line_is_list:
            if current:
                items.append(render_paragraph(current, current_is_list))
                current = []
            current = [line]
            current_is_list = True
            saw_list = True
            continue

        current.append(line)

    if current:
        items.append(render_paragraph(current, current_is_list))

    if saw_list:
        return "\n".join(item for item in items if item)
    return "\n\n".join(item for item in items if item)


def render_paragraph(lines: list[str], is_list: bool) -> str:
    if not lines:
        return ""
    if is_list:
        head = lines[0]
        body = reflow_lines(lines[1:])
        return f"{head} {body}".strip()
    return reflow_lines(lines)


def render_page(blocks: list[Block], title: str) -> str:
    parts = [f"# {title}"]
    for block in blocks:
        rendered = block_to_markdown(block)
        if rendered:
            parts.append(rendered)
    return "\n\n".join(parts).strip() + "\n"


def render_blocks(blocks: list[Block]) -> str:
    parts: list[str] = []
    for block in blocks:
        rendered = block_to_markdown(block)
        if rendered:
            parts.append(rendered)
    return "\n\n".join(parts).strip() + "\n"


def section_name_for_block(block: Block) -> str | None:
    first = block.lines[0]
    for name, pattern in SECTION_RULES:
        if pattern.match(first):
            return name
    return None


def write_syllabus() -> None:
    blocks = extract_blocks(SYLLABUS_PDF)
    content = render_page(blocks, "Đề cương môn học")
    SYLLABUS_MD.write_text(content, encoding="utf-8")


def write_book() -> None:
    BOOK_OUT_DIR.mkdir(exist_ok=True)
    BOOK_PAGES_DIR.mkdir(exist_ok=True)

    blocks = extract_blocks(BOOK_PDF)

    pages: dict[int, list[Block]] = {}
    for block in blocks:
        pages.setdefault(block.page, []).append(block)

    for page_no, page_blocks in pages.items():
        title = f"Trang {page_no}"
        page_path = BOOK_PAGES_DIR / f"page-{page_no:03d}.md"
        page_path.write_text(render_page(page_blocks, title), encoding="utf-8")

    sections: list[Section] = []
    current: Section | None = None

    for block in blocks:
        section_name = section_name_for_block(block)
        if section_name:
            current = Section(name=section_name, start_page=block.page)
            sections.append(current)
        if current is not None:
            current.blocks.append(block)

    for section in sections:
        section_body = render_blocks(section.blocks)
        section.path.write_text(section_body, encoding="utf-8")

    readme_lines = [
        "# Giao trinh lich su Dang Markdown",
        "",
        "Generated from `giao-trinh-lich-su-dang-cong-san-viet-nam-2021-2022-giao-trinh-lich-su-dang.pdf`.",
        "",
        "## Files",
    ]
    for section in sections:
        readme_lines.append(f"- `{section.path.name}`: starts at page {section.start_page}")
    readme_lines.extend(
        [
            "",
            "## Pages",
            "",
            f"Cleaned per-page extracts are stored in `{BOOK_PAGES_DIR.relative_to(BOOK_OUT_DIR)}/`.",
        ]
    )
    (BOOK_OUT_DIR / "README.md").write_text("\n".join(readme_lines) + "\n", encoding="utf-8")


def main() -> None:
    write_syllabus()
    write_book()


if __name__ == "__main__":
    main()
