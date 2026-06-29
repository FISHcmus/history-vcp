from __future__ import annotations

import copy
import sys
import tempfile
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET


NS = {
    "w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main",
    "o": "urn:schemas-microsoft-com:office:office",
    "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
    "v": "urn:schemas-microsoft-com:vml",
    "w10": "urn:schemas-microsoft-com:office:word",
    "wp": "http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing",
    "pic": "http://schemas.openxmlformats.org/drawingml/2006/picture",
    "wps": "http://schemas.microsoft.com/office/word/2010/wordprocessingShape",
    "wpg": "http://schemas.microsoft.com/office/word/2010/wordprocessingGroup",
    "mc": "http://schemas.openxmlformats.org/markup-compatibility/2006",
    "wp14": "http://schemas.microsoft.com/office/word/2010/wordprocessingDrawing",
    "w14": "http://schemas.microsoft.com/office/word/2010/wordml",
    "w15": "http://schemas.microsoft.com/office/word/2012/wordml",
    "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
}

for prefix, uri in NS.items():
    ET.register_namespace(prefix, uri)


def qn(prefix: str, tag: str) -> str:
    return f"{{{NS[prefix]}}}{tag}"


def load_doc_xml(docx_path: Path) -> tuple[str, ET.Element]:
    with zipfile.ZipFile(docx_path) as zf:
        xml = zf.read("word/document.xml").decode("utf-8")
    return xml, ET.fromstring(xml)


def paragraph_text(paragraph: ET.Element) -> str:
    return "".join(node.text or "" for node in paragraph.findall(".//w:t", NS)).strip()


def build_output_docx(template_docx: Path, body_docx: Path, output_docx: Path) -> None:
    template_xml, template_root = load_doc_xml(template_docx)
    _, body_root = load_doc_xml(body_docx)

    replacements = [
        ("&lt;TÊN CHỦ ĐỀ&gt;", "QUÁ TRÌNH NHẬN THỨC CỦA ĐẢNG VỀ XÂY DỰNG NỀN VĂN HÓA THỜI KỲ ĐỔI MỚI"),
        ("SVTH: …………………………… MSSV: …………………………", "SVTH: Nguyễn Hữu Thiện Nhân        MSSV: 25310023"),
        ("LỚP: ………………………………………………………………….", "LỚP: CGD (Công nghệ giáo dục)"),
        ("Tp. Hồ Chí Minh, tháng …… năm 2026", "Tp. Hồ Chí Minh, tháng 5 năm 2026"),
    ]

    for old, new in replacements:
        template_xml = template_xml.replace(old, new, 1 if old.startswith("SVTH:") else -1)

    template_root = ET.fromstring(template_xml)

    template_body = template_root.find(qn("w", "body"))
    body_body = body_root.find(qn("w", "body"))
    if template_body is None or body_body is None:
        raise RuntimeError("Unable to locate document body in template or body DOCX.")

    template_children = list(template_body)
    body_children = list(body_body)

    if not template_children or template_children[-1].tag != qn("w", "sectPr"):
        raise RuntimeError("Template DOCX is missing final section properties.")
    if body_children and body_children[-1].tag == qn("w", "sectPr"):
        body_children = body_children[:-1]

    bai_lam_index = None
    for idx, child in enumerate(template_children):
        if child.tag == qn("w", "p") and paragraph_text(child) == "BÀI LÀM":
            bai_lam_index = idx
            break
    if bai_lam_index is None:
        raise RuntimeError("Could not locate the 'BÀI LÀM' marker in the template.")

    sect_pr = template_children[-1]
    keep_children = template_children[: bai_lam_index + 1]

    for child in list(template_body):
        template_body.remove(child)

    for child in keep_children:
        template_body.append(child)

    for child in body_children:
        template_body.append(copy.deepcopy(child))

    template_body.append(sect_pr)

    with tempfile.TemporaryDirectory() as tmpdir:
        tmpdir_path = Path(tmpdir)
        with zipfile.ZipFile(template_docx) as zf:
            zf.extractall(tmpdir_path)

        doc_xml_path = tmpdir_path / "word" / "document.xml"
        doc_xml_path.write_bytes(
            ET.tostring(template_root, encoding="utf-8", xml_declaration=True)
        )

        with zipfile.ZipFile(output_docx, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            for path in sorted(tmpdir_path.rglob("*")):
                if path.is_file():
                    zf.write(path, path.relative_to(tmpdir_path).as_posix())


def main(argv: list[str]) -> int:
    if len(argv) != 4:
        print(
            "Usage: build_submission_from_template.py TEMPLATE.docx BODY.docx OUTPUT.docx",
            file=sys.stderr,
        )
        return 2

    template_docx = Path(argv[1]).resolve()
    body_docx = Path(argv[2]).resolve()
    output_docx = Path(argv[3]).resolve()
    build_output_docx(template_docx, body_docx, output_docx)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
