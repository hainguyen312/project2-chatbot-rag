import re


def convert_roman_to_num(roman_num):
    roman_num = roman_num.upper()
    roman_to_num = {'I': 10, 'V': 50, 'X': 100, 'L': 500, 'C': 1000, 'D': 5000, 'M': 10000}
    alphabet = ['A', 'B', 'C', 'D', 'E', 'F', 'G', 'H', 'I']
    num = 0
    for i in range(len(roman_num)):
        romain_char = roman_num[i]
        if romain_char not in roman_to_num.keys():
            num += alphabet.index(romain_char) + 1
            continue
        if i > 0 and roman_to_num[romain_char] > roman_to_num[roman_num[i - 1]]:
            num += roman_to_num[romain_char] - 2 * roman_to_num[roman_num[i - 1]]
        else:
            num += roman_to_num[romain_char]
    return num


# Mã điều trong tên, vd "Điều 1.12.LQ.11. Biện pháp..." -> "1.12.LQ.11"
# (cần dạng <chủ đề>.<đề mục>.<...> để không bắt nhầm "Điều 73 Luật ..." của văn bản gốc)
DIEU_CODE_RE = re.compile(r"Điều\s+(\d+\.\d+\.[\w.]*?)\.(?=\s|;|\)|$)")


def dieu_code(ten):
    m = DIEU_CODE_RE.match(ten or "")
    return m.group(1) if m else None


def parse_dieu_section(section):
    """Đọc một <section id="<mapc>"> của HTML đề mục (định dạng Pháp điển mới, tải 12/2026).

    Trả về dict: ten, vbqppl, vbqppl_link, noidung, tables (list html), lienquan_codes (mã điều liên quan).
    """
    title = section.find(class_="article-title", recursive=False)
    ten = title.get_text(" ", strip=True) if title else None

    note = section.find("p", class_="structure-note", recursive=False)
    vbqppl = note.get_text(strip=True) if note else ""
    note_link = note.find("a", href=True) if note else None
    vbqppl_link = note_link["href"] if note_link else None

    noidung = ""
    tables = []
    content = section.find("div", class_="structure-content", recursive=False)
    if content:
        for child in content.contents:
            if child.name == "table":
                tables.append(str(child))
                continue
            text = child.get_text().strip() if child.name else str(child).strip()
            if text:
                noidung += text + "\n"

    # HTML mới chỉ ghi tên các điều liên quan (không còn mapc) -> trả về mã điều để tra mapc sau
    lienquan_codes = []
    instruction = section.find("p", class_="structure-instruction", recursive=False)
    if instruction:
        lienquan_codes = DIEU_CODE_RE.findall(instruction.get_text(" ", strip=True))

    # Mọi link ra ngoài (vbpl.vn, ...) theo vị trí -> bảng pdlink
    links = []
    for loai, element in (("nguon", note), ("lienquan", instruction), ("noidung", content)):
        if element is None:
            continue
        seen = set()
        for a in element.find_all("a", href=True):
            href = a["href"].strip()
            if not href or href.startswith("#") or href in seen:
                continue
            seen.add(href)
            links.append({"loai": loai, "link": href, "text": a.get_text(" ", strip=True) or None})

    return {"ten": ten, "vbqppl": vbqppl, "vbqppl_link": vbqppl_link,
            "noidung": noidung, "tables": tables, "lienquan_codes": lienquan_codes, "links": links}


def extract_input(input_string):
    # Define a regular expression pattern to match the content inside parentheses
    pattern = r"\((.*?)\)"

    # Use re.search to find the first match in the input string
    match = re.search(pattern, input_string)

    # Check if a match is found
    if match:
        # Extract and return the content inside parentheses
        return match.group(1)
    else:
        # Return None if no match is found
        return None