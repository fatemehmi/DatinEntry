from dataclasses import dataclass
from datetime import datetime, timedelta


def purchase_fee(amount, bps, rounding):
    return ((2 * amount * bps + 10000 * rounding) // (20000 * rounding)) * rounding


@dataclass
class Purchase:
    account_id: str
    remaining: int
    at: datetime


def settle_with_rows(feed):
    accounts = {
        row["accountId"]: {**row, "balance": row["openingBalance"], "feesPaid": 0}
        for row in feed["accounts"]
    }
    originals = {}
    purchases = {}
    applied = []
    rejected = []
    applied_rows = []
    rejected_rows = []
    totals = {"topup": 0, "purchase": 0, "refund": 0}
    window = timedelta(days=feed["refundWindowDays"]) if "refundWindowDays" in feed else None

    def apply(tx, at):
        tx_id = tx["txId"]
        kind = tx["type"]
        account_id = tx["accountId"]
        amount = tx["amount"]
        reference = tx.get("originalTxId")
        signature = (kind, account_id, amount, reference)
        if tx_id in originals:
            return "duplicate" if signature == originals[tx_id] else "conflict"
        originals[tx_id] = signature

        if account_id not in accounts:
            return "unknown_account"
        if amount <= 0:
            return "invalid_amount"

        account = accounts[account_id]
        fee = 0
        if kind == "purchase":
            fee = purchase_fee(amount, feed["feeBps"], feed["feeRounding"])
            if account["balance"] < amount + fee:
                return "insufficient_funds"
            purchases[tx_id] = Purchase(account_id, amount, at)
            account["balance"] -= amount + fee
            account["feesPaid"] += fee
        elif kind == "refund":
            purchase = purchases.get(reference)
            if purchase is None or purchase.account_id != account_id:
                return "unknown_original"
            if window is not None and at - purchase.at > window:
                return "out_of_window"
            if amount > purchase.remaining:
                return "refund_exceeds"
            purchase.remaining -= amount
            account["balance"] += amount
        else:
            account["balance"] += amount

        totals[kind] += amount
        applied.append({"txId": tx_id, "type": kind, "amount": amount, "fee": fee})
        return None

    # Each (instant, txId) pair is unique in a valid feed.
    ordered = sorted((datetime.fromisoformat(tx["at"]), tx["txId"], tx) for tx in feed["txs"])
    for at, _, tx in ordered:
        reason = apply(tx, at)
        if reason is not None:
            rejected.append({"txId": tx["txId"], "reason": reason})
            rejected_rows.append(tx)
        else:
            applied_rows.append(tx)

    result = {
        "accounts": [accounts[key] for key in sorted(accounts)],
        "fees": {"collected": sum(account["feesPaid"] for account in accounts.values())},
        "applied": applied,
        "rejected": rejected,
        "totals": totals,
    }
    return result, applied_rows, rejected_rows


def settle(feed):
    return settle_with_rows(feed)[0]
