from __future__ import annotations


def markdown_report(audit: dict) -> str:
    result = audit["result"]
    lines = [
        f"# Blindspot audit",
        "",
        f"- Score: {audit['score']} / 100",
        f"- Source: {audit['source_type']}",
        f"- Badge: {result.get('badge')}",
        f"- When: {audit['created_at']}",
        "",
        result.get("note") or "",
        "",
    ]
    issues = result.get("issues") or []
    if not issues:
        lines.append("No flaws found.")
    for index, issue in enumerate(issues, start=1):
        lines.append(f"## {index}. {issue['summary']}")
        lines.append("")
        lines.append(issue.get("detail") or "")
        lines.append("")
        for fix in issue.get("fixes") or []:
            lines.append(f"- {fix['title']}: {fix['detail']}")
            if fix.get("css"):
                lines.append("")
                lines.append("```css")
                lines.append(fix["css"])
                lines.append("```")
            lines.append("")
    if result.get("badge") == "Estimated":
        lines.append("Screenshot findings are estimates. They are not exact measurements.")
    return "\n".join(lines).strip() + "\n"


def _pdf(text: str) -> bytes:
    lines = []
    for raw in text.splitlines():
        cleaned = raw.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
        cleaned = "".join(ch if 32 <= ord(ch) < 127 else " " for ch in cleaned)
        lines.append(cleaned[:100] or " ")
    lines = lines[:70] or [" "]
    commands = ["BT", "/F1 11 Tf", "48 760 Td"]
    for index, line in enumerate(lines):
        if index:
            commands.append("0 -14 Td")
        commands.append(f"({line}) Tj")
    commands.append("ET")
    stream = "\n".join(commands).encode("latin-1", errors="replace")
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Count 1 /Kids [3 0 R] >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>",
        b"<< /Length " + str(len(stream)).encode() + b" >>\nstream\n" + stream + b"\nendstream",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    output = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for number, body in enumerate(objects, start=1):
        offsets.append(len(output))
        output += f"{number} 0 obj\n".encode() + body + b"\nendobj\n"
    xref = len(output)
    output += f"xref\n0 {len(objects) + 1}\n".encode()
    output += b"0000000000 65535 f \n"
    for offset in offsets[1:]:
        output += f"{offset:010d} 00000 n \n".encode()
    output += f"trailer << /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF".encode()
    return bytes(output)


def pdf_report(audit: dict) -> bytes:
    return _pdf(markdown_report(audit))
