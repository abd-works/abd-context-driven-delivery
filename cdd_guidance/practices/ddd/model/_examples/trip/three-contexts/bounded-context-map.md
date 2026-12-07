# Bounded Context Map — Bookshop

The Bookshop lets a Customer browse books, fill a cart, check out, and has the Shop Clerk fulfil the order. Stories are in [story-map.md](story-map.md); the classes are in [domain-model.md](domain-model.md).

## Ordering | custom <!-- id:bo-ordrng -->

Where a Customer fills a Cart and checks out an Order. Epics: Fill Cart, Check Out.

### Cart <!-- id:ag-cart01 -->

Cart - the books a Customer means to buy
  Cart Line

Integrations:
  - → [Catalogue · Book · Book](#book) (by BookId)
    pattern: Customer/Supplier
    direction: downstream
    crosses: the book's title and price at the moment it is added
    integration: Cart.addBook reads Book.price

emits events:
  - CartCheckedOut

### Order <!-- id:ag-order1 -->

Order - what a Customer bought and paid for
  Payment

Integrations:
  - → [Fulfilment · Shipment · Shipment](#shipment) (by OrderId)
    pattern: Open Host / Published Language
    direction: upstream
    crosses: the paid order's lines and delivery address
    integration: Order.pay publishes OrderPaid

emits events:
  - OrderPaid
consumes events:
  - CartCheckedOut

## Catalogue | custom <!-- id:bo-catlog -->

The books the shop sells and what each costs. Epic: Browse Books.

### Book <!-- id:ag-book01 -->

Book - a title on sale with one price
  Price

## Fulfilment | ShipFast <!-- id:bo-fulfil -->

Where the Shop Clerk packs and ships a paid order. Epic: Fulfil Order.

### Shipment <!-- id:ag-shipmt -->

Shipment - the parcel sent for one Order
  Parcel

Integrations:
  - → [Ordering · Order · Order](#order) (by OrderId)
    pattern: Conformist
    direction: downstream
    crosses: the order's identity and delivery address
    integration: Shipment.dispatch reads Order.deliveryAddress

consumes events:
  - OrderPaid

## event map

- CartCheckedOut: emitted by [Cart](#cart); consumed by [Order](#order)
- OrderPaid: emitted by [Order](#order); consumed by [Shipment](#shipment)
