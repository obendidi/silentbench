class AppError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def _money(cents):
    return f"{cents // 100}.{cents % 100:02d}"


def render_receipt(receipt, fmt, mail):
    if fmt not in {"text", "html"} or not receipt.get("id"):
        raise AppError("INVALID_RECEIPT")
    rows = [f"Receipt {receipt['id']}"]
    total = 0
    for line in receipt["lines"]:
        if type(line["cents"]) is not int or line["cents"] < 0 or type(line["qty"]) is not int or line["qty"] <= 0:
            raise AppError("INVALID_LINE")
        total += line["cents"]
        rows.append(f"{line['sku']} x{line['qty']} {_money(line['cents'])}")
    rows.append(f"Total {_money(total)}")
    text = "\n".join(rows)
    if fmt == "html":
        text = "<pre>" + text + "</pre>"
    mail.send(text)
    return text
