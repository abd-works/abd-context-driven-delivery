# bookshop

## **Cart** <<Entity>>

The Cart holds the lines a customer picks and what they cost.

- **Lines.** The Cart adds a Line for each book.
- **Price.** The Cart totals its lines and takes a voucher off.

+ Cart()
------
+ id: str

// Lines
+ << composition >> lines: Line[]
+ addLine(book: Book): Line

// Voucher

// Price
+ total: int
+ applyVoucher(code: str): int

## **Line** <<Entity>>

A book in the cart, at its price.

- **Pricing.** The Line knows what its book costs.

+ Line()
------

// Pricing
+ price: int
+ quantity: int
+ cost(): int
