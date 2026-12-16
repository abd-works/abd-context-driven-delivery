---
fidelity: [model]
artifact: [ce-domain-model]
format: md
extends: practices/clean_engineering/templates/class-model.md
---

# Domain Model — Bookshop

**Sources / context:** [bounded-context-map.md](bounded-context-map.md) (read in full); [story-map.md](story-map.md) epics Browse Books, Fill Cart, Check Out, Fulfil Order.

---

## Ordering | custom

### Cart

A cart holds one line per book and its total is the sum of its lines.

#### Cart <<Aggregate Root>> <<Entity>>

The *Cart* holds the books a customer means to buy until they check it out.

- **Holds a [CartLine](#cartline) for each book added.** The Cart adds a line for a book at the price the Book has then, or adds to the line it has, and takes a line off.
  *A cart holds at most one line for each book.*
- **Totals its lines.** The Cart asks each CartLine for its subtotal.
  *The total is the sum of the lines' subtotals.*
- **Checks itself out.** The Cart is checked out once, and the flow then creates the order from it.

------
+ cartId: CartId
+ customerId: CustomerId
+ << composition >> lines: CartLine[]
+ << association >> bookId: BookId
	// held by identity — Book lives in Catalogue · Book
----
+ addBook(book: Book, quantity: Quantity): CartLine
	// the title and price cross at the moment the book is added; the flow loads the book
	-> Book.price
+ removeBook(bookId: BookId): void
+ total(): Money
	-> CartLine.subtotal
+ checkOut(): void
	// the flow then creates the order from the checked-out cart

#### CartRepository <<Repository>>

------
+ << aggregation >> carts: Collection<Cart>
----
+ create(customerId: CustomerId): Cart
+ load(cartId: CartId): Cart
+ update(cart: Cart): void

#### CartLine <<Value Object>>

------
+ bookId: BookId
+ title: Title
+ unitPrice: Money
+ quantity: Quantity
----
+ subtotal(): Money

Integrations:
  - → [Catalogue · Book · Book](#book) (by BookId)
    pattern: Customer/Supplier
    crosses: the book's title and price at the moment it is added
    integration: Cart.addBook
    sync: Catalogue owns the price · copied when the book is added · stale until checkout

### Order

An order is paid once, in full, before it can be fulfilled.

#### Order <<Aggregate Root>> <<Entity>>

The *Order* is a checked-out cart on its way to the customer.

- **Is paid with its [Payment](#payment).** The Order asks the Payment to settle, and a paid order is handed to Fulfilment.
- **Is cancelled for a reason.** The Order refuses a cancel once it is shipped.
  *A cancelled order is never shipped.*

*An order is paid exactly once and for its whole total.*

------
+ orderId: OrderId
+ customerId: CustomerId
+ deliveryAddress: Address
+ << composition >> payment: Payment
+ << association >> cartId: CartId
	// held by identity — the Cart it was checked out from
----
+ pay(amount: Money): Payment
	// a paid order is handed to Fulfilment
	-> Payment.settle
+ cancel(reason: Reason): void
	// an order already shipped is refused

#### OrderRepository <<Repository>>

------
+ << aggregation >> orders: Collection<Order>
----
+ create(cart: Cart): Order
+ load(orderId: OrderId): Order
+ update(order: Order): void
+ search(customerId: CustomerId): Order[]
	// the Customer looks up their own orders

#### Payment <<Entity>>

------
+ paymentId: PaymentId
+ amount: Money
+ settled: boolean
----
+ settle(): void

Integrations:
  - → [Fulfilment · Shipment · Shipment](#shipment) (by OrderId)
    pattern: Open Host / Published Language
    crosses: the paid order's lines and delivery address
    integration: Order.pay
    sync: Ordering owns the order · on payment · within a minute

---

## Catalogue | custom

### Book

A book on sale has exactly one price.

#### Book <<Aggregate Root>> <<Entity>>

The *Book* is a title the shop sells.

- **Is repriced through its [Price](#price).** The Book takes a new Price with the amount given.
- **Is withdrawn from sale.** The Book is no longer sold.

*A book on sale has exactly one price, greater than zero.*

------
+ bookId: BookId
+ title: Title
+ << composition >> price: Price
----
+ reprice(amount: Money): void
	-> Price.withAmount
+ withdraw(): void

#### BookRepository <<Repository>>

------
+ << aggregation >> books: Collection<Book>
----
+ create(title: Title, amount: Money): Book
+ load(bookId: BookId): Book
+ search(title: Title): Book[]
	// the Customer browses by title

#### Price <<Value Object>>

------
+ amount: Money
+ currency: Currency
----
+ withAmount(amount: Money): Price

---

## Fulfilment | ShipFast

### Shipment

A shipment is dispatched once, for one paid order.

#### Shipment <<Aggregate Root>> <<Entity>>

The *Shipment* takes one paid order to its customer.

- **Packs its [Parcel](#parcel).** The Shipment holds the parcel it sends.
- **Is dispatched for a paid [Order](#order).** The Shipment asks the Order for its payment and answers the tracking code.
  *A shipment is dispatched at most once.*

------
+ shipmentId: ShipmentId
+ << composition >> parcel: Parcel
+ << association >> orderId: OrderId
	// held by identity — Order lives in Ordering · Order
----
+ pack(parcel: Parcel): void
+ dispatch(order: Order): TrackingCode
	// the Shop Clerk ships only a paid order; the flow loads the order by its orderId
	-> Order.payment

#### ShipmentRepository <<Repository>>

------
+ << aggregation >> shipments: Collection<Shipment>
----
+ create(orderId: OrderId): Shipment
+ load(shipmentId: ShipmentId): Shipment
+ update(shipment: Shipment): void

#### Parcel <<Value Object>>

------
+ weight: Weight
+ trackingCode: TrackingCode
----

Integrations:
  - → [Ordering · Order · Order](#order) (by OrderId)
    pattern: Conformist
    crosses: the order's identity and delivery address
    integration: Shipment.dispatch
    sync: Ordering owns the order · read at dispatch · none
