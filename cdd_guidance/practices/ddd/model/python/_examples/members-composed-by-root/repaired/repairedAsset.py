from example.order.order import Order


# <<Aggregate Root>> <<Entity>>
class Shipment:
    def __init__(self, shipment_id: str, order_id: str, line_id: str) -> None:
        self.shipment_id = shipment_id
        self.order_id = order_id
        self.line_id = line_id

    def send_cheaper(self, order: Order, price: int) -> Order:
        order.reprice_line(self.line_id, price)
        return order
