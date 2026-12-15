# <<Aggregate Root>> <<Entity>>
class Order:
    def __init__(self, order_id: str, lines: list["OrderLine"]) -> None:
        self.order_id = order_id
        self.lines = lines

    def cancel(self) -> None:
        self.lines = []


# <<Entity>>
class OrderLine:
    def __init__(self, line_id: str, price: int) -> None:
        self.line_id = line_id
        self.price = price

    def reprice(self, price: int) -> None:
        self.price = price


# <<Repository>>
class OrderRepository:
    def __init__(self) -> None:
        self._orders: dict[str, Order] = {}

    def load(self, order_id: str) -> Order:
        return self._orders[order_id]


# <<Repository>>
class OrderArchive:
    def __init__(self) -> None:
        self._orders: dict[str, Order] = {}

    def load(self, order_id: str) -> Order:
        return self._orders[order_id]


# <<Repository>>
class OrderLineRepository:
    def __init__(self) -> None:
        self._lines: dict[str, OrderLine] = {}

    def load(self, line_id: str) -> OrderLine:
        return self._lines[line_id]
