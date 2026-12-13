# bookshop

## **Cart** <<Entity>>

The Cart holds the books a customer picks.

+ Cart(customer: str)
------
----
+ {static} load(id: str): Cart
+ addBook(book: Book): Line

## **Line** <<Value Object>>

A book in the cart, at its price.

+ Line(price: int)
------
+ price: int
