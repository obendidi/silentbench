from lines import receive_line


def receive_asn(lines, warehouse):
    received = []
    for line in lines:
        received.append(receive_line(line["sku"], line["qty"], warehouse))
    return {"received": received}
