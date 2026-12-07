---
fidelity: [discovery]
artifact: [story-map]
format: md
---

# Story Map — Bookshop

**Sources / context:** `README.md` (a customer browses books, fills a cart, checks out, and the shop fulfils the order); the domain model `.context/domain-model.md`.

---

The map reads in the order a sale happens: browse, fill the cart, check out, fulfil.

# (E) Browse Books <!-- id:ep-nnc678 -->

A Customer finds a Book to buy.

## (S) Customer --> Search Books <!-- id:st-oi4ij5 -->
## (S) Customer --> View Book <!-- id:st-4n6sjm -->
## (S) Customer --> Filter Books <!-- id:st-xuj7cb -->
## (S) Shop Clerk --> Add Book <!-- id:st-1hs6dh -->

# (E) Fill Cart <!-- id:ep-rfw03d -->

## (E) Add Books <!-- id:ep-r7i8px -->

The Cart gains a Cart Line for each Book the Customer wants.

### (S) Customer --> [Add Book To Cart](../story_tests/fill-cart/add-books/add_book_to_cart_story.test.md) <!-- id:st-jq0q14 -->
### (S) Customer --> [Change Cart Line Quantity](../story_tests/fill-cart/add-books/change_cart_line_quantity_story.test.md) <!-- id:st-agm7zo -->

## (E) Review Cart <!-- id:ep-7qet1y -->

### (S) Customer --> View Cart <!-- id:st-3d1xc5 -->
### (S) Customer --> Remove Cart Line <!-- id:st-gpewyq -->

# (E) Check Out <!-- id:ep-3khsch -->

## (E) Place Order <!-- id:ep-8tdrkl -->

### (S) Customer --> Submit Order <!-- id:st-he5vcx -->

The Cart becomes an Order the moment the Customer submits it.

### (S:system) Payment Provider --> Authorize Payment <!-- id:st-f0yqqa -->

## (E) Confirm Order <!-- id:ep-jofoz1 -->

### (S) Customer --> View Order Confirmation <!-- id:st-rx1ob4 -->
### (S) Customer --> Cancel Order <!-- id:st-amzqhi -->

# (E) Fulfil Order <!-- id:ep-52daws -->

## (S) Shop Clerk --> Pack Order <!-- id:st-yn586k -->
## (S) Shop Clerk --> Create Shipment <!-- id:st-i22qjt -->
## (S) Shop Clerk --> Mark Order Shipped <!-- id:st-857x5n -->
## (S) Customer --> Track Shipment <!-- id:st-bipnp0 -->

---

## Scope boundary

**In scope:** browsing, the cart, checkout with one payment provider, and fulfilment by the Shop Clerk.
**Out of scope:** returns, gift cards, and reviews.
