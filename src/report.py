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
KINDS = {"topup": "شارژ", "purchase": "خرید", "refund": "استرداد"}
ACCOUNT_COLUMNS = ("شناسه حساب", "موجودی اول", "تغییر خالص", "موجودی نهایی", "کارمزد پرداختی")
TX_COLUMNS = ("شناسه تراکنش", "حساب", "نوع", "مبلغ", "خرید مرجع", "زمان ثبت با آفست")


def number(value):
    return f"{value:,}".translate(DIGITS)


def metric(key, label, value, unit="تومان"):
    return (
        f'<div class="metric" data-k="{key}" data-v="{value}">'
        f'<dt>{label}</dt><dd><bdi>{number(value)}</bdi> <small>{unit}</small></dd></div>'
    )


def ltr(value):
    return f'<bdi dir="ltr">{escape(value)}</bdi>'


def table(columns, rows, title, empty):
    header = "".join(f'<th scope="col">{label}</th>' for label in columns)
    body = []
    for attributes, values in rows:
        cells = [f'<th scope="row" data-label="{columns[0]}">{values[0]}</th>']
        cells.extend(
            f'<td data-label="{label}">{value}</td>'
            for label, value in zip(columns[1:], values[1:], strict=True)
        )
        body.append(f'<tr{attributes}>{"".join(cells)}</tr>')
    if not body:
        return f'<p class="no-rows">{empty}</p>'
    return (
        f'<div class="scroll"><table aria-labelledby="{title}">'
        f'<thead><tr>{header}</tr></thead><tbody>{"".join(body)}</tbody></table></div>'
    )


def account_row(account):
    account_id = account["accountId"]
    delta = account["balance"] - account["openingBalance"]
    sign = "+" if delta > 0 else ""
    return f' data-account="{escape(account_id)}"', (
        ltr(account_id), number(account["openingBalance"]), ltr(sign + number(delta)),
        f'<strong>{number(account["balance"])}</strong>', number(account["feesPaid"]),
    )


def transaction_row(tx, outcome):
    detail = REASONS[outcome["reason"]] if "reason" in outcome else number(outcome["fee"])
    return "", (
        ltr(tx["txId"]), ltr(tx["accountId"]), KINDS[tx["type"]], ltr(number(tx["amount"])),
        ltr(tx["originalTxId"]) if tx.get("originalTxId") else "—",
        ltr(tx["at"].replace("T", " ")), detail,
    )


def render(result, applied_rows, rejected_rows):
    applied = result["applied"]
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
    template = Template(Path(__file__).with_name("report.html.tmpl").read_text(encoding="utf-8"))
    return template.substitute(
        metrics="".join(metrics),
        account_count=number(len(result["accounts"])),
        applied_count=number(len(applied)),
        rejected_count=number(len(rejected)),
        empty='<p data-k="empty">تراکنشی برای تسویه ثبت نشده است.</p>'
        if not result["applied"] and not rejected else "",
        accounts=table(ACCOUNT_COLUMNS, map(account_row, result["accounts"]),
                       "accounts-title", "حسابی ثبت نشده است."),
        applied=table(TX_COLUMNS + ("کارمزد",),
                      (transaction_row(tx, row) for tx, row in zip(applied_rows, applied, strict=True)),
                      "applied-title", "تراکنش اعمال‌شده‌ای وجود ندارد."),
        reasons="".join(
            f'<li data-k="reason.{code}" data-v="{count}">{REASONS[code]} <b>{number(count)}</b></li>'
            for code, count in counts.items()
        ),
        rejected=table(TX_COLUMNS + ("دلیل رد",),
                       (transaction_row(tx, row) for tx, row in zip(rejected_rows, rejected, strict=True)),
                       "rejected-title", "تراکنش ردشده‌ای وجود ندارد."),
    )
