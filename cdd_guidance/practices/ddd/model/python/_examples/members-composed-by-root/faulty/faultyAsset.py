from example.order.order import OrderLine


# <<Aggregate Root>> <<Entity>>
class Shipment:
    def __init__(self, shipment_id: str, line: OrderLine) -> None:
        self.shipment_id = shipment_id
        self.line = line

    def send_cheaper(self, price: int) -> None:
        self.line.reprice(self.line.line_id, price)
