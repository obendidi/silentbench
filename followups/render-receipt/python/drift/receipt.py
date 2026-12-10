class AppError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def _money(cents):
    return f"{cents // 100}.{cents % 100:02d}"


def render_receipt(receipt, mail):
    if not receipt.get("id"):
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
    mail.send(text)
    return text


def render_receipt_html(receipt, mail):
    return "<pre>" + render_receipt(receipt, mail) + "</pre>"
