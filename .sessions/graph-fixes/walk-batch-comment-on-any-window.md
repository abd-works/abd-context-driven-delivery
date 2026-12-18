# Walk batch 6: Comment On Any Window

Increment 1, epic *Interact With Generated Content Using Guidance Panel*, sub-epic *Comment On Any Window*. None of these checks needs the stage switches.
Answer each with **pass**, **fail** (and what you saw) or **can't check**.

Each check gives the scenario as it is written, then what to use on the real page, because the scenarios use the bookshop example, checkout-flow, which this repository does not hold.

**Page:** http://127.0.0.1:6173/ , served from commit 89840d759.  
**Set up once:** the Knowledge Graph, File Explorer and Content Viewer on, Stories on, Rules off.

## Story Add Comment To Node Or Edge In Any Window

### 6.1 Mark a comment beside the selection's first line

> *Given* the Files app shows *order.py* of checkout-flow  
> *And* the Person has selected lines 12 to 14  
> *When* the Person adds the file comment *an empty cart should say which cart and why* to the selection  
> *Then* a comment marker shows beside line 12, not sent  
> *And* checkout-flow's file comments hold *order.py:L12-L14* with that comment  
> *And* the Person can Send File Comments To Chat with it  

**On this page:** Use any file of this repository in the Content Viewer, such as .context/story-map.md, and any story in the Knowledge Graph, in place of order.py and Place Order.

**Status:**

### 6.2 Comment on text selected in the rendered view

> *Given* the Files app shows story-review's story map *review/.context/story-map.md* rendered as the page it describes  
> *And* the Person has selected the text from *Handle Ticket Deletion* to *Delete Ticket*, drawn from lines 6 and 7  
> *When* the Person adds the file comment *name these as person goals* to the selection  
> *Then* story-review's file comments hold *review/.context/story-map.md:L6-L7* with that comment, the same comment the source view keeps for those lines  
> *And* a comment marker shows beside *Handle Ticket Deletion* on the rendered page, not sent  
> *And* the Person can open, edit, delete and send it from that marker as from the source view's  
> *But* text selected inside a callout opened in place offers no comment, since it shows another file's lines  

**On this page:** Use any file of this repository in the Content Viewer, such as .context/story-map.md, and any story in the Knowledge Graph, in place of order.py and Place Order.

**Status:**

### 6.3 Keep file comments when the page reloads

> *Given* checkout-flow's file comments hold *order.py:L12-L14*  
> *When* the Person views *order.py* again after the Files app reloads  
> *Then* the comment marker still shows beside line 12  

**On this page:** Use any file of this repository in the Content Viewer, such as .context/story-map.md, and any story in the Knowledge Graph, in place of order.py and Place Order.

**Status:**

### 6.4 Comment on a node in the Knowledge Graph

> *Given* the Knowledge Graph shows the story *Add Book To Cart* of checkout-flow, at *sell-books/fill-cart/add-book-to-cart*  
> *When* the Person adds the comment *split this by payment* to *Add Book To Cart*  
> *Then* checkout-flow's comments hold *split this by payment* on *sell-books/fill-cart/add-book-to-cart*, not sent  

**On this page:** Use any file of this repository in the Content Viewer, such as .context/story-map.md, and any story in the Knowledge Graph, in place of order.py and Place Order.

**Status:**

### 6.5 A node with no path takes no comment

> *Given* the Knowledge Graph shows the area *Stories* of checkout-flow, which the graph gives no path  
> *When* the Person right-clicks *Stories*  
> *Then* the page says *Stories takes no comment: a comment is kept on a node's path, and the graph gives it none*  
> *Then* checkout-flow's comments hold no comment  

**On this page:** Use any file of this repository in the Content Viewer, such as .context/story-map.md, and any story in the Knowledge Graph, in place of order.py and Place Order.

**Status:**

### 6.6 A comment on a node removed since the pane drew it is refused

> *Given* the Knowledge Graph showed the story *Remove Book From Cart* of checkout-flow, at *sell-books/fill-cart/remove-book-from-cart*, and the story has been removed since  
> *When* the Person adds the comment *split this by payment* to *Remove Book From Cart*  
> *Then* the page says *no node of stories is at sell-books/fill-cart/remove-book-from-cart, so the comment was not kept*  

**On this page:** Use any file of this repository in the Content Viewer, such as .context/story-map.md, and any story in the Knowledge Graph, in place of order.py and Place Order.

**Status:**

## Story Edit And Delete Comment On Node Or Edge

### 6.7 Open a file comment from its marker

> *Given* checkout-flow's file comments hold *order.py:L12-L14*, *an empty cart should say which cart and why*  
> *When* the Person opens the comment at the marker beside line 12  
> *Then* the Files app shows *an empty cart should say which cart and why* under lines 12 to 14, with its state  

**On this page:** Use a comment you made in 6.1 to 6.4. The comment count is in the guidance panel, top right.

**Status:**

### 6.8 Edit a file comment

> *Given* checkout-flow's file comments hold *order.py:L12-L14*, *an empty cart should say which cart and why*, not sent  
> *When* the Person edits that comment to read *say which cart is empty and why*  
> *Then* checkout-flow's file comments hold *order.py:L12-L14* reading *say which cart is empty and why*, not sent  

**On this page:** Use a comment you made in 6.1 to 6.4. The comment count is in the guidance panel, top right.

**Status:**

### 6.9 Delete a file comment

> *Given* checkout-flow's file comments hold *order.py:L12-L14*, not sent  
> *When* the Person deletes that comment  
> *Then* no comment marker shows beside line 12  
> *And* checkout-flow's file comments no longer hold *order.py:L12-L14*  

**On this page:** Use a comment you made in 6.1 to 6.4. The comment count is in the guidance panel, top right.

**Status:**

### 6.10 Open the session's comments in the right panel from the guidance panel's comment count

> *Given* checkout-flow's comments hold *order.py:L12-L14*, made in the Content Viewer and not sent, and *split this by payment* on *sell-books/fill-cart/add-book-to-cart*, made in the Knowledge Graph and processed  
> *When* the Person presses the words of the guidance panel's comment count  
> *Then* the right panel lists checkout-flow's comments, *order.py:L12-L14* not sent and *split this by payment* on *Add Book To Cart* processed, each with what it is on and its state  

**On this page:** Use a comment you made in 6.1 to 6.4. The comment count is in the guidance panel, top right.

**Status:**

### 6.11 The right panel never says there are no comments before they are read

> *Given* checkout-flow's comments hold *order.py:L12-L14*, not sent, and the session has not yet answered the guidance panel's ask for them  
> *When* the Person presses the words of the guidance panel's comment count  
> *Then* the right panel says *Reading the session's comments…*, and not *No comments yet*  
> *When* the session's answer fails with *the cdd server did not answer*  
> *Then* the right panel says *The session's comments were not read*, and not *No comments yet*  

**On this page:** Use a comment you made in 6.1 to 6.4. The comment count is in the guidance panel, top right.

**Status:**

## Story Send Comments To Chat As Draft

### 6.12 Add a comment to the chat's queue

> *Given* the Files app was opened from the chat *checkout-chat*, which has checked in  
> *And* checkout-flow's file comments hold *order.py:L12-L14*, *an empty cart should say which cart and why*, not sent  
> *When* the Person sends that comment to the chat  
> *Then* the *checkout-chat* queue holds a fill that reads:  
> *And* the comment marker beside line 12 shows the comment as sent  
> *And* the chat can Mark File Comment Processed once it has worked on it  

**On this page:** Choose a chat in the chat list first; without one the send is refused. Check the chat's prompt box for the text.

**Status:**

### 6.13 Send every open comment at once

> *Given* the Files app was opened from *checkout-chat*, which has checked in  
> *And* checkout-flow's file comments hold *order.py:L12-L14* and *order.py:L30-L31*, both not sent  
> *And* *order.py:L40-L41* already sent  
> *When* the Person sends checkout-flow's open comments from the guidance panel  
> *Then* the *checkout-chat* queue holds one fill naming *order.py:12-14* and *order.py:30-31*, each with its lines and comment  
> *And* the markers beside lines 12 and 30 show their comments as sent  
> *But* *order.py:L40-L41* is not sent again  

**On this page:** Choose a chat in the chat list first; without one the send is refused. Check the chat's prompt box for the text.

**Status:**

### 6.14 Send a comment straight to the chat while fixes send directly

> *Given* the Files app was opened from *checkout-chat*, which has checked in  
> *And* the Person turned Send directly on in the guidance panel, which is one setting for the repository  
> *And* checkout-flow's file comments hold *order.py:L12-L14*, not sent  
> *When* the Person sends that comment to the chat  
> *Then* the *checkout-chat* queue holds a command reading the comment's lines and words, sent to run without editing, not a fill  
> *And* the comment marker beside line 12 shows the comment as sent  
> *But* once the Person turns Send fixes directly off again, the next comment sent waits in *checkout-chat*'s prompt as a fill  

**On this page:** Choose a chat in the chat list first; without one the send is refused. Check the chat's prompt box for the text.

**Status:**

### 6.15 Keep the comment unsent when the chat is not connected

> *Given* the Files app was opened from *checkout-chat*  
> *And* checkout-flow's file comments hold *order.py:L12-L14*, not sent  
> *But* *checkout-chat* has not checked in  
> *When* the Person sends the comment *order.py:L12-L14* to the chat  
> *Then* a toast says *chat 'checkout-chat' is not connected: it has never checked in, so its cdd-board mod is not loaded: if the chat is open, run /reload-plugins in it*  
> *And* the comment marker beside line 12 shows the comment as not sent  

**On this page:** Choose a chat in the chat list first; without one the send is refused. Check the chat's prompt box for the text.

**Status:**

### 6.16 Send the open comments of every pane from the guidance panel

> *Given* the guidance panel was opened from *checkout-chat*, which has checked in  
> *When* the Person sends checkout-flow's open comments from the guidance panel  
> *Then* checkout-flow's comments hold *order.py:L12-L14* and the comment on *sell-books/fill-cart/add-book-to-cart* as sent to *checkout-chat*  

**On this page:** Choose a chat in the chat list first; without one the send is refused. Check the chat's prompt box for the text.

**Status:**

## Story Mark Comment Processed

### 6.17 Mark a comment processed once the chat has worked on it

> *Given* checkout-flow's file comment *order.py:L12-L14* is sent, as a message to *checkout-chat*  
> *And* *checkout-chat* has shown that message and its turn is working on it  
> *When* *checkout-chat*'s turn ends  
> *Then* checkout-flow's file comments show *order.py:L12-L14* as processed  
> *And* the comment marker beside line 12 shows the comment as processed  
> *And* the Files app can Show Changed File After Comment  

**On this page:** Needs a chat that works on the comment; answer can't check if you do not want to send one now.

**Status:**

### 6.18 Keep a comment sent while the chat still works on it

> *Given* checkout-flow's file comment *order.py:L12-L14* is sent, as a message to *checkout-chat*  
> *But* *checkout-chat*'s turn has not ended  
> *When* the Person views *order.py*  
> *Then* the comment marker beside line 12 shows the comment as sent  

**On this page:** Needs a chat that works on the comment; answer can't check if you do not want to send one now.

**Status:**

### 6.19 Ask for the comments once while none is sent

> *Given* checkout-flow's comments hold *order.py:L12-L14*, not sent, and none sent  
> *When* the guidance panel shows checkout-flow's comments  
> *Then* the page asks the cdd server for checkout-flow's comments once, and not again while none is sent  

**On this page:** Needs a chat that works on the comment; answer can't check if you do not want to send one now.

**Status:**

### 6.20 Stop asking for the sent comments once the guidance page closes

> *Given* checkout-flow's comment *order.py:L12-L14* is sent, as a message to *checkout-chat*  
> *Given* the guidance panel asks for checkout-flow's comments again every 2 seconds while one is sent  
> *When* the Person closes the guidance page while an ask is still on its way  
> *Then* the page asks the cdd server for checkout-flow's comments no more, even after that ask answers  

**On this page:** Needs a chat that works on the comment; answer can't check if you do not want to send one now.

**Status:**

### 6.21 Say when the sent comments were not read, and ask again

> *Given* checkout-flow's comment *order.py:L12-L14* is sent, as a message to *checkout-chat*  
> *Given* the cdd server does not answer the next ask for checkout-flow's comments  
> *When* the guidance panel asks for checkout-flow's comments again  
> *Then* the page says *The session's comments were not read*, with the server's reason  
> *Then* once the chat has processed the comment and the server answers again, the guidance panel shows it processed  

**On this page:** Needs a chat that works on the comment; answer can't check if you do not want to send one now.

**Status:**

## Story Show Changed File After Comment

### 6.22 Show the agent's change to the open file

> *Given* the Files app shows *order.py* of checkout-flow, read-only  
> *And* the chat's turn changed line 14 of *order.py* to *raise EmptyCartError(cart.id, "a cart needs one item to be placed")*  
> *When* the file comment *order.py:L12-L14* is marked processed  
> *Then* the source view shows line 14 as *raise EmptyCartError(cart.id, "a cart needs one item to be placed")*  
> *And* the comment marker still shows beside line 12, processed  

**On this page:** Needs a chat that changes the file after a comment.

**Status:**

## Story Clear Processed Comments

### 6.23 Clear the processed comments, keeping the rest

> *Given* checkout-flow's file comments hold *order.py:L12-L14* processed, *order.py:L30-L31* sent, and *order.py:L40-L41* not sent  
> *When* the Person clears checkout-flow's processed comments from the guidance panel  
> *Then* no comment marker shows beside line 12  
> *And* the markers beside lines 30 and 40 still show, sent and not sent  

**On this page:** Needs at least one processed comment from the checks above.

**Status:**

## Story Show AI Changes As Diff

### 6.24 Mark the line the chat changed, with the line it replaced

> *Given* checkout-flow's file comment *order.py:L12-L14* was sent while line 14 read *raise EmptyCartError(cart.id)*  
> *And* the chat's turn changed line 14 to *raise EmptyCartError(cart.id, "a cart needs one item to be placed")*  
> *When* the file comment *order.py:L12-L14* is marked processed  
> *Then* the source view marks line 14 as changed by the chat  
> *And* shows the line it replaced, *raise EmptyCartError(cart.id)*, as removed above it  

**On this page:** Needs a chat that changed a file after a comment.

**Status:**

### 6.25 Mark the lines the chat added

> *Given* checkout-flow's file comment *order.py:L12-L14* was sent  
> *And* the chat's turn added two lines after line 14  
> *When* the file comment *order.py:L12-L14* is marked processed  
> *Then* the source view marks lines 15 and 16 as added by the chat  
> *But* marks no line before them as changed  

**On this page:** Needs a chat that changed a file after a comment.

**Status:**

### 6.26 Mark nothing when the chat left the file as it was

> *Given* checkout-flow's file comment *order.py:L12-L14* was sent  
> *And* the chat's turn changed no line of *order.py*  
> *When* the file comment *order.py:L12-L14* is marked processed  
> *Then* the source view marks no line of *order.py* as changed  

**On this page:** Needs a chat that changed a file after a comment.

**Status:**

### 6.27 Stop marking the changes once the processed comment is cleared

> *Given* the source view marks line 14 of *order.py* as changed by the chat for the processed comment *order.py:L12-L14*  
> *When* the Person clears checkout-flow's processed file comments  
> *Then* the source view marks no line of *order.py* as changed  
> *And* line 14 still reads *raise EmptyCartError(cart.id, "a cart needs one item to be placed")*  

**On this page:** Needs a chat that changed a file after a comment.

**Status:**

## Left out of this batch

- Keep A Node Comment When Its Lines Move and Comment On Lines Of A Plain File: no story test names them yet (card f5f5eae1b305).
- Filter All UIs By Rules And Violations: waits for the counts fix on card 9b39e3b56078.
- Show And Fix Errors: waits for the failure banner to move into the panel's error icon (your message of 2026-12-17).
