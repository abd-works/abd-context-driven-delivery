---
fidelity: [model]
artifact: [ce-domain-model]
format: md
extends: practices/clean_engineering/templates/class-model.md
---

# Domain Model — Bookshop

**Sources / context:** `bounded-context-map.md` (read in full).

---

## Ordering | custom

### Order

An order keeps its lines and its total in step.

#### Order <<Aggregate Root>> <<Entity>>

The *Order* is the books a customer buys, each an [OrderLine](#orderline).

- **Totals its [OrderLine](#orderline)s.** The Order asks each line for its price.
  *The total is the sum of the lines' prices.*
- **Is cancelled for a reason.** The Order refuses a cancel once it is shipped.

*An order holds at least one line.*

------
+ orderId: OrderId
+ << composition >> lines: OrderLine
+ << association >> bookId: BookId
	// held by identity — Book lives in Catalog
----
+ total(): Money
	-> OrderLine.price
+ cancel(reason: Reason): void
	// an order already shipped is refused

#### OrderRepository <<Repository>>

------
+ << aggregation >> orders: Collection<Order>
----
+ load(orderId: OrderId): Order

#### OrderLine <<Value Object>>

------
+ title: Title
+ price: Money
----

## Catalog | custom

### Book

A book has one price.

#### Book <<Aggregate Root>> <<Entity>>

------
+ bookId: BookId
+ price: Money
----
+ reprice(price: Money): void
