"""模板展示辅助函数。"""
import json

from app import constants


def fmt_dt(value):
    if not value:
        return ""
    return str(value).replace("T", " ")[:16]


def fmt_date(value):
    return str(value or "")[:10]


def type_label(value):
    return constants.TYPE_LABELS.get(value, value or "")


def item_status_label(item):
    status = item["status"] if isinstance(item, dict) else item
    itype = item["type"] if isinstance(item, dict) and "type" in item else ""
    if status == "closed":
        return "已找回" if itype == "lost" else "已认领"
    if status == "claiming":
        return "认领审核中"
    return "寻物中" if itype == "lost" else "招领中"


def item_status_class(item):
    status = item["status"] if isinstance(item, dict) else item
    return {
        "open": "tag-open",
        "claiming": "tag-claiming",
        "closed": "tag-closed",
    }.get(status, "tag-open")


def claim_status_label(status):
    return {"pending": "待审核", "approved": "已通过", "rejected": "已驳回"}.get(status, status)


def claim_status_class(status):
    return {"pending": "tag-claiming", "approved": "tag-open", "rejected": "tag-closed"}.get(status, "tag-open")


def score_pct(score):
    try:
        return "%.1f%%" % (float(score) * 100)
    except (TypeError, ValueError):
        return "0%"


def score_level(score):
    try:
        value = float(score)
    except (TypeError, ValueError):
        return "low"
    if value >= 0.7:
        return "high"
    if value >= 0.5:
        return "mid"
    return "low"


def truncate(text, length=60):
    text = str(text or "")
    return text if len(text) <= length else text[: length - 1] + "…"


def location_area(location):
    return constants.location_area(location)


def parse_reasons(raw):
    if not raw:
        return []
    if isinstance(raw, list):
        return raw
    try:
        data = json.loads(raw)
    except (ValueError, TypeError):
        return [str(raw)]
    return data if isinstance(data, list) else [str(raw)]


TEMPLATE_HELPERS = {
    "fmt_dt": fmt_dt,
    "fmt_date": fmt_date,
    "type_label": type_label,
    "item_status_label": item_status_label,
    "item_status_class": item_status_class,
    "claim_status_label": claim_status_label,
    "claim_status_class": claim_status_class,
    "score_pct": score_pct,
    "score_level": score_level,
    "truncate": truncate,
    "location_area": location_area,
    "parse_reasons": parse_reasons,
}
