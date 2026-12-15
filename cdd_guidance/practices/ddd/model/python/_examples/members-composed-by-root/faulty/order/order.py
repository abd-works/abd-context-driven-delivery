# <<Aggregate Root>> <<Entity>>
class Order:
    def __init__(self, order_id: str, lines: list["OrderLine"]) -> None:
        self.order_id = order_id
        self.lines = lines

    def reprice_line(self, line_id: str, price: int) -> None:
        for line in self.lines:
            line.reprice(line_id, price)


# <<Entity>>
class OrderLine:
    def __init__(self, line_id: str, price: int) -> None:
        self.line_id = line_id
        self.price = price

    def reprice(self, line_id: str, price: int) -> None:
        if line_id == self.line_id:
            self.price = price
