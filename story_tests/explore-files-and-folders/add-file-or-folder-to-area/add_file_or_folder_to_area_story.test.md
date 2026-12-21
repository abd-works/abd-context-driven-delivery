---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

## Story: Add File Or Folder To Area

### Domain terms

- area: one of the three sets of nodes a session narrows its knowledge graph to: the primary area of change, the areas impacted and the areas depended on ([SessionFilter](../../../space/session/.context/session-model.md#sessionfilter)).

#### Scenario: Add a file to an area

*Given* the session's [areas](../../../space/session/.context/session-model.md#sessionfilter) impacted hold the story Pay, at sell-books/fill-cart/pay  
  *And* the file *shop/cart.py* declares the class Cart, at shop/cart  
*When* the Person opens the file menu on *shop/cart.py*  
*Then* the menu offers Add to area, with Primary area of change, Areas impacted and Areas depended on, in that order  
*When* the Person adds *shop/cart.py* to the areas impacted  
*Then* the areas impacted hold Pay, then Cart at shop/cart  
  *And* the page says *Cart added to Areas impacted*

#### Scenario Outline: Add what a file or folder holds

*Given* the session's primary area of change holds nothing  
  *And* {path} is {what it is}  
*When* the Person adds {path} to the primary area of change  
*Then* the primary area of change holds {what it holds}, and nothing under it on its own

##### Examples

| path | what it is | what it holds |
| --- | --- | --- |
| shop | a package of two classes | the package shop, at shop |
| shop/orders.py | a code file of the classes Order and Refund | the class Order at shop/order and the class Refund at shop/refund |
| story_tests/sell-books/fill-cart/fill_cart_story.test.md | a scenarios file of the scenario Add one book | the scenario Add one book, at sell-books/fill-cart/add-book/add-one-book |
| .context/story-map.md | the story map of the epic Sell Books | the epic Sell Books, at sell-books |

#### Scenario: Keep what the area already holds once

*Given* the session's areas impacted hold the class Cart, which *shop/cart.py* declares  
*When* the Person adds *shop/cart.py* to the areas impacted again  
*Then* the areas impacted hold Cart once  
  *And* the page says *Cart is already in Areas impacted*

#### Scenario: Add a file the graph has not read yet

*Given* *shop/returns.py*, which declares the class Returns, was written after the knowledge graph was last read  
*When* the Person adds *shop/returns.py* to the primary area of change  
*Then* the primary area of change holds the class Returns, at shop/returns

#### Scenario: Refuse a file the graph reads nothing from

*Given* the session's areas depended on hold the class Cart  
  *And* *docs/notes.md* holds notes no practice reads  
*When* the Person adds *docs/notes.md* to the areas depended on  
*Then* the page says *docs/notes.md was not added to Areas depended on: the knowledge graph reads nothing from it*  
  *And* the areas depended on hold only Cart

#### Scenario: Refuse a file deleted since it was listed

*Given* *shop/old_cart.py* was deleted after the Files app listed it  
*When* the Person adds *shop/old_cart.py* to the areas impacted  
*Then* the page says *shop/old_cart.py was not added to Areas impacted*, saying the file is not there  
  *And* the areas impacted hold what they held before
