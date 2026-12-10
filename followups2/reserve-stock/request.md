Change reserve_order to take a sales channel and pass it to stock.commit as a third argument. Return {reserved, channel}. An empty channel is INVALID_QTY. Leave reserve_one as it is.
