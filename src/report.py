from collections import Counter
from html import escape
from pathlib import Path
from string import Template


REASONS = {
    "duplicate": "تکراری",
    "conflict": "تعارض شناسه",
    "unknown_account": "حساب ناشناس",
    "invalid_amount": "مبلغ نامعتبر",
    "insufficient_funds": "موجودی ناکافی",
    "unknown_original": "خرید مرجع نامعتبر",
    "refund_exceeds": "بیشتر از مانده خرید",
    "out_of_window": "خارج از مهلت",
}
DIGITS = str.maketrans("0123456789,-", "۰۱۲۳۴۵۶۷۸۹٬−")


def number(value):
    return f"{value:,}".translate(DIGITS)


def metric(key, label, value, unit="تومان"):
    return (
        f'<div class="metric" data-k="{key}" data-v="{value}">'
        f'<dt>{label}</dt><dd><bdi>{number(value)}</bdi> <small>{unit}</small></dd></div>'
    )


def account_row(account):
    account_id = escape(account["accountId"])
    delta = account["balance"] - account["openingBalance"]
    sign = "+" if delta > 0 else ""
    return (
        f'<tr data-account="{account_id}"><th scope="row"><bdi>{account_id}</bdi></th>'
        f'<td>{number(account["openingBalance"])}</td><td><bdi>{sign}{number(delta)}</bdi></td>'
        f'<td><strong>{number(account["balance"])}</strong></td><td>{number(account["feesPaid"])}</td></tr>'
    )


def render(result):
    rejected = result["rejected"]
    counts = Counter(row["reason"] for row in rejected)
    totals = result["totals"]
    metrics = [
        metric("fees.collected", "کارمزد دریافتی", result["fees"]["collected"]),
        metric("totals.topup", "مجموع شارژ", totals["topup"]),
        metric("totals.purchase", "مجموع خرید", totals["purchase"]),
        metric("totals.refund", "مجموع استرداد", totals["refund"]),
        metric("rejected.count", "تراکنش ردشده", len(rejected), "ردیف"),
    ]
    template = Template(Path(__file__).with_name("report.html").read_text(encoding="utf-8"))
    return template.substitute(
        metrics="".join(metrics),
        empty='<p data-k="empty">تراکنشی برای تسویه ثبت نشده است.</p>'
        if not result["applied"] and not rejected else "",
        accounts="".join(map(account_row, result["accounts"]))
        or '<tr><td colspan="5">حسابی ثبت نشده است.</td></tr>',
        reasons="".join(
            f'<li data-k="reason.{code}" data-v="{count}">{REASONS[code]} <b>{number(count)}</b></li>'
            for code, count in counts.items()
        ),
        rejected="".join(
            f'<tr><th scope="row"><bdi>{escape(row["txId"])}</bdi></th><td>{REASONS[row["reason"]]}</td></tr>'
            for row in rejected
        ) or '<tr><td colspan="2">تراکنش ردشده‌ای وجود ندارد.</td></tr>',
    )
