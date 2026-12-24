"""Ghi lại docs/specs/drafting-v1/09-cau-chu-huong-dan.md từ services/drafting/huong_dan.yaml. Chạy từ gốc repo sau khi sửa YAML."""
import sys
from pathlib import Path

GOC = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(GOC))
from services.drafting.huong_dan import ban_gop  # noqa: E402

(GOC / "docs/specs/drafting-v1/09-cau-chu-huong-dan.md").write_text(ban_gop(), encoding="utf-8", newline="\n")
