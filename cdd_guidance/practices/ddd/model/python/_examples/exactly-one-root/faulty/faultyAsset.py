# <<Aggregate Root>> <<Entity>>
class Order:
    def __init__(self, order_id: str, lines: list["OrderLine"]) -> None:
        self.order_id = order_id
        self.lines = lines

    def cancel(self) -> None:
        self.lines = []


# <<Aggregate Root>> <<Entity>>
class OrderLine:
    def __init__(self, line_id: str, price: int) -> None:
        self.line_id = line_id
        self.price = price

    def reprice(self, price: int) -> None:
        self.price = price
