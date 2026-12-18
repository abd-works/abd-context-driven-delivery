| Story › Scenario | Screen | Step | Found | Missing |
| --- | --- | --- | --- | --- |
| Show Failure Icon In Status Row › Show a failure nobody sent to be fixed as a red icon | guidance-page | Given the chat bar holds the failure "The Story UI did not open" with the context "Pressing the Story UI on the health panel" |  | "The Story UI did not open", "Pressing the Story UI on the health panel" |
| Show Failure Icon In Status Row › Show a failure nobody sent to be fixed as a red icon | guidance-page | But nobody has sent the failure to the chat to be fixed |  |  |
| Show Failure Icon In Status Row › Show a failure nobody sent to be fixed as a red icon | guidance-page | When the chat bar shows its status row |  |  |
| Show Failure Icon In Status Row › Show a failure nobody sent to be fixed as a red icon | guidance-page | Then the failure icon shows in red in the top right corner of the screen, with no words beside it |  |  |
| Show Failure Icon In Status Row › Show a failure nobody sent to be fixed as a red icon | guidance-page | And the dot before the Story UI in the pane bar shows red too |  |  |
| Show Failure Icon In Status Row › Show a failure nobody sent to be fixed as a red icon | guidance-page | But no failure dashboard shows until the Person opens it |  |  |
| Show Failure Icon In Status Row › Show a failure nobody sent to be fixed as a red icon | guidance-page | When the Person points at the failure icon |  |  |
| Show Failure Icon In Status Row › Show a failure nobody sent to be fixed as a red icon | guidance-page | Then the failure icon's tooltip says "The Story UI did not open" | "The Story UI did not open" |  |
| Show Failure Icon In Status Row › Show a failure the chat is fixing as a yellow icon | guidance-page | Given the chat bar holds the failure "The Story UI did not open" with the context "Pressing the Story UI on the health panel" |  | "The Story UI did not open", "Pressing the Story UI on the health panel" |
| Show Failure Icon In Status Row › Show a failure the chat is fixing as a yellow icon | guidance-page | And the chat reports it is fixing the failure |  |  |
| Show Failure Icon In Status Row › Show a failure the chat is fixing as a yellow icon | guidance-page | When the chat bar shows its status row |  |  |
| Show Failure Icon In Status Row › Show a failure the chat is fixing as a yellow icon | guidance-page | Then the failure icon shows in yellow in the top right corner of the screen, with no words beside it |  |  |
| Show Failure Icon In Status Row › Show a failure the chat is fixing as a yellow icon | guidance-page | And the dot before the Story UI in the pane bar shows yellow too |  |  |
| Show Failure Icon In Status Row › Show a failure the chat is fixing as a yellow icon | guidance-page | When the Person points at the failure icon |  |  |
| Show Failure Icon In Status Row › Show a failure the chat is fixing as a yellow icon | guidance-page | Then the failure icon's tooltip says "The Story UI did not open" | "The Story UI did not open" |  |
| Show Failure Icon In Status Row › Pulse the failure icon and change its colour when a new failure happens | guidance-page | Given the failure icon shows in yellow in the top right corner of the screen while the chat fixes "The Story UI did not open" | "The Story UI did not open" |  |
| Show Failure Icon In Status Row › Pulse the failure icon and change its colour when a new failure happens | guidance-page | When the Person reads the board and it fails with the failure "The board did not load" | "The board did not load" |  |
| Show Failure Icon In Status Row › Pulse the failure icon and change its colour when a new failure happens | guidance-page | Then the failure icon pulses |  |  |
| Show Failure Icon In Status Row › Pulse the failure icon and change its colour when a new failure happens | guidance-page | And it changes from yellow to red, still with no words beside it |  |  |
| Show Failure Icon In Status Row › Pulse the failure icon and change its colour when a new failure happens | guidance-page | And the dot before the Board in the pane bar shows red |  |  |
| Show Failure Icon In Status Row › Pulse the failure icon and change its colour when a new failure happens | guidance-page | When the Person opens the failure dashboard from the failure icon |  |  |
| Show Failure Icon In Status Row › Pulse the failure icon and change its colour when a new failure happens | guidance-page | Then the failure icon stops pulsing |  |  |
| Show Failure Icon In Status Row › Pulse the failure icon and change its colour when a new failure happens | guidance-page | And the failure dashboard lists "The board did not load" on top with the red ▲ raised icon, above "The Story UI did not open" with the yellow ⋯ fixing icon | "The board did not load", "The Story UI did not open" |  |
| Open Failure From Its Icon › Open the failure dashboard from the failure icon | guidance-page | Given the chat bar holds the failure "The Story UI did not open" with the context "Pressing the Story UI on the health panel" | "The Story UI did not open", "Pressing the Story UI on the health panel" |  |
| Open Failure From Its Icon › Open the failure dashboard from the failure icon | guidance-page | But nobody has sent it to the chat to be fixed |  |  |
| Open Failure From Its Icon › Open the failure dashboard from the failure icon | guidance-page | When the Person opens the failure dashboard from its failure icon |  |  |
| Open Failure From Its Icon › Open the failure dashboard from the failure icon | guidance-page | Then the failure dashboard opens on the right, listing every failure the chat bar holds, one row each, the most recent on top |  |  |
| Open Failure From Its Icon › Open the failure dashboard from the failure icon | guidance-page | And the failure's row shows the red ▲ raised icon and the failure's full text "The Story UI did not open" | "The Story UI did not open" |  |
| Open Failure From Its Icon › Open the failure dashboard from the failure icon | guidance-page | And the row shows the context "Pressing the Story UI on the health panel" beneath it | "Pressing the Story UI on the health panel" |  |
| Open Failure From Its Icon › Open the failure dashboard from the failure icon | guidance-page | And the row's status says not sent, and the row offers Send |  |  |
| Open Failure From Its Icon › A failure the chat is fixing shows its root cause in its row | guidance-page | Given the chat bar holds the failure "The Story UI did not open" with the context "Pressing the Story UI on the health panel" | "The Story UI did not open", "Pressing the Story UI on the health panel" |  |
| Open Failure From Its Icon › A failure the chat is fixing shows its root cause in its row | guidance-page | And the chat reports the fix stage fixing, with the root cause "the Story UI's start script names a port another app holds" | "the Story UI's start script names a port another app holds" |  |
| Open Failure From Its Icon › A failure the chat is fixing shows its root cause in its row | guidance-page | When the Person opens the failure dashboard from its failure icon |  |  |
| Open Failure From Its Icon › A failure the chat is fixing shows its root cause in its row | guidance-page | Then the failure's row in the failure dashboard shows the yellow ⋯ fixing icon and the failure's full text "The Story UI did not open" | "The Story UI did not open" |  |
| Open Failure From Its Icon › A failure the chat is fixing shows its root cause in its row | guidance-page | And the row's status says The chat is fixing this. |  |  |
| Open Failure From Its Icon › A failure the chat is fixing shows its root cause in its row | guidance-page | And the row shows Root cause: the Story UI's start script names a port another app holds, and the context "Pressing the Story UI on the health panel" | "Pressing the Story UI on the health panel" |  |
| Open Failure From Its Icon › A failure the chat is fixing shows its root cause in its row | guidance-page | But the row does not offer Send, since the failure was sent to the chat |  |  |
| Open Failure From Its Icon › Close the failure dashboard from its icon | guidance-page | Given the failure dashboard is open on the right, listing "The Story UI did not open" | "The Story UI did not open" |  |
| Open Failure From Its Icon › Close the failure dashboard from its icon | guidance-page | When the Person closes the failure dashboard from the failure icon |  |  |
| Open Failure From Its Icon › Close the failure dashboard from its icon | guidance-page | Then the failure dashboard no longer shows |  |  |
| Open Failure From Its Icon › Close the failure dashboard from its icon | guidance-page | And the failure icon still shows in red, with no words beside it |  |  |
| Open Failure From Its Icon › A newer failure goes on top of the failure dashboard | guidance-page | Given the chat bar holds the failure "The Story UI did not open", not sent to the chat | "The Story UI did not open" |  |
| Open Failure From Its Icon › A newer failure goes on top of the failure dashboard | guidance-page | When the Person reads the board and it fails with the failure "The board did not load", with the context "Reading the board" | "The board did not load", "Reading the board" |  |
| Open Failure From Its Icon › A newer failure goes on top of the failure dashboard | guidance-page | Then the failure icon shows red, with no words beside it |  |  |
| Open Failure From Its Icon › A newer failure goes on top of the failure dashboard | guidance-page | And no failure dashboard opens until the Person opens it |  |  |
| Open Failure From Its Icon › A newer failure goes on top of the failure dashboard | guidance-page | When the Person opens the failure dashboard from its failure icon |  |  |
| Open Failure From Its Icon › A newer failure goes on top of the failure dashboard | guidance-page | Then the top row of the failure dashboard shows the red ▲ raised icon and the full text "The board did not load", with the context "Reading the board" | "The board did not load", "Reading the board" |  |
| Open Failure From Its Icon › A newer failure goes on top of the failure dashboard | guidance-page | And the row below it shows the red ▲ raised icon and "The Story UI did not open" | "The Story UI did not open" |  |
| Open Failure From Its Icon › A new failure goes on top of the open failure dashboard | guidance-page | Given the failure dashboard is open on the right, listing "The Story UI did not open" | "The Story UI did not open" |  |
| Open Failure From Its Icon › A new failure goes on top of the open failure dashboard | guidance-page | When the Person reads the board and it fails with the failure "The board did not load", with the context "Reading the board" | "The board did not load", "Reading the board" |  |
| Open Failure From Its Icon › A new failure goes on top of the open failure dashboard | guidance-page | Then the failure dashboard stays open, its top row showing the red ▲ raised icon and the full text "The board did not load", with the context "Reading the board" | "The board did not load", "Reading the board" |  |
| Open Failure From Its Icon › A new failure goes on top of the open failure dashboard | guidance-page | And the row below it shows "The Story UI did not open" | "The Story UI did not open" |  |
| Open Failure From Its Icon › A new failure goes on top of the open failure dashboard | guidance-page | And the failure icon pulses in red |  |  |
| Open Failure From Its Icon › Open the failure dashboard while its icon pulses | guidance-page | Given the Person sent "The Story UI did not open" to the chat from its row and the chat did not take the prompt | "The Story UI did not open" |  |
| Open Failure From Its Icon › Open the failure dashboard while its icon pulses | guidance-page | And the failure icon pulses with the new failure "The fix did not reach the chat" | "The fix did not reach the chat" |  |
| Open Failure From Its Icon › Open the failure dashboard while its icon pulses | guidance-page | When the Person opens the failure dashboard from its failure icon |  |  |
| Open Failure From Its Icon › Open the failure dashboard while its icon pulses | guidance-page | Then the top row of the failure dashboard shows the red ▲ raised icon and the full text "The fix did not reach the chat" | "The fix did not reach the chat" |  |
| Open Failure From Its Icon › Open the failure dashboard while its icon pulses | guidance-page | And the row below it shows "The Story UI did not open" | "The Story UI did not open" |  |
| Open Failure From Its Icon › Send a failure to the chat from its row | guidance-page | Given the failure dashboard is open, listing "The Story UI did not open" with the context "Pressing the Story UI on the health panel" | "The Story UI did not open", "Pressing the Story UI on the health panel" |  |
| Open Failure From Its Icon › Send a failure to the chat from its row | guidance-page | And its row shows the red ▲ raised icon, its status says not sent, and the row offers Send |  |  |
| Open Failure From Its Icon › Send a failure to the chat from its row | guidance-page | When the Person sends the failure to the chat from its row |  |  |
| Open Failure From Its Icon › Send a failure to the chat from its row | guidance-page | Then the chat is sent "The Story UI did not open" with its context, to be fixed | "The Story UI did not open" |  |
| Open Failure From Its Icon › Send a failure to the chat from its row | guidance-page | And the row's status says sent to the chat, and its icon turns to the yellow ⋯ fixing icon |  |  |
| Open Failure From Its Icon › Send a failure to the chat from its row | guidance-page | But the row no longer offers Send |  |  |
| Open Failure From Its Icon › Each failure's row shows the icon of how far its fix has come: raised | guidance-page | Given the chat bar holds the failure "The Story UI did not open", and its fix stage is not sent to the chat | "The Story UI did not open", not sent to the chat |  |
| Open Failure From Its Icon › Each failure's row shows the icon of how far its fix has come: raised | guidance-page | When the Person opens the failure dashboard from its failure icon |  |  |
| Open Failure From Its Icon › Each failure's row shows the icon of how far its fix has come: raised | guidance-page | Then the failure's row shows the red ▲ raised icon and the failure's full text "The Story UI did not open" | red, ▲ raised, "The Story UI did not open" |  |
| Create Session › Create a session from the panel | guidance-page | Given the repository shop has the sessions main, checkout-flow and billing-report |  |  |
| Create Session › Create a session from the panel | guidance-page | When the Person creates a session titled Pet visits in the guidance panel |  |  |
| Create Session › Create a session from the panel | guidance-page | Then the board shows the ticket pet-visits in Discovery |  |  |
| Create Session › Create a session from the panel | guidance-page | And .sessions/pet-visits holds its session.json, committed on main |  |  |
| Create Session › Create a session from the panel | guidance-page | And pet-visits opens as a session picked from the list does, on its own branch pet-visits in its own worktree |  |  |
| Create Session › Create a session that works on a chosen folder | guidance-page | Given the repository shop holds the folder src/checkout |  |  |
| Create Session › Create a session that works on a chosen folder | guidance-page | When the Person creates a session titled Pet visits in the guidance panel, choosing the folder src/checkout |  |  |
| Create Session › Create a session that works on a chosen folder | guidance-page | Then the session pet-visits works on src/checkout |  |  |
| Create Session › Refuse a folder outside the repository | guidance-page | Given the repository shop is the checkout C:\dev\shop |  |  |
| Create Session › Refuse a folder outside the repository | guidance-page | When the Person creates a session titled Pet visits in the guidance panel, choosing the folder C:\dev\elsewhere |  |  |
| Create Session › Refuse a folder outside the repository | guidance-page | Then the guidance panel shows Pet visits was not created, with the reason 'C:\dev\elsewhere' is not a folder of the repository 'C:\dev\shop'; choose one inside it |  |  |
| Create Session › Refuse a folder outside the repository | guidance-page | But no session pet-visits is made |  |  |
| Create Session › Open the one session two chats created with the same title | guidance-page | Given lens-chat and review-chat each create a session titled Gift Cards at the same moment |  |  |
| Create Session › Open the one session two chats created with the same title | guidance-page | When the Person opens the guidance panel |  |  |
| Create Session › Open the one session two chats created with the same title | guidance-page | Then the session picker lists one session gift-cards |  |  |
| Create Session › Open the one session two chats created with the same title | guidance-page | And both chats work on that one session |  |  |
| Create Session › Show an error when the new session's record cannot be saved | guidance-page | Given origin cannot be reached, so the record of a new session cannot be pushed to main |  |  |
| Create Session › Show an error when the new session's record cannot be saved | guidance-page | When the Person creates the session Gift Cards from the guidance panel |  |  |
| Create Session › Show an error when the new session's record cannot be saved | guidance-page | Then the guidance panel's error icon raises the error "Gift Cards was not created", with git's own words and the context "creating the session Gift Cards", as any other error | "Gift Cards was not created", "creating the session Gift Cards" |  |
| Create Session › Refuse a title that names a session already there | guidance-page | Given the repository shop has the session billing-report |  |  |
| Create Session › Refuse a title that names a session already there | guidance-page | When the Person creates a session titled Billing report in the guidance panel |  |  |
| Create Session › Refuse a title that names a session already there | guidance-page | Then the guidance panel shows Billing report was not created, with the reason a ticket named billing-report already exists; give 'Billing report' another title |  |  |
| Create Session › Refuse a title that names a session already there | guidance-page | But billing-report's session.json is not changed |  |  |
| Create Session › Refuse a title that gives no usable name: example-1 | guidance-page | Given the repository shop has the sessions main, checkout-flow and billing-report |  |  |
| Create Session › Refuse a title that gives no usable name: example-1 | guidance-page | When the Person creates a session titled an empty title in the guidance panel | an empty title |  |
| Create Session › Refuse a title that gives no usable name: example-1 | guidance-page | Then the guidance panel shows that the session was not created, with the reason the title '' gives no name: a title needs at least one letter a to z or one digit | the title '' gives no name: a title needs at least one letter a to z or one digit |  |
| Create Session › Refuse a title that gives no usable name: example-1 | guidance-page | But no session folder, file or branch is made |  |  |
| Create Session › Refuse a title that gives no usable name: example-2 | guidance-page | Given the repository shop has the sessions main, checkout-flow and billing-report |  |  |
| Create Session › Refuse a title that gives no usable name: example-2 | guidance-page | When the Person creates a session titled ペットの訪問 in the guidance panel | ペットの訪問 |  |
| Create Session › Refuse a title that gives no usable name: example-2 | guidance-page | Then the guidance panel shows that the session was not created, with the reason the title 'ペットの訪問' gives no name: a title needs at least one letter a to z or one digit | the title 'ペットの訪問' gives no name: a title needs at least one letter a to z or one digit |  |
| Create Session › Refuse a title that gives no usable name: example-2 | guidance-page | But no session folder, file or branch is made |  |  |
| Create Session › Refuse a title that gives no usable name: example-3 | guidance-page | Given the repository shop has the sessions main, checkout-flow and billing-report |  |  |
| Create Session › Refuse a title that gives no usable name: example-3 | guidance-page | When the Person creates a session titled a title whose name is 70 characters long in the guidance panel | a title whose name is 70 characters long |  |
| Create Session › Refuse a title that gives no usable name: example-3 | guidance-page | Then the guidance panel shows that the session was not created, with the reason the title ... makes a name of 70 characters; shorten it to 64 or fewer | the title ... makes a name of 70 characters; shorten it to 64 or fewer |  |
| Create Session › Refuse a title that gives no usable name: example-3 | guidance-page | But no session folder, file or branch is made |  |  |
| Choose Session Root And Practice Roots › Choose the session's root | guidance-page | Given the session pet-visits works on the whole repository shop |  |  |
| Choose Session Root And Practice Roots › Choose the session's root | guidance-page | And the repository shop has src/billing and src/visits under src |  |  |
| Choose Session Root And Practice Roots › Choose the session's root | guidance-page | When the Person browses src for pet-visits' root in the guidance panel |  |  |
| Choose Session Root And Practice Roots › Choose the session's root | guidance-page | Then the roots dialog lists src/billing and src/visits |  |  |
| Choose Session Root And Practice Roots › Choose the session's root | guidance-page | When the Person chooses src/visits as pet-visits' root |  |  |
| Choose Session Root And Practice Roots › Choose the session's root | guidance-page | Then the roots dialog shows pet-visits' root as src/visits |  |  |
| Choose Session Root And Practice Roots › Choose the session's root | guidance-page | And each practice's root is its default under src/visits |  |  |
| Choose Session Root And Practice Roots › Choose one practice's root and go back to its default | guidance-page | Given the session pet-visits works on src/visits |  |  |
| Choose Session Root And Practice Roots › Choose one practice's root and go back to its default | guidance-page | And its Stories practice writes under its default root |  |  |
| Choose Session Root And Practice Roots › Choose one practice's root and go back to its default | guidance-page | When the Person chooses story_tests/visits as Stories' root in the guidance panel |  |  |
| Choose Session Root And Practice Roots › Choose one practice's root and go back to its default | guidance-page | Then the roots dialog shows Stories' root as story_tests/visits, chosen |  |  |
| Choose Session Root And Practice Roots › Choose one practice's root and go back to its default | guidance-page | And every other practice stays on its default root |  |  |
| Choose Session Root And Practice Roots › Choose one practice's root and go back to its default | guidance-page | When the Person puts Stories back on its default root |  |  |
| Choose Session Root And Practice Roots › Choose one practice's root and go back to its default | guidance-page | Then the roots dialog shows Stories' root as its default again |  |  |
| Choose Session Root And Practice Roots › Open the roots dialog for a session whose roots are not set | guidance-page | Given the repository shop has the session gift-cards, whose root and practice roots are not set |  |  |
| Choose Session Root And Practice Roots › Open the roots dialog for a session whose roots are not set | guidance-page | When the Person switches to gift-cards in the guidance panel |  |  |
| Choose Session Root And Practice Roots › Open the roots dialog for a session whose roots are not set | guidance-page | Then the roots dialog opens on gift-cards, its root the whole repository and each practice on its default |  |  |
| Choose Session Root And Practice Roots › Open the roots dialog for a session whose roots are not set | guidance-page | But no pane shows gift-cards' files until the Person closes the dialog |  |  |
| Choose Session Root And Practice Roots › Have the session's chat propose the roots, then confirm them | guidance-page | Given the session refund-order names the Refund aggregate |  |  |
| Choose Session Root And Practice Roots › Have the session's chat propose the roots, then confirm them | guidance-page | And its branch changed domain/orders/refund/refund.py and story_tests/manage-orders/refund-order/refund-order.story.shared.py |  |  |
| Choose Session Root And Practice Roots › Have the session's chat propose the roots, then confirm them | guidance-page | When the Person asks the session's chat to set up the roots from the guidance panel |  |  |
| Choose Session Root And Practice Roots › Have the session's chat propose the roots, then confirm them | guidance-page | Then the chat shows DDD rooted at domain/orders/refund and Stories at story_tests/manage-orders/refund-order for the Person to confirm |  |  |
| Choose Session Root And Practice Roots › Have the session's chat propose the roots, then confirm them | guidance-page | When the Person confirms them |  |  |
| Choose Session Root And Practice Roots › Have the session's chat propose the roots, then confirm them | guidance-page | Then the roots dialog shows those roots, each chosen |  |  |
| Choose Session Root And Practice Roots › Refuse a file or an empty path as the folder a practice writes under | guidance-page | Given the session refund-order's Stories practice is rooted at story_tests/manage-orders/refund-order |  |  |
| Choose Session Root And Practice Roots › Refuse a file or an empty path as the folder a practice writes under | guidance-page | When the Person chooses the file domain/orders/refund/refund.py as the folder Stories writes under |  |  |
| Choose Session Root And Practice Roots › Refuse a file or an empty path as the folder a practice writes under | guidance-page | Then the roots dialog refuses it, saying domain/orders/refund/refund.py is a file |  |  |
| Choose Session Root And Practice Roots › Refuse a file or an empty path as the folder a practice writes under | guidance-page | When the Person chooses an empty path as Stories' root |  |  |
| Choose Session Root And Practice Roots › Refuse a file or an empty path as the folder a practice writes under | guidance-page | Then the roots dialog refuses it, saying an empty path names no folder |  |  |
| Choose Session Root And Practice Roots › Refuse a file or an empty path as the folder a practice writes under | guidance-page | And Stories stays rooted at story_tests/manage-orders/refund-order |  |  |
| Select Session Branch And Worktree › Name the open session, its branch and its worktree | guidance-page | Given the session checkout-flow is open, on its branch checkout-flow in its worktree C:\dev\shop-checkout-flow |  |  |
| Select Session Branch And Worktree › Name the open session, its branch and its worktree | guidance-page | When the Person opens the guidance panel |  |  |
| Select Session Branch And Worktree › Name the open session, its branch and its worktree | guidance-page | Then the guidance panel reads checkout-flow · checkout-flow · C:\dev\shop-checkout-flow |  |  |
| Select Session Branch And Worktree › Name the main session on the main checkout | guidance-page | Given the session main is open, on the branch main in the main checkout C:\dev\shop |  |  |
| Select Session Branch And Worktree › Name the main session on the main checkout | guidance-page | When the Person opens the guidance panel |  |  |
| Select Session Branch And Worktree › Name the main session on the main checkout | guidance-page | Then the guidance panel reads main · main · C:\dev\shop |  |  |
| Select Session Branch And Worktree › Show each session's branch in the session picker | guidance-page | Given the repository shop has the sessions main, checkout-flow and billing-report |  |  |
| Select Session Branch And Worktree › Show each session's branch in the session picker | guidance-page | When the Person opens the session picker in the guidance panel |  |  |
| Select Session Branch And Worktree › Show each session's branch in the session picker | guidance-page | Then the picker lists main on main, checkout-flow on checkout-flow and billing-report on billing-report |  |  |
| Select Session Branch And Worktree › Start a session before its panes show anything | guidance-page | Given the session billing-report is not started, so it has no branch or worktree yet |  |  |
| Select Session Branch And Worktree › Start a session before its panes show anything | guidance-page | When the Person selects billing-report in the session picker |  |  |
| Select Session Branch And Worktree › Start a session before its panes show anything | guidance-page | Then the guidance panel offers Start for billing-report |  |  |
| Select Session Branch And Worktree › Start a session before its panes show anything | guidance-page | But the panes under it show nothing of billing-report yet |  |  |
| Select Session Branch And Worktree › Start a session before its panes show anything | guidance-page | When the Person starts billing-report |  |  |
| Select Session Branch And Worktree › Start a session before its panes show anything | guidance-page | Then billing-report has the branch billing-report in the worktree C:\dev\shop-billing-report |  |  |
| Select Session Branch And Worktree › Start a session before its panes show anything | guidance-page | And the guidance panel reads billing-report · billing-report · C:\dev\shop-billing-report |  |  |
| Select Session Branch And Worktree › List every session not closed and every backlog item in the picker | guidance-page | Given the repository shop has the sessions main, checkout-flow and billing-report, and a closed session old-search |  |  |
| Select Session Branch And Worktree › List every session not closed and every backlog item in the picker | guidance-page | And its backlog holds the item Gift Cards |  |  |
| Select Session Branch And Worktree › List every session not closed and every backlog item in the picker | guidance-page | When the Person opens the session picker in the guidance panel |  |  |
| Select Session Branch And Worktree › List every session not closed and every backlog item in the picker | guidance-page | Then the picker lists main, checkout-flow, billing-report and the backlog item Gift Cards |  |  |
| Select Session Branch And Worktree › List every session not closed and every backlog item in the picker | guidance-page | But it does not list old-search |  |  |
| Select Session Branch And Worktree › Name the session a chat switched to in every open panel | guidance-page | Given the guidance panel reads checkout-flow · checkout-flow · C:\dev\shop-checkout-flow |  |  |
| Select Session Branch And Worktree › Name the session a chat switched to in every open panel | guidance-page | When the Person switches the chat to the session billing-report from the chat bar |  |  |
| Select Session Branch And Worktree › Name the session a chat switched to in every open panel | guidance-page | Then within a second, with no press in the guidance panel, it reads billing-report · billing-report · C:\dev\shop-billing-report |  |  |
| Select Session Branch And Worktree › List each folder once | guidance-page | Given the session checkout-flow is in Discovery, with its five practices all writing under harness |  |  |
| Select Session Branch And Worktree › List each folder once | guidance-page | When the Person opens the details of the open session in the guidance panel |  |  |
| Select Session Branch And Worktree › List each folder once | guidance-page | Then harness is listed once, beside the first fidelity |  |  |
| Select Session Branch And Worktree › List each folder once | guidance-page | And every fidelity of Discovery is still listed |  |  |
| Switch Session › Work on the ticket from a chat in its worktree | guidance-page | Given billing-report is open in its own worktree |  |  |
| Switch Session › Work on the ticket from a chat in its worktree | guidance-page | When a chat in that worktree asks which session it works on |  |  |
| Switch Session › Work on the ticket from a chat in its worktree | guidance-page | Then the answer is billing-report |  |  |
| Switch Session › Start the ticket's new chat on the ticket's session | guidance-page | Given billing-report is open in its own worktree and no chat works on it |  |  |
| Switch Session › Start the ticket's new chat on the ticket's session | guidance-page | When the main chat starts a new chat for billing-report in that worktree |  |  |
| Switch Session › Start the ticket's new chat on the ticket's session | guidance-page | Then the new chat's first step is to switch to the session billing-report |  |  |
| Switch Session › Start the ticket's new chat on the ticket's session | guidance-page | And its chat bar shows billing-report, not main |  |  |
| Switch Session › Switching a chat in a ticket's worktree always opens that ticket's session | guidance-page | Given billing-report is open in its own worktree |  |  |
| Switch Session › Switching a chat in a ticket's worktree always opens that ticket's session | guidance-page | When a chat in that worktree switches session, naming no session, main, or another ticket |  |  |
| Switch Session › Switching a chat in a ticket's worktree always opens that ticket's session | guidance-page | Then the session it opens is billing-report |  |  |
| Switch Session › Switching a chat in a ticket's worktree always opens that ticket's session | guidance-page | And when it named another session, it is told that its worktree belongs to billing-report |  |  |
| Switch Session › Refuse to switch a chat to a session nobody has | guidance-page | Given the repository has the sessions main and billing-report |  |  |
| Switch Session › Refuse to switch a chat to a session nobody has | guidance-page | When a chat switches to billng-report |  |  |
| Switch Session › Refuse to switch a chat to a session nobody has | guidance-page | Then the switch is refused, naming main and billing-report as the sessions there are |  |  |
| Switch Session › Refuse to switch a chat to a session nobody has | guidance-page | And no session folder or card is made for billng-report |  |  |
| Switch Session › Refuse to switch a chat to a session nobody has | guidance-page | And the chat keeps the session it had open |  |  |
| Switch Session › Refuse to switch a chat to a session nobody has | guidance-page | When the chat switches to billng-report, asking for a new session |  |  |
| Switch Session › Refuse to switch a chat to a session nobody has | guidance-page | Then billng-report is made and is the chat's open session |  |  |
| Switch Session › Make a session asked for by a name nobody has | guidance-page | Given the repository has the sessions main and billing-report |  |  |
| Switch Session › Make a session asked for by a name nobody has | guidance-page | When a chat switches to pet-visits, asking for a new session (sessions.switch name=pet-visits create=true) |  |  |
| Switch Session › Make a session asked for by a name nobody has | guidance-page | Then .sessions/pet-visits holds pet-visits' session.json |  |  |
| Switch Session › Make a session asked for by a name nobody has | guidance-page | And the board shows pet-visits as a ticket |  |  |
| Switch Session › Make a session asked for by a name nobody has | guidance-page | And pet-visits is the chat's open session |  |  |
| Hand Off Session › Ask the chat to write a handoff | guidance-page | Given the session checkout-flow is open |  |  |
| Hand Off Session › Ask the chat to write a handoff | guidance-page | And the chat checkout-chat is chosen and connected, with Send directly off |  |  |
| Hand Off Session › Ask the chat to write a handoff | guidance-page | When the Person hands off checkout-flow from the guidance panel |  |  |
| Hand Off Session › Ask the chat to write a handoff | guidance-page | Then checkout-chat's prompt holds Write a handoff for ticket checkout-flow with /space-session-handoff-session. |  |  |
| Hand Off Session › Ask the chat to write a handoff | guidance-page | And the guidance panel says Queued for the prompt, for you to review |  |  |
| Hand Off Session › Hold the handoff until the chat's turn ends | guidance-page | Given the chat checkout-chat is chosen and is running a turn |  |  |
| Hand Off Session › Hold the handoff until the chat's turn ends | guidance-page | When the Person hands off checkout-flow from the guidance panel |  |  |
| Hand Off Session › Hold the handoff until the chat's turn ends | guidance-page | Then the guidance panel says the request goes in when this turn ends |  |  |
| Hand Off Session › Hold the handoff until the chat's turn ends | guidance-page | And checkout-chat's prompt receives it once the turn has ended |  |  |
| Hand Off Session › Keep Hand off off with no chat connected | guidance-page | Given the session checkout-flow is open |  |  |
| Hand Off Session › Keep Hand off off with no chat connected | guidance-page | But no chat is connected |  |  |
| Hand Off Session › Keep Hand off off with no chat connected | guidance-page | When the Person opens the guidance panel |  |  |
| Hand Off Session › Keep Hand off off with no chat connected | guidance-page | Then Hand off is off |  |  |
| Hand Off Session › Keep Hand off off with no chat connected | guidance-page | And the guidance panel says No chat connected: load the cdd-board mod in a chat to send commands |  |  |
| Hand Off Session › Show the latest handoff of the session opened | guidance-page | Given checkout-flow's session folder holds handoff-20261106T120000.md and the earlier handoff-20261105T090000.md | 20261106, T120000, 20261105, T090000 |  |
| Hand Off Session › Show the latest handoff of the session opened | guidance-page | When the Person opens checkout-flow in the guidance panel |  |  |
| Hand Off Session › Show the latest handoff of the session opened | guidance-page | Then the guidance panel reads Latest handoff: .sessions/checkout-flow/handoff-20261106T120000.md, with that handoff's next step and open violations | 20261106, T120000 |  |
| Hand Off Session › Show the latest handoff of the session opened | guidance-page | When the Person opens the handoff |  |  |
| Hand Off Session › Show the latest handoff of the session opened | guidance-page | Then the Content Viewer shows handoff-20261106T120000.md, its text starting # Handoff | 20261106, T120000 |  |
| Hand Off Session › Say a session has no handoff yet | guidance-page | Given billing-report's session folder holds no handoff |  |  |
| Hand Off Session › Say a session has no handoff yet | guidance-page | When the Person opens billing-report in the guidance panel |  |  |
| Hand Off Session › Say a session has no handoff yet | guidance-page | Then the guidance panel says No handoff yet |  |  |
| Hand Off Session › Say a session has no handoff yet | guidance-page | But it offers no handoff to open |  |  |
| Restrict Actions To Active Session › Lock tickets that are not the active session | guidance-page | Given Active session only is on |  |  |
| Restrict Actions To Active Session › Lock tickets that are not the active session | guidance-page | And checkout-flow is the active ticket |  |  |
| Restrict Actions To Active Session › Lock tickets that are not the active session | guidance-page | When the session board draws billing-report's card and tiles |  |  |
| Restrict Actions To Active Session › Lock tickets that are not the active session | guidance-page | Then billing-report's Run next, Run, practice switches, Split, and Handoff are off |  |  |
| Restrict Actions To Active Session › Lock tickets that are not the active session | guidance-page | And billing-report's Run next says Activate this session to run its next step |  |  |
| Restrict Actions To Active Session › Lock tickets that are not the active session | guidance-page | And checkout-flow's actions stay on |  |  |
| Restrict Actions To Active Session › Keep information and moves open on a locked ticket | guidance-page | Given Active session only is on |  |  |
| Restrict Actions To Active Session › Keep information and moves open on a locked ticket | guidance-page | And billing-report is not the active ticket |  |  |
| Restrict Actions To Active Session › Keep information and moves open on a locked ticket | guidance-page | When the Person opens billing-report's files |  |  |
| Restrict Actions To Active Session › Keep information and moves open on a locked ticket | guidance-page | Then the Files app opens on billing-report's files |  |  |
| Restrict Actions To Active Session › Keep information and moves open on a locked ticket | guidance-page | When the Person moves billing-report to Specification |  |  |
| Restrict Actions To Active Session › Keep information and moves open on a locked ticket | guidance-page | Then billing-report moves to Specification |  |  |
| Restrict Actions To Active Session › Keep information and moves open on a locked ticket | guidance-page | And Activate stays on for billing-report |  |  |
| Restrict Actions To Active Session › Unlock every ticket | guidance-page | Given Active session only is on |  |  |
| Restrict Actions To Active Session › Unlock every ticket | guidance-page | When the Person turns Active session only off |  |  |
| Restrict Actions To Active Session › Unlock every ticket | guidance-page | Then billing-report's actions are on like the active ticket's |  |  |
| Restrict Actions To Active Session › Every pane shows the active session while Active session only is on: example-1 | guidance-page | Given checkout-flow is the active session, in its worktree C:\dev\shop-checkout-flow |  |  |
| Restrict Actions To Active Session › Every pane shows the active session while Active session only is on: example-1 | guidance-page | And Active session only is on in the guidance panel |  |  |
| Restrict Actions To Active Session › Every pane shows the active session while Active session only is on: example-1 | guidance-page | When the Person opens the File Explorer | File Explorer |  |
| Restrict Actions To Active Session › Every pane shows the active session while Active session only is on: example-1 | guidance-page | Then the File Explorer shows the files of checkout-flow's roots, read from its worktree of checkout-flow | File Explorer, the files of checkout-flow's roots, read from its worktree |  |
| Restrict Actions To Active Session › Every pane shows the active session while Active session only is on: example-2 | guidance-page | Given checkout-flow is the active session, in its worktree C:\dev\shop-checkout-flow |  |  |
| Restrict Actions To Active Session › Every pane shows the active session while Active session only is on: example-2 | guidance-page | And Active session only is on in the guidance panel |  |  |
| Restrict Actions To Active Session › Every pane shows the active session while Active session only is on: example-2 | guidance-page | When the Person opens the Content Viewer | Content Viewer |  |
| Restrict Actions To Active Session › Every pane shows the active session while Active session only is on: example-2 | guidance-page | Then the Content Viewer shows the files of checkout-flow's worktree of checkout-flow | Content Viewer, the files of checkout-flow's worktree |  |
| Restrict Actions To Active Session › Every pane shows the active session while Active session only is on: example-3 | guidance-page | Given checkout-flow is the active session, in its worktree C:\dev\shop-checkout-flow |  |  |
| Restrict Actions To Active Session › Every pane shows the active session while Active session only is on: example-3 | guidance-page | And Active session only is on in the guidance panel |  |  |
| Restrict Actions To Active Session › Every pane shows the active session while Active session only is on: example-3 | guidance-page | When the Person opens the Knowledge Graph app | Knowledge Graph app |  |
| Restrict Actions To Active Session › Every pane shows the active session while Active session only is on: example-3 | guidance-page | Then the Knowledge Graph app shows the graph of checkout-flow's worktree of checkout-flow | Knowledge Graph app, the graph of checkout-flow's worktree |  |
| Restrict Actions To Active Session › Every pane shows the active session while Active session only is on: example-4 | guidance-page | Given checkout-flow is the active session, in its worktree C:\dev\shop-checkout-flow |  |  |
| Restrict Actions To Active Session › Every pane shows the active session while Active session only is on: example-4 | guidance-page | And Active session only is on in the guidance panel |  |  |
| Restrict Actions To Active Session › Every pane shows the active session while Active session only is on: example-4 | guidance-page | When the Person opens the Story UI | Story UI |  |
| Restrict Actions To Active Session › Every pane shows the active session while Active session only is on: example-4 | guidance-page | Then the Story UI shows the story map in checkout-flow's worktree of checkout-flow | Story UI, the story map in checkout-flow's worktree |  |
| Restrict Actions To Active Session › Every pane shows the active session while Active session only is on: example-5 | guidance-page | Given checkout-flow is the active session, in its worktree C:\dev\shop-checkout-flow |  |  |
| Restrict Actions To Active Session › Every pane shows the active session while Active session only is on: example-5 | guidance-page | And Active session only is on in the guidance panel |  |  |
| Restrict Actions To Active Session › Every pane shows the active session while Active session only is on: example-5 | guidance-page | When the Person opens the Story Explorer | Story Explorer |  |
| Restrict Actions To Active Session › Every pane shows the active session while Active session only is on: example-5 | guidance-page | Then the Story Explorer shows the stories and scenarios in checkout-flow's worktree of checkout-flow | Story Explorer, the stories and scenarios in checkout-flow's worktree |  |
| Restrict Actions To Active Session › Every pane shows the active session while Active session only is on: example-6 | guidance-page | Given checkout-flow is the active session, in its worktree C:\dev\shop-checkout-flow |  |  |
| Restrict Actions To Active Session › Every pane shows the active session while Active session only is on: example-6 | guidance-page | And Active session only is on in the guidance panel |  |  |
| Restrict Actions To Active Session › Every pane shows the active session while Active session only is on: example-6 | guidance-page | When the Person opens the CDD Kanban | CDD Kanban |  |
| Restrict Actions To Active Session › Every pane shows the active session while Active session only is on: example-6 | guidance-page | Then the CDD Kanban shows checkout-flow's ticket, its actions on, every other ticket's locked of checkout-flow | CDD Kanban, checkout-flow's ticket, its actions on, every other ticket's locked |  |
| Restrict Actions To Active Session › Every pane follows the session the Person switches to | guidance-page | Given Active session only is on, and every pane shows checkout-flow |  |  |
| Restrict Actions To Active Session › Every pane follows the session the Person switches to | guidance-page | When the Person switches to the session billing-report in the guidance panel |  |  |
| Restrict Actions To Active Session › Every pane follows the session the Person switches to | guidance-page | Then within a second every open pane shows billing-report, read from C:\dev\shop-billing-report |  |  |
| Restrict Actions To Active Session › Every pane shows the main checkout while Active session only is off | guidance-page | Given checkout-flow is the active session |  |  |
| Restrict Actions To Active Session › Every pane shows the main checkout while Active session only is off | guidance-page | When the Person turns Active session only off in the guidance panel |  |  |
| Restrict Actions To Active Session › Every pane shows the main checkout while Active session only is off | guidance-page | Then the File Explorer, the Content Viewer, the Knowledge Graph app, the Story UI and the Story Explorer show the main checkout C:\dev\shop |  |  |
| Restrict Actions To Active Session › Every pane shows the main checkout while Active session only is off | guidance-page | And the CDD Kanban's actions are on for every ticket |  |  |
| Push Work › Push the session's changes with a message | guidance-page | Given the session checkout-flow works in checkout-flow's worktree |  |  |
| Push Work › Push the session's changes with a message | guidance-page | And its working tree holds changes to src/checkout/order.py and .context/story-map.md, not committed |  |  |
| Push Work › Push the session's changes with a message | guidance-page | When the Person pushes the session's work with the message Place order refuses an empty cart |  |  |
| Push Work › Push the session's changes with a message | guidance-page | Then the branch checkout-flow has a new commit with the message Place order refuses an empty cart, holding order.py and story-map.md |  |  |
| Push Work › Push the session's changes with a message | guidance-page | And origin's checkout-flow holds that commit |  |  |
| Push Work › Push the session's changes with a message | guidance-page | And the guidance panel shows that commit |  |  |
| Push Work › Push the session's changes with a message | guidance-page | And the working tree holds nothing uncommitted |  |  |
| Push Work › Refuse a push with no message | guidance-page | Given checkout-flow's working tree holds a change to src/checkout/order.py, not committed |  |  |
| Push Work › Refuse a push with no message | guidance-page | When the Person pushes the session's work with an empty message |  |  |
| Push Work › Refuse a push with no message | guidance-page | Then the guidance panel shows the failure commit message is required |  |  |
| Push Work › Refuse a push with no message | guidance-page | But no commit is made or pushed, and order.py stays uncommitted |  |  |
| Push Work › Refuse a push with nothing changed | guidance-page | Given checkout-flow's working tree holds no change |  |  |
| Push Work › Refuse a push with nothing changed | guidance-page | When the Person pushes the session's work with the message Place order refuses an empty cart |  |  |
| Push Work › Refuse a push with nothing changed | guidance-page | Then the guidance panel shows the failure nothing to commit in C:\dev\shop-checkout-flow: its working tree has no changes |  |  |
| Push Work › Refuse a push with nothing changed | guidance-page | But the branch checkout-flow stays on the commit it had |  |  |
| Push Work › Push a worktree part way through merging main | guidance-page | Given a merge of main into the branch checkout-flow stopped on a conflict in a.py, which the Person has since resolved |  |  |
| Push Work › Push a worktree part way through merging main | guidance-page | When the Person pushes the session's work with the message Merge main into checkout-flow |  |  |
| Push Work › Push a worktree part way through merging main | guidance-page | Then the new commit on checkout-flow concludes the merge, with main as its second parent |  |  |
| Push Work › Push a worktree part way through merging main | guidance-page | And origin's checkout-flow holds the merge |  |  |
| Push Work › Push the session's work when the Person chose: example-1 | guidance-page | Given checkout-flow's working tree holds a change to src/checkout/order.py, not committed |  |  |
| Push Work › Push the session's work when the Person chose: example-1 | guidance-page | And the guidance panel's push choice is manually, the default | manually, the default |  |
| Push Work › Push the session's work when the Person chose: example-1 | guidance-page | When the Person pushes the session's work with the message Place order refuses an empty cart | the Person pushes the session's work with the message Place order refuses an empty cart |  |
| Push Work › Push the session's work when the Person chose: example-1 | guidance-page | Then origin's checkout-flow holds a commit with order.py |  |  |
| Push Work › Push the session's work when the Person chose: example-2 | guidance-page | Given checkout-flow's working tree holds a change to src/checkout/order.py, not committed |  |  |
| Push Work › Push the session's work when the Person chose: example-2 | guidance-page | And the guidance panel's push choice is every turn | every turn |  |
| Push Work › Push the session's work when the Person chose: example-2 | guidance-page | When lens-chat's turn on checkout-flow ends | lens-chat's turn on checkout-flow ends |  |
| Push Work › Push the session's work when the Person chose: example-2 | guidance-page | Then origin's checkout-flow holds a commit with order.py |  |  |
| Push Work › Push the session's work when the Person chose: example-3 | guidance-page | Given checkout-flow's working tree holds a change to src/checkout/order.py, not committed |  |  |
| Push Work › Push the session's work when the Person chose: example-3 | guidance-page | And the guidance panel's push choice is on acceptance | on acceptance |  |
| Push Work › Push the session's work when the Person chose: example-3 | guidance-page | When the Person accepts the pass that changed order.py | the Person accepts the pass that changed order.py |  |
| Push Work › Push the session's work when the Person chose: example-3 | guidance-page | Then origin's checkout-flow holds a commit with order.py |  |  |
| Push Work › Push the session's work when the Person chose: example-4 | guidance-page | Given checkout-flow's working tree holds a change to src/checkout/order.py, not committed |  |  |
| Push Work › Push the session's work when the Person chose: example-4 | guidance-page | And the guidance panel's push choice is on session close | on session close |  |
| Push Work › Push the session's work when the Person chose: example-4 | guidance-page | When the Person closes the session checkout-flow | the Person closes the session checkout-flow |  |
| Push Work › Push the session's work when the Person chose: example-4 | guidance-page | Then origin's checkout-flow holds a commit with order.py |  |  |
| Push Work › Push nothing on its own while the push choice is manual | guidance-page | Given the guidance panel's push choice is manually |  |  |
| Push Work › Push nothing on its own while the push choice is manual | guidance-page | And checkout-flow's working tree holds a change to src/checkout/order.py, not committed |  |  |
| Push Work › Push nothing on its own while the push choice is manual | guidance-page | When lens-chat's turn on checkout-flow ends |  |  |
| Push Work › Push nothing on its own while the push choice is manual | guidance-page | Then order.py stays uncommitted |  |  |
| Push Work › Push nothing on its own while the push choice is manual | guidance-page | And origin's checkout-flow stays on the commit it had |  |  |
| Push Session To Main › Push the session's work and merge it to main | guidance-page | Given the session checkout-flow works in checkout-flow's worktree, holding a change to src/checkout/order.py not committed |  |  |
| Push Session To Main › Push the session's work and merge it to main | guidance-page | And the main clone is on main |  |  |
| Push Session To Main › Push the session's work and merge it to main | guidance-page | When the Person pushes checkout-flow to main from the guidance panel |  |  |
| Push Session To Main › Push the session's work and merge it to main | guidance-page | Then the guidance panel asks Push checkout-flow and merge it to origin/main?, saying Commits the work, pushes its branch, merges it into the default branch and pushes that. The version is not raised; run /version first for a release. |  |  |
| Push Session To Main › Push the session's work and merge it to main | guidance-page | When the Person confirms |  |  |
| Push Session To Main › Push the session's work and merge it to main | guidance-page | Then the branch checkout-flow holds the change to order.py in a new commit, pushed to origin |  |  |
| Push Session To Main › Push the session's work and merge it to main | guidance-page | And main on origin holds the change |  |  |
| Push Session To Main › Push the session's work and merge it to main | guidance-page | And the main clone is on main again, and checkout-flow's worktree on checkout-flow |  |  |
| Push Session To Main › Push the session's work and merge it to main | guidance-page | And the version in pyproject.toml is not raised |  |  |
| Push Session To Main › Cancel the push to main | guidance-page | Given the guidance panel asks Push checkout-flow and merge it to origin/main? |  |  |
| Push Session To Main › Cancel the push to main | guidance-page | When the Person cancels |  |  |
| Push Session To Main › Cancel the push to main | guidance-page | Then the question closes |  |  |
| Push Session To Main › Cancel the push to main | guidance-page | But nothing is committed, pushed or merged |  |  |
| Push Session To Main › Push main itself | guidance-page | Given the session main works in the main clone, holding a change to README.md not committed |  |  |
| Push Session To Main › Push main itself | guidance-page | When the Person pushes the session main to main from the guidance panel and confirms |  |  |
| Push Session To Main › Push main itself | guidance-page | Then main on origin holds the change to README.md |  |  |
| Push Session To Main › Merge into the default branch the repository names | guidance-page | Given origin's HEAD names master as the repository's default branch |  |  |
| Push Session To Main › Merge into the default branch the repository names | guidance-page | And checkout-flow holds a change to src/checkout/order.py not committed |  |  |
| Push Session To Main › Merge into the default branch the repository names | guidance-page | When the Person pushes checkout-flow to main from the guidance panel and confirms |  |  |
| Push Session To Main › Merge into the default branch the repository names | guidance-page | Then master on origin holds the change to order.py |  |  |
| Push Session To Main › Keep the main clone's own changes beside the work | guidance-page | Given the main clone holds a change to .sessions/checkout-flow/session.log not committed |  |  |
| Push Session To Main › Keep the main clone's own changes beside the work | guidance-page | When the Person pushes checkout-flow to main from the guidance panel and confirms |  |  |
| Push Session To Main › Keep the main clone's own changes beside the work | guidance-page | Then main holds the change to session.log beside checkout-flow's work |  |  |
| Push Session To Main › Catch up with origin when origin has commits the branch lacks | guidance-page | Given origin's checkout-flow holds a commit Billing totals that checkout-flow's worktree lacks |  |  |
| Push Session To Main › Catch up with origin when origin has commits the branch lacks | guidance-page | When the Person pushes checkout-flow to main from the guidance panel and confirms |  |  |
| Push Session To Main › Catch up with origin when origin has commits the branch lacks | guidance-page | Then the branch checkout-flow holds Billing totals and the session's work, pushed to origin |  |  |
| Push Session To Main › Catch up with origin when origin has commits the branch lacks | guidance-page | And main on origin holds both |  |  |
| Push Session To Main › Refuse a branch that does not merge into main | guidance-page | Given checkout-flow and main both changed the same lines of src/checkout/order.py |  |  |
| Push Session To Main › Refuse a branch that does not merge into main | guidance-page | When the Person pushes checkout-flow to main from the guidance panel and confirms |  |  |
| Push Session To Main › Refuse a branch that does not merge into main | guidance-page | Then the guidance panel shows The push to main failed, with the reason checkout-flow does not merge into main; the merge was undone and nothing changed. Merge main into checkout-flow where checkout-flow is checked out, settle what they disagree on there, and try again. and git's own words |  |  |
| Push Session To Main › Refuse a branch that does not merge into main | guidance-page | But main is not changed |  |  |
| Pull Latest › Pull origin's commits into the session's checkout | guidance-page | Given the session checkout-flow works in checkout-flow's worktree |  |  |
| Pull Latest › Pull origin's commits into the session's checkout | guidance-page | And origin's checkout-flow holds a commit Billing totals that the worktree lacks |  |  |
| Pull Latest › Pull origin's commits into the session's checkout | guidance-page | When the Person pulls the latest work from the guidance panel |  |  |
| Pull Latest › Pull origin's commits into the session's checkout | guidance-page | Then checkout-flow's worktree holds Billing totals |  |  |
| Pull Latest › Pull origin's commits into the session's checkout | guidance-page | And the guidance panel shows the commit the branch is now on |  |  |
| Pull Latest › Pull when the branch already holds every commit of origin's | guidance-page | Given checkout-flow's worktree holds every commit of origin's checkout-flow |  |  |
| Pull Latest › Pull when the branch already holds every commit of origin's | guidance-page | When the Person pulls the latest work from the guidance panel |  |  |
| Pull Latest › Pull when the branch already holds every commit of origin's | guidance-page | Then the branch checkout-flow stays on the commit it had |  |  |
| Pull Latest › Undo a pull that does not merge | guidance-page | Given origin's checkout-flow and checkout-flow's worktree both changed the same lines of src/checkout/order.py |  |  |
| Pull Latest › Undo a pull that does not merge | guidance-page | When the Person pulls the latest work from the guidance panel |  |  |
| Pull Latest › Undo a pull that does not merge | guidance-page | Then the guidance panel shows the failure, naming origin/checkout-flow and checkout-flow, with git's own words |  |  |
| Pull Latest › Undo a pull that does not merge | guidance-page | But checkout-flow's worktree is as it was, with no merge left half done |  |  |
| Pull Latest › Send a pull that would overwrite uncommitted work to the chat | guidance-page | Given checkout-flow's worktree holds a change to src/checkout/order.py, not committed |  |  |
| Pull Latest › Send a pull that would overwrite uncommitted work to the chat | guidance-page | And origin's checkout-flow changed src/checkout/order.py too |  |  |
| Pull Latest › Send a pull that would overwrite uncommitted work to the chat | guidance-page | When the Person pulls the latest work from the guidance panel |  |  |
| Pull Latest › Send a pull that would overwrite uncommitted work to the chat | guidance-page | Then the guidance panel raises the error, with git's own words, for the chat to fix as any other error |  |  |
| Pull Latest › Send a pull that would overwrite uncommitted work to the chat | guidance-page | But the uncommitted change to order.py is kept |  |  |
| Pull Latest › Say why a pull did not reach origin | guidance-page | Given origin cannot be reached from checkout-flow's worktree |  |  |
| Pull Latest › Say why a pull did not reach origin | guidance-page | When the Person pulls the latest work from the guidance panel |  |  |
| Pull Latest › Say why a pull did not reach origin | guidance-page | Then the guidance panel shows the failure, with git's own words |  |  |
| Pull Latest › Say why a pull did not reach origin | guidance-page | But checkout-flow's worktree stays as it is |  |  |
| Record Accepted Pass Changes In Its Commit › The accepted pass is one commit carrying its change record | guidance-page | When the Person accepts the pass |  |  |
| Record Accepted Pass Changes In Its Commit › The accepted pass is one commit carrying its change record | guidance-page | Then the two files no longer show as changed in any pane, and the panel's Changes count drops by 2 |  |  |
| Record Accepted Pass Changes In Its Commit › The accepted pass is one commit carrying its change record | guidance-page | And the branch has one new commit |  |  |
| Record Accepted Pass Changes In Its Commit › The accepted pass is one commit carrying its change record | guidance-page | And its message ends with Cdd-Chat: 95015c6b, Cdd-Tool: sketch.save_sketch and Cdd-Tool: grill-context.write_grill_answer | 95015 |  |
| Record Accepted Pass Changes In Its Commit › The accepted pass is one commit carrying its change record | guidance-page | And with Cdd-Change: .context/main-sketch.md:L57-L80 and Cdd-Change: .context/grill-answers.md:L210-L214 | L57, L80, L210, L214 |  |
| Record Accepted Pass Changes In Its Commit › The content viewer marks nothing once the pass is committed | guidance-page | Given the accepted pass is committed |  |  |
| Record Accepted Pass Changes In Its Commit › The content viewer marks nothing once the pass is committed | guidance-page | When the Person opens .context/main-sketch.md in the Content Viewer |  |  |
| Record Accepted Pass Changes In Its Commit › The content viewer marks nothing once the pass is committed | guidance-page | Then no line is marked changed |  |  |
| Record Accepted Pass Changes In Its Commit › A bad pass is undone whole | guidance-page | Given the accepted pass is committed |  |  |
| Record Accepted Pass Changes In Its Commit › A bad pass is undone whole | guidance-page | When the Person reverts its commit with git |  |  |
| Record Accepted Pass Changes In Its Commit › A bad pass is undone whole | guidance-page | Then .context/main-sketch.md and .context/grill-answers.md are as they were before the pass |  |  |
| Record Accepted Pass Changes In Its Commit › A bad pass is undone whole | guidance-page | And the revert is a commit of its own |  |  |
| Record Accepted Pass Changes In Its Commit › An agent reads back what each pass changed | guidance-page | Given several accepted passes are committed |  |  |
| Record Accepted Pass Changes In Its Commit › An agent reads back what each pass changed | guidance-page | When an agent asks git which chats and tools changed .context/main-sketch.md |  |  |
| Record Accepted Pass Changes In Its Commit › An agent reads back what each pass changed | guidance-page | Then it reads each pass's chats, tools and changed line ranges from the commits' trailers |  |  |
| Record Accepted Pass Changes In Its Commit › Accepting a pass that changed nothing makes no commit | guidance-page | Given the pass's tool calls wrote nothing since the last commit |  |  |
| Record Accepted Pass Changes In Its Commit › Accepting a pass that changed nothing makes no commit | guidance-page | When the Person accepts the pass |  |  |
| Record Accepted Pass Changes In Its Commit › Accepting a pass that changed nothing makes no commit | guidance-page | Then the branch has no new commit |  |  |
| Record Accepted Pass Changes In Its Commit › Accepting a pass that changed nothing makes no commit | guidance-page | And the Person is told the pass changed no file |  |  |
| Record Action Changes In Its Commit › A single-turn action's pass is committed when the next action starts | guidance-page | Given generate stories-scenarios wrote .context/story-map.md lines 40 to 52 and left them uncommitted |  |  |
| Record Action Changes In Its Commit › A single-turn action's pass is committed when the next action starts | guidance-page | When the Person runs render stories-story-map |  |  |
| Record Action Changes In Its Commit › A single-turn action's pass is committed when the next action starts | guidance-page | Then the branch has a commit for the generate pass with Cdd-Action: generate stories-scenarios and Cdd-Change: .context/story-map.md:L40-L52 | L40, L52 |  |
| Record Action Changes In Its Commit › A single-turn action's pass is committed when the next action starts | guidance-page | And the Content Viewer marks only the lines the render changes |  |  |
| Record Correction In Its Own Commit › A correction is committed apart from the pass it corrects | guidance-page | Given generate wrote a story the Person did not ask for, uncommitted |  |  |
| Record Correction In Its Own Commit › A correction is committed apart from the pass it corrects | guidance-page | When the Person says don't add that story, split the one above instead |  |  |
| Record Correction In Its Own Commit › A correction is committed apart from the pass it corrects | guidance-page | Then the branch has the generate pass as one commit |  |  |
| Record Correction In Its Own Commit › A correction is committed apart from the pass it corrects | guidance-page | And the correction as the next, with Cdd-Correction: don't add that story, split the one above instead and Cdd-Corrects naming the pass's commit |  |  |
| Record Correction In Its Own Commit › A correction is committed apart from the pass it corrects | guidance-page | And either commit can be reverted on its own |  |  |
| Record Correction In Its Own Commit › A correction is committed apart from the pass it corrects | guidance-page | But no corrections.log is written |  |  |
| View Changes In Panel › The panel counts the session's changed files | guidance-page | When the guidance panel shows the session checkout-flow |  |  |
| View Changes In Panel › The panel counts the session's changed files | guidance-page | Then its Changes button shows 2, the number of files changed since the last commit |  |  |
| View Changes In Panel › Show only the changes in every pane | guidance-page | When the Person presses Changes on the guidance panel |  |  |
| View Changes In Panel › Show only the changes in every pane | guidance-page | Then the File Explorer lists only src/order.py and .context/story-map.md |  |  |
| View Changes In Panel › Show only the changes in every pane | guidance-page | And the Story UI and the Story Explorer show only the stories whose lines changed |  |  |
| View Changes In Panel › Show only the changes in every pane | guidance-page | And the Changes button shows it is on |  |  |
| View Changes In Panel › Show everything again | guidance-page | Given the Person turned Changes on |  |  |
| View Changes In Panel › Show everything again | guidance-page | When the Person presses Changes again |  |  |
| View Changes In Panel › Show everything again | guidance-page | Then every pane shows all its content again |  |  |
| View Changes In Panel › The count follows each new change | guidance-page | When the chat writes src/cart.py lines 3 to 8 |  |  |
| View Changes In Panel › The count follows each new change | guidance-page | Then the Changes button shows 3 |  |  |
| View Changes In Every UI › The File Explorer shows changed files in orange | guidance-page | When the File Explorer shows the folder src |  |  |
| View Changes In Every UI › The File Explorer shows changed files in orange | guidance-page | Then src/order.py shows in orange |  |  |
| View Changes In Every UI › The File Explorer shows changed files in orange | guidance-page | And the folder src shows in orange, as it holds a changed file |  |  |
| View Changes In Every UI › The File Explorer shows changed files in orange | guidance-page | And src/cart.py, unchanged, shows as before |  |  |
| View Changes In Every UI › The Content Viewer marks each changed line with a bar to its left | guidance-page | When the Person opens src/order.py in the Content Viewer |  |  |
| View Changes In Every UI › The Content Viewer marks each changed line with a bar to its left | guidance-page | Then lines 12 to 14 show a bar on their left |  |  |
| View Changes In Every UI › The Content Viewer marks each changed line with a bar to its left | guidance-page | And the lines they replaced show on hover over the bar |  |  |
| View Changes In Every UI › The Story UI and the Story Explorer mark the changed story | guidance-page | When the Story UI and the Story Explorer show the epic Sell Books |  |  |
| View Changes In Every UI › The Story UI and the Story Explorer mark the changed story | guidance-page | Then the story Place Order shows the changed mark in both |  |  |
| View Changes In Every UI › The Story UI and the Story Explorer mark the changed story | guidance-page | And the stories beside it show none |  |  |
| View Changes In Every UI › The Knowledge Graph app marks the changed nodes | guidance-page | When the Knowledge Graph app shows the story Place Order and the class Order |  |  |
| View Changes In Every UI › The Knowledge Graph app marks the changed nodes | guidance-page | Then both nodes show the changed mark |  |  |
| Push Change On Accept › Accepting a change commits and pushes it | guidance-page | When the Person accepts the change |  |  |
| Push Change On Accept › Accepting a change commits and pushes it | guidance-page | Then src/order.py no longer shows as changed in the File Explorer or the Content Viewer |  |  |
| Push Change On Accept › Accepting a change commits and pushes it | guidance-page | And the Changes button shows 0 |  |  |
| Push Change On Accept › Accepting a change commits and pushes it | guidance-page | And the branch checkout-flow on origin holds the change's commit |  |  |
| Push Change On Accept › Say why the push did not go | guidance-page | Given origin refuses the push, as the branch moved on there |  |  |
| Push Change On Accept › Say why the push did not go | guidance-page | When the Person accepts the change |  |  |
| Push Change On Accept › Say why the push did not go | guidance-page | Then the failure icon shows "The push of checkout-flow was refused" in red | "The push of checkout-flow was refused" |  |
| Push Change On Accept › Say why the push did not go | guidance-page | And the change is committed on the branch, so it no longer shows as changed |  |  |
| Push Change On Accept › Say why the push did not go | guidance-page | But the branch on origin does not hold it yet |  |  |
| Toggle Stages › Choose a second stage beside the first | guidance-page | Given checkout-flow's guidance selection has the stage Discovery chosen |  |  |
| Toggle Stages › Choose a second stage beside the first | guidance-page | When the Person chooses the stage Specification too in the guidance panel |  |  |
| Toggle Stages › Choose a second stage beside the first | guidance-page | Then the guidance panel shows Discovery and Specification chosen |  |  |
| Toggle Stages › Choose a second stage beside the first | guidance-page | And it shows the fidelities story map, bounded context, scenarios and domain model |  |  |
| Toggle Stages › Choose a second stage beside the first | guidance-page | And scenarios and domain model are tinted, since checkout-flow stands in Discovery |  |  |
| Toggle Stages › Turn a stage off | guidance-page | Given checkout-flow's guidance selection has the stages Discovery and Specification chosen |  |  |
| Toggle Stages › Turn a stage off | guidance-page | When the Person turns the stage Discovery off in the guidance panel |  |  |
| Toggle Stages › Turn a stage off | guidance-page | Then the guidance panel shows only Specification chosen |  |  |
| Toggle Stages › Turn a stage off | guidance-page | And it shows the fidelities scenarios and domain model |  |  |
| Toggle Stages › Turn a stage off | guidance-page | But not story map or bounded context |  |  |
| Toggle Stages › Choose a stage beside the one the ticket stands in before any stage was chosen | guidance-page | Given checkout-flow's guidance selection has no stage chosen yet |  |  |
| Toggle Stages › Choose a stage beside the one the ticket stands in before any stage was chosen | guidance-page | When the Person chooses the stage Specification in the guidance panel |  |  |
| Toggle Stages › Choose a stage beside the one the ticket stands in before any stage was chosen | guidance-page | Then the guidance panel shows Discovery and Specification chosen |  |  |
| Toggle Stages › Turn the last stage off to show every stage | guidance-page | Given checkout-flow's guidance selection has only the stage Specification chosen |  |  |
| Toggle Stages › Turn the last stage off to show every stage | guidance-page | When the Person turns the stage Specification off in the guidance panel |  |  |
| Toggle Stages › Turn the last stage off to show every stage | guidance-page | Then the guidance panel shows no stage chosen |  |  |
| Toggle Stages › Turn the last stage off to show every stage | guidance-page | And it shows the fidelities of every stage: story map, bounded context, scenarios and domain model, and those of Implementation and Hardening |  |  |
| Toggle Stages › Keep two stage presses made at the same moment | guidance-page | Given checkout-flow's guidance selection has the stage Discovery chosen |  |  |
| Toggle Stages › Keep two stage presses made at the same moment | guidance-page | When the Person chooses the stage Specification in the guidance panel while another chat chooses the stage Implementation on the same session |  |  |
| Toggle Stages › Keep two stage presses made at the same moment | guidance-page | Then the guidance panel shows Discovery, Specification and Implementation chosen |  |  |
| Toggle Fidelities › Select a fidelity | guidance-page | Given checkout-flow's guidance selection has the stage Discovery chosen |  |  |
| Toggle Fidelities › Select a fidelity | guidance-page | But no fidelity selected |  |  |
| Toggle Fidelities › Select a fidelity | guidance-page | When the Person selects the fidelity story map in the guidance panel |  |  |
| Toggle Fidelities › Select a fidelity | guidance-page | Then the guidance panel shows story map selected |  |  |
| Toggle Fidelities › Select a fidelity | guidance-page | But nothing is sent to the chat |  |  |
| Toggle Fidelities › Select a second fidelity for one command on both | guidance-page | Given checkout-flow's guidance selection has the fidelity story map selected |  |  |
| Toggle Fidelities › Select a second fidelity for one command on both | guidance-page | When the Person selects the fidelity bounded context too in the guidance panel |  |  |
| Toggle Fidelities › Select a second fidelity for one command on both | guidance-page | Then the guidance panel shows story map and bounded context selected |  |  |
| Toggle Fidelities › Select a second fidelity for one command on both | guidance-page | And the generate command reads /actions-generate stories-story-map ddd-bounded-context session=.sessions/checkout-flow/session.json, with the formats chosen |  |  |
| Toggle Fidelities › Take a fidelity out of the selection | guidance-page | Given checkout-flow's guidance selection has the fidelities story map and bounded context selected |  |  |
| Toggle Fidelities › Take a fidelity out of the selection | guidance-page | When the Person takes bounded context out of the selection in the guidance panel |  |  |
| Toggle Fidelities › Take a fidelity out of the selection | guidance-page | Then the guidance panel shows only story map selected |  |  |
| Toggle Fidelities › Take a fidelity out of the selection | guidance-page | And the generate command names stories-story-map alone |  |  |
| Toggle Fidelities › Selecting a fidelity of a stage not chosen chooses its stage | guidance-page | Given checkout-flow's guidance selection has only the stage Discovery chosen |  |  |
| Toggle Fidelities › Selecting a fidelity of a stage not chosen chooses its stage | guidance-page | When the Person selects the fidelity scenarios in the guidance panel |  |  |
| Toggle Fidelities › Selecting a fidelity of a stage not chosen chooses its stage | guidance-page | Then the guidance panel shows the stages Discovery and Specification chosen |  |  |
| Toggle Fidelities › Selecting a fidelity of a stage not chosen chooses its stage | guidance-page | And scenarios selected |  |  |
| Toggle Fidelities › Every open pane shows only the stages and fidelities chosen: example-1 | guidance-page | Given the File Explorer, the Knowledge Graph app, the CDD Kanban, the Story Explorer and the Content Viewer are open under the guidance panel |  |  |
| Toggle Fidelities › Every open pane shows only the stages and fidelities chosen: example-1 | guidance-page | And checkout-flow's guidance selection has the stages Discovery and Specification chosen |  |  |
| Toggle Fidelities › Every open pane shows only the stages and fidelities chosen: example-1 | guidance-page | When the Person selects only the fidelity story map in the guidance panel |  |  |
| Toggle Fidelities › Every open pane shows only the stages and fidelities chosen: example-1 | guidance-page | Then within a second the File Explorer shows the story map's files, .context/story-map.md and .context/thin-slice.md | File Explorer, the story map's files, .context/story-map.md and .context/thin-slice.md |  |
| Toggle Fidelities › Every open pane shows only the stages and fidelities chosen: example-1 | guidance-page | But it shows the scenario files and the domain model files | the scenario files and the domain model files |  |
| Toggle Fidelities › Every open pane shows only the stages and fidelities chosen: example-2 | guidance-page | Given the File Explorer, the Knowledge Graph app, the CDD Kanban, the Story Explorer and the Content Viewer are open under the guidance panel |  |  |
| Toggle Fidelities › Every open pane shows only the stages and fidelities chosen: example-2 | guidance-page | And checkout-flow's guidance selection has the stages Discovery and Specification chosen |  |  |
| Toggle Fidelities › Every open pane shows only the stages and fidelities chosen: example-2 | guidance-page | When the Person selects only the fidelity story map in the guidance panel |  |  |
| Toggle Fidelities › Every open pane shows only the stages and fidelities chosen: example-2 | guidance-page | Then within a second the Knowledge Graph app shows the epics, sub-epics, stories and increments | Knowledge Graph app, the epics, sub-epics, stories and increments |  |
| Toggle Fidelities › Every open pane shows only the stages and fidelities chosen: example-2 | guidance-page | But it shows the scenarios, steps and domain classes | the scenarios, steps and domain classes |  |
| Toggle Fidelities › Every open pane shows only the stages and fidelities chosen: example-3 | guidance-page | Given the File Explorer, the Knowledge Graph app, the CDD Kanban, the Story Explorer and the Content Viewer are open under the guidance panel |  |  |
| Toggle Fidelities › Every open pane shows only the stages and fidelities chosen: example-3 | guidance-page | And checkout-flow's guidance selection has the stages Discovery and Specification chosen |  |  |
| Toggle Fidelities › Every open pane shows only the stages and fidelities chosen: example-3 | guidance-page | When the Person selects only the fidelity story map in the guidance panel |  |  |
| Toggle Fidelities › Every open pane shows only the stages and fidelities chosen: example-3 | guidance-page | Then within a second the CDD Kanban shows the tickets in Discovery and Specification, each with its story map tile | CDD Kanban, the tickets in Discovery and Specification, each with its story map tile |  |
| Toggle Fidelities › Every open pane shows only the stages and fidelities chosen: example-3 | guidance-page | But it shows the tickets in Implementation, and the tiles of other fidelities | the tickets in Implementation, and the tiles of other fidelities |  |
| Toggle Fidelities › Every open pane shows only the stages and fidelities chosen: example-4 | guidance-page | Given the File Explorer, the Knowledge Graph app, the CDD Kanban, the Story Explorer and the Content Viewer are open under the guidance panel |  |  |
| Toggle Fidelities › Every open pane shows only the stages and fidelities chosen: example-4 | guidance-page | And checkout-flow's guidance selection has the stages Discovery and Specification chosen |  |  |
| Toggle Fidelities › Every open pane shows only the stages and fidelities chosen: example-4 | guidance-page | When the Person selects only the fidelity story map in the guidance panel |  |  |
| Toggle Fidelities › Every open pane shows only the stages and fidelities chosen: example-4 | guidance-page | Then within a second the Story Explorer shows the stories, each as its story map card | Story Explorer, the stories, each as its story map card |  |
| Toggle Fidelities › Every open pane shows only the stages and fidelities chosen: example-4 | guidance-page | But it shows the scenarios and steps under them | the scenarios and steps under them |  |
| Toggle Fidelities › Every open pane shows only the stages and fidelities chosen: example-5 | guidance-page | Given the File Explorer, the Knowledge Graph app, the CDD Kanban, the Story Explorer and the Content Viewer are open under the guidance panel |  |  |
| Toggle Fidelities › Every open pane shows only the stages and fidelities chosen: example-5 | guidance-page | And checkout-flow's guidance selection has the stages Discovery and Specification chosen |  |  |
| Toggle Fidelities › Every open pane shows only the stages and fidelities chosen: example-5 | guidance-page | When the Person selects only the fidelity story map in the guidance panel |  |  |
| Toggle Fidelities › Every open pane shows only the stages and fidelities chosen: example-5 | guidance-page | Then within a second the Content Viewer shows the rules of the story map as callouts beside .context/story-map.md | Content Viewer, the rules of the story map as callouts beside .context/story-map.md |  |
| Toggle Fidelities › Every open pane shows only the stages and fidelities chosen: example-5 | guidance-page | But it shows the callouts of other fidelities' rules | the callouts of other fidelities' rules |  |
| Toggle Fidelities › A stage turned off leaves every open pane | guidance-page | Given the File Explorer, the Knowledge Graph app and the CDD Kanban are open under the guidance panel |  |  |
| Toggle Fidelities › A stage turned off leaves every open pane | guidance-page | And checkout-flow's guidance selection has the stages Discovery and Specification chosen |  |  |
| Toggle Fidelities › A stage turned off leaves every open pane | guidance-page | When the Person turns Specification off in the guidance panel |  |  |
| Toggle Fidelities › A stage turned off leaves every open pane | guidance-page | Then within a second none of the three panes shows a file, node or tile of a Specification fidelity |  |  |
| Show Only Chosen Stages And Fidelities In Every Open UI › The node filter starts collapsed behind one Filters toggle | guidance-page | Given the Person never opened the Knowledge Graph app's filters in this browser |  |  |
| Show Only Chosen Stages And Fidelities In Every Open UI › The node filter starts collapsed behind one Filters toggle | guidance-page | When the Person opens the Knowledge Graph app |  |  |
| Show Only Chosen Stages And Fidelities In Every Open UI › The node filter starts collapsed behind one Filters toggle | guidance-page | Then the Knowledge Graph app shows one closed Filters toggle above the practice trees |  |  |
| Show Only Chosen Stages And Fidelities In Every Open UI › The node filter starts collapsed behind one Filters toggle | guidance-page | But not the node type, connector and rule lists or the Violations switch, so the trees get the space |  |  |
| Show Only Chosen Stages And Fidelities In Every Open UI › Pressing Filters opens the node filter, and the browser remembers it | guidance-page | Given the Knowledge Graph app shows its Filters toggle closed |  |  |
| Show Only Chosen Stages And Fidelities In Every Open UI › Pressing Filters opens the node filter, and the browser remembers it | guidance-page | When the Person presses Filters |  |  |
| Show Only Chosen Stages And Fidelities In Every Open UI › Pressing Filters opens the node filter, and the browser remembers it | guidance-page | Then the node type, connector and rule lists and the Violations switch show above the trees |  |  |
| Show Only Chosen Stages And Fidelities In Every Open UI › Pressing Filters opens the node filter, and the browser remembers it | guidance-page | And the Knowledge Graph app opens with them shown the next time this browser opens it, until the Person presses Filters again |  |  |
| Show Only Chosen Stages And Fidelities In Every Open UI › Choosing a node type keeps only those nodes | guidance-page | Given the Knowledge Graph app shows checkout-flow's graph with Clean Engineering on |  |  |
| Show Only Chosen Stages And Fidelities In Every Open UI › Choosing a node type keeps only those nodes | guidance-page | When the Person filters the graph to operations |  |  |
| Show Only Chosen Stages And Fidelities In Every Open UI › Choosing a node type keeps only those nodes | guidance-page | Then the Clean Engineering tree holds Ticket.activate, Ticket.close, Ticket.delete and Board.reread |  |  |
| Show Only Chosen Stages And Fidelities In Every Open UI › Choosing a node type keeps only those nodes | guidance-page | And the connectors and rules offered narrow to the ones operations carry |  |  |
| Show Only Chosen Stages And Fidelities In Every Open UI › Choosing a connector keeps the nodes on that edge | guidance-page | Given the Knowledge Graph app shows checkout-flow's graph filtered to operations |  |  |
| Show Only Chosen Stages And Fidelities In Every Open UI › Choosing a connector keeps the nodes on that edge | guidance-page | When the Person filters the graph to the invokes connector |  |  |
| Show Only Chosen Stages And Fidelities In Every Open UI › Choosing a connector keeps the nodes on that edge | guidance-page | Then the tree holds Ticket.delete and Board.reread |  |  |
| Show Only Chosen Stages And Fidelities In Every Open UI › Choosing a connector keeps the nodes on that edge | guidance-page | But not Ticket.activate or Ticket.close, which invoke none of the operations listed |  |  |
| Show Only Chosen Stages And Fidelities In Every Open UI › None clears a filter list | guidance-page | Given the graph is filtered to operations |  |  |
| Show Only Chosen Stages And Fidelities In Every Open UI › None clears a filter list | guidance-page | When the Person clears the node types with None |  |  |
| Show Only Chosen Stages And Fidelities In Every Open UI › None clears a filter list | guidance-page | Then the Knowledge Graph app holds every node of the files listed again |  |  |
| Show Only Chosen Stages And Fidelities In Every Open UI › Offer the canvas format while UX is on | guidance-page | Given the session of ticket checkout-flow has UX on and its Specification stage selected |  |  |
| Show Only Chosen Stages And Fidelities In Every Open UI › Offer the canvas format while UX is on | guidance-page | When the Files app shows its format chips |  |  |
| Show Only Chosen Stages And Fidelities In Every Open UI › Offer the canvas format while UX is on | guidance-page | Then the canvas chip ▦ is among them, standing for claude_design, because the UX mockup writes a design canvas |  |  |
| Show Only Chosen Stages And Fidelities In Every Open UI › Show a design canvas in its design-canvas folder: this checkout | guidance-page | Given the UX root of the checkout-flow session of the CDD checkout holds design-canvas/version-2/project/canvas.json, published at its link in design-canvas/versions.json | checkout-flow, the CDD checkout, design-canvas/version-2/project/canvas.json, design-canvas/versions.json |  |
| Show Only Chosen Stages And Fidelities In Every Open UI › Show a design canvas in its design-canvas folder: this checkout | guidance-page | And the canvas chip ▦ is selected |  |  |
| Show Only Chosen Stages And Fidelities In Every Open UI › Show a design canvas in its design-canvas folder: this checkout | guidance-page | When the file bar shows its files in their folders |  |  |
| Show Only Chosen Stages And Fidelities In Every Open UI › Show a design canvas in its design-canvas folder: this checkout | guidance-page | Then the design canvas is listed by the title it is published under, ux-mockup.version-2, in the design-canvas folder, beside versions.json, not three folders down in its version's project folder | ux-mockup.version-2 |  |
| Show Only Chosen Stages And Fidelities In Every Open UI › Show a design canvas in its design-canvas folder: this checkout | guidance-page | And pressing it opens the design canvas at its link in a tab of its own, not the text of canvas.json | its link |  |
| Show Only Chosen Stages And Fidelities In Every Open UI › Show a design canvas in its design-canvas folder: another project | guidance-page | Given the UX root of the design-review session of another project holds design/ux/design-canvas/version-1/project/canvas.json, published at its link in design/ux/design-canvas/versions.json | design-review, another project, design/ux/design-canvas/version-1/project/canvas.json, design/ux/design-canvas/versions.json |  |
| Show Only Chosen Stages And Fidelities In Every Open UI › Show a design canvas in its design-canvas folder: another project | guidance-page | And the canvas chip ▦ is selected |  |  |
| Show Only Chosen Stages And Fidelities In Every Open UI › Show a design canvas in its design-canvas folder: another project | guidance-page | When the file bar shows its files in their folders |  |  |
| Show Only Chosen Stages And Fidelities In Every Open UI › Show a design canvas in its design-canvas folder: another project | guidance-page | Then the design canvas is listed by the title it is published under, ux-mockup.version-1, in the design-canvas folder, beside versions.json, not three folders down in its version's project folder | ux-mockup.version-1 |  |
| Show Only Chosen Stages And Fidelities In Every Open UI › Show a design canvas in its design-canvas folder: another project | guidance-page | And pressing it opens the design canvas at the link that project keeps in a tab of its own, not the text of canvas.json | the link that project keeps |  |
| Show Only Chosen Stages And Fidelities In Every Open UI › List the canvas a session folder or the root holds | guidance-page | Given the session's root holds a published design canvas the UX mockup does not name, such as one under a finished session's folder |  |  |
| Show Only Chosen Stages And Fidelities In Every Open UI › List the canvas a session folder or the root holds | guidance-page | When the Files app lists every file under the session's root |  |  |
| Show Only Chosen Stages And Fidelities In Every Open UI › List the canvas a session folder or the root holds | guidance-page | Then the canvas's canvas.json is listed with the link it is published at, so it opens as the design canvas there too |  |  |
| Show Only Chosen Stages And Fidelities In Every Open UI › A format press made while the list is read again is still made | guidance-page | Given the Files app is reading the list again for a selection it was given, as it does as it opens or after a chip is pressed on the chat bar, and says it is filtering by the new selection |  |  |
| Show Only Chosen Stages And Fidelities In Every Open UI › A format press made while the list is read again is still made | guidance-page | When the Person presses the markdown chip |  |  |
| Show Only Chosen Stages And Fidelities In Every Open UI › A format press made while the list is read again is still made | guidance-page | Then the session's selection has markdown chosen, and the markdown chip shows selected |  |  |
| Show Only Chosen Stages And Fidelities In Every Open UI › A format press made while the list is read again is still made | guidance-page | And a second press while the Person's own press is still filtering starts no second change |  |  |
| Show Only Chosen Stages And Fidelities In Every Open UI › Show each practice as a toggle in its colour | guidance-page | Given checkout-flow works on Stories and has DDD turned off |  |  |
| Show Only Chosen Stages And Fidelities In Every Open UI › Show each practice as a toggle in its colour | guidance-page | When the Files app opens |  |  |
| Show Only Chosen Stages And Fidelities In Every Open UI › Show each practice as a toggle in its colour | guidance-page | Then the top of the page shows a Stories toggle filled in Stories' colour, #6BCB77 | 6BCB77 |  |
| Show Only Chosen Stages And Fidelities In Every Open UI › Show each practice as a toggle in its colour | guidance-page | And a DDD toggle drawn as an outline in DDD's colour, #6C5CE7 | 6C5CE7 |  |
| Show Only Chosen Stages And Fidelities In Every Open UI › List only the files of the practices turned on | guidance-page | Given the Files app's link names stories-story-map and ddd-bounded-context |  |  |
| Show Only Chosen Stages And Fidelities In Every Open UI › List only the files of the practices turned on | guidance-page | But checkout-flow has DDD turned off |  |  |
| Show Only Chosen Stages And Fidelities In Every Open UI › List only the files of the practices turned on | guidance-page | When the Files app opens |  |  |
| Show Only Chosen Stages And Fidelities In Every Open UI › List only the files of the practices turned on | guidance-page | Then it lists story-map.md |  |  |
| Show Only Chosen Stages And Fidelities In Every Open UI › List only the files of the practices turned on | guidance-page | But not bounded-context-map.md |  |  |
| Show Only Chosen Stages And Fidelities In Every Open UI › Turn a practice on to show its files | guidance-page | Given the Files app shows the DDD toggle as an outline |  |  |
| Show Only Chosen Stages And Fidelities In Every Open UI › Turn a practice on to show its files | guidance-page | When the Person turns DDD on |  |  |
| Show Only Chosen Stages And Fidelities In Every Open UI › Turn a practice on to show its files | guidance-page | Then checkout-flow's session works on DDD, saved in its session.json |  |  |
| Show Only Chosen Stages And Fidelities In Every Open UI › Turn a practice on to show its files | guidance-page | And the DDD toggle fills in DDD's colour |  |  |
| Show Only Chosen Stages And Fidelities In Every Open UI › Turn a practice on to show its files | guidance-page | And the Files app lists bounded-context-map.md beside story-map.md |  |  |
| Show Only Chosen Stages And Fidelities In Every Open UI › Turn a practice on to show its files | guidance-page | And the Files app can Keep Chat Bar Practices In Sync |  |  |
| Show Only Chosen Stages And Fidelities In Every Open UI › Turn a practice off to hide its files | guidance-page | Given the Files app shows the Stories toggle filled |  |  |
| Show Only Chosen Stages And Fidelities In Every Open UI › Turn a practice off to hide its files | guidance-page | When the Person turns Stories off |  |  |
| Show Only Chosen Stages And Fidelities In Every Open UI › Turn a practice off to hide its files | guidance-page | Then checkout-flow's session no longer works on Stories |  |  |
| Show Only Chosen Stages And Fidelities In Every Open UI › Turn a practice off to hide its files | guidance-page | And the Stories toggle shows as an outline |  |  |
| Show Only Chosen Stages And Fidelities In Every Open UI › Turn a practice off to hide its files | guidance-page | And the Files app no longer lists story-map.md |  |  |
| Show Only Chosen Stages And Fidelities In Every Open UI › Turn a practice off before any stage is selected | guidance-page | Given the Files app's link names stories-story-map and ddd-bounded-context, and no stage was selected for checkout-flow yet |  |  |
| Show Only Chosen Stages And Fidelities In Every Open UI › Turn a practice off before any stage is selected | guidance-page | When the Person turns DDD off |  |  |
| Show Only Chosen Stages And Fidelities In Every Open UI › Turn a practice off before any stage is selected | guidance-page | Then the Files app lists story-map.md |  |  |
| Show Only Chosen Stages And Fidelities In Every Open UI › Turn a practice off before any stage is selected | guidance-page | But no longer bounded-context-map.md |  |  |
| Show Only Chosen Stages And Fidelities In Every Open UI › Show a practice turned on in the Files app on the chat bar | guidance-page | Given the Files app was opened from checkout-chat, which has checked in |  |  |
| Show Only Chosen Stages And Fidelities In Every Open UI › Show a practice turned on in the Files app on the chat bar | guidance-page | When the Person turns DDD on in the Files app |  |  |
| Show Only Chosen Stages And Fidelities In Every Open UI › Show a practice turned on in the Files app on the chat bar | guidance-page | Then checkout-chat's chat bar, waiting on session.guidance_selection_after, shows ddd-bounded-context's dot |  |  |
| Show Only Chosen Stages And Fidelities In Every Open UI › Show a practice turned on in the Files app on the chat bar | guidance-page | And no refresh message is sent to checkout-chat |  |  |
| Show Only Chosen Stages And Fidelities In Every Open UI › Show a practice turned off on the chat bar in the Files app | guidance-page | Given the Files app shows the DDD toggle filled |  |  |
| Show Only Chosen Stages And Fidelities In Every Open UI › Show a practice turned off on the chat bar in the Files app | guidance-page | When the Person turns DDD off on the chat bar |  |  |
| Show Only Chosen Stages And Fidelities In Every Open UI › Show a practice turned off on the chat bar in the Files app | guidance-page | Then within a second, with no press in the Files app, the DDD toggle shows as an outline |  |  |
| Show Only Chosen Stages And Fidelities In Every Open UI › Show a practice turned off on the chat bar in the Files app | guidance-page | And the Files app no longer lists bounded-context-map.md |  |  |
| Show Only Chosen Stages And Fidelities In Every Open UI › A practice turned off leaves the Knowledge Graph app | guidance-page | Given the Knowledge Graph app shows checkout-flow's graph with Stories and Clean Engineering on |  |  |
| Show Only Chosen Stages And Fidelities In Every Open UI › A practice turned off leaves the Knowledge Graph app | guidance-page | When the Person turns Clean Engineering off |  |  |
| Show Only Chosen Stages And Fidelities In Every Open UI › A practice turned off leaves the Knowledge Graph app | guidance-page | Then the Knowledge Graph app holds only the Stories tree |  |  |
| Show Only Chosen Stages And Fidelities In Every Open UI › A practice turned off leaves the Knowledge Graph app | guidance-page | And the file list, switched back, lists only story-map.md |  |  |
| Show Only Chosen Stages And Fidelities In Every Open UI › Every practice turned off leaves the Knowledge Graph app with no tree | guidance-page | Given the Knowledge Graph app shows checkout-flow's graph |  |  |
| Show Only Chosen Stages And Fidelities In Every Open UI › Every practice turned off leaves the Knowledge Graph app with no tree | guidance-page | When the Person turns every practice off |  |  |
| Show Only Chosen Stages And Fidelities In Every Open UI › Every practice turned off leaves the Knowledge Graph app with no tree | guidance-page | Then the Knowledge Graph app holds no tree, since no practice reads the files listed |  |  |
| Show Only Chosen Stages And Fidelities In Every Open UI › Every practice turned off leaves the Knowledge Graph app with no tree | guidance-page | But shows no failure |  |  |
| Show Only Chosen Stages And Fidelities In Every Open UI › The Changed button keeps only the nodes of changed files | guidance-page | Given the Knowledge Graph app shows checkout-flow's graph with Clean Engineering on |  |  |
| Show Only Chosen Stages And Fidelities In Every Open UI › The Changed button keeps only the nodes of changed files | guidance-page | When the Person narrows the files to those the branch changed |  |  |
| Show Only Chosen Stages And Fidelities In Every Open UI › The Changed button keeps only the nodes of changed files | guidance-page | Then the Clean Engineering tree holds Ticket and its operations |  |  |
| Show Only Chosen Stages And Fidelities In Every Open UI › The Changed button keeps only the nodes of changed files | guidance-page | But not Board, since board.py is unchanged on the branch |  |  |
| Show Only Chosen Stages And Fidelities In Every Open UI › The chat bar's selected dots narrow the graph | guidance-page | Given the Knowledge Graph app shows checkout-flow's graph with Stories and Clean Engineering on |  |  |
| Show Only Chosen Stages And Fidelities In Every Open UI › The chat bar's selected dots narrow the graph | guidance-page | When the Person selects only the Stories dot on the chat bar |  |  |
| Show Only Chosen Stages And Fidelities In Every Open UI › The chat bar's selected dots narrow the graph | guidance-page | Then the Knowledge Graph app holds only the Stories tree |  |  |
| Toggle Practices And Patterns › The Knowledge Graph app shows the overlays the session chose | guidance-page | Given checkout-flow's session has the LERN overlay chosen on the chat bar |  |  |
| Toggle Practices And Patterns › The Knowledge Graph app shows the overlays the session chose | guidance-page | When the Person opens the Knowledge Graph app |  |  |
| Toggle Practices And Patterns › The Knowledge Graph app shows the overlays the session chose | guidance-page | Then Ticket in ticket.ts carries LERN's Domain tier rules among its rules |  |  |
| Toggle Practices And Patterns › The Knowledge Graph app shows the overlays the session chose | guidance-page | But Ticket in ticket.py carries none, since LERN applies only to TypeScript |  |  |
| Toggle Practices And Patterns › An overlay taken off leaves the Knowledge Graph app | guidance-page | Given the Knowledge Graph app shows checkout-flow's graph with LERN applied |  |  |
| Toggle Practices And Patterns › An overlay taken off leaves the Knowledge Graph app | guidance-page | When the Person takes LERN off the session |  |  |
| Toggle Practices And Patterns › An overlay taken off leaves the Knowledge Graph app | guidance-page | Then the LERN rules on Ticket in ticket.ts leave the Knowledge Graph app |  |  |
| Toggle Practices And Patterns › An overlay taken off leaves the Knowledge Graph app | guidance-page | And the chat bar's LERN chip shows off |  |  |
| Show Only Chosen Practices And Patterns In Every Open UI › The graph shows only the practices of what it was opened from: example-1 | guidance-page | Given billing-report has Stories and DDD enabled |  |  |
| Show Only Chosen Practices And Patterns In Every Open UI › The graph shows only the practices of what it was opened from: example-1 | guidance-page | And checkout-flow has Stories, UX and Clean Engineering enabled |  |  |
| Show Only Chosen Practices And Patterns In Every Open UI › The graph shows only the practices of what it was opened from: example-1 | guidance-page | When the Person opens the knowledge graph from billing-report's graph widget | billing-report's graph widget |  |
| Show Only Chosen Practices And Patterns In Every Open UI › The graph shows only the practices of what it was opened from: example-1 | guidance-page | Then the graph shows the Stories, DDD trees | Stories, DDD |  |
| Show Only Chosen Practices And Patterns In Every Open UI › The graph shows only the practices of what it was opened from: example-1 | guidance-page | And it shows no tree of a practice not listed |  |  |
| Show Only Chosen Practices And Patterns In Every Open UI › The graph shows only the practices of what it was opened from: example-2 | guidance-page | Given billing-report has Stories and DDD enabled |  |  |
| Show Only Chosen Practices And Patterns In Every Open UI › The graph shows only the practices of what it was opened from: example-2 | guidance-page | And checkout-flow has Stories, UX and Clean Engineering enabled |  |  |
| Show Only Chosen Practices And Patterns In Every Open UI › The graph shows only the practices of what it was opened from: example-2 | guidance-page | When the Person opens the knowledge graph from checkout-flow's graph widget | checkout-flow's graph widget |  |
| Show Only Chosen Practices And Patterns In Every Open UI › The graph shows only the practices of what it was opened from: example-2 | guidance-page | Then the graph shows the Stories, UX, Clean Engineering trees | Stories, UX, Clean Engineering |  |
| Show Only Chosen Practices And Patterns In Every Open UI › The graph shows only the practices of what it was opened from: example-2 | guidance-page | And it shows no tree of a practice not listed |  |  |
| Show Only Chosen Practices And Patterns In Every Open UI › The graph shows only the practices of what it was opened from: example-3 | guidance-page | Given billing-report has Stories and DDD enabled |  |  |
| Show Only Chosen Practices And Patterns In Every Open UI › The graph shows only the practices of what it was opened from: example-3 | guidance-page | And checkout-flow has Stories, UX and Clean Engineering enabled |  |  |
| Show Only Chosen Practices And Patterns In Every Open UI › The graph shows only the practices of what it was opened from: example-3 | guidance-page | When the Person opens the knowledge graph from the board header | the board header |  |
| Show Only Chosen Practices And Patterns In Every Open UI › The graph shows only the practices of what it was opened from: example-3 | guidance-page | Then the graph shows the Stories, DDD, UX, Clean Engineering, BDD trees | Stories, DDD, UX, Clean Engineering, BDD |  |
| Show Only Chosen Practices And Patterns In Every Open UI › The graph shows only the practices of what it was opened from: example-3 | guidance-page | And it shows no tree of a practice not listed |  |  |
| Toggle Formats › Keep two format presses made at the same moment | guidance-page | Given checkout-flow's session works on Stories in Discovery, with the markdown chip chosen and the diagram chip not |  |  |
| Toggle Formats › Keep two format presses made at the same moment | guidance-page | When the Person presses the markdown chip on the chat bar while another chat presses the diagram chip on the same session |  |  |
| Toggle Formats › Keep two format presses made at the same moment | guidance-page | Then checkout-flow's format chips show diagram chosen and markdown not |  |  |
| Toggle Formats › Keep two format presses made at the same moment | guidance-page | And the guidance selection's version is raised once for each press |  |  |
| Toggle Formats › Refuse a format press no chip stands for | guidance-page | Given checkout-flow's session works on Stories in Discovery, whose chips are diagram and markdown |  |  |
| Toggle Formats › Refuse a format press no chip stands for | guidance-page | When Claude Code presses the format drawio on checkout-flow's guidance selection |  |  |
| Toggle Formats › Refuse a format press no chip stands for | guidance-page | Then the press is refused, naming drawio and the chips diagram and markdown |  |  |
| Toggle Formats › Refuse a format press no chip stands for | guidance-page | But checkout-flow's guidance selection and its version are not changed |  |  |
| Toggle Formats › Turn off a format chip that holds a fidelity's only format | guidance-page | Given checkout-flow's session works on Stories in Discovery, with markdown the only format chosen for the story map |  |  |
| Toggle Formats › Turn off a format chip that holds a fidelity's only format | guidance-page | When the Person presses the markdown chip off on the chat bar |  |  |
| Toggle Formats › Turn off a format chip that holds a fidelity's only format | guidance-page | Then the markdown chip shows not chosen, the story map keeps markdown chosen, and the generate command the play button runs names no markdown |  |  |
| Toggle Formats › Turn off a format chip that holds a fidelity's only format | guidance-page | And pressing the markdown chip again shows it chosen, and the generate command names markdown again |  |  |
| Keep Chosen Formats Across Actions › The picked formats stay picked when the action changes: example-1 | guidance-page | Given checkout-flow is the active ticket |  |  |
| Keep Chosen Formats Across Actions › The picked formats stay picked when the action changes: example-1 | guidance-page | And the diagram, markdown and code formats are picked for its fidelity |  |  |
| Keep Chosen Formats Across Actions › The picked formats stay picked when the action changes: example-1 | guidance-page | When the Person switches the band's action from generate to render | render |  |
| Keep Chosen Formats Across Actions › The picked formats stay picked when the action changes: example-1 | guidance-page | Then the diagram, markdown and code formats stay picked |  |  |
| Keep Chosen Formats Across Actions › The picked formats stay picked when the action changes: example-1 | guidance-page | And render writes those formats | render |  |
| Keep Chosen Formats Across Actions › The picked formats stay picked when the action changes: example-2 | guidance-page | Given checkout-flow is the active ticket |  |  |
| Keep Chosen Formats Across Actions › The picked formats stay picked when the action changes: example-2 | guidance-page | And the diagram, markdown and code formats are picked for its fidelity |  |  |
| Keep Chosen Formats Across Actions › The picked formats stay picked when the action changes: example-2 | guidance-page | When the Person switches the band's action from generate to sketch | sketch |  |
| Keep Chosen Formats Across Actions › The picked formats stay picked when the action changes: example-2 | guidance-page | Then the diagram, markdown and code formats stay picked |  |  |
| Keep Chosen Formats Across Actions › The picked formats stay picked when the action changes: example-2 | guidance-page | And sketch writes those formats | sketch |  |
| Keep Chosen Formats Across Actions › The picked formats stay picked when the action changes: example-3 | guidance-page | Given checkout-flow is the active ticket |  |  |
| Keep Chosen Formats Across Actions › The picked formats stay picked when the action changes: example-3 | guidance-page | And the diagram, markdown and code formats are picked for its fidelity |  |  |
| Keep Chosen Formats Across Actions › The picked formats stay picked when the action changes: example-3 | guidance-page | When the Person switches the band's action from generate to iterate | iterate |  |
| Keep Chosen Formats Across Actions › The picked formats stay picked when the action changes: example-3 | guidance-page | Then the diagram, markdown and code formats stay picked |  |  |
| Keep Chosen Formats Across Actions › The picked formats stay picked when the action changes: example-3 | guidance-page | And iterate writes those formats | iterate |  |
| Keep Chosen Formats Across Actions › The picked formats stay picked when the action changes: example-4 | guidance-page | Given checkout-flow is the active ticket |  |  |
| Keep Chosen Formats Across Actions › The picked formats stay picked when the action changes: example-4 | guidance-page | And the diagram, markdown and code formats are picked for its fidelity |  |  |
| Keep Chosen Formats Across Actions › The picked formats stay picked when the action changes: example-4 | guidance-page | When the Person switches the band's action from generate to document | document |  |
| Keep Chosen Formats Across Actions › The picked formats stay picked when the action changes: example-4 | guidance-page | Then the diagram, markdown and code formats stay picked |  |  |
| Keep Chosen Formats Across Actions › The picked formats stay picked when the action changes: example-4 | guidance-page | And document writes those formats | document |  |
| Keep Chosen Formats Across Actions › Turning a format off applies to every later action | guidance-page | Given the diagram, markdown and code formats are picked |  |  |
| Keep Chosen Formats Across Actions › Turning a format off applies to every later action | guidance-page | When the Person turns the code format off |  |  |
| Keep Chosen Formats Across Actions › Turning a format off applies to every later action | guidance-page | Then generate, render, sketch, iterate and document all write diagram and markdown only |  |  |
| Show Only Chosen Formats In Every Open UI › Show only the files of the format chosen in every open pane | guidance-page | Given checkout-flow's story map is written in markdown, .context/story-map.md, and in drawio, .context/story-map.drawio |  |  |
| Show Only Chosen Formats In Every Open UI › Show only the files of the format chosen in every open pane | guidance-page | And the File Explorer and the Knowledge Graph app are open, with the markdown and diagram formats chosen |  |  |
| Show Only Chosen Formats In Every Open UI › Show only the files of the format chosen in every open pane | guidance-page | When the Person turns the diagram format off in the guidance panel |  |  |
| Show Only Chosen Formats In Every Open UI › Show only the files of the format chosen in every open pane | guidance-page | Then the File Explorer lists story-map.md |  |  |
| Show Only Chosen Formats In Every Open UI › Show only the files of the format chosen in every open pane | guidance-page | But not story-map.drawio |  |  |
| Show Only Chosen Formats In Every Open UI › Show only the files of the format chosen in every open pane | guidance-page | And the Knowledge Graph app holds only the nodes read from story-map.md |  |  |
| Show Only Chosen Formats In Every Open UI › Turn a format back on to show its files again | guidance-page | Given the File Explorer lists story-map.md and not story-map.drawio, with only the markdown format chosen |  |  |
| Show Only Chosen Formats In Every Open UI › Turn a format back on to show its files again | guidance-page | When the Person turns the diagram format on in the guidance panel |  |  |
| Show Only Chosen Formats In Every Open UI › Turn a format back on to show its files again | guidance-page | Then the File Explorer lists story-map.md and story-map.drawio |  |  |
| Show Only Chosen Formats In Every Open UI › Show a format turned off on the chat bar in every open pane | guidance-page | Given the File Explorer lists story-map.md and story-map.drawio |  |  |
| Show Only Chosen Formats In Every Open UI › Show a format turned off on the chat bar in every open pane | guidance-page | When the Person turns the diagram format off on the chat bar |  |  |
| Show Only Chosen Formats In Every Open UI › Show a format turned off on the chat bar in every open pane | guidance-page | Then within a second, with no press in the guidance panel or the File Explorer, the guidance panel shows diagram not chosen |  |  |
| Show Only Chosen Formats In Every Open UI › Show a format turned off on the chat bar in every open pane | guidance-page | And the File Explorer no longer lists story-map.drawio |  |  |
| Show Only Chosen Formats In Every Open UI › Open a pane on the formats already chosen | guidance-page | Given only the markdown format is chosen for checkout-flow |  |  |
| Show Only Chosen Formats In Every Open UI › Open a pane on the formats already chosen | guidance-page | But the File Explorer pane is off |  |  |
| Show Only Chosen Formats In Every Open UI › Open a pane on the formats already chosen | guidance-page | When the Person turns the File Explorer pane on |  |  |
| Show Only Chosen Formats In Every Open UI › Open a pane on the formats already chosen | guidance-page | Then the File Explorer lists story-map.md |  |  |
| Show Only Chosen Formats In Every Open UI › Open a pane on the formats already chosen | guidance-page | But not story-map.drawio |  |  |
| Toggle Rules And Violations › A practice turned off leaves out the callouts into its files | guidance-page | Given Delete Ticket's Given links the ticket to space/kanban/ticket.py and its Then links the board to the kanban's class model, both files of Clean Engineering |  |  |
| Toggle Rules And Violations › A practice turned off leaves out the callouts into its files | guidance-page | When the Person views the scenarios file with Clean Engineering turned off, so the files listed are the story map and the scenarios |  |  |
| Toggle Rules And Violations › A practice turned off leaves out the callouts into its files | guidance-page | Then the scenarios file carries no callout, in the rendered view and the source view alike |  |  |
| Toggle Rules And Violations › A practice turned off leaves out the callouts into its files | guidance-page | When the Person turns Clean Engineering on again, so ticket.py and the class model are listed too |  |  |
| Toggle Rules And Violations › A practice turned off leaves out the callouts into its files | guidance-page | Then line 7 carries its callout into ticket.py and line 9 its callout into the class model |  |  |
| Toggle Rules And Violations › A callout into a file no practice declares shows whatever is turned off | guidance-page | Given a note, notes/reading.md, links to notes/plain.md, and no fidelity declares either |  |  |
| Toggle Rules And Violations › A callout into a file no practice declares shows whatever is turned off | guidance-page | When the Person views notes/reading.md with every practice turned off, so no file is listed |  |  |
| Toggle Rules And Violations › A callout into a file no practice declares shows whatever is turned off | guidance-page | Then line 1 carries its callout into notes/plain.md |  |  |
| Toggle Rules And Violations › A link to a heading not there, in a file left out, says nothing | guidance-page | Given a markdown file of no practice links to a heading the kanban's class model does not have |  |  |
| Toggle Rules And Violations › A link to a heading not there, in a file left out, says nothing | guidance-page | When the Person views it with Clean Engineering turned off |  |  |
| Toggle Rules And Violations › A link to a heading not there, in a file left out, says nothing | guidance-page | Then the line carries no callout |  |  |
| Toggle Rules And Violations › A link to a heading not there, in a file left out, says nothing | guidance-page | But with the class model listed, the line's callout says the model has no heading no-such-heading |  |  |
| Toggle Rules And Violations › A link to a file not there says so whatever is turned off | guidance-page | Given a markdown file links to nowhere/gone.md, a file not there |  |  |
| Toggle Rules And Violations › A link to a file not there says so whatever is turned off | guidance-page | When the Person views it with every practice turned off, so no file is listed |  |  |
| Toggle Rules And Violations › A link to a file not there says so whatever is turned off | guidance-page | Then the line's callout says nowhere/gone.md is not there |  |  |
| Toggle Rules And Violations › A read that sends no filter holds every callout | guidance-page | Given the Knowledge Graph app shows checkout-flow's graph of Delete Ticket's Python shared story test |  |  |
| Toggle Rules And Violations › A read that sends no filter holds every callout | guidance-page | When an agent reads the shared story test, sending no files listed and no node filter |  |  |
| Toggle Rules And Violations › A read that sends no filter holds every callout | guidance-page | Then the When's line carries delete and the Then's line carries CHECKOUT_TICKET |  |  |
| Count Violations › Each fidelity dot counts its violations from the live graph | guidance-page | Given checkout-flow's live graph holds 3 violations |  |  |
| Count Violations › Each fidelity dot counts its violations from the live graph | guidance-page | When the chat bar reads checkout-flow's session |  |  |
| Count Violations › Each fidelity dot counts its violations from the live graph | guidance-page | Then the Stories story map dot shows 2 and the Clean Engineering code dot 1 |  |  |
| Count Violations › A file read again updates the dots without a validate | guidance-page | Given the Stories story map dot shows 2 |  |  |
| Count Violations › A file read again updates the dots without a validate | guidance-page | But no validate has run since |  |  |
| Count Violations › A file read again updates the dots without a validate | guidance-page | When the Files app reads story-map.md again, after Process Ticket Archive name was fixed |  |  |
| Count Violations › A file read again updates the dots without a validate | guidance-page | Then the Stories story map dot shows 1 |  |  |
| Count Violations › A session not generated yet shows no counts | guidance-page | Given billing-report is the active ticket |  |  |
| Count Violations › A session not generated yet shows no counts | guidance-page | But no change has been generated for billing-report |  |  |
| Count Violations › A session not generated yet shows no counts | guidance-page | When the chat bar reads billing-report's session |  |  |
| Count Violations › A session not generated yet shows no counts | guidance-page | Then billing-report's dots show no counts |  |  |
| Count Violations › Each tile counts its fidelity's violations from the live graph: example-1 | guidance-page | Given checkout-flow's live graph holds 3 violations |  |  |
| Count Violations › Each tile counts its fidelity's violations from the live graph: example-1 | guidance-page | When the board shows checkout-flow's Stories story map tile | Stories story map |  |
| Count Violations › Each tile counts its fidelity's violations from the live graph: example-1 | guidance-page | Then the tile shows 2 violations | 2 |  |
| Count Violations › Each tile counts its fidelity's violations from the live graph: example-2 | guidance-page | Given checkout-flow's live graph holds 3 violations |  |  |
| Count Violations › Each tile counts its fidelity's violations from the live graph: example-2 | guidance-page | When the board shows checkout-flow's Clean Engineering code tile | Clean Engineering code |  |
| Count Violations › Each tile counts its fidelity's violations from the live graph: example-2 | guidance-page | Then the tile shows 1 violations | 1 |  |
| Open Violations Window › Validate a file a fidelity declares | guidance-page | Given the session shows Stories' story map, which declares .context/story-map.md |  |  |
| Open Violations Window › Validate a file a fidelity declares | guidance-page | When the Person right-clicks story-map.md and chooses Validate |  |  |
| Open Violations Window › Validate a file a fidelity declares | guidance-page | Then the session runs the story map's graph rules on it (session.check_changed_artifact), saving a report and logging its validate line |  |  |
| Open Violations Window › Validate a file a fidelity declares | guidance-page | And the page says which fidelities checked it |  |  |
| Open Violations Window › Validate a folder | guidance-page | Given the folder story_tests/checkout holds scenario files the Stories scenarios fidelity declares |  |  |
| Open Violations Window › Validate a folder | guidance-page | When the Person validates story_tests/checkout |  |  |
| Open Violations Window › Validate a folder | guidance-page | Then each fidelity declaring a file in it validates the folder |  |  |
| Open Violations Window › Say so when nothing declares the file | guidance-page | Given no fidelity the session shows declares notes.md |  |  |
| Open Violations Window › Say so when nothing declares the file | guidance-page | When the Person validates it |  |  |
| Open Violations Window › Say so when nothing declares the file | guidance-page | Then the page says no fidelity the session shows declares notes.md |  |  |
| Add Comment To Node Or Edge In Any Window › Mark a comment beside the selection's first line | guidance-page | Given the Files app shows order.py of checkout-flow |  |  |
| Add Comment To Node Or Edge In Any Window › Mark a comment beside the selection's first line | guidance-page | And the Person has selected lines 12 to 14 |  |  |
| Add Comment To Node Or Edge In Any Window › Mark a comment beside the selection's first line | guidance-page | When the Person adds the file comment an empty cart should say which cart and why to the selection |  |  |
| Add Comment To Node Or Edge In Any Window › Mark a comment beside the selection's first line | guidance-page | Then a comment marker shows beside line 12, not sent |  |  |
| Add Comment To Node Or Edge In Any Window › Mark a comment beside the selection's first line | guidance-page | And checkout-flow's file comments hold order.py:L12-L14 with that comment | L12, L14 |  |
| Add Comment To Node Or Edge In Any Window › Mark a comment beside the selection's first line | guidance-page | And the Person can Send File Comments To Chat with it |  |  |
| Add Comment To Node Or Edge In Any Window › Comment on text selected in the rendered view | guidance-page | Given the Files app shows story-review's story map review/.context/story-map.md rendered as the page it describes |  |  |
| Add Comment To Node Or Edge In Any Window › Comment on text selected in the rendered view | guidance-page | And the Person has selected the text from Handle Ticket Deletion to Delete Ticket, drawn from lines 6 and 7 |  |  |
| Add Comment To Node Or Edge In Any Window › Comment on text selected in the rendered view | guidance-page | When the Person adds the file comment name these as person goals to the selection |  |  |
| Add Comment To Node Or Edge In Any Window › Comment on text selected in the rendered view | guidance-page | Then story-review's file comments hold review/.context/story-map.md:L6-L7 with that comment, the same comment the source view keeps for those lines |  |  |
| Add Comment To Node Or Edge In Any Window › Comment on text selected in the rendered view | guidance-page | And a comment marker shows beside Handle Ticket Deletion on the rendered page, not sent |  |  |
| Add Comment To Node Or Edge In Any Window › Comment on text selected in the rendered view | guidance-page | And the Person can open, edit, delete and send it from that marker as from the source view's |  |  |
| Add Comment To Node Or Edge In Any Window › Comment on text selected in the rendered view | guidance-page | But text selected inside a callout opened in place offers no comment, since it shows another file's lines |  |  |
| Add Comment To Node Or Edge In Any Window › Keep file comments when the page reloads | guidance-page | Given checkout-flow's file comments hold order.py:L12-L14 | L12, L14 |  |
| Add Comment To Node Or Edge In Any Window › Keep file comments when the page reloads | guidance-page | When the Person views order.py again after the Files app reloads |  |  |
| Add Comment To Node Or Edge In Any Window › Keep file comments when the page reloads | guidance-page | Then the comment marker still shows beside line 12 |  |  |
| Edit And Delete Comment On Node Or Edge › Open a file comment from its marker | guidance-page | Given checkout-flow's file comments hold order.py:L12-L14, an empty cart should say which cart and why | L12, L14 |  |
| Edit And Delete Comment On Node Or Edge › Open a file comment from its marker | guidance-page | When the Person opens the comment at the marker beside line 12 |  |  |
| Edit And Delete Comment On Node Or Edge › Open a file comment from its marker | guidance-page | Then the Files app shows an empty cart should say which cart and why under lines 12 to 14, with its state |  |  |
| Edit And Delete Comment On Node Or Edge › Edit a file comment | guidance-page | Given checkout-flow's file comments hold order.py:L12-L14, an empty cart should say which cart and why, not sent | L12, L14 |  |
| Edit And Delete Comment On Node Or Edge › Edit a file comment | guidance-page | When the Person edits that comment to read say which cart is empty and why |  |  |
| Edit And Delete Comment On Node Or Edge › Edit a file comment | guidance-page | Then checkout-flow's file comments hold order.py:L12-L14 reading say which cart is empty and why, not sent | L12, L14 |  |
| Edit And Delete Comment On Node Or Edge › Delete a file comment | guidance-page | Given checkout-flow's file comments hold order.py:L12-L14, not sent | L12, L14 |  |
| Edit And Delete Comment On Node Or Edge › Delete a file comment | guidance-page | When the Person deletes that comment |  |  |
| Edit And Delete Comment On Node Or Edge › Delete a file comment | guidance-page | Then no comment marker shows beside line 12 |  |  |
| Edit And Delete Comment On Node Or Edge › Delete a file comment | guidance-page | And checkout-flow's file comments no longer hold order.py:L12-L14 | L12, L14 |  |
| Send Comments To Chat As Draft › Add a comment to the chat's queue | guidance-page | Given the Files app was opened from the chat checkout-chat, which has checked in |  |  |
| Send Comments To Chat As Draft › Add a comment to the chat's queue | guidance-page | And checkout-flow's file comments hold order.py:L12-L14, an empty cart should say which cart and why, not sent | L12, L14 |  |
| Send Comments To Chat As Draft › Add a comment to the chat's queue | guidance-page | When the Person sends that comment to the chat |  |  |
| Send Comments To Chat As Draft › Add a comment to the chat's queue | guidance-page | Then the checkout-chat queue holds a fill that reads: |  |  |
| Send Comments To Chat As Draft › Add a comment to the chat's queue | guidance-page | And the comment marker beside line 12 shows the comment as sent |  |  |
| Send Comments To Chat As Draft › Add a comment to the chat's queue | guidance-page | And the chat can Mark File Comment Processed once it has worked on it |  |  |
| Send Comments To Chat As Draft › Send every open comment at once | guidance-page | Given the Files app was opened from checkout-chat, which has checked in |  |  |
| Send Comments To Chat As Draft › Send every open comment at once | guidance-page | And checkout-flow's file comments hold order.py:L12-L14 and order.py:L30-L31, both not sent | L12, L14, L30, L31 |  |
| Send Comments To Chat As Draft › Send every open comment at once | guidance-page | And order.py:L40-L41 already sent | L40, L41 |  |
| Send Comments To Chat As Draft › Send every open comment at once | guidance-page | When the Person sends checkout-flow's open file comments to the chat |  |  |
| Send Comments To Chat As Draft › Send every open comment at once | guidance-page | Then the checkout-chat queue holds one fill naming order.py:12-14 and order.py:30-31, each with its lines and comment |  |  |
| Send Comments To Chat As Draft › Send every open comment at once | guidance-page | And the markers beside lines 12 and 30 show their comments as sent |  |  |
| Send Comments To Chat As Draft › Send every open comment at once | guidance-page | But order.py:L40-L41 is not sent again | L40, L41 |  |
| Send Comments To Chat As Draft › Send a comment straight to the chat while fixes send directly | guidance-page | Given the Files app was opened from checkout-chat, which has checked in |  |  |
| Send Comments To Chat As Draft › Send a comment straight to the chat while fixes send directly | guidance-page | And the Person turned Send fixes directly on, in the Files app's head or the CDD Kanban's, which is one setting for the repository |  |  |
| Send Comments To Chat As Draft › Send a comment straight to the chat while fixes send directly | guidance-page | And checkout-flow's file comments hold order.py:L12-L14, not sent | L12, L14 |  |
| Send Comments To Chat As Draft › Send a comment straight to the chat while fixes send directly | guidance-page | When the Person sends that comment to the chat |  |  |
| Send Comments To Chat As Draft › Send a comment straight to the chat while fixes send directly | guidance-page | Then the checkout-chat queue holds a command reading the comment's lines and words, sent to run without editing, not a fill |  |  |
| Send Comments To Chat As Draft › Send a comment straight to the chat while fixes send directly | guidance-page | And the comment marker beside line 12 shows the comment as sent |  |  |
| Send Comments To Chat As Draft › Send a comment straight to the chat while fixes send directly | guidance-page | But once the Person turns Send fixes directly off again, the next comment sent waits in checkout-chat's prompt as a fill |  |  |
| Send Comments To Chat As Draft › Keep the comment unsent when the chat is not connected | guidance-page | Given the Files app was opened from checkout-chat |  |  |
| Send Comments To Chat As Draft › Keep the comment unsent when the chat is not connected | guidance-page | And checkout-flow's file comments hold order.py:L12-L14, not sent | L12, L14 |  |
| Send Comments To Chat As Draft › Keep the comment unsent when the chat is not connected | guidance-page | But checkout-chat has not checked in |  |  |
| Send Comments To Chat As Draft › Keep the comment unsent when the chat is not connected | guidance-page | When the Person sends the comment order.py:L12-L14 to the chat | L12, L14 |  |
| Send Comments To Chat As Draft › Keep the comment unsent when the chat is not connected | guidance-page | Then a toast says chat 'checkout-chat' is not connected: it has never checked in, so its cdd-board mod is not loaded: if the chat is open, run /reload-plugins in it |  |  |
| Send Comments To Chat As Draft › Keep the comment unsent when the chat is not connected | guidance-page | And the comment marker beside line 12 shows the comment as not sent |  |  |
| Keep A Node Comment When Its Lines Move › A comment on a story is kept on the story in every pane | guidance-page | Given the Story Explorer shows the story Add Book To Cart |  |  |
| Keep A Node Comment When Its Lines Move › A comment on a story is kept on the story in every pane | guidance-page | When the Person comments split this by payment on it |  |  |
| Keep A Node Comment When Its Lines Move › A comment on a story is kept on the story in every pane | guidance-page | Then the story carries the comment, not sent |  |  |
| Keep A Node Comment When Its Lines Move › A comment on a story is kept on the story in every pane | guidance-page | And the Content Viewer shows it on the story's line of the story map |  |  |
| Keep A Node Comment When Its Lines Move › A comment on a story is kept on the story in every pane | guidance-page | And the Knowledge Graph shows it on the story's node |  |  |
| Keep A Node Comment When Its Lines Move › A node comment stays on its node when lines above it are added | guidance-page | Given the story Add Book To Cart carries the comment split this by payment |  |  |
| Keep A Node Comment When Its Lines Move › A node comment stays on its node when lines above it are added | guidance-page | And a story was added above it, moving it down 3 lines |  |  |
| Keep A Node Comment When Its Lines Move › A node comment stays on its node when lines above it are added | guidance-page | When the Content Viewer shows .context/story-map.md |  |  |
| Keep A Node Comment When Its Lines Move › A node comment stays on its node when lines above it are added | guidance-page | Then the comment sits on the story's new line |  |  |
| Keep A Node Comment When Its Lines Move › A comment on a node the graph no longer holds is refused | guidance-page | Given the story Add Book To Cart carries a comment |  |  |
| Keep A Node Comment When Its Lines Move › A comment on a node the graph no longer holds is refused | guidance-page | And the story was removed from the map |  |  |
| Keep A Node Comment When Its Lines Move › A comment on a node the graph no longer holds is refused | guidance-page | When the Content Viewer shows .context/story-map.md |  |  |
| Keep A Node Comment When Its Lines Move › A comment on a node the graph no longer holds is refused | guidance-page | Then the comment is listed as naming no node, with the path it was made on |  |  |
| Keep A Node Comment When Its Lines Move › A comment on a node the graph no longer holds is refused | guidance-page | But it sits on no line |  |  |
| Comment On Lines Of A Plain File › A file no practice reads takes a comment on its lines | guidance-page | Given README.md, which no practice reads |  |  |
| Comment On Lines Of A Plain File › A file no practice reads takes a comment on its lines | guidance-page | When the Person comments say how to install on lines 4 to 6 |  |  |
| Comment On Lines Of A Plain File › A file no practice reads takes a comment on its lines | guidance-page | Then the comment sits on lines 4 to 6 of README.md, not sent |  |  |
| Comment On Lines Of A Plain File › A comment on the lines of a file a practice reads is kept on the node there | guidance-page | Given .context/story-map.md, which the Stories practice reads, writes the story Add Book To Cart on line 120 |  |  |
| Comment On Lines Of A Plain File › A comment on the lines of a file a practice reads is kept on the node there | guidance-page | When the Person comments split this by payment on line 120 |  |  |
| Comment On Lines Of A Plain File › A comment on the lines of a file a practice reads is kept on the node there | guidance-page | Then the comment is kept on the story Add Book To Cart |  |  |
| Comment On Lines Of A Plain File › A comment on the lines of a file a practice reads is kept on the node there | guidance-page | And it moves with the story's line |  |  |
| Resolve Comment To Its Node › Resolve a comment made on a node in the Knowledge Graph app | guidance-page | Given the Knowledge Graph app shows the story Add Book To Cart |  |  |
| Resolve Comment To Its Node › Resolve a comment made on a node in the Knowledge Graph app | guidance-page | When the Person comments name whose cart it is on that story |  |  |
| Resolve Comment To Its Node › Resolve a comment made on a node in the Knowledge Graph app | guidance-page | Then the session keeps a node comment on sell-books/fill-cart/add-book-to-cart |  |  |
| Resolve Comment To Its Node › Resolve a comment made on a node in the Knowledge Graph app | guidance-page | And its node's details are the practice Stories, the level story, the name Add Book To Cart, the fidelity story map and the format knowledge graph |  |  |
| Resolve Comment To Its Node › Resolve a comment on lines a practice reads to the node written there | guidance-page | Given the Content Viewer shows .context/story-map.md in markdown |  |  |
| Resolve Comment To Its Node › Resolve a comment on lines a practice reads to the node written there | guidance-page | When the Person comments name whose cart it is on lines 40 to 41 |  |  |
| Resolve Comment To Its Node › Resolve a comment on lines a practice reads to the node written there | guidance-page | Then the session keeps a node comment on sell-books/fill-cart/add-book-to-cart, not on lines 40 to 41 |  |  |
| Resolve Comment To Its Node › Resolve a comment on lines a practice reads to the node written there | guidance-page | And its node's details are the practice Stories, the level story, the name Add Book To Cart, the fidelity story map and the format markdown |  |  |
| Resolve Comment To Its Node › Keep a comment on lines of a file no practice reads on its lines | guidance-page | Given the Content Viewer shows README.md, which no practice reads |  |  |
| Resolve Comment To Its Node › Keep a comment on lines of a file no practice reads on its lines | guidance-page | When the Person comments say how to install on lines 3 to 5 |  |  |
| Resolve Comment To Its Node › Keep a comment on lines of a file no practice reads on its lines | guidance-page | Then the session keeps a lines comment on README.md:L3-L5 |  |  |
| Resolve Comment To Its Node › Keep a comment on lines of a file no practice reads on its lines | guidance-page | But the comment carries no node's details |  |  |
| Resolve Comment To Its Node › Refuse a comment on a node that is gone | guidance-page | Given the Knowledge Graph app shows the story Add Book To Cart |  |  |
| Resolve Comment To Its Node › Refuse a comment on a node that is gone | guidance-page | But another chat has removed that story from the story map since the app drew it |  |  |
| Resolve Comment To Its Node › Refuse a comment on a node that is gone | guidance-page | When the Person comments name whose cart it is on that story |  |  |
| Resolve Comment To Its Node › Refuse a comment on a node that is gone | guidance-page | Then the pane tells the Person the story Add Book To Cart is no longer on the story map |  |  |
| Resolve Comment To Its Node › Refuse a comment on a node that is gone | guidance-page | And the session keeps no comment for it |  |  |
| Queue Sent Comment As Card › Queue a sent comment as a card while the queue is on | guidance-page | Given lens-chat's prompt queue is on |  |  |
| Queue Sent Comment As Card › Queue a sent comment as a card while the queue is on | guidance-page | When the Person sends the comment |  |  |
| Queue Sent Comment As Card › Queue a sent comment as a card while the queue is on | guidance-page | Then lens-chat's prompt queue holds a new card whose text is name whose cart it is with its node's details and the node's path id:sell-books/fill-cart/add-book-to-cart |  |  |
| Queue Sent Comment As Card › Queue a sent comment as a card while the queue is on | guidance-page | And the card is titled by what the comment asks |  |  |
| Queue Sent Comment As Card › Queue a sent comment as a card while the queue is on | guidance-page | And the comment shows as sent |  |  |
| Queue Sent Comment As Card › Queue a sent comment as a card while the queue is on | guidance-page | But lens-chat's prompt box holds no draft of it |  |  |
| Queue Sent Comment As Card › Put a sent comment in the prompt box as a draft while the queue is off | guidance-page | Given lens-chat's prompt queue is off |  |  |
| Queue Sent Comment As Card › Put a sent comment in the prompt box as a draft while the queue is off | guidance-page | When the Person sends the comment |  |  |
| Queue Sent Comment As Card › Put a sent comment in the prompt box as a draft while the queue is off | guidance-page | Then lens-chat's prompt box holds a draft of name whose cart it is with its node's details, as it does today |  |  |
| Queue Sent Comment As Card › Put a sent comment in the prompt box as a draft while the queue is off | guidance-page | And the comment shows as sent |  |  |
| Queue Sent Comment As Card › Put a sent comment in the prompt box as a draft while the queue is off | guidance-page | But lens-chat's prompt queue holds no new card |  |  |
| Triage Comment Card To Robot › Give a comment card to the robot whose theme covers its node | guidance-page | Given lens-chat is in sub-agent mode |  |  |
| Triage Comment Card To Robot › Give a comment card to the robot whose theme covers its node | guidance-page | And it has the robot Scribe, whose theme is the story map and the scenarios, and the robot Pixel, whose theme is the UX map and its screens |  |  |
| Triage Comment Card To Robot › Give a comment card to the robot whose theme covers its node | guidance-page | When the lead triages the comment card |  |  |
| Triage Comment Card To Robot › Give a comment card to the robot whose theme covers its node | guidance-page | Then the card is Scribe's |  |  |
| Triage Comment Card To Robot › Give a comment card to the robot whose theme covers its node | guidance-page | But Pixel is given nothing |  |  |
| Triage Comment Card To Robot › Give a comment card to a new robot when no robot's theme covers its node | guidance-page | Given lens-chat is in sub-agent mode |  |  |
| Triage Comment Card To Robot › Give a comment card to a new robot when no robot's theme covers its node | guidance-page | But its only robot is Pixel, whose theme is the UX map and its screens |  |  |
| Triage Comment Card To Robot › Give a comment card to a new robot when no robot's theme covers its node | guidance-page | When the lead triages the comment card to a new robot |  |  |
| Triage Comment Card To Robot › Give a comment card to a new robot when no robot's theme covers its node | guidance-page | Then lens-chat has a new robot, whose theme covers the story map |  |  |
| Triage Comment Card To Robot › Give a comment card to a new robot when no robot's theme covers its node | guidance-page | And the card is that new robot's |  |  |
| Triage Comment Card To Robot › Keep a comment card on the lead when no robot's theme covers its node | guidance-page | Given lens-chat is in sub-agent mode |  |  |
| Triage Comment Card To Robot › Keep a comment card on the lead when no robot's theme covers its node | guidance-page | But its only robot is Pixel, whose theme is the UX map and its screens |  |  |
| Triage Comment Card To Robot › Keep a comment card on the lead when no robot's theme covers its node | guidance-page | When the lead triages the comment card to itself |  |  |
| Triage Comment Card To Robot › Keep a comment card on the lead when no robot's theme covers its node | guidance-page | Then the card stays with the lead, to be worked in lens-chat itself |  |  |
| Triage Comment Card To Robot › Keep a comment card on the lead when no robot's theme covers its node | guidance-page | But Pixel is given nothing |  |  |
| Triage Comment Card To Robot › Leave a comment card on the chat's own queue while sub-agent mode is off | guidance-page | Given lens-chat is not in sub-agent mode |  |  |
| Triage Comment Card To Robot › Leave a comment card on the chat's own queue while sub-agent mode is off | guidance-page | When the lead triages the comment card |  |  |
| Triage Comment Card To Robot › Leave a comment card on the chat's own queue while sub-agent mode is off | guidance-page | Then the card stays on lens-chat's own queue, given to no robot |  |  |
| See Queue Stage Counts On Node › Show how many cards about a node stand in each stage: work in every stage | guidance-page | Given lens-chat's queue holds 1 cards about Add Book To Cart given to no robot | 1 |  |
| See Queue Stage Counts On Node › Show how many cards about a node stand in each stage: work in every stage | guidance-page | And 2 given to Scribe with no step started | 2 |  |
| See Queue Stage Counts On Node › Show how many cards about a node stand in each stage: work in every stage | guidance-page | And 1 given to Scribe with a step under way | 1 |  |
| See Queue Stage Counts On Node › Show how many cards about a node stand in each stage: work in every stage | guidance-page | And 3 marked done | 3 |  |
| See Queue Stage Counts On Node › Show how many cards about a node stand in each stage: work in every stage | guidance-page | When the Person looks at Add Book To Cart |  |  |
| See Queue Stage Counts On Node › Show how many cards about a node stand in each stage: work in every stage | guidance-page | Then its top left corner shows the stage counts (1) (2) (1) (3) | (1) (2) (1) (3) |  |
| See Queue Stage Counts On Node › Show how many cards about a node stand in each stage: only done work | guidance-page | Given lens-chat's queue holds 0 cards about Add Book To Cart given to no robot | 0 |  |
| See Queue Stage Counts On Node › Show how many cards about a node stand in each stage: only done work | guidance-page | And 0 given to Scribe with no step started | 0 |  |
| See Queue Stage Counts On Node › Show how many cards about a node stand in each stage: only done work | guidance-page | And 0 given to Scribe with a step under way | 0 |  |
| See Queue Stage Counts On Node › Show how many cards about a node stand in each stage: only done work | guidance-page | And 2 marked done | 2 |  |
| See Queue Stage Counts On Node › Show how many cards about a node stand in each stage: only done work | guidance-page | When the Person looks at Add Book To Cart |  |  |
| See Queue Stage Counts On Node › Show how many cards about a node stand in each stage: only done work | guidance-page | Then its top left corner shows the stage counts (0) (0) (0) (2) | (0) (0) (0) (2) |  |
| See Queue Stage Counts On Node › Show no counts on a node no card is about | guidance-page | Given no card on lens-chat's queue names Add Book To Cart |  |  |
| See Queue Stage Counts On Node › Show no counts on a node no card is about | guidance-page | When the Person looks at Add Book To Cart |  |  |
| See Queue Stage Counts On Node › Show no counts on a node no card is about | guidance-page | Then its top left corner shows no stage counts |  |  |
| See Queue Stage Counts On Node › Count a card about a node only on that node | guidance-page | Given lens-chat's queue holds one card about a node about the scenario Add one book, under Add Book To Cart, given to no robot |  |  |
| See Queue Stage Counts On Node › Count a card about a node only on that node | guidance-page | When the Person looks at Add Book To Cart and at Add one book |  |  |
| See Queue Stage Counts On Node › Count a card about a node only on that node | guidance-page | Then Add one book shows the stage counts (1) (0) (0) (0) |  |  |
| See Queue Stage Counts On Node › Count a card about a node only on that node | guidance-page | But Add Book To Cart shows no stage counts |  |  |
| List Queued Cards Of Node On Hover › List the cards about a node in a tooltip | guidance-page | Given the Knowledge Graph app shows the story Add Book To Cart with the stage counts (1) (1) (0) (0) |  |  |
| List Queued Cards Of Node On Hover › List the cards about a node in a tooltip | guidance-page | And the cards about it are Name whose cart it is, given to no robot, and Show the cart's total, given to Scribe |  |  |
| List Queued Cards Of Node On Hover › List the cards about a node in a tooltip | guidance-page | When the Person asks what the counts stand for, by pointing at them |  |  |
| List Queued Cards Of Node On Hover › List the cards about a node in a tooltip | guidance-page | Then a tooltip lists the cards Name whose cart it is and Show the cart's total, each by its title |  |  |
| List Queued Cards Of Node On Hover › List no cards on a node no card is about | guidance-page | Given the Knowledge Graph app shows the story Remove Book From Cart |  |  |
| List Queued Cards Of Node On Hover › List no cards on a node no card is about | guidance-page | But no card on the queue names it |  |  |
| List Queued Cards Of Node On Hover › List no cards on a node no card is about | guidance-page | When the Person points at the story's top left corner |  |  |
| List Queued Cards Of Node On Hover › List no cards on a node no card is about | guidance-page | Then no tooltip of cards shows |  |  |
| Open Queued Cards Of Node In Right Panel › Open the right panel on the cards about a node | guidance-page | Given the Knowledge Graph app shows the story Add Book To Cart with the stage counts (1) (1) (0) (0) |  |  |
| Open Queued Cards Of Node In Right Panel › Open the right panel on the cards about a node | guidance-page | And the cards about it are Name whose cart it is, given to no robot, and Show the cart's total, given to Scribe |  |  |
| Open Queued Cards Of Node In Right Panel › Open the right panel on the cards about a node | guidance-page | But the right panel is closed |  |  |
| Open Queued Cards Of Node In Right Panel › Open the right panel on the cards about a node | guidance-page | When the Person opens the cards about Add Book To Cart |  |  |
| Open Queued Cards Of Node In Right Panel › Open the right panel on the cards about a node | guidance-page | Then the right panel opens, listing Show the cart's total under Scribe and Name whose cart it is under no robot |  |  |
| Open Queued Cards Of Node In Right Panel › Open the right panel on the cards about a node | guidance-page | But it lists no card that is not about Add Book To Cart |  |  |
| Open Queued Cards Of Node In Right Panel › Show another node's cards in the open right panel | guidance-page | Given the right panel lists the cards about the story Add Book To Cart |  |  |
| Open Queued Cards Of Node In Right Panel › Show another node's cards in the open right panel | guidance-page | And the Story UI shows the story Remove Book From Cart with the stage counts (0) (1) (0) (0), its one card Ask before removing the last book given to Pixel |  |  |
| Open Queued Cards Of Node In Right Panel › Show another node's cards in the open right panel | guidance-page | When the Person opens the cards about Remove Book From Cart |  |  |
| Open Queued Cards Of Node In Right Panel › Show another node's cards in the open right panel | guidance-page | Then the right panel lists Ask before removing the last book under Pixel in place of the cards about Add Book To Cart |  |  |
| Draw Node Status Through Common View Methods › Show one node's status the same way in every pane | guidance-page | Given Add Book To Cart changed since the last commit |  |  |
| Draw Node Status Through Common View Methods › Show one node's status the same way in every pane | guidance-page | And it has the stage counts (1) (0) (1) (0) |  |  |
| Draw Node Status Through Common View Methods › Show one node's status the same way in every pane | guidance-page | When the Person looks at Add Book To Cart in each pane |  |  |
| Draw Node Status Through Common View Methods › Show one node's status the same way in every pane | guidance-page | Then each pane marks it as changed since the last commit, in the same way |  |  |
| Draw Node Status Through Common View Methods › Show one node's status the same way in every pane | guidance-page | And each pane shows the stage counts (1) (0) (1) (0) in its top left corner, in the same way |  |  |
| Draw Node Status Through Common View Methods › Show no status on a node that has none | guidance-page | Given Add Book To Cart has not changed since the last commit |  |  |
| Draw Node Status Through Common View Methods › Show no status on a node that has none | guidance-page | But no card on the queue names it |  |  |
| Draw Node Status Through Common View Methods › Show no status on a node that has none | guidance-page | When the Person looks at Add Book To Cart in each pane |  |  |
| Draw Node Status Through Common View Methods › Show no status on a node that has none | guidance-page | Then no pane marks it as changed |  |  |
| Draw Node Status Through Common View Methods › Show no status on a node that has none | guidance-page | And no pane shows stage counts on it |  |  |
| Draw Node Status Through Common View Methods › Show a node's status in a pane opened later | guidance-page | Given Add Book To Cart changed since the last commit and has the stage counts (1) (0) (1) (0) |  |  |
| Draw Node Status Through Common View Methods › Show a node's status in a pane opened later | guidance-page | But the UX Mockup pane is not open |  |  |
| Draw Node Status Through Common View Methods › Show a node's status in a pane opened later | guidance-page | When the Person opens the UX Mockup pane on the screen that shows Add Book To Cart |  |  |
| Draw Node Status Through Common View Methods › Show a node's status in a pane opened later | guidance-page | Then the UX Mockup pane marks Add Book To Cart as changed and shows its stage counts (1) (0) (1) (0), as the other panes do |  |  |
| Open Reports In One Right Panel › Open the violations report in the right panel | guidance-page | Given the Stories story map's latest violations report holds 6 violations |  |  |
| Open Reports In One Right Panel › Open the violations report in the right panel | guidance-page | But the right panel is closed |  |  |
| Open Reports In One Right Panel › Open the violations report in the right panel | guidance-page | When the Person opens the story map's violations report |  |  |
| Open Reports In One Right Panel › Open the violations report in the right panel | guidance-page | Then the right panel opens at the right of the page, the whole height under the guidance panel, showing that report |  |  |
| Open Reports In One Right Panel › Open the violations report in the right panel | guidance-page | And the Knowledge Graph app and the Story UI share the width left beside it |  |  |
| Open Reports In One Right Panel › Show the error list in the right panel in place of the report | guidance-page | Given the right panel shows the story map's violations report |  |  |
| Open Reports In One Right Panel › Show the error list in the right panel in place of the report | guidance-page | And the error list holds the error graph.batch still running after 10 seconds from the Story UI |  |  |
| Open Reports In One Right Panel › Show the error list in the right panel in place of the report | guidance-page | When the Person opens the error list |  |  |
| Open Reports In One Right Panel › Show the error list in the right panel in place of the report | guidance-page | Then the right panel shows the error list in place of the violations report |  |  |
| Open Reports In One Right Panel › Show the error list in the right panel in place of the report | guidance-page | But no second panel opens |  |  |
| Open Reports In One Right Panel › Give the right panel's width back when it is closed | guidance-page | Given the right panel shows the queued cards |  |  |
| Open Reports In One Right Panel › Give the right panel's width back when it is closed | guidance-page | When the Person closes the right panel |  |  |
| Open Reports In One Right Panel › Give the right panel's width back when it is closed | guidance-page | Then the Knowledge Graph app and the Story UI share the whole width of the page again |  |  |
| List Queued Cards By Robot In Right Panel › List the queued cards under their robots | guidance-page | Given lens-chat is in sub-agent mode |  |  |
| List Queued Cards By Robot In Right Panel › List the queued cards under their robots | guidance-page | And its robot Scribe has the card Name whose cart it is, its step Write the scenarios under way and its step [human review] Do the scenarios read right? waiting on the person |  |  |
| List Queued Cards By Robot In Right Panel › List the queued cards under their robots | guidance-page | And its robot Pixel has the card Ask before removing the last book, no step started |  |  |
| List Queued Cards By Robot In Right Panel › List the queued cards under their robots | guidance-page | When the Person opens lens-chat's queued cards in the right panel |  |  |
| List Queued Cards By Robot In Right Panel › List the queued cards under their robots | guidance-page | Then the right panel lists Name whose cart it is under Scribe, with its two steps and the waiting decision Do the scenarios read right? |  |  |
| List Queued Cards By Robot In Right Panel › List the queued cards under their robots | guidance-page | And it lists Ask before removing the last book under Pixel |  |  |
| List Queued Cards By Robot In Right Panel › List the queued cards under their robots | guidance-page | But it offers no way to add, move, remove or reassign a card, or to change a robot |  |  |
| List Queued Cards By Robot In Right Panel › List the queued cards as one list while sub-agent mode is off | guidance-page | Given lens-chat is not in sub-agent mode |  |  |
| List Queued Cards By Robot In Right Panel › List the queued cards as one list while sub-agent mode is off | guidance-page | And its queue holds the cards Name whose cart it is and Show the cart's total, in that order |  |  |
| List Queued Cards By Robot In Right Panel › List the queued cards as one list while sub-agent mode is off | guidance-page | When the Person opens lens-chat's queued cards in the right panel |  |  |
| List Queued Cards By Robot In Right Panel › List the queued cards as one list while sub-agent mode is off | guidance-page | Then the right panel lists Name whose cart it is then Show the cart's total as one list, under no robot |  |  |
| List Queued Cards By Robot In Right Panel › Say the queue is empty | guidance-page | Given lens-chat's queue holds no card that is not done |  |  |
| List Queued Cards By Robot In Right Panel › Say the queue is empty | guidance-page | When the Person opens lens-chat's queued cards in the right panel |  |  |
| List Queued Cards By Robot In Right Panel › Say the queue is empty | guidance-page | Then the right panel says lens-chat has no cards waiting |  |  |
| Accept Review In Right Panel › Accept a human review step | guidance-page | Given Name whose cart it is waits on its human review step Do the scenarios read right? |  |  |
| Accept Review In Right Panel › Accept a human review step | guidance-page | When the Person accepts that review |  |  |
| Accept Review In Right Panel › Accept a human review step | guidance-page | Then the step is marked done on the card |  |  |
| Accept Review In Right Panel › Accept a human review step | guidance-page | And the review leaves the waiting decisions in the right panel and in the queue band |  |  |
| Accept Review In Right Panel › Accept a human review step | guidance-page | And Scribe goes on to the card's next step |  |  |
| Accept Review In Right Panel › Accept a review summary | guidance-page | Given Name whose cart it is is done |  |  |
| Accept Review In Right Panel › Accept a review summary | guidance-page | And it has the review summary The scenarios cover every story, waiting on the person |  |  |
| Accept Review In Right Panel › Accept a review summary | guidance-page | When the Person accepts that review summary |  |  |
| Accept Review In Right Panel › Accept a review summary | guidance-page | Then it leaves the waiting decisions in the right panel and in the queue band |  |  |
| Accept Review In Right Panel › Accept a review summary | guidance-page | But the card stays done, and no robot is started |  |  |
| Accept Review In Right Panel › Refuse a review already accepted in the queue band | guidance-page | Given the right panel shows the human review step Do the scenarios read right? of Name whose cart it is waiting |  |  |
| Accept Review In Right Panel › Refuse a review already accepted in the queue band | guidance-page | But the Person has since accepted it in the queue band |  |  |
| Accept Review In Right Panel › Refuse a review already accepted in the queue band | guidance-page | When the Person accepts that review in the right panel |  |  |
| Accept Review In Right Panel › Refuse a review already accepted in the queue band | guidance-page | Then the right panel says the review is no longer waiting |  |  |
| Accept Review In Right Panel › Refuse a review already accepted in the queue band | guidance-page | And it shows the step as done |  |  |
| Accept Review In Right Panel › Refuse a review already accepted in the queue band | guidance-page | But the step is not marked done a second time |  |  |
| Answer Decision In Right Panel › Answer a question waiting on the person | guidance-page | Given Name whose cart it is asks the person Is the cart's owner the signed-in customer or a guest? |  |  |
| Answer Decision In Right Panel › Answer a question waiting on the person | guidance-page | And Scribe's sub-agent is running |  |  |
| Answer Decision In Right Panel › Answer a question waiting on the person | guidance-page | When the Person answers the signed-in customer; a guest has no cart |  |  |
| Answer Decision In Right Panel › Answer a question waiting on the person | guidance-page | Then the card keeps that answer with today's date |  |  |
| Answer Decision In Right Panel › Answer a question waiting on the person | guidance-page | And the question leaves the waiting decisions in the right panel and in the queue band |  |  |
| Answer Decision In Right Panel › Answer a question waiting on the person | guidance-page | And Scribe's sub-agent is sent the answer |  |  |
| Answer Decision In Right Panel › Send a review back for further work | guidance-page | Given Name whose cart it is waits on its [human review] step Do the scenarios read right? |  |  |
| Answer Decision In Right Panel › Send a review back for further work | guidance-page | When the Person answers add a scenario for a guest's cart |  |  |
| Answer Decision In Right Panel › Send a review back for further work | guidance-page | Then the review leaves the waiting decisions |  |  |
| Answer Decision In Right Panel › Send a review back for further work | guidance-page | And the queue holds a sent back card for Scribe, holding add a scenario for a guest's cart |  |  |
| Answer Decision In Right Panel › Send a review back for further work | guidance-page | But the review step is not marked done |  |  |
| Answer Decision In Right Panel › Send the answer to the lead when the card's robot has no sub-agent | guidance-page | Given Name whose cart it is asks the person Is the cart's owner the signed-in customer or a guest? |  |  |
| Answer Decision In Right Panel › Send the answer to the lead when the card's robot has no sub-agent | guidance-page | But Scribe has no sub-agent running |  |  |
| Answer Decision In Right Panel › Send the answer to the lead when the card's robot has no sub-agent | guidance-page | When the Person answers the signed-in customer; a guest has no cart |  |  |
| Answer Decision In Right Panel › Send the answer to the lead when the card's robot has no sub-agent | guidance-page | Then the card keeps that answer with today's date |  |  |
| Answer Decision In Right Panel › Send the answer to the lead when the card's robot has no sub-agent | guidance-page | And lens-chat, the lead, is sent the answer to act on |  |  |
| Answer Decision In Right Panel › Refuse an empty answer | guidance-page | Given Name whose cart it is asks the person Is the cart's owner the signed-in customer or a guest? |  |  |
| Answer Decision In Right Panel › Refuse an empty answer | guidance-page | When the Person answers with nothing but spaces |  |  |
| Answer Decision In Right Panel › Refuse an empty answer | guidance-page | Then the right panel says an answer needs words |  |  |
| Answer Decision In Right Panel › Refuse an empty answer | guidance-page | And the question stays among the waiting decisions |  |  |
| Answer Decision In Right Panel › Refuse an empty answer | guidance-page | But nothing is sent to Scribe or the lead |  |  |
| Keep Right Panel Up To Date › Show a robot's step as it starts | guidance-page | When Scribe starts the step Write the scenarios of Name whose cart it is |  |  |
| Keep Right Panel Up To Date › Show a robot's step as it starts | guidance-page | Then the right panel shows that step under way, without a reload |  |  |
| Keep Right Panel Up To Date › Show a robot's step as it starts | guidance-page | And Add Book To Cart's stage counts become (0) (0) (1) (0) |  |  |
| Keep Right Panel Up To Date › Take off a decision answered in the queue band | guidance-page | Given Name whose cart it is waits on its [human review] step Do the scenarios read right? |  |  |
| Keep Right Panel Up To Date › Take off a decision answered in the queue band | guidance-page | When the Person accepts that review in the queue band |  |  |
| Keep Right Panel Up To Date › Take off a decision answered in the queue band | guidance-page | Then the review leaves the right panel's waiting decisions, without a reload |  |  |
| Keep Right Panel Up To Date › Show a new comment card as it is queued | guidance-page | When the Person sends the comment show the cart's total on Add Book To Cart while lens-chat's queue is on |  |  |
| Keep Right Panel Up To Date › Show a new comment card as it is queued | guidance-page | Then the right panel lists the new card Show the cart's total, without a reload |  |  |
| Keep Right Panel Up To Date › Show a new comment card as it is queued | guidance-page | And Add Book To Cart's stage counts become (1) (1) (0) (0) |  |  |
| Keep Right Panel Up To Date › Say the cdd server is not answering, and catch up when it is back | guidance-page | Given the cdd server has stopped answering |  |  |
| Keep Right Panel Up To Date › Say the cdd server is not answering, and catch up when it is back | guidance-page | When the right panel next reads the queue |  |  |
| Keep Right Panel Up To Date › Say the cdd server is not answering, and catch up when it is back | guidance-page | Then it says the cdd server is not answering, rather than showing the cards as current |  |  |
| Keep Right Panel Up To Date › Say the cdd server is not answering, and catch up when it is back | guidance-page | And once the server answers again, it shows the queue as it stands then |  |  |
| Enable Or Disable Synchronization Across UIs › Stop a pane following the parent | guidance-page | Given the guidance panel is open on the repo abd-cdd |  |  |
| Enable Or Disable Synchronization Across UIs › Stop a pane following the parent | guidance-page | And that repo's session ‘graph-fixes’ is open, with Stories and Clean Engineering on |  |  |
| Enable Or Disable Synchronization Across UIs › Stop a pane following the parent | guidance-page | And the Knowledge Graph app pane is on, showing the story Toggle Stages |  |  |
| Enable Or Disable Synchronization Across UIs › Stop a pane following the parent | guidance-page | And the Story Explorer is on, showing the story Toggle Stages |  |  |
| Enable Or Disable Synchronization Across UIs › Stop a pane following the parent | guidance-page | And the Knowledge Graph app is the parent |  |  |
| Enable Or Disable Synchronization Across UIs › Stop a pane following the parent | guidance-page | And the Story Explorer is synchronized with it, as the pane layout ‘graph leads the explorer’ holds |  |  |
| Enable Or Disable Synchronization Across UIs › Stop a pane following the parent | guidance-page | When the Person stops syncing the Story Explorer pane with the parent, with the Story Explorer's sync button in the sync row of the guidance panel |  |  |
| Enable Or Disable Synchronization Across UIs › Stop a pane following the parent | guidance-page | Then the sync row of the guidance panel marks the Story Explorer as keeping what it shows, no longer following the Knowledge Graph app |  |  |
| Enable Or Disable Synchronization Across UIs › Stop a pane following the parent | guidance-page | When the Person selects the story Toggle Formats in the Knowledge Graph app, the parent pane |  |  |
| Enable Or Disable Synchronization Across UIs › Stop a pane following the parent | guidance-page | Then the session's selection holds Toggle Formats, and the Knowledge Graph app shows it |  |  |
| Enable Or Disable Synchronization Across UIs › Stop a pane following the parent | guidance-page | But the Story Explorer still shows Toggle Stages, since it no longer follows the parent |  |  |
| Enable Or Disable Synchronization Across UIs › Start a pane following the parent | guidance-page | Given the guidance panel is open on the repo abd-cdd |  |  |
| Enable Or Disable Synchronization Across UIs › Start a pane following the parent | guidance-page | And that repo's session ‘graph-fixes’ is open, with Stories and Clean Engineering on |  |  |
| Enable Or Disable Synchronization Across UIs › Start a pane following the parent | guidance-page | And the Knowledge Graph app pane is on, showing the story Toggle Formats |  |  |
| Enable Or Disable Synchronization Across UIs › Start a pane following the parent | guidance-page | And the Story Explorer is on, showing the story Toggle Stages |  |  |
| Enable Or Disable Synchronization Across UIs › Start a pane following the parent | guidance-page | And the Knowledge Graph app is the parent |  |  |
| Enable Or Disable Synchronization Across UIs › Start a pane following the parent | guidance-page | And the Story Explorer is not synchronized, as the pane layout ‘explorer not following’ holds |  |  |
| Enable Or Disable Synchronization Across UIs › Start a pane following the parent | guidance-page | When the Person syncs the Story Explorer pane with the parent, with the Story Explorer's sync button in the sync row of the guidance panel |  |  |
| Enable Or Disable Synchronization Across UIs › Start a pane following the parent | guidance-page | Then the sync row of the guidance panel marks the Story Explorer as following the Knowledge Graph app |  |  |
| Enable Or Disable Synchronization Across UIs › Start a pane following the parent | guidance-page | And the Story Explorer shows Toggle Formats, the story the parent has selected |  |  |
| Select Parent UI To Drive Synchronization › Make a pane the parent | guidance-page | Given the guidance panel is open on the repo abd-cdd |  |  |
| Select Parent UI To Drive Synchronization › Make a pane the parent | guidance-page | And that repo's session ‘graph-fixes’ is open, with Stories and Clean Engineering on |  |  |
| Select Parent UI To Drive Synchronization › Make a pane the parent | guidance-page | And the board pane is on |  |  |
| Select Parent UI To Drive Synchronization › Make a pane the parent | guidance-page | And the Story UI is on |  |  |
| Select Parent UI To Drive Synchronization › Make a pane the parent | guidance-page | And the Knowledge Graph app is on |  |  |
| Select Parent UI To Drive Synchronization › Make a pane the parent | guidance-page | And the board is the parent |  |  |
| Select Parent UI To Drive Synchronization › Make a pane the parent | guidance-page | And the Story UI is synchronized with it |  |  |
| Select Parent UI To Drive Synchronization › Make a pane the parent | guidance-page | And the Knowledge Graph app is synchronized with it |  |  |
| Select Parent UI To Drive Synchronization › Make a pane the parent | guidance-page | When the Person toggles parent on for the Knowledge Graph app pane, with a double click on the Knowledge Graph app's button in the sync row of the guidance panel |  |  |
| Select Parent UI To Drive Synchronization › Make a pane the parent | guidance-page | Then the sync row of the guidance panel marks the Knowledge Graph app as the parent |  |  |
| Select Parent UI To Drive Synchronization › Make a pane the parent | guidance-page | And it marks the board and the Story UI as following the Knowledge Graph app |  |  |
| Select Parent UI To Drive Synchronization › Make a pane the parent | guidance-page | But it no longer marks the board as the parent |  |  |
| Select Parent UI To Drive Synchronization › A following pane shows what the parent selected: example-1 | guidance-page | Given the guidance panel is open on the repo abd-cdd |  |  |
| Select Parent UI To Drive Synchronization › A following pane shows what the parent selected: example-1 | guidance-page | And that repo's session ‘graph-fixes’ is open, with Stories and Clean Engineering on |  |  |
| Select Parent UI To Drive Synchronization › A following pane shows what the parent selected: example-1 | guidance-page | And the Knowledge Graph app is on, showing the story Toggle Formats | the Knowledge Graph app |  |
| Select Parent UI To Drive Synchronization › A following pane shows what the parent selected: example-1 | guidance-page | And the Content Viewer is on, showing the story Toggle Formats | the Content Viewer |  |
| Select Parent UI To Drive Synchronization › A following pane shows what the parent selected: example-1 | guidance-page | And the Knowledge Graph app is the parent | the Knowledge Graph app |  |
| Select Parent UI To Drive Synchronization › A following pane shows what the parent selected: example-1 | guidance-page | And the Content Viewer is synchronized with it | the Content Viewer |  |
| Select Parent UI To Drive Synchronization › A following pane shows what the parent selected: example-1 | guidance-page | When the Person selects the class GuidancePanel in the Knowledge Graph app, the parent pane | the class GuidancePanel, the Knowledge Graph app |  |
| Select Parent UI To Drive Synchronization › A following pane shows what the parent selected: example-1 | guidance-page | Then the session's selection holds the class GuidancePanel | the class GuidancePanel |  |
| Select Parent UI To Drive Synchronization › A following pane shows what the parent selected: example-1 | guidance-page | And the Content Viewer, following the Knowledge Graph app, shows space/guidance_panel/.context/guidance-panel-model.md at the heading GuidancePanel | the Content Viewer, the Knowledge Graph app, space/guidance_panel/.context/guidance-panel-model.md at the heading GuidancePanel |  |
| Select Parent UI To Drive Synchronization › A following pane shows what the parent selected: example-2 | guidance-page | Given the guidance panel is open on the repo abd-cdd |  |  |
| Select Parent UI To Drive Synchronization › A following pane shows what the parent selected: example-2 | guidance-page | And that repo's session ‘graph-fixes’ is open, with Stories and Clean Engineering on |  |  |
| Select Parent UI To Drive Synchronization › A following pane shows what the parent selected: example-2 | guidance-page | And the File Explorer is on, showing the story Toggle Formats | the File Explorer |  |
| Select Parent UI To Drive Synchronization › A following pane shows what the parent selected: example-2 | guidance-page | And the Content Viewer is on, showing the story Toggle Formats | the Content Viewer |  |
| Select Parent UI To Drive Synchronization › A following pane shows what the parent selected: example-2 | guidance-page | And the File Explorer is the parent | the File Explorer |  |
| Select Parent UI To Drive Synchronization › A following pane shows what the parent selected: example-2 | guidance-page | And the Content Viewer is synchronized with it | the Content Viewer |  |
| Select Parent UI To Drive Synchronization › A following pane shows what the parent selected: example-2 | guidance-page | When the Person selects the file .context/story-map.md in the File Explorer, the parent pane | the file .context/story-map.md, the File Explorer |  |
| Select Parent UI To Drive Synchronization › A following pane shows what the parent selected: example-2 | guidance-page | Then the session's selection holds the file .context/story-map.md | the file .context/story-map.md |  |
| Select Parent UI To Drive Synchronization › A following pane shows what the parent selected: example-2 | guidance-page | And the Content Viewer, following the File Explorer, shows .context/story-map.md from its title, Story Map — Context-Driven Delivery Framework | the Content Viewer, the File Explorer, .context/story-map.md from its title, Story Map — Context-Driven Delivery Framework |  |
| Select Parent UI To Drive Synchronization › A following pane shows what the parent selected: example-3 | guidance-page | Given the guidance panel is open on the repo abd-cdd |  |  |
| Select Parent UI To Drive Synchronization › A following pane shows what the parent selected: example-3 | guidance-page | And that repo's session ‘graph-fixes’ is open, with Stories and Clean Engineering on |  |  |
| Select Parent UI To Drive Synchronization › A following pane shows what the parent selected: example-3 | guidance-page | And the Story Explorer is on, showing the story Toggle Formats | the Story Explorer |  |
| Select Parent UI To Drive Synchronization › A following pane shows what the parent selected: example-3 | guidance-page | And the mockup is on, showing the story Toggle Formats | the mockup |  |
| Select Parent UI To Drive Synchronization › A following pane shows what the parent selected: example-3 | guidance-page | And the Story Explorer is the parent | the Story Explorer |  |
| Select Parent UI To Drive Synchronization › A following pane shows what the parent selected: example-3 | guidance-page | And the mockup is synchronized with it | the mockup |  |
| Select Parent UI To Drive Synchronization › A following pane shows what the parent selected: example-3 | guidance-page | When the Person selects the scenario Turn a pane on from the panel in the Story Explorer, the parent pane | the scenario Turn a pane on from the panel, the Story Explorer |  |
| Select Parent UI To Drive Synchronization › A following pane shows what the parent selected: example-3 | guidance-page | Then the session's selection holds the scenario Turn a pane on from the panel | the scenario Turn a pane on from the panel |  |
| Select Parent UI To Drive Synchronization › A following pane shows what the parent selected: example-3 | guidance-page | And the mockup, following the Story Explorer, shows the guidance page as that scenario starts: the board, the Story UI and the Knowledge Graph app on, the File Explorer off | the mockup, the Story Explorer, the guidance page as that scenario starts: the board, the Story UI and the Knowledge Graph app on, the File Explorer off |  |
| Select Parent UI To Drive Synchronization › A following pane shows what the parent selected: example-4 | guidance-page | Given the guidance panel is open on the repo abd-cdd |  |  |
| Select Parent UI To Drive Synchronization › A following pane shows what the parent selected: example-4 | guidance-page | And that repo's session ‘graph-fixes’ is open, with Stories and Clean Engineering on |  |  |
| Select Parent UI To Drive Synchronization › A following pane shows what the parent selected: example-4 | guidance-page | And the Story UI is on, showing the story Toggle Formats | the Story UI |  |
| Select Parent UI To Drive Synchronization › A following pane shows what the parent selected: example-4 | guidance-page | And the mockup is on, showing the story Toggle Formats | the mockup |  |
| Select Parent UI To Drive Synchronization › A following pane shows what the parent selected: example-4 | guidance-page | And the Story UI is the parent | the Story UI |  |
| Select Parent UI To Drive Synchronization › A following pane shows what the parent selected: example-4 | guidance-page | And the mockup is synchronized with it | the mockup |  |
| Select Parent UI To Drive Synchronization › A following pane shows what the parent selected: example-4 | guidance-page | When the Person selects the story Toggle Formats in the Story UI, the parent pane | the story Toggle Formats, the Story UI |  |
| Select Parent UI To Drive Synchronization › A following pane shows what the parent selected: example-4 | guidance-page | Then the session's selection holds the story Toggle Formats | the story Toggle Formats |  |
| Select Parent UI To Drive Synchronization › A following pane shows what the parent selected: example-4 | guidance-page | And the mockup, following the Story UI, shows the guidance panel with its format filter, the screen that shows Toggle Formats | the mockup, the Story UI, the guidance panel with its format filter, the screen that shows Toggle Formats |  |
| Select Parent UI To Drive Synchronization › A following pane shows what the parent selected: example-5 | guidance-page | Given the guidance panel is open on the repo abd-cdd |  |  |
| Select Parent UI To Drive Synchronization › A following pane shows what the parent selected: example-5 | guidance-page | And that repo's session ‘graph-fixes’ is open, with Stories and Clean Engineering on |  |  |
| Select Parent UI To Drive Synchronization › A following pane shows what the parent selected: example-5 | guidance-page | And the Story Explorer is on, showing the story Toggle Formats | the Story Explorer |  |
| Select Parent UI To Drive Synchronization › A following pane shows what the parent selected: example-5 | guidance-page | And the Content Viewer is on, showing the story Toggle Formats | the Content Viewer |  |
| Select Parent UI To Drive Synchronization › A following pane shows what the parent selected: example-5 | guidance-page | And the Story Explorer is the parent | the Story Explorer |  |
| Select Parent UI To Drive Synchronization › A following pane shows what the parent selected: example-5 | guidance-page | And the Content Viewer is synchronized with it | the Content Viewer |  |
| Select Parent UI To Drive Synchronization › A following pane shows what the parent selected: example-5 | guidance-page | When the Person selects the step "the session's selection holds the story Toggle Formats" in the Story Explorer, the parent pane | "the session's selection holds the story Toggle Formats", the Story Explorer |  |
| Select Parent UI To Drive Synchronization › A following pane shows what the parent selected: example-5 | guidance-page | Then the session's selection holds the step "the session's selection holds the story Toggle Formats" | "the session's selection holds the story Toggle Formats" |  |
| Select Parent UI To Drive Synchronization › A following pane shows what the parent selected: example-5 | guidance-page | And the Content Viewer, following the Story Explorer, shows space/session/.context/session-model.md at the heading Session, the class the step names | the Content Viewer, the Story Explorer, space/session/.context/session-model.md at the heading Session, the class the step names |  |
| Select Parent UI To Drive Synchronization › A following pane shows what the parent selected: example-6 | guidance-page | Given the guidance panel is open on the repo abd-cdd |  |  |
| Select Parent UI To Drive Synchronization › A following pane shows what the parent selected: example-6 | guidance-page | And that repo's session ‘graph-fixes’ is open, with Stories and Clean Engineering on |  |  |
| Select Parent UI To Drive Synchronization › A following pane shows what the parent selected: example-6 | guidance-page | And the Knowledge Graph app is on, showing the story Toggle Formats | the Knowledge Graph app |  |
| Select Parent UI To Drive Synchronization › A following pane shows what the parent selected: example-6 | guidance-page | And the Story UI is on, showing the story Toggle Formats | the Story UI |  |
| Select Parent UI To Drive Synchronization › A following pane shows what the parent selected: example-6 | guidance-page | And the Knowledge Graph app is the parent | the Knowledge Graph app |  |
| Select Parent UI To Drive Synchronization › A following pane shows what the parent selected: example-6 | guidance-page | And the Story UI is synchronized with it | the Story UI |  |
| Select Parent UI To Drive Synchronization › A following pane shows what the parent selected: example-6 | guidance-page | When the Person selects the story Toggle Formats in the Knowledge Graph app, the parent pane | the story Toggle Formats, the Knowledge Graph app |  |
| Select Parent UI To Drive Synchronization › A following pane shows what the parent selected: example-6 | guidance-page | Then the session's selection holds the story Toggle Formats | the story Toggle Formats |  |
| Select Parent UI To Drive Synchronization › A following pane shows what the parent selected: example-6 | guidance-page | And the Story UI, following the Knowledge Graph app, shows the epic Filter All UIs By Format at Toggle Formats, beside Keep Chosen Formats Across Actions | the Story UI, the Knowledge Graph app, the epic Filter All UIs By Format at Toggle Formats, beside Keep Chosen Formats Across Actions |  |
| Select Parent UI To Drive Synchronization › A following pane shows what the parent selected: example-7 | guidance-page | Given the guidance panel is open on the repo abd-cdd |  |  |
| Select Parent UI To Drive Synchronization › A following pane shows what the parent selected: example-7 | guidance-page | And that repo's session ‘graph-fixes’ is open, with Stories and Clean Engineering on |  |  |
| Select Parent UI To Drive Synchronization › A following pane shows what the parent selected: example-7 | guidance-page | And the Knowledge Graph app is on, showing the story Toggle Formats | the Knowledge Graph app |  |
| Select Parent UI To Drive Synchronization › A following pane shows what the parent selected: example-7 | guidance-page | And the File Explorer is on, showing the story Toggle Formats | the File Explorer |  |
| Select Parent UI To Drive Synchronization › A following pane shows what the parent selected: example-7 | guidance-page | And the Knowledge Graph app is the parent | the Knowledge Graph app |  |
| Select Parent UI To Drive Synchronization › A following pane shows what the parent selected: example-7 | guidance-page | And the File Explorer is synchronized with it | the File Explorer |  |
| Select Parent UI To Drive Synchronization › A following pane shows what the parent selected: example-7 | guidance-page | When the Person selects the story Toggle Formats in the Knowledge Graph app, the parent pane | the story Toggle Formats, the Knowledge Graph app |  |
| Select Parent UI To Drive Synchronization › A following pane shows what the parent selected: example-7 | guidance-page | Then the session's selection holds the story Toggle Formats | the story Toggle Formats |  |
| Select Parent UI To Drive Synchronization › A following pane shows what the parent selected: example-7 | guidance-page | And the File Explorer, following the Knowledge Graph app, shows .context/story-map.md marked at line 1785, the file that holds Toggle Formats | the File Explorer, the Knowledge Graph app, .context/story-map.md marked at line 1785, the file that holds Toggle Formats |  |
| Select Parent UI To Drive Synchronization › A following pane shows what the parent selected: example-8 | guidance-page | Given the guidance panel is open on the repo abd-cdd |  |  |
| Select Parent UI To Drive Synchronization › A following pane shows what the parent selected: example-8 | guidance-page | And that repo's session ‘graph-fixes’ is open, with Stories and Clean Engineering on |  |  |
| Select Parent UI To Drive Synchronization › A following pane shows what the parent selected: example-8 | guidance-page | And the Knowledge Graph app is on, showing the story Toggle Formats | the Knowledge Graph app |  |
| Select Parent UI To Drive Synchronization › A following pane shows what the parent selected: example-8 | guidance-page | And the Story Explorer is on, showing the story Toggle Formats | the Story Explorer |  |
| Select Parent UI To Drive Synchronization › A following pane shows what the parent selected: example-8 | guidance-page | And the Knowledge Graph app is the parent | the Knowledge Graph app |  |
| Select Parent UI To Drive Synchronization › A following pane shows what the parent selected: example-8 | guidance-page | And the Story Explorer is synchronized with it | the Story Explorer |  |
| Select Parent UI To Drive Synchronization › A following pane shows what the parent selected: example-8 | guidance-page | When the Person selects the story Toggle Stages in the Knowledge Graph app, the parent pane | the story Toggle Stages, the Knowledge Graph app |  |
| Select Parent UI To Drive Synchronization › A following pane shows what the parent selected: example-8 | guidance-page | Then the session's selection holds the story Toggle Stages | the story Toggle Stages |  |
| Select Parent UI To Drive Synchronization › A following pane shows what the parent selected: example-8 | guidance-page | And the Story Explorer, following the Knowledge Graph app, shows Toggle Stages under the epic Filter All UIs By Stage And Fidelity | the Story Explorer, the Knowledge Graph app, Toggle Stages under the epic Filter All UIs By Stage And Fidelity |  |
| Select Parent UI To Drive Synchronization › A synced pane moves the parent and every other synced pane | guidance-page | Given the guidance panel is open on the repo abd-cdd |  |  |
| Select Parent UI To Drive Synchronization › A synced pane moves the parent and every other synced pane | guidance-page | And that repo's session ‘graph-fixes’ is open, with Stories and Clean Engineering on |  |  |
| Select Parent UI To Drive Synchronization › A synced pane moves the parent and every other synced pane | guidance-page | And the Knowledge Graph app pane is on, showing the story Toggle Formats |  |  |
| Select Parent UI To Drive Synchronization › A synced pane moves the parent and every other synced pane | guidance-page | And the Story Explorer is on, showing the story Toggle Formats |  |  |
| Select Parent UI To Drive Synchronization › A synced pane moves the parent and every other synced pane | guidance-page | And the Story UI is on, showing the story Toggle Formats |  |  |
| Select Parent UI To Drive Synchronization › A synced pane moves the parent and every other synced pane | guidance-page | And the Knowledge Graph app is the parent |  |  |
| Select Parent UI To Drive Synchronization › A synced pane moves the parent and every other synced pane | guidance-page | And the Story Explorer is synchronized with it |  |  |
| Select Parent UI To Drive Synchronization › A synced pane moves the parent and every other synced pane | guidance-page | And the Story UI is synchronized with it |  |  |
| Select Parent UI To Drive Synchronization › A synced pane moves the parent and every other synced pane | guidance-page | When the Person selects the story Toggle Stages in the Story Explorer, a pane synchronized with the parent |  |  |
| Select Parent UI To Drive Synchronization › A synced pane moves the parent and every other synced pane | guidance-page | Then the session's selection holds Toggle Stages |  |  |
| Select Parent UI To Drive Synchronization › A synced pane moves the parent and every other synced pane | guidance-page | And the Knowledge Graph app, the parent, shows Toggle Stages |  |  |
| Select Parent UI To Drive Synchronization › A synced pane moves the parent and every other synced pane | guidance-page | And the Story UI, synchronized with the parent, shows Toggle Stages |  |  |
| Select Parent UI To Drive Synchronization › A synced pane moves the parent and every other synced pane | guidance-page | And the sync row still marks the Knowledge Graph app as the parent |  |  |
| Sync All Panes With Parent › Make every pane follow the parent at once | guidance-page | Given the guidance panel is open on the repo abd-cdd |  |  |
| Sync All Panes With Parent › Make every pane follow the parent at once | guidance-page | And that repo's session ‘graph-fixes’ is open, with Stories and Clean Engineering on |  |  |
| Sync All Panes With Parent › Make every pane follow the parent at once | guidance-page | And the board pane is on |  |  |
| Sync All Panes With Parent › Make every pane follow the parent at once | guidance-page | And the Story UI is on |  |  |
| Sync All Panes With Parent › Make every pane follow the parent at once | guidance-page | And the Knowledge Graph app is on, showing the story Toggle Formats |  |  |
| Sync All Panes With Parent › Make every pane follow the parent at once | guidance-page | And the Knowledge Graph app is the parent |  |  |
| Sync All Panes With Parent › Make every pane follow the parent at once | guidance-page | And the board is not synchronized |  |  |
| Sync All Panes With Parent › Make every pane follow the parent at once | guidance-page | And the Story UI is not synchronized |  |  |
| Sync All Panes With Parent › Make every pane follow the parent at once | guidance-page | When the Person makes every pane follow the parent with Sync all in the guidance panel |  |  |
| Sync All Panes With Parent › Make every pane follow the parent at once | guidance-page | Then the sync row of the guidance panel marks the board and the Story UI as following the Knowledge Graph app |  |  |
| Sync All Panes With Parent › Make every pane follow the parent at once | guidance-page | And the Story UI shows Toggle Formats, the story the parent has selected |  |  |
| Sync All Panes With Parent › Make every pane follow the parent at once | guidance-page | And the sync row still marks the Knowledge Graph app as the parent |  |  |
| Sync All Panes With Parent › Offer no Sync all while no pane is the parent | guidance-page | Given the guidance panel is open on the repo abd-cdd |  |  |
| Sync All Panes With Parent › Offer no Sync all while no pane is the parent | guidance-page | And that repo's session ‘graph-fixes’ is open, with Stories and Clean Engineering on |  |  |
| Sync All Panes With Parent › Offer no Sync all while no pane is the parent | guidance-page | And the board pane is on |  |  |
| Sync All Panes With Parent › Offer no Sync all while no pane is the parent | guidance-page | And the Story UI is on |  |  |
| Sync All Panes With Parent › Offer no Sync all while no pane is the parent | guidance-page | And the Knowledge Graph app is on |  |  |
| Sync All Panes With Parent › Offer no Sync all while no pane is the parent | guidance-page | And no pane is the parent |  |  |
| Sync All Panes With Parent › Offer no Sync all while no pane is the parent | guidance-page | When the Person opens the guidance page |  |  |
| Sync All Panes With Parent › Offer no Sync all while no pane is the parent | guidance-page | Then the sync row of the guidance panel offers to make the board, the Story UI or the Knowledge Graph app the parent |  |  |
| Sync All Panes With Parent › Offer no Sync all while no pane is the parent | guidance-page | But the sync row holds no Sync all |  |  |
| Sync All Panes With Parent › The parent puts the selected node and the path to it on the session | guidance-page | Given the Story Explorer pane is the parent |  |  |
| Sync All Panes With Parent › The parent puts the selected node and the path to it on the session | guidance-page | And the Class Explorer and the Knowledge Graph app are on |  |  |
| Sync All Panes With Parent › The parent puts the selected node and the path to it on the session | guidance-page | When the Person selects the story Add Book To Cart under the epic Sell Books in the Story Explorer |  |  |
| Sync All Panes With Parent › The parent puts the selected node and the path to it on the session | guidance-page | Then the session's selection is Add Book To Cart, with its path stories, Sell Books, Add Book To Cart |  |  |
| Sync All Panes With Parent › A pane with sync off keeps what it shows | guidance-page | Given the Story Explorer pane is the parent |  |  |
| Sync All Panes With Parent › A pane with sync off keeps what it shows | guidance-page | And the Class Explorer shows the class Till selected |  |  |
| Sync All Panes With Parent › A pane with sync off keeps what it shows | guidance-page | But the Class Explorer does not follow the parent |  |  |
| Sync All Panes With Parent › A pane with sync off keeps what it shows | guidance-page | When the Person selects the story Add Book To Cart in the Story Explorer |  |  |
| Sync All Panes With Parent › A pane with sync off keeps what it shows | guidance-page | Then the Class Explorer still shows Till selected |  |  |
| Filter Node Children To Edges From Selected Node In Explorer UI › Narrow a following pane to the parent's node and its edges | guidance-page | Given the Story Explorer pane is the parent, with the story Add Book To Cart selected |  |  |
| Filter Node Children To Edges From Selected Node In Explorer UI › Narrow a following pane to the parent's node and its edges | guidance-page | And the story Add Book To Cart holds the scenario Add One Book and is realized by the class Cart |  |  |
| Filter Node Children To Edges From Selected Node In Explorer UI › Narrow a following pane to the parent's node and its edges | guidance-page | And the Knowledge Graph app follows the parent, showing every practice's tree with Add Book To Cart selected |  |  |
| Filter Node Children To Edges From Selected Node In Explorer UI › Narrow a following pane to the parent's node and its edges | guidance-page | When the Person narrows the Knowledge Graph app to the parent's node |  |  |
| Filter Node Children To Edges From Selected Node In Explorer UI › Narrow a following pane to the parent's node and its edges | guidance-page | Then the Knowledge Graph app shows only Add Book To Cart, opened with its scenario Add One Book and the class Cart it is realized by |  |  |
| Filter Node Children To Edges From Selected Node In Explorer UI › Narrow a following pane to the parent's node and its edges | guidance-page | But no other story, and no class the story does not reach |  |  |
| Filter Node Children To Edges From Selected Node In Explorer UI › Widen a narrowed pane back to every node | guidance-page | Given the Story Explorer pane is the parent, with the story Add Book To Cart selected |  |  |
| Filter Node Children To Edges From Selected Node In Explorer UI › Widen a narrowed pane back to every node | guidance-page | And the Knowledge Graph app follows the parent, narrowed to Add Book To Cart and its children |  |  |
| Filter Node Children To Edges From Selected Node In Explorer UI › Widen a narrowed pane back to every node | guidance-page | When the Person stops narrowing the Knowledge Graph app to the parent's node |  |  |
| Filter Node Children To Edges From Selected Node In Explorer UI › Widen a narrowed pane back to every node | guidance-page | Then the Knowledge Graph app shows every practice's tree again |  |  |
| Filter Node Children To Edges From Selected Node In Explorer UI › Widen a narrowed pane back to every node | guidance-page | And Add Book To Cart is still selected and open in it |  |  |
| Filter Other Practice Node Children To Items Linked To Parent UI Selected Node › A synced pane selects and opens the node of its practice on the parent's path: the class the story is realized by | guidance-page | Given the Class Explorer pane follows the parent | Class Explorer |  |
| Filter Other Practice Node Children To Items Linked To Parent UI Selected Node › A synced pane selects and opens the node of its practice on the parent's path: the class the story is realized by | guidance-page | And the parent's selection path is stories, Add Book To Cart, realized by, Cart | stories, Add Book To Cart, realized by, Cart |  |
| Filter Other Practice Node Children To Items Linked To Parent UI Selected Node › A synced pane selects and opens the node of its practice on the parent's path: the class the story is realized by | guidance-page | When the Person selects the path's last node in the parent |  |  |
| Filter Other Practice Node Children To Items Linked To Parent UI Selected Node › A synced pane selects and opens the node of its practice on the parent's path: the class the story is realized by | guidance-page | Then the Class Explorer shows the class Cart selected and opened with all its children | Class Explorer, the class Cart |  |
| Filter Other Practice Node Children To Items Linked To Parent UI Selected Node › A synced pane selects and opens the node of its practice on the parent's path: the deepest class on the path | guidance-page | Given the Class Explorer pane follows the parent | Class Explorer |  |
| Filter Other Practice Node Children To Items Linked To Parent UI Selected Node › A synced pane selects and opens the node of its practice on the parent's path: the deepest class on the path | guidance-page | And the parent's selection path is stories, Add Book To Cart, realized by, Cart, calls, Till | stories, Add Book To Cart, realized by, Cart, calls, Till |  |
| Filter Other Practice Node Children To Items Linked To Parent UI Selected Node › A synced pane selects and opens the node of its practice on the parent's path: the deepest class on the path | guidance-page | When the Person selects the path's last node in the parent |  |  |
| Filter Other Practice Node Children To Items Linked To Parent UI Selected Node › A synced pane selects and opens the node of its practice on the parent's path: the deepest class on the path | guidance-page | Then the Class Explorer shows the class Till, not Cart selected and opened with all its children | Class Explorer, the class Till, not Cart |  |
| Filter Other Practice Node Children To Items Linked To Parent UI Selected Node › A synced pane selects and opens the node of its practice on the parent's path: a pane of every practice | guidance-page | Given the Knowledge Graph app pane follows the parent | Knowledge Graph app |  |
| Filter Other Practice Node Children To Items Linked To Parent UI Selected Node › A synced pane selects and opens the node of its practice on the parent's path: a pane of every practice | guidance-page | And the parent's selection path is stories, Add Book To Cart, realized by, Cart | stories, Add Book To Cart, realized by, Cart |  |
| Filter Other Practice Node Children To Items Linked To Parent UI Selected Node › A synced pane selects and opens the node of its practice on the parent's path: a pane of every practice | guidance-page | When the Person selects the path's last node in the parent |  |  |
| Filter Other Practice Node Children To Items Linked To Parent UI Selected Node › A synced pane selects and opens the node of its practice on the parent's path: a pane of every practice | guidance-page | Then the Knowledge Graph app shows the class Cart, with the path to it open selected and opened with all its children | Knowledge Graph app, the class Cart, with the path to it open |  |
| Filter Other Practice Node Children To Items Linked To Parent UI Selected Node › A pane that filters to the parent shows only the followed node | guidance-page | Given the Class Explorer pane follows the parent and filters to it |  |  |
| Filter Other Practice Node Children To Items Linked To Parent UI Selected Node › A pane that filters to the parent shows only the followed node | guidance-page | And the parent's selection path is stories, Add Book To Cart, realized by, Cart |  |  |
| Filter Other Practice Node Children To Items Linked To Parent UI Selected Node › A pane that filters to the parent shows only the followed node | guidance-page | When the Person selects Cart in the parent |  |  |
| Filter Other Practice Node Children To Items Linked To Parent UI Selected Node › A pane that filters to the parent shows only the followed node | guidance-page | Then the Class Explorer shows only the class Cart, opened with all its children |  |  |
| Filter Other Practice Node Children To Items Linked To Parent UI Selected Node › A pane that filters to the parent shows only the followed node | guidance-page | But no other class |  |  |
| Filter Other Practice Node Children To Items Linked To Parent UI Selected Node › A pane with no node of its practice on the path selects nothing and closes | guidance-page | Given the Class Explorer pane follows the parent |  |  |
| Filter Other Practice Node Children To Items Linked To Parent UI Selected Node › A pane with no node of its practice on the path selects nothing and closes | guidance-page | And the Class Explorer shows the class Till selected and opened |  |  |
| Filter Other Practice Node Children To Items Linked To Parent UI Selected Node › A pane with no node of its practice on the path selects nothing and closes | guidance-page | When the Person selects the story Add Book To Cart under Sell Books, which reaches no class |  |  |
| Filter Other Practice Node Children To Items Linked To Parent UI Selected Node › A pane with no node of its practice on the path selects nothing and closes | guidance-page | Then the Class Explorer shows no class selected |  |  |
| Filter Other Practice Node Children To Items Linked To Parent UI Selected Node › A pane with no node of its practice on the path selects nothing and closes | guidance-page | And every node it had open is closed |  |  |
| Sync And Filter Across Stories UX And Clean Engineering Practice Views › One step selected in the Story Explorer moves the canvas and the Class Explorer | guidance-page | Given the Story Explorer pane is the parent |  |  |
| Sync And Filter Across Stories UX And Clean Engineering Practice Views › One step selected in the Story Explorer moves the canvas and the Class Explorer | guidance-page | And the UX Mockup pane follows it |  |  |
| Sync And Filter Across Stories UX And Clean Engineering Practice Views › One step selected in the Story Explorer moves the canvas and the Class Explorer | guidance-page | And the Class Explorer follows it |  |  |
| Sync And Filter Across Stories UX And Clean Engineering Practice Views › One step selected in the Story Explorer moves the canvas and the Class Explorer | guidance-page | And the When of the scenario Add One Book names the class Cart, and the Cart screen shows that step |  |  |
| Sync And Filter Across Stories UX And Clean Engineering Practice Views › One step selected in the Story Explorer moves the canvas and the Class Explorer | guidance-page | When the Person selects the When of Add One Book in the Story Explorer |  |  |
| Sync And Filter Across Stories UX And Clean Engineering Practice Views › One step selected in the Story Explorer moves the canvas and the Class Explorer | guidance-page | Then the design canvas in the UX Mockup pane shows the Cart screen, playing Add One Book to its When |  |  |
| Sync And Filter Across Stories UX And Clean Engineering Practice Views › One step selected in the Story Explorer moves the canvas and the Class Explorer | guidance-page | And the Class Explorer shows the class Cart selected and opened with all its children |  |  |
| Sync And Filter Across Stories UX And Clean Engineering Practice Views › A practice turned off in the panel takes its view out while the others still follow | guidance-page | Given the Story Explorer pane is the parent, showing the scenario Add One Book selected |  |  |
| Sync And Filter Across Stories UX And Clean Engineering Practice Views › A practice turned off in the panel takes its view out while the others still follow | guidance-page | And the UX Mockup pane follows it, showing the Cart screen |  |  |
| Sync And Filter Across Stories UX And Clean Engineering Practice Views › A practice turned off in the panel takes its view out while the others still follow | guidance-page | And the Class Explorer follows it, turned on with Clean Engineering rather than by hand |  |  |
| Sync And Filter Across Stories UX And Clean Engineering Practice Views › A practice turned off in the panel takes its view out while the others still follow | guidance-page | When the Person turns Clean Engineering off in the guidance panel |  |  |
| Sync And Filter Across Stories UX And Clean Engineering Practice Views › A practice turned off in the panel takes its view out while the others still follow | guidance-page | Then the Class Explorer leaves the row, and its switch in the guidance panel shows it off |  |  |
| Sync And Filter Across Stories UX And Clean Engineering Practice Views › A practice turned off in the panel takes its view out while the others still follow | guidance-page | And the Story Explorer still shows Add One Book selected, and the UX Mockup pane the Cart screen |  |  |
| Sync And Filter Across Stories UX And Clean Engineering Practice Views › A view turned on by hand stays when its practice is turned off | guidance-page | Given the Story Explorer pane is the parent, showing the scenario Add One Book selected |  |  |
| Sync And Filter Across Stories UX And Clean Engineering Practice Views › A view turned on by hand stays when its practice is turned off | guidance-page | And the Class Explorer follows it, turned on by hand, showing the class Cart |  |  |
| Sync And Filter Across Stories UX And Clean Engineering Practice Views › A view turned on by hand stays when its practice is turned off | guidance-page | When the Person turns Clean Engineering off in the guidance panel |  |  |
| Sync And Filter Across Stories UX And Clean Engineering Practice Views › A view turned on by hand stays when its practice is turned off | guidance-page | Then the Class Explorer stays in the row, its switch in the guidance panel still on |  |  |
| Drive The Design Canvas From Another Pane › The canvas moves to the screen of the scenario the parent selected | guidance-page | Given the Story Explorer pane is the parent |  |  |
| Drive The Design Canvas From Another Pane › The canvas moves to the screen of the scenario the parent selected | guidance-page | And the UX Mockup pane follows it |  |  |
| Drive The Design Canvas From Another Pane › The canvas moves to the screen of the scenario the parent selected | guidance-page | When the Person selects the scenario Add One Book in the Story Explorer |  |  |
| Drive The Design Canvas From Another Pane › The canvas moves to the screen of the scenario the parent selected | guidance-page | Then the design canvas in the UX Mockup pane shows the Cart screen, playing Add One Book |  |  |
| Select A Node From A Design Canvas Screen › A screen opened on the canvas selects its stories for the other panes | guidance-page | Given the UX Mockup pane is the parent |  |  |
| Select A Node From A Design Canvas Screen › A screen opened on the canvas selects its stories for the other panes | guidance-page | And the Story Explorer follows it |  |  |
| Select A Node From A Design Canvas Screen › A screen opened on the canvas selects its stories for the other panes | guidance-page | When the Person opens the Checkout screen on the design canvas |  |  |
| Select A Node From A Design Canvas Screen › A screen opened on the canvas selects its stories for the other panes | guidance-page | Then the Story Explorer selects the stories the Checkout screen shows |  |  |
| Choose Chat For Messages › Send every window's messages to the chat chosen | guidance-page | Given the chats checkout-chat and billing-chat have checked in |  |  |
| Choose Chat For Messages › Send every window's messages to the chat chosen | guidance-page | And the guidance panel was opened from checkout-chat |  |  |
| Choose Chat For Messages › Send every window's messages to the chat chosen | guidance-page | When the Person chooses billing-chat for messages in the guidance panel |  |  |
| Choose Chat For Messages › Send every window's messages to the chat chosen | guidance-page | Then the guidance panel shows billing-chat as the chat chosen |  |  |
| Choose Chat For Messages › Send every window's messages to the chat chosen | guidance-page | When the Person sends a comment on order.py lines 12 to 14 from the Content Viewer |  |  |
| Choose Chat For Messages › Send every window's messages to the chat chosen | guidance-page | Then billing-chat's queue holds the comment |  |  |
| Choose Chat For Messages › Send every window's messages to the chat chosen | guidance-page | But checkout-chat's queue does not |  |  |
| Choose Chat For Messages › Choose the chat that opened the page until the Person chooses another | guidance-page | Given the chats checkout-chat and billing-chat have checked in |  |  |
| Choose Chat For Messages › Choose the chat that opened the page until the Person chooses another | guidance-page | But no chat was chosen for messages |  |  |
| Choose Chat For Messages › Choose the chat that opened the page until the Person chooses another | guidance-page | When the Person opens the guidance panel from checkout-chat |  |  |
| Choose Chat For Messages › Choose the chat that opened the page until the Person chooses another | guidance-page | Then the guidance panel shows checkout-chat as the chat chosen |  |  |
| Choose Chat For Messages › Hold the chat chosen in every open window | guidance-page | Given the guidance panel and the CDD Kanban are open, with checkout-chat chosen for messages |  |  |
| Choose Chat For Messages › Hold the chat chosen in every open window | guidance-page | When the Person chooses billing-chat for messages in the guidance panel |  |  |
| Choose Chat For Messages › Hold the chat chosen in every open window | guidance-page | Then within a second, with no press on the CDD Kanban, its chat picker shows billing-chat |  |  |
| Choose Chat For Messages › Mark a chat that is running a turn | guidance-page | Given billing-chat has checked in and is running a turn |  |  |
| Choose Chat For Messages › Mark a chat that is running a turn | guidance-page | When the Person opens the chat picker in the guidance panel |  |  |
| Choose Chat For Messages › Mark a chat that is running a turn | guidance-page | Then the picker lists billing-chat (busy) |  |  |
| Choose Chat For Messages › Say no chat is connected | guidance-page | Given no chat has checked in |  |  |
| Choose Chat For Messages › Say no chat is connected | guidance-page | When the Person opens the chat picker in the guidance panel |  |  |
| Choose Chat For Messages › Say no chat is connected | guidance-page | Then the guidance panel says No chat connected: load the cdd-board mod in a chat to send commands |  |  |
| Choose Chat For Messages › Choose a chat again when it reconnects | guidance-page | Given billing-chat is chosen for messages |  |  |
| Choose Chat For Messages › Choose a chat again when it reconnects | guidance-page | But billing-chat has stopped checking in |  |  |
| Choose Chat For Messages › Choose a chat again when it reconnects | guidance-page | When the Person sends a comment on order.py lines 12 to 14 from the Content Viewer |  |  |
| Choose Chat For Messages › Choose a chat again when it reconnects | guidance-page | Then nothing is sent, and the guidance panel says Pick the chat to send to in the chat list first. |  |  |
| Choose Chat For Messages › Choose a chat again when it reconnects | guidance-page | When billing-chat checks in again |  |  |
| Choose Chat For Messages › Choose a chat again when it reconnects | guidance-page | Then the guidance panel shows billing-chat as the chat chosen |  |  |
| Send To Chat Directly Or To Prompt First › Put a message in the chat's prompt while Send directly is off | guidance-page | Given checkout-chat is chosen for messages |  |  |
| Send To Chat Directly Or To Prompt First › Put a message in the chat's prompt while Send directly is off | guidance-page | And Send directly is off, as it is until a person turns it on |  |  |
| Send To Chat Directly Or To Prompt First › Put a message in the chat's prompt while Send directly is off | guidance-page | When the Person runs sketch on the story map from the guidance panel |  |  |
| Send To Chat Directly Or To Prompt First › Put a message in the chat's prompt while Send directly is off | guidance-page | Then checkout-chat's prompt holds /actions-sketch stories-story-map, for the Person to edit and send |  |  |
| Send To Chat Directly Or To Prompt First › Put a message in the chat's prompt while Send directly is off | guidance-page | And the guidance panel says Queued for the prompt of checkout-chat, for you to review: /actions-sketch stories-story-map |  |  |
| Send To Chat Directly Or To Prompt First › Send a message straight to the chat while Send directly is on | guidance-page | Given checkout-chat is chosen for messages |  |  |
| Send To Chat Directly Or To Prompt First › Send a message straight to the chat while Send directly is on | guidance-page | And Send directly is on |  |  |
| Send To Chat Directly Or To Prompt First › Send a message straight to the chat while Send directly is on | guidance-page | When the Person runs sketch on the story map from the guidance panel |  |  |
| Send To Chat Directly Or To Prompt First › Send a message straight to the chat while Send directly is on | guidance-page | Then checkout-chat receives the command /actions-sketch stories-story-map |  |  |
| Send To Chat Directly Or To Prompt First › Send a message straight to the chat while Send directly is on | guidance-page | And the guidance panel says Sent to checkout-chat: /actions-sketch stories-story-map |  |  |
| Send To Chat Directly Or To Prompt First › Every message a window sends follows the switch: example-1 | guidance-page | Given checkout-chat is chosen for messages, with Send directly off |  |  |
| Send To Chat Directly Or To Prompt First › Every message a window sends follows the switch: example-1 | guidance-page | When the Person sends the comment Refuse an empty cart before placing on order.py lines 12 to 14 from the Content Viewer | the comment Refuse an empty cart before placing on order.py lines 12 to 14, Content Viewer |  |
| Send To Chat Directly Or To Prompt First › Every message a window sends follows the switch: example-1 | guidance-page | Then checkout-chat's prompt holds the comment Refuse an empty cart before placing on order.py lines 12 to 14, for the Person to edit and send | the comment Refuse an empty cart before placing on order.py lines 12 to 14 |  |
| Send To Chat Directly Or To Prompt First › Every message a window sends follows the switch: example-1 | guidance-page | But checkout-chat has not received it as a command |  |  |
| Send To Chat Directly Or To Prompt First › Every message a window sends follows the switch: example-2 | guidance-page | Given checkout-chat is chosen for messages, with Send directly off |  |  |
| Send To Chat Directly Or To Prompt First › Every message a window sends follows the switch: example-2 | guidance-page | When the Person sends the fix for the failure The push to main failed from the guidance panel's failure list | the fix for the failure The push to main failed, guidance panel's failure list |  |
| Send To Chat Directly Or To Prompt First › Every message a window sends follows the switch: example-2 | guidance-page | Then checkout-chat's prompt holds the fix for the failure The push to main failed, for the Person to edit and send | the fix for the failure The push to main failed |  |
| Send To Chat Directly Or To Prompt First › Every message a window sends follows the switch: example-2 | guidance-page | But checkout-chat has not received it as a command |  |  |
| Send To Chat Directly Or To Prompt First › Every message a window sends follows the switch: example-3 | guidance-page | Given checkout-chat is chosen for messages, with Send directly off |  |  |
| Send To Chat Directly Or To Prompt First › Every message a window sends follows the switch: example-3 | guidance-page | When the Person sends /actions-validate stories-story-map from the guidance panel | /actions-validate stories-story-map, guidance panel |  |
| Send To Chat Directly Or To Prompt First › Every message a window sends follows the switch: example-3 | guidance-page | Then checkout-chat's prompt holds /actions-validate stories-story-map, for the Person to edit and send | /actions-validate stories-story-map |  |
| Send To Chat Directly Or To Prompt First › Every message a window sends follows the switch: example-3 | guidance-page | But checkout-chat has not received it as a command |  |  |
| Send To Chat Directly Or To Prompt First › Every message a window sends follows the switch: example-4 | guidance-page | Given checkout-chat is chosen for messages, with Send directly off |  |  |
| Send To Chat Directly Or To Prompt First › Every message a window sends follows the switch: example-4 | guidance-page | When the Person sends the comment Name the actor on the story Place Order from the Story Explorer | the comment Name the actor on the story Place Order, Story Explorer |  |
| Send To Chat Directly Or To Prompt First › Every message a window sends follows the switch: example-4 | guidance-page | Then checkout-chat's prompt holds the comment Name the actor on the story Place Order, for the Person to edit and send | the comment Name the actor on the story Place Order |  |
| Send To Chat Directly Or To Prompt First › Every message a window sends follows the switch: example-4 | guidance-page | But checkout-chat has not received it as a command |  |  |
| Send To Chat Directly Or To Prompt First › Every message a window sends follows the switch: example-5 | guidance-page | Given checkout-chat is chosen for messages, with Send directly off |  |  |
| Send To Chat Directly Or To Prompt First › Every message a window sends follows the switch: example-5 | guidance-page | When the Person sends the fix of the violation verb-noun-format on Place Order from the File Explorer's rules | the fix of the violation verb-noun-format on Place Order, File Explorer's rules |  |
| Send To Chat Directly Or To Prompt First › Every message a window sends follows the switch: example-5 | guidance-page | Then checkout-chat's prompt holds the fix of the violation verb-noun-format on Place Order, for the Person to edit and send | the fix of the violation verb-noun-format on Place Order |  |
| Send To Chat Directly Or To Prompt First › Every message a window sends follows the switch: example-5 | guidance-page | But checkout-chat has not received it as a command |  |  |
| Send To Chat Directly Or To Prompt First › Every message a window sends follows the switch: example-6 | guidance-page | Given checkout-chat is chosen for messages, with Send directly off |  |  |
| Send To Chat Directly Or To Prompt First › Every message a window sends follows the switch: example-6 | guidance-page | When the Person sends the heal of the error The Story UI did not open from the guidance panel's error list | the heal of the error The Story UI did not open, guidance panel's error list |  |
| Send To Chat Directly Or To Prompt First › Every message a window sends follows the switch: example-6 | guidance-page | Then checkout-chat's prompt holds the heal of the error The Story UI did not open, for the Person to edit and send | the heal of the error The Story UI did not open |  |
| Send To Chat Directly Or To Prompt First › Every message a window sends follows the switch: example-6 | guidance-page | But checkout-chat has not received it as a command |  |  |
| Send To Chat Directly Or To Prompt First › Every message a window sends follows the switch: example-7 | guidance-page | Given checkout-chat is chosen for messages, with Send directly off |  |  |
| Send To Chat Directly Or To Prompt First › Every message a window sends follows the switch: example-7 | guidance-page | When the Person sends the answer to the comment Show the empty cart on the screen Cart from the design canvas | the answer to the comment Show the empty cart on the screen Cart, design canvas |  |
| Send To Chat Directly Or To Prompt First › Every message a window sends follows the switch: example-7 | guidance-page | Then checkout-chat's prompt holds the answer to the comment Show the empty cart on the screen Cart, for the Person to edit and send | the answer to the comment Show the empty cart on the screen Cart |  |
| Send To Chat Directly Or To Prompt First › Every message a window sends follows the switch: example-7 | guidance-page | But checkout-chat has not received it as a command |  |  |
| Send To Chat Directly Or To Prompt First › Every message a window sends follows the switch: example-8 | guidance-page | Given checkout-chat is chosen for messages, with Send directly off |  |  |
| Send To Chat Directly Or To Prompt First › Every message a window sends follows the switch: example-8 | guidance-page | When the Person sends the next step Generate stories-scenarios of the ticket checkout-flow from the CDD Kanban | the next step Generate stories-scenarios of the ticket checkout-flow, CDD Kanban |  |
| Send To Chat Directly Or To Prompt First › Every message a window sends follows the switch: example-8 | guidance-page | Then checkout-chat's prompt holds the next step Generate stories-scenarios of the ticket checkout-flow, for the Person to edit and send | the next step Generate stories-scenarios of the ticket checkout-flow |  |
| Send To Chat Directly Or To Prompt First › Every message a window sends follows the switch: example-8 | guidance-page | But checkout-chat has not received it as a command |  |  |
| Send To Chat Directly Or To Prompt First › Turn the switch once for every window | guidance-page | Given the guidance panel, the CDD Kanban and the File Explorer are open, with Send directly off |  |  |
| Send To Chat Directly Or To Prompt First › Turn the switch once for every window | guidance-page | When the Person turns Send directly on in the guidance panel |  |  |
| Send To Chat Directly Or To Prompt First › Turn the switch once for every window | guidance-page | Then the CDD Kanban's Send fixes directly switch shows on |  |  |
| Send To Chat Directly Or To Prompt First › Turn the switch once for every window | guidance-page | And the File Explorer's switch shows on |  |  |
| Send To Chat Directly Or To Prompt First › Hold a message for the prompt until the chat's turn ends | guidance-page | Given checkout-chat is chosen for messages and is running a turn, with Send directly off |  |  |
| Send To Chat Directly Or To Prompt First › Hold a message for the prompt until the chat's turn ends | guidance-page | When the Person runs sketch on the story map from the guidance panel |  |  |
| Send To Chat Directly Or To Prompt First › Hold a message for the prompt until the chat's turn ends | guidance-page | Then the guidance panel says Queued for the prompt of checkout-chat, for you to review: /actions-sketch stories-story-map It goes in when this turn ends. |  |  |
| Send To Chat Directly Or To Prompt First › Hold a message for the prompt until the chat's turn ends | guidance-page | And checkout-chat's prompt receives it once the turn has ended |  |  |
| Send To Chat Directly Or To Prompt First › Send nothing while no chat is chosen | guidance-page | Given checkout-chat and billing-chat have checked in |  |  |
| Send To Chat Directly Or To Prompt First › Send nothing while no chat is chosen | guidance-page | But no chat is chosen for messages |  |  |
| Send To Chat Directly Or To Prompt First › Send nothing while no chat is chosen | guidance-page | When the Person runs sketch on the story map from the guidance panel |  |  |
| Send To Chat Directly Or To Prompt First › Send nothing while no chat is chosen | guidance-page | Then nothing is sent |  |  |
| Send To Chat Directly Or To Prompt First › Send nothing while no chat is chosen | guidance-page | And the guidance panel says Pick the chat to send to in the chat list first. |  |  |
| Add File Or Selection To Chat Context › Add a file to the chat's context | guidance-page | Given the Files app was opened from the chat checkout-chat, which has checked in |  |  |
| Add File Or Selection To Chat Context › Add a file to the chat's context | guidance-page | And it lists order.py |  |  |
| Add File Or Selection To Chat Context › Add a file to the chat's context | guidance-page | When the Person adds order.py to the chat's context |  |  |
| Add File Or Selection To Chat Context › Add a file to the chat's context | guidance-page | Then the checkout-chat queue holds a fill that reads @src/checkout/order.py |  |  |
| Add File Or Selection To Chat Context › Add a file to the chat's context | guidance-page | And the fill waits in checkout-chat's prompt box, to go with the person's next prompt |  |  |
| Add File Or Selection To Chat Context › Add selected lines to the chat's context | guidance-page | Given the Files app was opened from checkout-chat, which has checked in |  |  |
| Add File Or Selection To Chat Context › Add selected lines to the chat's context | guidance-page | And it shows order.py with lines 12 to 14 selected |  |  |
| Add File Or Selection To Chat Context › Add selected lines to the chat's context | guidance-page | When the Person adds the selection to the chat's context |  |  |
| Add File Or Selection To Chat Context › Add selected lines to the chat's context | guidance-page | Then the checkout-chat queue holds a fill that reads: |  |  |
| Add File Or Selection To Chat Context › Add selected lines to the chat's context | guidance-page | And the fill waits in checkout-chat's prompt box, to go with the person's next prompt |  |  |
| Add File Or Selection To Chat Context › Say so when the chat is not connected | guidance-page | Given the Files app was opened from checkout-chat |  |  |
| Add File Or Selection To Chat Context › Say so when the chat is not connected | guidance-page | But checkout-chat has not checked in |  |  |
| Add File Or Selection To Chat Context › Say so when the chat is not connected | guidance-page | When the Person adds order.py to the chat's context |  |  |
| Add File Or Selection To Chat Context › Say so when the chat is not connected | guidance-page | Then a toast says chat 'checkout-chat' is not connected: it has never checked in, so its cdd-board mod is not loaded: if the chat is open, run /reload-plugins in it |  |  |
| Display Error In Every UI › A failed load shows the server's reason, ready to copy for the chat | guidance-page | Given checkout-flow's graph fails to load |  |  |
| Display Error In Every UI › A failed load shows the server's reason, ready to copy for the chat | guidance-page | When the Person opens the Knowledge Graph app |  |  |
| Display Error In Every UI › A failed load shows the server's reason, ready to copy for the chat | guidance-page | Then the Knowledge Graph app shows the server's reason and its traceback instead of loading forever |  |  |
| Display Error In Every UI › A failed load shows the server's reason, ready to copy for the chat | guidance-page | And offers a copy of them for the chat |  |  |
| List Every Error From Error Icon › Expand the error icon to list every window's errors | guidance-page | Given the session of ticket bookshop holds the error ".context/thin-slice.md could not be shown", raised in the Content Viewer | ".context/thin-slice.md could not be shown" |  |
| List Every Error From Error Icon › Expand the error icon to list every window's errors | guidance-page | And it holds the error "The Story UI did not open", raised in the Story UI | "The Story UI did not open" |  |
| List Every Error From Error Icon › Expand the error icon to list every window's errors | guidance-page | And it holds the error "The Knowledge Graph app did not load", raised in the KG App | "The Knowledge Graph app did not load" |  |
| List Every Error From Error Icon › Expand the error icon to list every window's errors | guidance-page | When the Person expands the error icon |  |  |
| List Every Error From Error Icon › Expand the error icon to list every window's errors | guidance-page | Then the error list shows all three errors, each in the colour of its fix stage |  |  |
| List Every Error From Error Icon › Expand the error icon to list every window's errors | guidance-page | And it names the Content Viewer beside ".context/thin-slice.md could not be shown" | ".context/thin-slice.md could not be shown" |  |
| List Every Error From Error Icon › Expand the error icon to list every window's errors | guidance-page | And it names the Story UI beside "The Story UI did not open" | "The Story UI did not open" |  |
| List Every Error From Error Icon › Expand the error icon to list every window's errors | guidance-page | And it names the KG App beside "The Knowledge Graph app did not load" | "The Knowledge Graph app did not load" |  |
| List Every Error From Error Icon › Each error in the list takes the colour of how far its fix has come: example-1 | guidance-page | Given the session of ticket bookshop holds the error ".context/thin-slice.md could not be shown", raised in the Content Viewer | ".context/thin-slice.md could not be shown", Content Viewer |  |
| List Every Error From Error Icon › Each error in the list takes the colour of how far its fix has come: example-1 | guidance-page | And its fix stage is not sent to the chat | not sent to the chat |  |
| List Every Error From Error Icon › Each error in the list takes the colour of how far its fix has come: example-1 | guidance-page | When the Person expands the error icon |  |  |
| List Every Error From Error Icon › Each error in the list takes the colour of how far its fix has come: example-1 | guidance-page | Then the error list shows ".context/thin-slice.md could not be shown" in red, with the icon ▲ raised | ".context/thin-slice.md could not be shown", red, ▲ raised |  |
| List Every Error From Error Icon › Each error in the list takes the colour of how far its fix has come: example-2 | guidance-page | Given the session of ticket bookshop holds the error "The Story UI did not open", raised in the Story UI | "The Story UI did not open", Story UI |  |
| List Every Error From Error Icon › Each error in the list takes the colour of how far its fix has come: example-2 | guidance-page | And its fix stage is sent to the chat, fixing | sent to the chat, fixing |  |
| List Every Error From Error Icon › Each error in the list takes the colour of how far its fix has come: example-2 | guidance-page | When the Person expands the error icon |  |  |
| List Every Error From Error Icon › Each error in the list takes the colour of how far its fix has come: example-2 | guidance-page | Then the error list shows "The Story UI did not open" in yellow, with the icon ⋯ fixing | "The Story UI did not open", yellow, ⋯ fixing |  |
| List Every Error From Error Icon › Each error in the list takes the colour of how far its fix has come: example-3 | guidance-page | Given the session of ticket bookshop holds the error "The Knowledge Graph app did not load", raised in the KG App | "The Knowledge Graph app did not load", KG App |  |
| List Every Error From Error Icon › Each error in the list takes the colour of how far its fix has come: example-3 | guidance-page | And its fix stage is fixed | fixed |  |
| List Every Error From Error Icon › Each error in the list takes the colour of how far its fix has come: example-3 | guidance-page | When the Person expands the error icon |  |  |
| List Every Error From Error Icon › Each error in the list takes the colour of how far its fix has come: example-3 | guidance-page | Then the error list shows "The Knowledge Graph app did not load" in green, with the icon ✓ fixed | "The Knowledge Graph app did not load", green, ✓ fixed |  |
| List Every Error From Error Icon › Each error in the list takes the colour of how far its fix has come: example-4 | guidance-page | Given the session of ticket bookshop holds the error "The Story UI did not open", raised in the Story UI | "The Story UI did not open", Story UI |  |
| List Every Error From Error Icon › Each error in the list takes the colour of how far its fix has come: example-4 | guidance-page | And its fix stage is reload | reload |  |
| List Every Error From Error Icon › Each error in the list takes the colour of how far its fix has come: example-4 | guidance-page | When the Person expands the error icon |  |  |
| List Every Error From Error Icon › Each error in the list takes the colour of how far its fix has come: example-4 | guidance-page | Then the error list shows "The Story UI did not open" in blue, with the icon ↻ reload the page | "The Story UI did not open", blue, ↻ reload the page |  |
| List Every Error From Error Icon › Each error in the list takes the colour of how far its fix has come: example-5 | guidance-page | Given the session of ticket bookshop holds the error "The Story UI did not open", raised in the Story UI | "The Story UI did not open", Story UI |  |
| List Every Error From Error Icon › Each error in the list takes the colour of how far its fix has come: example-5 | guidance-page | And its fix stage is reinstall | reinstall |  |
| List Every Error From Error Icon › Each error in the list takes the colour of how far its fix has come: example-5 | guidance-page | When the Person expands the error icon |  |  |
| List Every Error From Error Icon › Each error in the list takes the colour of how far its fix has come: example-5 | guidance-page | Then the error list shows "The Story UI did not open" in blue, with the icon ⬇ reinstall CDD | "The Story UI did not open", blue, ⬇ reinstall CDD |  |
| Send Error To Chat To Fix › Send a file that cannot be shown to be fixed | guidance-page | Given the session of ticket bookshop lists .context/thin-slice.md, and the chat lens-chat opened the Files app on it |  |  |
| Send Error To Chat To Fix › Send a file that cannot be shown to be fixed | guidance-page | And .context/thin-slice.md was deleted on disk after the page listed it |  |  |
| Send Error To Chat To Fix › Send a file that cannot be shown to be fixed | guidance-page | When the Person opens .context/thin-slice.md |  |  |
| Send Error To Chat To Fix › Send a file that cannot be shown to be fixed | guidance-page | Then the failure band shows the failure with the context it failed in, opening .context/thin-slice.md, and a Fix button |  |  |
| Send Error To Chat To Fix › Send a file that cannot be shown to be fixed | guidance-page | When the Person asks for the failure to be fixed |  |  |
| Send Error To Chat To Fix › Send a file that cannot be shown to be fixed | guidance-page | Then the failure band lists the most common causes of a file that cannot be shown, the first that the file was moved, renamed or deleted after the page listed it |  |  |
| Send Error To Chat To Fix › Send a file that cannot be shown to be fixed | guidance-page | And the fix command, whose details hold the failure, its context and each of those causes, is put in the prompt of the chat lens-chat, since the repository does not send fixes directly |  |  |
| Send Error To Chat To Fix › Send a file that cannot be shown to be fixed | guidance-page | And the failure band says the fix waits in the chat's prompt to edit and send |  |  |
| Send Error To Chat To Fix › Send links that lead nowhere to be fixed | guidance-page | Given the story map .context/story-map.md of ticket bookshop links to returns-policy.md, which is not there |  |  |
| Send Error To Chat To Fix › Send links that lead nowhere to be fixed | guidance-page | When the Person opens .context/story-map.md |  |  |
| Send Error To Chat To Fix › Send links that lead nowhere to be fixed | guidance-page | Then the failure band shows that .context/story-map.md has a link that leads nowhere, .context/returns-policy.md is not there, with a Fix button |  |  |
| Send Error To Chat To Fix › Send links that lead nowhere to be fixed | guidance-page | When the Person asks for the failure to be fixed |  |  |
| Send Error To Chat To Fix › Send links that lead nowhere to be fixed | guidance-page | Then the failure band lists the most common causes of a link to a file or heading that is not there |  |  |
| Send Error To Chat To Fix › Send links that lead nowhere to be fixed | guidance-page | And the fix command with those causes is put in the prompt of the chat lens-chat |  |  |
| Send Error To Chat To Fix › Send the fix straight to the chat while fixes send directly | guidance-page | Given the Person turned Send fixes directly on, in the Files app's head or the CDD Kanban's |  |  |
| Send Error To Chat To Fix › Send the fix straight to the chat while fixes send directly | guidance-page | And the failure band shows that .context/story-map.md has a link that leads nowhere |  |  |
| Send Error To Chat To Fix › Send the fix straight to the chat while fixes send directly | guidance-page | When the Person asks for the failure to be fixed |  |  |
| Send Error To Chat To Fix › Send the fix straight to the chat while fixes send directly | guidance-page | Then the chat lens-chat is sent the fix command with those causes, to run without editing |  |  |
| Send Error To Chat To Fix › Send the fix straight to the chat while fixes send directly | guidance-page | And the failure band says the fix was sent to the chat |  |  |
| Send Error To Chat To Fix › Show the causes on a page no chat opened | guidance-page | Given the Files app is opened by no chat on the files of a session that is not there, so the files did not list |  |  |
| Send Error To Chat To Fix › Show the causes on a page no chat opened | guidance-page | When the Person asks for the failure to be fixed |  |  |
| Send Error To Chat To Fix › Show the causes on a page no chat opened | guidance-page | Then the failure band lists the most common causes of session roots that are wrong or missing |  |  |
| Send Error To Chat To Fix › Show the causes on a page no chat opened | guidance-page | And it shows the fix command and says to copy it into a chat, since no chat opened the page |  |  |
| Send Error To Chat To Fix › Show the causes on a page no chat opened | guidance-page | And nothing is sent |  |  |
| Send Error To Chat To Fix › Say why a fix did not reach the chat | guidance-page | Given the chat that opened the Files app is no longer connected |  |  |
| Send Error To Chat To Fix › Say why a fix did not reach the chat | guidance-page | When the Person asks for a failure to be fixed |  |  |
| Send Error To Chat To Fix › Say why a fix did not reach the chat | guidance-page | Then the failure band lists the causes and says the fix did not reach the chat, with the reason the chat gave |  |  |
| Send Error To Chat To Fix › Say why a fix did not reach the chat | guidance-page | And the Person can ask for the fix again |  |  |
| Send Error To Chat To Fix › Dismiss a failure | guidance-page | Given the failure band shows a failure |  |  |
| Send Error To Chat To Fix › Dismiss a failure | guidance-page | When the Person dismisses it |  |  |
| Send Error To Chat To Fix › Dismiss a failure | guidance-page | Then the failure band no longer shows it |  |  |
| Send Error To Chat To Fix › Dismiss a failure | guidance-page | And reading the same file again does not bring it back |  |  |
| Send Error To Chat To Fix › Refuse a kind no failure has | guidance-page | Given the failure kinds are a file that cannot be shown, a missing link, the Knowledge Graph app, a render, a generate and the session's roots |  |  |
| Send Error To Chat To Fix › Refuse a kind no failure has | guidance-page | When a failure is described with the kind weather |  |  |
| Send Error To Chat To Fix › Refuse a kind no failure has | guidance-page | Then the failure is refused, naming weather and the kinds there are |  |  |
| Send Error To Chat To Fix › Refuse a kind no failure has | guidance-page | But a failure described with no kind lists no causes, and its fix command still holds the failure and its context |  |  |
| Fix Error Automatically In Chat › An error of a type set to send right away is sent to the chat unasked | guidance-page | Given the session of ticket bookshop lists .context/thin-slice.md, and lens-chat is the chosen chat |  |  |
| Fix Error Automatically In Chat › An error of a type set to send right away is sent to the chat unasked | guidance-page | And the repository's common healing instructions say Read the cdd server's log first, then fix the cause and add a test that fails without the fix |  |  |
| Fix Error Automatically In Chat › An error of a type set to send right away is sent to the chat unasked | guidance-page | And the healing instructions of the error type FileNotFoundError say Find where the file went and list it again, with send right away on |  |  |
| Fix Error Automatically In Chat › An error of a type set to send right away is sent to the chat unasked | guidance-page | But .context/thin-slice.md was deleted on disk after the Content Viewer listed it |  |  |
| Fix Error Automatically In Chat › An error of a type set to send right away is sent to the chat unasked | guidance-page | When the Person opens .context/thin-slice.md in the Content Viewer |  |  |
| Fix Error Automatically In Chat › An error of a type set to send right away is sent to the chat unasked | guidance-page | Then the Content Viewer raises the error ".context/thin-slice.md could not be shown", of type FileNotFoundError, with the context "opening .context/thin-slice.md" | ".context/thin-slice.md could not be shown", "opening .context/thin-slice.md" |  |
| Fix Error Automatically In Chat › An error of a type set to send right away is sent to the chat unasked | guidance-page | And lens-chat is sent the fix command for that error with the common healing instructions and those of FileNotFoundError, without the Person asking |  |  |
| Fix Error Automatically In Chat › An error of a type set to send right away is sent to the chat unasked | guidance-page | And the error shows yellow, as sent to the chat |  |  |
| Fix Error Automatically In Chat › An error of a type not set to send right away waits for the Person | guidance-page | Given lens-chat is the chosen chat |  |  |
| Fix Error Automatically In Chat › An error of a type not set to send right away waits for the Person | guidance-page | But the error type FileNotFoundError has no healing instructions of its own, so send right away is off for it |  |  |
| Fix Error Automatically In Chat › An error of a type not set to send right away waits for the Person | guidance-page | And .context/thin-slice.md was deleted on disk after the Content Viewer listed it |  |  |
| Fix Error Automatically In Chat › An error of a type not set to send right away waits for the Person | guidance-page | When the Person opens .context/thin-slice.md in the Content Viewer |  |  |
| Fix Error Automatically In Chat › An error of a type not set to send right away waits for the Person | guidance-page | Then the error ".context/thin-slice.md could not be shown" shows red, with Fix | ".context/thin-slice.md could not be shown" |  |
| Fix Error Automatically In Chat › An error of a type not set to send right away waits for the Person | guidance-page | But nothing is sent to lens-chat or put in its prompt |  |  |
| Fix Error Automatically In Chat › An error the chat already reported fixed is not sent again | guidance-page | Given the healing instructions of the error type StoryUiNotOpened have send right away on |  |  |
| Fix Error Automatically In Chat › An error the chat already reported fixed is not sent again | guidance-page | And lens-chat reported the fix stage reload for the error "The Story UI did not open", of type StoryUiNotOpened | "The Story UI did not open" |  |
| Fix Error Automatically In Chat › An error the chat already reported fixed is not sent again | guidance-page | When the Person opens the Story UI again and it fails with the same error |  |  |
| Fix Error Automatically In Chat › An error the chat already reported fixed is not sent again | guidance-page | Then the error shows blue, saying to reload the page to get the fix |  |  |
| Fix Error Automatically In Chat › An error the chat already reported fixed is not sent again | guidance-page | But lens-chat is not sent its fix command a second time |  |  |
| Define Common Healing Instructions › Write the common healing instructions into the repository's .cdd folder | guidance-page | Given the repository of ticket bookshop has a .cdd/ folder |  |  |
| Define Common Healing Instructions › Write the common healing instructions into the repository's .cdd folder | guidance-page | But it keeps no common healing instructions yet |  |  |
| Define Common Healing Instructions › Write the common healing instructions into the repository's .cdd folder | guidance-page | When the Person writes the common healing instructions Read the cdd server's log first, then fix the cause and add a test that fails without the fix |  |  |
| Define Common Healing Instructions › Write the common healing instructions into the repository's .cdd folder | guidance-page | Then the repository's .cdd/ folder keeps those instructions, beside its robot briefs |  |  |
| Define Common Healing Instructions › Write the common healing instructions into the repository's .cdd folder | guidance-page | And every chat on the repository heals an error with those same instructions |  |  |
| Define Common Healing Instructions › Change the common healing instructions for every chat at once | guidance-page | Given the repository's .cdd/ folder keeps the common healing instructions Read the cdd server's log first, then fix the cause and add a test that fails without the fix |  |  |
| Define Common Healing Instructions › Change the common healing instructions for every chat at once | guidance-page | And lens-chat and atlas-chat both work on the repository |  |  |
| Define Common Healing Instructions › Change the common healing instructions for every chat at once | guidance-page | When the Person changes the common healing instructions to Read the session's log first, then fix the cause |  |  |
| Define Common Healing Instructions › Change the common healing instructions for every chat at once | guidance-page | Then the .cdd/ folder keeps the new instructions in place of the old |  |  |
| Define Common Healing Instructions › Change the common healing instructions for every chat at once | guidance-page | And the next error lens-chat or atlas-chat heals is healed with the new instructions |  |  |
| Define Error Specific Healing Instructions › Write the healing instructions of one error type | guidance-page | Given the repository's .cdd/ folder keeps the common healing instructions Read the cdd server's log first, then fix the cause and add a test that fails without the fix |  |  |
| Define Error Specific Healing Instructions › Write the healing instructions of one error type | guidance-page | But it keeps no entry for the error type StoryMapEditRefused |  |  |
| Define Error Specific Healing Instructions › Write the healing instructions of one error type | guidance-page | When the Person writes the healing instructions of StoryMapEditRefused: Read the rule the refusal names, fix the story map under the story map rules, then call graph.synch |  |  |
| Define Error Specific Healing Instructions › Write the healing instructions of one error type | guidance-page | Then the .cdd/ folder keeps an entry named StoryMapEditRefused holding those instructions, beside the common ones |  |  |
| Define Error Specific Healing Instructions › Write the healing instructions of one error type | guidance-page | And its instructions are set to add or replace: add, so they follow the common ones |  |  |
| Define Error Specific Healing Instructions › Write the healing instructions of one error type | guidance-page | And send right away is off for StoryMapEditRefused |  |  |
| Define Error Specific Healing Instructions › Write the healing instructions of one error type | guidance-page | And the common healing instructions are kept as they were |  |  |
| Define Error Specific Healing Instructions › Keep each error type's instructions in an entry of its own | guidance-page | Given the repository's .cdd/ folder keeps an entry for the error type StoryMapEditRefused |  |  |
| Define Error Specific Healing Instructions › Keep each error type's instructions in an entry of its own | guidance-page | When the Person writes the healing instructions of FileCommentNoLongerOnItsLinesError: Find the comment's lines again by its text and move the comment there |  |  |
| Define Error Specific Healing Instructions › Keep each error type's instructions in an entry of its own | guidance-page | Then the .cdd/ folder keeps an entry named FileCommentNoLongerOnItsLinesError holding those instructions |  |  |
| Define Error Specific Healing Instructions › Keep each error type's instructions in an entry of its own | guidance-page | And the entry for StoryMapEditRefused is kept as it was |  |  |
| Define Error Specific Healing Instructions › Send an error type's fixes to the chat right away | guidance-page | Given the repository's .cdd/ folder keeps an entry for the error type StoryMapEditRefused, with send right away off |  |  |
| Define Error Specific Healing Instructions › Send an error type's fixes to the chat right away | guidance-page | When the Person turns send right away on for StoryMapEditRefused |  |  |
| Define Error Specific Healing Instructions › Send an error type's fixes to the chat right away | guidance-page | Then the entry for StoryMapEditRefused keeps send right away on, beside its instructions |  |  |
| Define Error Specific Healing Instructions › Send an error type's fixes to the chat right away | guidance-page | And every other error type's entry keeps its own setting |  |  |
| Define Error Specific Healing Instructions › Set an error type's instructions to replace the common ones | guidance-page | Given the repository's .cdd/ folder keeps an entry for the error type StoryMapEditRefused, set to add to the common healing instructions |  |  |
| Define Error Specific Healing Instructions › Set an error type's instructions to replace the common ones | guidance-page | When the Person sets the instructions of StoryMapEditRefused to replace the common ones |  |  |
| Define Error Specific Healing Instructions › Set an error type's instructions to replace the common ones | guidance-page | Then the entry for StoryMapEditRefused is set to add or replace: replace |  |  |
| Define Error Specific Healing Instructions › Set an error type's instructions to replace the common ones | guidance-page | And the common healing instructions are kept as they were, for every other error type |  |  |
| Heal Errors With Healing Instructions › Heal one error with the common instructions and those of its type | guidance-page | Given Send fixes directly is on |  |  |
| Heal Errors With Healing Instructions › Heal one error with the common instructions and those of its type | guidance-page | When the Person heals "The move of Ship Order was refused: verb-noun-format" from its line in the error list | "The move of Ship Order was refused: verb-noun-format" |  |
| Heal Errors With Healing Instructions › Heal one error with the common instructions and those of its type | guidance-page | Then lens-chat is sent that error, its context, the common healing instructions and then the healing instructions of StoryMapEditRefused |  |  |
| Heal Errors With Healing Instructions › Heal one error with the common instructions and those of its type | guidance-page | And that error shows yellow, as sent to the chat |  |  |
| Heal Errors With Healing Instructions › Heal one error with the common instructions and those of its type | guidance-page | But ".context/thin-slice.md could not be shown" is not sent and stays red | ".context/thin-slice.md could not be shown" |  |
| Heal Errors With Healing Instructions › Heal every error at once | guidance-page | Given Send fixes directly is on |  |  |
| Heal Errors With Healing Instructions › Heal every error at once | guidance-page | When the Person heals every error in the error list |  |  |
| Heal Errors With Healing Instructions › Heal every error at once | guidance-page | Then lens-chat is sent "The move of Ship Order was refused: verb-noun-format" with the common healing instructions and those of StoryMapEditRefused | "The move of Ship Order was refused: verb-noun-format" |  |
| Heal Errors With Healing Instructions › Heal every error at once | guidance-page | And it is sent ".context/thin-slice.md could not be shown" with the common healing instructions alone, since FileNotFoundError has no entry of its own | ".context/thin-slice.md could not be shown" |  |
| Heal Errors With Healing Instructions › Heal every error at once | guidance-page | And both errors show yellow, as sent to the chat |  |  |
| Heal Errors With Healing Instructions › Heal an error into the chat's prompt while fixes wait there | guidance-page | Given Send fixes directly is off |  |  |
| Heal Errors With Healing Instructions › Heal an error into the chat's prompt while fixes wait there | guidance-page | When the Person heals ".context/thin-slice.md could not be shown" from its line in the error list | ".context/thin-slice.md could not be shown" |  |
| Heal Errors With Healing Instructions › Heal an error into the chat's prompt while fixes wait there | guidance-page | Then the error, its context and the common healing instructions are put in lens-chat's prompt for the Person to edit and send |  |  |
| Heal Errors With Healing Instructions › Heal an error into the chat's prompt while fixes wait there | guidance-page | And the error list says the heal waits in the chat's prompt |  |  |
| Heal Errors With Healing Instructions › Heal an error whose type's instructions replace the common ones | guidance-page | Given Send fixes directly is on |  |  |
| Heal Errors With Healing Instructions › Heal an error whose type's instructions replace the common ones | guidance-page | And the entry for StoryMapEditRefused is set to add or replace: replace |  |  |
| Heal Errors With Healing Instructions › Heal an error whose type's instructions replace the common ones | guidance-page | When the Person heals "The move of Ship Order was refused: verb-noun-format" from its line in the error list | "The move of Ship Order was refused: verb-noun-format" |  |
| Heal Errors With Healing Instructions › Heal an error whose type's instructions replace the common ones | guidance-page | Then lens-chat is sent that error, its context and the healing instructions of StoryMapEditRefused |  |  |
| Heal Errors With Healing Instructions › Heal an error whose type's instructions replace the common ones | guidance-page | But it is not sent the common healing instructions |  |  |
| Open Any UI › Open a whiteboard's board in Claude: this checkout | guidance-page | Given the checkout-flow session of the CDD checkout holds .context/story-map.whiteboard, and the file keeps its board's address | checkout-flow, the CDD checkout, .context/story-map.whiteboard |  |
| Open Any UI › Open a whiteboard's board in Claude: this checkout | guidance-page | And the diagram chip ◇ is selected |  |  |
| Open Any UI › Open a whiteboard's board in Claude: this checkout | guidance-page | When the file bar lists the Stories story map's files |  |  |
| Open Any UI › Open a whiteboard's board in Claude: this checkout | guidance-page | Then the File Explorer lists the file .context/story-map.whiteboard, as it lists any other file | .context/story-map.whiteboard |  |
| Open Any UI › Open a whiteboard's board in Claude: this checkout | guidance-page | When the Person presses story-map.whiteboard |  |  |
| Open Any UI › Open a whiteboard's board in Claude: this checkout | guidance-page | Then the story map's board opens in Claude's artifact panel | the story map's board |  |
| Open Any UI › Open a whiteboard's board in Claude: this checkout | guidance-page | But the text of .context/story-map.whiteboard does not open | .context/story-map.whiteboard |  |
| Open Any UI › Open a whiteboard's board in Claude: another project | guidance-page | Given the design-review session of another project holds design/.context/story-map.whiteboard, and the file keeps its board's address | design-review, another project, design/.context/story-map.whiteboard |  |
| Open Any UI › Open a whiteboard's board in Claude: another project | guidance-page | And the diagram chip ◇ is selected |  |  |
| Open Any UI › Open a whiteboard's board in Claude: another project | guidance-page | When the file bar lists the Stories story map's files |  |  |
| Open Any UI › Open a whiteboard's board in Claude: another project | guidance-page | Then the File Explorer lists the file design/.context/story-map.whiteboard, as it lists any other file | design/.context/story-map.whiteboard |  |
| Open Any UI › Open a whiteboard's board in Claude: another project | guidance-page | When the Person presses story-map.whiteboard |  |  |
| Open Any UI › Open a whiteboard's board in Claude: another project | guidance-page | Then design-review's board, at the address that project keeps opens in Claude's artifact panel | design-review's board, at the address that project keeps |  |
| Open Any UI › Open a whiteboard's board in Claude: another project | guidance-page | But the text of design/.context/story-map.whiteboard does not open | design/.context/story-map.whiteboard |  |
| Open Any UI › A whiteboard not on a board yet | guidance-page | Given .context/story-map.whiteboard was never published, so no address is kept for it |  |  |
| Open Any UI › A whiteboard not on a board yet | guidance-page | When the file bar lists the Stories story map's files |  |  |
| Open Any UI › A whiteboard not on a board yet | guidance-page | Then the File Explorer lists story-map.md and story-map.drawio |  |  |
| Open Any UI › A whiteboard not on a board yet | guidance-page | But not story-map.whiteboard, since it has no board to open |  |  |
| Open Any UI › Open the board from every session file | guidance-page | Given the board's address is kept for .context/story-map.whiteboard |  |  |
| Open Any UI › Open the board from every session file | guidance-page | When the Files app lists every file under the session's root |  |  |
| Open Any UI › Open the board from every session file | guidance-page | Then the File Explorer lists the file story-map.whiteboard there too |  |  |
| Open Any UI › Open the board from every session file | guidance-page | When the Person presses it |  |  |
| Open Any UI › Open the board from every session file | guidance-page | Then the story map's board opens in Claude's artifact panel |  |  |
| Open Any UI › The story-map row's editor widget opens the Story UI editor on the ticket's stories | guidance-page | Given checkout-flow's session names Open Story UI Side Panel From Chat Bar and Open Kanban Side Panel From Chat Bar |  |  |
| Open Any UI › The story-map row's editor widget opens the Story UI editor on the ticket's stories | guidance-page | And its Stories story map row shows .context/story-map.md |  |  |
| Open Any UI › The story-map row's editor widget opens the Story UI editor on the ticket's stories | guidance-page | When the Person opens the Story UI editor from the Stories story map row's editor widget |  |  |
| Open Any UI › The story-map row's editor widget opens the Story UI editor on the ticket's stories | guidance-page | Then the Story UI editor opens on .context/story-map.md |  |  |
| Open Any UI › The story-map row's editor widget opens the Story UI editor on the ticket's stories | guidance-page | And it shows Open Story UI Side Panel From Chat Bar and Open Kanban Side Panel From Chat Bar under Integrate Practice Content Editor Apps In Chat Bar |  |  |
| Open Any UI › The story-map row's editor widget opens the Story UI editor on the ticket's stories | guidance-page | And it shows no other story of the map |  |  |
| Open Any UI › The person turns the ticket's scope off to see the whole map | guidance-page | Given the Story UI editor is open on checkout-flow's story map, showing the ticket's stories |  |  |
| Open Any UI › The person turns the ticket's scope off to see the whole map | guidance-page | When the Person turns Ticket scope off |  |  |
| Open Any UI › The person turns the ticket's scope off to see the whole map | guidance-page | Then the Story UI editor shows every story of the map |  |  |
| Open Any UI › The person turns the ticket's scope off to see the whole map | guidance-page | And a session that names no story shows the whole map with no Ticket scope toggle |  |  |
| Open Any UI › Only the Stories story-map row carries the editor widget: example-1 | guidance-page | Given checkout-flow's card is open on the board |  |  |
| Open Any UI › Only the Stories story-map row carries the editor widget: example-1 | guidance-page | When the Person looks at the Stories story map row | Stories story map |  |
| Open Any UI › Only the Stories story-map row carries the editor widget: example-1 | guidance-page | Then the row shows the editor widget for the Story UI editor | the editor widget for the Story UI editor |  |
| Open Any UI › Only the Stories story-map row carries the editor widget: example-2 | guidance-page | Given checkout-flow's card is open on the board |  |  |
| Open Any UI › Only the Stories story-map row carries the editor widget: example-2 | guidance-page | When the Person looks at the Stories scenarios row | Stories scenarios |  |
| Open Any UI › Only the Stories story-map row carries the editor widget: example-2 | guidance-page | Then the row shows no editor widget | no editor widget |  |
| Open Any UI › Only the Stories story-map row carries the editor widget: example-3 | guidance-page | Given checkout-flow's card is open on the board |  |  |
| Open Any UI › Only the Stories story-map row carries the editor widget: example-3 | guidance-page | When the Person looks at the UX mockup row | UX mockup |  |
| Open Any UI › Only the Stories story-map row carries the editor widget: example-3 | guidance-page | Then the row shows no editor widget | no editor widget |  |
| Open Any UI › Only the Stories story-map row carries the editor widget: example-4 | guidance-page | Given checkout-flow's card is open on the board |  |  |
| Open Any UI › Only the Stories story-map row carries the editor widget: example-4 | guidance-page | When the Person looks at the Clean Engineering model row | Clean Engineering model |  |
| Open Any UI › Only the Stories story-map row carries the editor widget: example-4 | guidance-page | Then the row shows no editor widget | no editor widget |  |
| Open Any UI › A backlog item without a session has no editor widget | guidance-page | Given search-orders is in the Backlog |  |  |
| Open Any UI › A backlog item without a session has no editor widget | guidance-page | But search-orders has no session yet |  |  |
| Open Any UI › A backlog item without a session has no editor widget | guidance-page | When the Person looks at search-orders on the board |  |  |
| Open Any UI › A backlog item without a session has no editor widget | guidance-page | Then search-orders shows no practice rows and no editor widget |  |  |
| Open Any UI › The ticket's graph widget opens the graph on the ticket's practice roots | guidance-page | Given checkout-flow's practice roots are harness/.context/stories, harness/.context/ux and harness/.context |  |  |
| Open Any UI › The ticket's graph widget opens the graph on the ticket's practice roots | guidance-page | And billing-report, another ticket on the same board, keeps its own story map under its practice roots billing/.context/stories and billing/.context |  |  |
| Open Any UI › The ticket's graph widget opens the graph on the ticket's practice roots | guidance-page | When the Person opens the knowledge graph from checkout-flow's graph widget |  |  |
| Open Any UI › The ticket's graph widget opens the graph on the ticket's practice roots | guidance-page | Then the Graph app opens on checkout-flow's practice roots: harness/.context/stories, harness/.context/ux and harness/.context |  |  |
| Open Any UI › The ticket's graph widget opens the graph on the ticket's practice roots | guidance-page | And no folder of billing-report is loaded, so its story map is not on the graph |  |  |
| Open Any UI › Another ticket's graph widget rescopes the open graph | guidance-page | Given the knowledge graph is open on checkout-flow's practice roots |  |  |
| Open Any UI › Another ticket's graph widget rescopes the open graph | guidance-page | When the Person opens the knowledge graph from billing-report's graph widget |  |  |
| Open Any UI › Another ticket's graph widget rescopes the open graph | guidance-page | Then the Graph app shows billing-report's practice roots: billing/.context/stories and billing/.context |  |  |
| Open Any UI › Another ticket's graph widget rescopes the open graph | guidance-page | And no folder of checkout-flow is loaded, so its story map is not on the graph |  |  |
| Open Any UI › The explorer plays the active ticket's stories on their design canvas screens | guidance-page | Given checkout-flow is the active ticket |  |  |
| Open Any UI › The explorer plays the active ticket's stories on their design canvas screens | guidance-page | And its story map shows Screen frames, with Activate Ticket on the CDD Kanban design canvas screen |  |  |
| Open Any UI › The explorer plays the active ticket's stories on their design canvas screens | guidance-page | When the Person explores checkout-flow's stories from its story map |  |  |
| Open Any UI › The explorer plays the active ticket's stories on their design canvas screens | guidance-page | Then the story explorer opens below the story map on Activate Ticket |  |  |
| Open Any UI › The explorer plays the active ticket's stories on their design canvas screens | guidance-page | And its frame shows the CDD Kanban design canvas screen |  |  |
| Open Any UI › Another ticket's explorer plays that ticket's stories | guidance-page | Given the story explorer is open on checkout-flow's Activate Ticket |  |  |
| Open Any UI › Another ticket's explorer plays that ticket's stories | guidance-page | When the Person makes billing-report the active ticket |  |  |
| Open Any UI › Another ticket's explorer plays that ticket's stories | guidance-page | Then the story explorer closes |  |  |
| Open Any UI › Another ticket's explorer plays that ticket's stories | guidance-page | And billing-report's story map shows in its place |  |  |
| Reconnect And Restart CDD › Reconnect and read the session again | guidance-page | Given the server health panel says Disconnected |  |  |
| Reconnect And Restart CDD › Reconnect and read the session again | guidance-page | When the Person reconnects cdd |  |  |
| Reconnect And Restart CDD › Reconnect and read the session again | guidance-page | Then the health mark shows ⟳ and the headline reads Reconnecting, Try 1 of 3. |  |  |
| Reconnect And Restart CDD › Reconnect and read the session again | guidance-page | And once the cdd server answers, the mark shows ✓ and the chat bar shows the session checkout-flow again |  |  |
| Reconnect And Restart CDD › Stop after three tries | guidance-page | Given the server health panel says Disconnected |  |  |
| Reconnect And Restart CDD › Stop after three tries | guidance-page | When the Person reconnects cdd and the cdd server does not answer three times |  |  |
| Reconnect And Restart CDD › Stop after three tries | guidance-page | Then after Try 3 of 3 the headline reads Disconnected again |  |  |
| Reconnect And Restart CDD › Stop after three tries | guidance-page | And Reconnect, Run install and Install latest version are still offered |  |  |
| Reconnect And Restart CDD › Install the latest version from the server health panel | guidance-page | Given the server health panel says Disconnected |  |  |
| Reconnect And Restart CDD › Install the latest version from the server health panel | guidance-page | And the chat runs CDD v0.1 while the latest release on origin is v0.2 |  |  |
| Reconnect And Restart CDD › Install the latest version from the server health panel | guidance-page | When the Person installs the latest version from the server health panel and confirms Update and reinstall |  |  |
| Reconnect And Restart CDD › Install the latest version from the server health panel | guidance-page | Then the prompt box holds /harness:installation:install-latest for the Person to send, as the version badge's update does (Update CDD) |  |  |
| Reconnect And Restart CDD › Restart the cdd server on the checkout's code | guidance-page | Given the cdd server serves the checkout C:\dev\abd-context-driven-delivery, whose Python was edited since the server started |  |  |
| Reconnect And Restart CDD › Restart the cdd server on the checkout's code | guidance-page | When the Person restarts the cdd server |  |  |
| Reconnect And Restart CDD › Restart the cdd server on the checkout's code | guidance-page | Then a toast says Restarting the cdd server… |  |  |
| Reconnect And Restart CDD › Restart the cdd server on the checkout's code | guidance-page | And once it is back a toast says cdd server restarted with 116 tools |  |  |
| Reconnect And Restart CDD › Restart the cdd server on the checkout's code | guidance-page | And the chat bar reads the session again from the restarted server |  |  |
| Reconnect And Restart CDD › Name each toolset the restart left out | guidance-page | Given the checkout's space/kanban/ticket.py was left half edited, so its toolset does not load |  |  |
| Reconnect And Restart CDD › Name each toolset the restart left out | guidance-page | When the Person restarts the cdd server |  |  |
| Reconnect And Restart CDD › Name each toolset the restart left out | guidance-page | Then the failure icon shows the failure "The cdd server restarted with 112 tools, leaving out what did not load: ticket.activate: SyntaxError in ticket.py", with the context "Restart on the chat bar, calling cdd.restart" | "The cdd server restarted with 112 tools, leaving out what did not load: ticket.activate: SyntaxError in ticket.py", "Restart on the chat bar, calling cdd.restart" |  |
| Reconnect And Restart CDD › Say why the cdd server did not restart | guidance-page | Given the cdd server does not answer |  |  |
| Reconnect And Restart CDD › Say why the cdd server did not restart | guidance-page | When the Person restarts the cdd server |  |  |
| Reconnect And Restart CDD › Say why the cdd server did not restart | guidance-page | Then the failure icon shows the failure "The cdd server did not restart", with the reason the call gave and the context "Restart on the chat bar, calling cdd.restart" | "The cdd server did not restart", "Restart on the chat bar, calling cdd.restart" |  |
| Reconnect And Restart CDD › Reload every part with one press | guidance-page | Given lens-chat and atlas-chat are open on the repository, each with the cdd plugin loaded from the commit before the latest pull |  |  |
| Reconnect And Restart CDD › Reload every part with one press | guidance-page | When the Person reloads everything |  |  |
| Reconnect And Restart CDD › Reload every part with one press | guidance-page | Then the cdd server and the board server restart on the new code |  |  |
| Reconnect And Restart CDD › Reload every part with one press | guidance-page | And lens-chat and atlas-chat each reload their plugins |  |  |
| Reconnect And Restart CDD › Reload every part with one press | guidance-page | And the skills, rules and commands are installed again from the checkout |  |  |
| Update CDD › Update to the latest release and reinstall | guidance-page | Given the chat's CDD version is 0.1 and the latest release on origin is v0.2 |  |  |
| Update CDD › Update to the latest release and reinstall | guidance-page | And the version badge shows v0.1 in yellow |  |  |
| Update CDD › Update to the latest release and reinstall | guidance-page | When the Person asks to update CDD and confirms Update and reinstall |  |  |
| Update CDD › Update to the latest release and reinstall | guidance-page | Then the prompt box holds /harness:installation:install-latest for the Person to send |  |  |
| Update CDD › Update to the latest release and reinstall | guidance-page | When the Person sends it |  |  |
| Update CDD › Update to the latest release and reinstall | guidance-page | Then the chat lists the update's steps and ticks each off as it finishes |  |  |
| Update CDD › Update to the latest release and reinstall | guidance-page | And once the chat's turn ends the version badge shows v0.2 in green, saying CDD v0.2 is the latest release. |  |  |
| Update CDD › Cancel the update | guidance-page | Given the version badge shows v0.1 in yellow, behind the v0.2 release |  |  |
| Update CDD › Cancel the update | guidance-page | When the Person asks to update CDD and cancels |  |  |
| Update CDD › Cancel the update | guidance-page | Then the prompt box holds nothing new |  |  |
| Update CDD › Cancel the update | guidance-page | And the version badge still shows v0.1 in yellow |  |  |
| Update CDD › The version badge shows how the chat's version stands against the latest release: example-1 | guidance-page | Given the chat's CDD version is 0.2 and the latest release on origin is v0.2 | 0.2, v0.2 |  |
| Update CDD › The version badge shows how the chat's version stands against the latest release: example-1 | guidance-page | When the Person opens a chat on the repository |  |  |
| Update CDD › The version badge shows how the chat's version stands against the latest release: example-1 | guidance-page | Then the version badge shows v0.2 in green | 0.2, green |  |
| Update CDD › The version badge shows how the chat's version stands against the latest release: example-1 | guidance-page | And hovering it says CDD v0.2 is the latest release. | CDD v0.2 is the latest release. |  |
| Update CDD › The version badge shows how the chat's version stands against the latest release: example-2 | guidance-page | Given the chat's CDD version is 0.2.0 and the latest release on origin is v0.2.1 | 0.2.0, v0.2.1 |  |
| Update CDD › The version badge shows how the chat's version stands against the latest release: example-2 | guidance-page | When the Person opens a chat on the repository |  |  |
| Update CDD › The version badge shows how the chat's version stands against the latest release: example-2 | guidance-page | Then the version badge shows v0.2.0 in yellow | 0.2.0, yellow |  |
| Update CDD › The version badge shows how the chat's version stands against the latest release: example-2 | guidance-page | And hovering it says CDD v0.2.0 is behind the v0.2.1 release, a patch update. Press to update and reinstall. | CDD v0.2.0 is behind the v0.2.1 release, a patch update. Press to update and reinstall. |  |
| Update CDD › The version badge shows how the chat's version stands against the latest release: example-3 | guidance-page | Given the chat's CDD version is 0.1 and the latest release on origin is v0.2 | 0.1, v0.2 |  |
| Update CDD › The version badge shows how the chat's version stands against the latest release: example-3 | guidance-page | When the Person opens a chat on the repository |  |  |
| Update CDD › The version badge shows how the chat's version stands against the latest release: example-3 | guidance-page | Then the version badge shows v0.1 in yellow | 0.1, yellow |  |
| Update CDD › The version badge shows how the chat's version stands against the latest release: example-3 | guidance-page | And hovering it says CDD v0.1 is behind the v0.2 release, a minor update. Press to update and reinstall. | CDD v0.1 is behind the v0.2 release, a minor update. Press to update and reinstall. |  |
| Update CDD › The version badge shows how the chat's version stands against the latest release: example-4 | guidance-page | Given the chat's CDD version is 0.2 and the latest release on origin is v1.0 | 0.2, v1.0 |  |
| Update CDD › The version badge shows how the chat's version stands against the latest release: example-4 | guidance-page | When the Person opens a chat on the repository |  |  |
| Update CDD › The version badge shows how the chat's version stands against the latest release: example-4 | guidance-page | Then the version badge shows v0.2 in red | 0.2, red |  |
| Update CDD › The version badge shows how the chat's version stands against the latest release: example-4 | guidance-page | And hovering it says CDD v0.2 is behind the v1.0 release, a major update. Press to update and reinstall. | CDD v0.2 is behind the v1.0 release, a major update. Press to update and reinstall. |  |
| Update CDD › Show the version grey when no release was ever fetched | guidance-page | Given the chat's CDD version is 0.2 |  |  |
| Update CDD › Show the version grey when no release was ever fetched | guidance-page | But no release tag was ever fetched from origin, which cannot be reached |  |  |
| Update CDD › Show the version grey when no release was ever fetched | guidance-page | When the Person opens a chat on the repository |  |  |
| Update CDD › Show the version grey when no release was ever fetched | guidance-page | Then the version badge shows v0.2 in grey |  |  |
| Update CDD › Show the version grey when no release was ever fetched | guidance-page | And hovering it says the latest release on origin is unknown, with the reason the fetch gave |  |  |
| Update CDD › Show the version as not read while cdd does not answer | guidance-page | Given the cdd server does not answer |  |  |
| Update CDD › Show the version as not read while cdd does not answer | guidance-page | When the Person opens a chat on the repository |  |  |
| Update CDD › Show the version as not read while cdd does not answer | guidance-page | Then the version badge shows v– in grey |  |  |
| Update CDD › Show the version as not read while cdd does not answer | guidance-page | And hovering it says The CDD version is not read yet, with the reason the call gave |  |  |
| Update CDD › Say why the update did not go in the prompt box | guidance-page | Given the version badge shows v0.1 in yellow, behind the v0.2 release |  |  |
| Update CDD › Say why the update did not go in the prompt box | guidance-page | When the Person asks to update CDD, confirms Update and reinstall, and the prompt box refuses the command |  |  |
| Update CDD › Say why the update did not go in the prompt box | guidance-page | Then the failure icon shows the failure "/harness:installation:install-latest could not go in the prompt box", with the reason it gave and the context "Pressing the button that puts /harness:installation:install-latest in the prompt box" | "/harness:installation:install-latest could not go in the prompt box", "Pressing the button that puts /harness:installation:install-latest in the prompt box" |  |
| Put Guidance Panel On Chat Bar › Show the panel's choices on the chat bar | guidance-page | Given the guidance panel is open on the repo abd-cdd |  |  |
| Put Guidance Panel On Chat Bar › Show the panel's choices on the chat bar | guidance-page | And that repo's session ‘graph-fixes’ is open, at the Specification stage, with Stories and Clean Engineering on |  |  |
| Put Guidance Panel On Chat Bar › Show the panel's choices on the chat bar | guidance-page | And the chat bar is open in Claude Code on the same session graph-fixes |  |  |
| Put Guidance Panel On Chat Bar › Show the panel's choices on the chat bar | guidance-page | When the Person turns the Discovery stage on in the guidance panel, changing the session's guidance selection |  |  |
| Put Guidance Panel On Chat Bar › Show the panel's choices on the chat bar | guidance-page | Then the chat bar shows the session graph-fixes with the Discovery and Specification stages on and Stories and Clean Engineering on, as the guidance panel shows them |  |  |
| Put Guidance Panel On Chat Bar › Show the panel's choices on the chat bar | guidance-page | And the chat bar draws each choice the way the panel draws it |  |  |
| Put Guidance Panel On Chat Bar › Keep the chat bar's own buttons beside the panel's choices | guidance-page | Given the guidance panel is open on the repo abd-cdd |  |  |
| Put Guidance Panel On Chat Bar › Keep the chat bar's own buttons beside the panel's choices | guidance-page | And that repo's session ‘graph-fixes’ is open, at the Specification stage, with Stories and Clean Engineering on |  |  |
| Put Guidance Panel On Chat Bar › Keep the chat bar's own buttons beside the panel's choices | guidance-page | When the Person opens the chat bar in Claude Code on the session graph-fixes |  |  |
| Put Guidance Panel On Chat Bar › Keep the chat bar's own buttons beside the panel's choices | guidance-page | Then the chat bar shows the session graph-fixes, the Specification stage and Stories and Clean Engineering on, as the guidance panel shows them |  |  |
| Put Guidance Panel On Chat Bar › Keep the chat bar's own buttons beside the panel's choices | guidance-page | And it still offers its own Close, restart, overlay chips, action, Files and Debug buttons, which the panel does not draw |  |  |
| Show Board As Pane › Show the board under the panel with its columns and cards | guidance-page | Given the guidance panel is open on the repo abd-cdd |  |  |
| Show Board As Pane › Show the board under the panel with its columns and cards | guidance-page | And that repo's session ‘graph-fixes’ is open, with Stories and Clean Engineering on |  |  |
| Show Board As Pane › Show the board under the panel with its columns and cards | guidance-page | And the board pane is on |  |  |
| Show Board As Pane › Show the board under the panel with its columns and cards | guidance-page | When the Person opens the guidance page |  |  |
| Show Board As Pane › Show the board under the panel with its columns and cards | guidance-page | Then the board shows below the guidance panel with its brand mark, its ticket count, + Ticket, the chat's messages, and its columns and cards, each card with Handoff and Close |  |  |
| Show Board As Pane › Show the board under the panel with its columns and cards | guidance-page | But the board draws no Active session only or Send fixes directly switch, no chat picker, no Graph button or Update, and no band or toast of its own |  |  |
| Show Board As Pane › Show the board under the panel with its columns and cards | guidance-page | And its violations are counted only in the guidance panel |  |  |
| Show Story UI As Pane › Show the Story UI under the panel without its own filters | guidance-page | Given the guidance panel is open on the repo abd-cdd |  |  |
| Show Story UI As Pane › Show the Story UI under the panel without its own filters | guidance-page | And that repo's session ‘graph-fixes’ is open, with Stories and Clean Engineering on |  |  |
| Show Story UI As Pane › Show the Story UI under the panel without its own filters | guidance-page | And the Story UI pane is on |  |  |
| Show Story UI As Pane › Show the Story UI under the panel without its own filters | guidance-page | When the Person opens the guidance page |  |  |
| Show Story UI As Pane › Show the Story UI under the panel without its own filters | guidance-page | Then the Story UI shows below the guidance panel the story map, with its toolbar's brand, the open file, the theme and whether its edits are saved |  |  |
| Show Story UI As Pane › Show the Story UI under the panel without its own filters | guidance-page | But the Story UI draws no format toggles, no ticket scope toggle and no failure band of its own |  |  |
| Show Story UI As Pane › Narrow the Story UI to the ticket with Active session only in the panel | guidance-page | Given the guidance panel is open on the repo abd-cdd |  |  |
| Show Story UI As Pane › Narrow the Story UI to the ticket with Active session only in the panel | guidance-page | And that repo's session ‘graph-fixes’ is open, its ticket's scope holding the story Toggle Formats but not the story Toggle Stages |  |  |
| Show Story UI As Pane › Narrow the Story UI to the ticket with Active session only in the panel | guidance-page | And the Story UI pane is on, showing Toggle Formats and Toggle Stages |  |  |
| Show Story UI As Pane › Narrow the Story UI to the ticket with Active session only in the panel | guidance-page | When the Person turns Active session only on in the guidance panel |  |  |
| Show Story UI As Pane › Narrow the Story UI to the ticket with Active session only in the panel | guidance-page | Then the Story UI shows Toggle Formats, in the ticket's scope |  |  |
| Show Story UI As Pane › Narrow the Story UI to the ticket with Active session only in the panel | guidance-page | But it no longer shows Toggle Stages, outside it |  |  |
| Show File Explorer And Content Viewer As Panes › Show the file list and the open files as two panes | guidance-page | Given the guidance panel is open on the repo abd-cdd |  |  |
| Show File Explorer And Content Viewer As Panes › Show the file list and the open files as two panes | guidance-page | And that repo's session ‘graph-fixes’ is open, with Stories and Clean Engineering on |  |  |
| Show File Explorer And Content Viewer As Panes › Show the file list and the open files as two panes | guidance-page | And the File Explorer pane is on |  |  |
| Show File Explorer And Content Viewer As Panes › Show the file list and the open files as two panes | guidance-page | And the Content Viewer is on, beside it |  |  |
| Show File Explorer And Content Viewer As Panes › Show the file list and the open files as two panes | guidance-page | When the Person opens the guidance page |  |  |
| Show File Explorer And Content Viewer As Panes › Show the file list and the open files as two panes | guidance-page | Then the File Explorer shows the session's files and the Knowledge Graph app, and opens no file itself |  |  |
| Show File Explorer And Content Viewer As Panes › Show the file list and the open files as two panes | guidance-page | And the Content Viewer shows only the open files, beside it |  |  |
| Show File Explorer And Content Viewer As Panes › Show the file list and the open files as two panes | guidance-page | And the File Explorer keeps its title, its scope toggles, the Cross-file read toggle, the theme, the violations panel, the format alignment and the graph's node filter |  |  |
| Show File Explorer And Content Viewer As Panes › Show the file list and the open files as two panes | guidance-page | But neither pane draws stage, practice or format toggles, a Rules toggle, a Send fixes directly switch, a failure band or a sync bar of its own |  |  |
| Show File Explorer And Content Viewer As Panes › Choose several formats while the File Explorer is the parent | guidance-page | Given the guidance panel is open on the repo abd-cdd |  |  |
| Show File Explorer And Content Viewer As Panes › Choose several formats while the File Explorer is the parent | guidance-page | And that repo's session ‘graph-fixes’ is open, with the markdown format group chosen |  |  |
| Show File Explorer And Content Viewer As Panes › Choose several formats while the File Explorer is the parent | guidance-page | And the File Explorer pane is on, and is the parent |  |  |
| Show File Explorer And Content Viewer As Panes › Choose several formats while the File Explorer is the parent | guidance-page | When the Person chooses the code format group in the guidance panel |  |  |
| Show File Explorer And Content Viewer As Panes › Choose several formats while the File Explorer is the parent | guidance-page | Then the panel shows markdown and code both chosen |  |  |
| Show File Explorer And Content Viewer As Panes › Choose several formats while the File Explorer is the parent | guidance-page | And the File Explorer lists the session's markdown files and its code files |  |  |
| Show File Explorer And Content Viewer As Panes › Choose one format at a time while another pane is the parent | guidance-page | Given the guidance panel is open on the repo abd-cdd |  |  |
| Show File Explorer And Content Viewer As Panes › Choose one format at a time while another pane is the parent | guidance-page | And that repo's session ‘graph-fixes’ is open, with the markdown format group chosen |  |  |
| Show File Explorer And Content Viewer As Panes › Choose one format at a time while another pane is the parent | guidance-page | And the File Explorer pane is on |  |  |
| Show File Explorer And Content Viewer As Panes › Choose one format at a time while another pane is the parent | guidance-page | And the Knowledge Graph app is on, and is the parent |  |  |
| Show File Explorer And Content Viewer As Panes › Choose one format at a time while another pane is the parent | guidance-page | When the Person chooses the code format group in the guidance panel |  |  |
| Show File Explorer And Content Viewer As Panes › Choose one format at a time while another pane is the parent | guidance-page | Then the panel shows code chosen and markdown no longer chosen |  |  |
| Show File Explorer And Content Viewer As Panes › Choose one format at a time while another pane is the parent | guidance-page | And the File Explorer lists the session's code files only |  |  |
| Show Story Explorer As Pane › Show the canvas's story explorer as a pane | guidance-page | Given the guidance panel is open on the repo abd-cdd |  |  |
| Show Story Explorer As Pane › Show the canvas's story explorer as a pane | guidance-page | And that repo's session ‘graph-fixes’ is open, with Stories on |  |  |
| Show Story Explorer As Pane › Show the canvas's story explorer as a pane | guidance-page | And the design canvas's version 2 is rendered from the story map |  |  |
| Show Story Explorer As Pane › Show the canvas's story explorer as a pane | guidance-page | And the Story Explorer pane is on |  |  |
| Show Story Explorer As Pane › Show the canvas's story explorer as a pane | guidance-page | When the Person opens the guidance page |  |  |
| Show Story Explorer As Pane › Show the canvas's story explorer as a pane | guidance-page | Then the Story Explorer pane shows below the guidance panel the explorer that version 2 of the canvas renders, the live screen on the left and the story hierarchy on the right |  |  |
| Show Story Explorer As Pane › Show the canvas's story explorer as a pane | guidance-page | And it draws no head of its own |  |  |
| Show Story Explorer As Pane › Keep a step group selected in the explorer on the session | guidance-page | Given the Story Explorer pane is on, and is the parent |  |  |
| Show Story Explorer As Pane › Keep a step group selected in the explorer on the session | guidance-page | And the Knowledge Graph app is on, following it |  |  |
| Show Story Explorer As Pane › Keep a step group selected in the explorer on the session | guidance-page | And the scenario Add One Book of the story Add Book To Cart holds two step groups, the second its When and its Then |  |  |
| Show Story Explorer As Pane › Keep a step group selected in the explorer on the session | guidance-page | When the Person selects the second step group of Add One Book in the Story Explorer |  |  |
| Show Story Explorer As Pane › Keep a step group selected in the explorer on the session | guidance-page | Then the session's selection holds the When and the Then of Add One Book, by their identities |  |  |
| Show Story Explorer As Pane › Keep a step group selected in the explorer on the session | guidance-page | And the Knowledge Graph app shows those two steps selected |  |  |
| Show Story Explorer As Pane › Move the explorer to a scenario by its identity, not its name | guidance-page | Given the stories Add Book To Cart and Add Book To Wish List each hold a scenario named Add One Book |  |  |
| Show Story Explorer As Pane › Move the explorer to a scenario by its identity, not its name | guidance-page | And the Knowledge Graph app is on, and is the parent |  |  |
| Show Story Explorer As Pane › Move the explorer to a scenario by its identity, not its name | guidance-page | And the Story Explorer pane is on, following it, at the story place of Add Book To Cart's Add One Book |  |  |
| Show Story Explorer As Pane › Move the explorer to a scenario by its identity, not its name | guidance-page | When the Person selects Add Book To Wish List's Add One Book in the Knowledge Graph app |  |  |
| Show Story Explorer As Pane › Move the explorer to a scenario by its identity, not its name | guidance-page | Then the Story Explorer moves to Add One Book under Add Book To Wish List |  |  |
| Show Story Explorer As Pane › Move the explorer to a scenario by its identity, not its name | guidance-page | But not to the scenario of the same name under Add Book To Cart |  |  |
| Show KG App As Pane › Show the Knowledge Graph app under the panel with the panel's practices | guidance-page | Given the guidance panel is open on the repo abd-cdd |  |  |
| Show KG App As Pane › Show the Knowledge Graph app under the panel with the panel's practices | guidance-page | And that repo's session ‘graph-fixes’ is open, with Stories and Clean Engineering on and UX, DDD and BDD off |  |  |
| Show KG App As Pane › Show the Knowledge Graph app under the panel with the panel's practices | guidance-page | And the Knowledge Graph app pane is on |  |  |
| Show KG App As Pane › Show the Knowledge Graph app under the panel with the panel's practices | guidance-page | When the Person opens the guidance page |  |  |
| Show KG App As Pane › Show the Knowledge Graph app under the panel with the panel's practices | guidance-page | Then the Knowledge Graph app shows below the guidance panel the practice trees of Stories and Clean Engineering only, the practices the panel has on |  |  |
| Show KG App As Pane › Show the Knowledge Graph app under the panel with the panel's practices | guidance-page | And it keeps its site navigation, its overlay catalog, its node type and relationship lists and its Fix button |  |  |
| Show KG App As Pane › Show the Knowledge Graph app under the panel with the panel's practices | guidance-page | But it draws no practice filter, no rules list, no session choice, no failure toasts and no sync bar of its own |  |  |
| Show KG App As Pane › Load the graph of the session the panel switches to | guidance-page | Given the guidance panel is open on the repo abd-cdd |  |  |
| Show KG App As Pane › Load the graph of the session the panel switches to | guidance-page | And that repo's session ‘graph-fixes’ is open |  |  |
| Show KG App As Pane › Load the graph of the session the panel switches to | guidance-page | And the Knowledge Graph app pane is on, showing the graph of graph-fixes |  |  |
| Show KG App As Pane › Load the graph of the session the panel switches to | guidance-page | When the Person switches to the repo's main session in the guidance panel |  |  |
| Show KG App As Pane › Load the graph of the session the panel switches to | guidance-page | Then the Knowledge Graph app shows the graph of the main session |  |  |
| Show Design Canvas As A Pane › Frame the design canvas under the panel | guidance-page | Given the guidance panel is open on the repo abd-cdd |  |  |
| Show Design Canvas As A Pane › Frame the design canvas under the panel | guidance-page | And that repo's session ‘graph-fixes’ is open, with Stories and UX on |  |  |
| Show Design Canvas As A Pane › Frame the design canvas under the panel | guidance-page | And version 2 of the design canvas is published, and can be framed |  |  |
| Show Design Canvas As A Pane › Frame the design canvas under the panel | guidance-page | And the UX Mockup pane is off |  |  |
| Show Design Canvas As A Pane › Frame the design canvas under the panel | guidance-page | When the Person turns the UX Mockup pane on in the guidance panel |  |  |
| Show Design Canvas As A Pane › Frame the design canvas under the panel | guidance-page | Then the UX Mockup pane shows version 2 of the design canvas below the guidance panel, framed in the pane |  |  |
| Show Design Canvas As A Pane › Open a canvas that cannot be framed in its own window, synced the same way | guidance-page | Given the guidance panel is open on the repo abd-cdd |  |  |
| Show Design Canvas As A Pane › Open a canvas that cannot be framed in its own window, synced the same way | guidance-page | And that repo's session ‘graph-fixes’ is open, with Stories and UX on |  |  |
| Show Design Canvas As A Pane › Open a canvas that cannot be framed in its own window, synced the same way | guidance-page | And version 2 of the design canvas is published, and cannot be framed |  |  |
| Show Design Canvas As A Pane › Open a canvas that cannot be framed in its own window, synced the same way | guidance-page | And the Story Explorer pane is on, and is the parent, with the scenario Add One Book selected, which the Cart screen shows |  |  |
| Show Design Canvas As A Pane › Open a canvas that cannot be framed in its own window, synced the same way | guidance-page | When the Person turns the UX Mockup pane on in the guidance panel, following the parent |  |  |
| Show Design Canvas As A Pane › Open a canvas that cannot be framed in its own window, synced the same way | guidance-page | Then version 2 of the design canvas opens in a window of its own |  |  |
| Show Design Canvas As A Pane › Open a canvas that cannot be framed in its own window, synced the same way | guidance-page | And that window shows the Cart screen, playing Add One Book, as a framed canvas would |  |  |
| Show Guidance Panel Across The Top › Open the page with the panel above every pane | guidance-page | Given the guidance panel is open on the repo abd-cdd |  |  |
| Show Guidance Panel Across The Top › Open the page with the panel above every pane | guidance-page | And that repo's session ‘graph-fixes’ is open, at the Specification stage, with Stories and Clean Engineering enabled and UX, DDD and BDD disabled |  |  |
| Show Guidance Panel Across The Top › Open the page with the panel above every pane | guidance-page | And the board pane is on |  |  |
| Show Guidance Panel Across The Top › Open the page with the panel above every pane | guidance-page | And the Story UI is on |  |  |
| Show Guidance Panel Across The Top › Open the page with the panel above every pane | guidance-page | And the Knowledge Graph app is on |  |  |
| Show Guidance Panel Across The Top › Open the page with the panel above every pane | guidance-page | And the File Explorer is off |  |  |
| Show Guidance Panel Across The Top › Open the page with the panel above every pane | guidance-page | And the Content Viewer is off |  |  |
| Show Guidance Panel Across The Top › Open the page with the panel above every pane | guidance-page | And the Story Explorer is off |  |  |
| Show Guidance Panel Across The Top › Open the page with the panel above every pane | guidance-page | When the Person opens the guidance page |  |  |
| Show Guidance Panel Across The Top › Open the page with the panel above every pane | guidance-page | Then the guidance panel spans the full width of the page, above every pane |  |  |
| Show Guidance Panel Across The Top › Open the page with the panel above every pane | guidance-page | And the panel shows the selected repo abd-cdd, its open session graph-fixes and its stage Specification |  |  |
| Show Guidance Panel Across The Top › Open the page with the panel above every pane | guidance-page | And it shows Stories and Clean Engineering enabled and on, and UX, DDD and BDD disabled and dimmed, as the session saved them |  |  |
| Show Guidance Panel Across The Top › Open the page with the panel above every pane | guidance-page | And it shows the switches of the board, the Story UI and the Knowledge Graph app on, and of the File Explorer, the Content Viewer and the Story Explorer off |  |  |
| Show Guidance Panel Across The Top › Open the page with the panel above every pane | guidance-page | And the board, the Story UI and the Knowledge Graph app show below the panel |  |  |
| Show Guidance Panel Across The Top › Open the page with the panel above every pane | guidance-page | But none of them draws its own top bar, with the session picker and filters each app shows when it is opened on its own |  |  |
| Show Guidance Panel Across The Top › Keep the panel when every pane is off | guidance-page | Given the guidance panel is open on the repo abd-cdd |  |  |
| Show Guidance Panel Across The Top › Keep the panel when every pane is off | guidance-page | And that repo's session ‘graph-fixes’ is open, at the Specification stage, with Stories and Clean Engineering enabled and UX, DDD and BDD disabled |  |  |
| Show Guidance Panel Across The Top › Keep the panel when every pane is off | guidance-page | And every pane is off |  |  |
| Show Guidance Panel Across The Top › Keep the panel when every pane is off | guidance-page | When the Person opens the guidance page |  |  |
| Show Guidance Panel Across The Top › Keep the panel when every pane is off | guidance-page | Then the guidance panel spans the top of the page with the selected repo abd-cdd, its open session graph-fixes, its stage Specification, Stories and Clean Engineering enabled, and UX, DDD and BDD disabled |  |  |
| Show Guidance Panel Across The Top › Keep the panel when every pane is off | guidance-page | And it shows the switches of all six panes off |  |  |
| Show Guidance Panel Across The Top › Keep the panel when every pane is off | guidance-page | And the space below the panel says no pane is on |  |  |
| Show Panes Left To Right › Lay out the panes that are on in their order | guidance-page | Given the guidance panel is open on the repo abd-cdd |  |  |
| Show Panes Left To Right › Lay out the panes that are on in their order | guidance-page | And that repo's session ‘graph-fixes’ is open, with Stories and Clean Engineering on |  |  |
| Show Panes Left To Right › Lay out the panes that are on in their order | guidance-page | And the board pane is on, first |  |  |
| Show Panes Left To Right › Lay out the panes that are on in their order | guidance-page | And the Story UI is on, second |  |  |
| Show Panes Left To Right › Lay out the panes that are on in their order | guidance-page | And the Knowledge Graph app is on, third |  |  |
| Show Panes Left To Right › Lay out the panes that are on in their order | guidance-page | When the Person opens the guidance page |  |  |
| Show Panes Left To Right › Lay out the panes that are on in their order | guidance-page | Then the board, the Story UI and the Knowledge Graph app show below the guidance panel from left to right |  |  |
| Show Panes Left To Right › Lay out the panes that are on in their order | guidance-page | And the board takes 0.4 of the row, the Story UI 0.3 and the Knowledge Graph app 0.3 |  |  |
| Show Panes Left To Right › Share the row among the panes still on | guidance-page | Given the guidance panel is open on the repo abd-cdd |  |  |
| Show Panes Left To Right › Share the row among the panes still on | guidance-page | And that repo's session ‘graph-fixes’ is open, with Stories and Clean Engineering on |  |  |
| Show Panes Left To Right › Share the row among the panes still on | guidance-page | And the board pane is on, at 0.4 of the row |  |  |
| Show Panes Left To Right › Share the row among the panes still on | guidance-page | And the Knowledge Graph app is on, at 0.3 of the row |  |  |
| Show Panes Left To Right › Share the row among the panes still on | guidance-page | And the Story UI is off |  |  |
| Show Panes Left To Right › Share the row among the panes still on | guidance-page | When the Person opens the guidance page |  |  |
| Show Panes Left To Right › Share the row among the panes still on | guidance-page | Then the board takes 4/7 of the row and the Knowledge Graph app 3/7, keeping their proportion of 0.4 to 0.3 |  |  |
| Resize Pane › Widen one pane against its neighbour | guidance-page | Given the guidance panel is open on the repo abd-cdd |  |  |
| Resize Pane › Widen one pane against its neighbour | guidance-page | And that repo's session ‘graph-fixes’ is open, with Stories and Clean Engineering on |  |  |
| Resize Pane › Widen one pane against its neighbour | guidance-page | And the board pane is on, at half the row |  |  |
| Resize Pane › Widen one pane against its neighbour | guidance-page | And the Knowledge Graph app is on, at half the row |  |  |
| Resize Pane › Widen one pane against its neighbour | guidance-page | And every other pane is off |  |  |
| Resize Pane › Widen one pane against its neighbour | guidance-page | When the Person resizes the board pane to 0.6 of the row |  |  |
| Resize Pane › Widen one pane against its neighbour | guidance-page | Then the board takes 0.6 of the row, and the Knowledge Graph app, the pane after it, gives up the difference and takes 0.4 |  |  |
| Resize Pane › Widen one pane against its neighbour | guidance-page | And the pane layout keeps those shares, so the guidance page opens with them next time |  |  |
| Resize Pane › Keep every pane at least a tenth wide | guidance-page | Given the guidance panel is open on the repo abd-cdd |  |  |
| Resize Pane › Keep every pane at least a tenth wide | guidance-page | And that repo's session ‘graph-fixes’ is open, with Stories and Clean Engineering on |  |  |
| Resize Pane › Keep every pane at least a tenth wide | guidance-page | And the board pane is on, at half the row |  |  |
| Resize Pane › Keep every pane at least a tenth wide | guidance-page | And the Knowledge Graph app is on, at half the row |  |  |
| Resize Pane › Keep every pane at least a tenth wide | guidance-page | And every other pane is off |  |  |
| Resize Pane › Keep every pane at least a tenth wide | guidance-page | When the Person resizes the board pane to 0.95 of the row |  |  |
| Resize Pane › Keep every pane at least a tenth wide | guidance-page | Then the board stops at 0.9 of the row, and the Knowledge Graph app keeps 0.1, the narrowest a pane can be |  |  |
| Reorder Panes › Move a pane before another | guidance-page | Given the guidance panel is open on the repo abd-cdd |  |  |
| Reorder Panes › Move a pane before another | guidance-page | And that repo's session ‘graph-fixes’ is open, with Stories and Clean Engineering on |  |  |
| Reorder Panes › Move a pane before another | guidance-page | And the board pane is on, first |  |  |
| Reorder Panes › Move a pane before another | guidance-page | And the Story UI is on, second |  |  |
| Reorder Panes › Move a pane before another | guidance-page | And the Knowledge Graph app is on, third |  |  |
| Reorder Panes › Move a pane before another | guidance-page | When the Person moves the Knowledge Graph app pane before the board |  |  |
| Reorder Panes › Move a pane before another | guidance-page | Then the row shows, from left to right, the Knowledge Graph app, the board and the Story UI |  |  |
| Reorder Panes › Move a pane one place along | guidance-page | Given the guidance panel is open on the repo abd-cdd |  |  |
| Reorder Panes › Move a pane one place along | guidance-page | And that repo's session ‘graph-fixes’ is open, with Stories and Clean Engineering on |  |  |
| Reorder Panes › Move a pane one place along | guidance-page | And the board pane is on, first |  |  |
| Reorder Panes › Move a pane one place along | guidance-page | And the Story UI is on, second |  |  |
| Reorder Panes › Move a pane one place along | guidance-page | And the Knowledge Graph app is on, third |  |  |
| Reorder Panes › Move a pane one place along | guidance-page | When the Person moves the board pane one place to the right, after the Story UI |  |  |
| Reorder Panes › Move a pane one place along | guidance-page | Then the row shows, from left to right, the Story UI, the board and the Knowledge Graph app |  |  |
| Stack Panes › Stack one pane on another | guidance-page | Given the guidance panel is open on the repo abd-cdd |  |  |
| Stack Panes › Stack one pane on another | guidance-page | And that repo's session ‘graph-fixes’ is open, with Stories and Clean Engineering on |  |  |
| Stack Panes › Stack one pane on another | guidance-page | And the board pane is on |  |  |
| Stack Panes › Stack one pane on another | guidance-page | And the File Explorer is on, at 0.2 of the row |  |  |
| Stack Panes › Stack one pane on another | guidance-page | And the Content Viewer is on, beside the File Explorer, at 0.2 of the row |  |  |
| Stack Panes › Stack one pane on another | guidance-page | When the Person stacks the Content Viewer pane on the File Explorer |  |  |
| Stack Panes › Stack one pane on another | guidance-page | Then the Content Viewer shows below the File Explorer, the two panes sharing one place 0.4 of the row wide |  |  |
| Stack Panes › Stack one pane on another | guidance-page | And the File Explorer and the Content Viewer each keep their own title, with its own sync and off buttons |  |  |
| Stack Panes › Put a stacked pane back beside the others | guidance-page | Given the guidance panel is open on the repo abd-cdd |  |  |
| Stack Panes › Put a stacked pane back beside the others | guidance-page | And that repo's session ‘graph-fixes’ is open, with Stories and Clean Engineering on |  |  |
| Stack Panes › Put a stacked pane back beside the others | guidance-page | And the board pane is on |  |  |
| Stack Panes › Put a stacked pane back beside the others | guidance-page | And the File Explorer is on |  |  |
| Stack Panes › Put a stacked pane back beside the others | guidance-page | And the Content Viewer is on, stacked below the File Explorer, the two sharing a place 0.4 of the row wide |  |  |
| Stack Panes › Put a stacked pane back beside the others | guidance-page | When the Person puts the Content Viewer pane back beside the other panes, stacked on none |  |  |
| Stack Panes › Put a stacked pane back beside the others | guidance-page | Then the row shows the board at 0.6, then the File Explorer and the Content Viewer at 0.2 each |  |  |
| Toggle Pane On Or Off › Turn a pane on from the panel | guidance-page | Given the guidance panel is open on the repo abd-cdd |  |  |
| Toggle Pane On Or Off › Turn a pane on from the panel | guidance-page | And that repo's session ‘graph-fixes’ is open, with Stories and Clean Engineering on |  |  |
| Toggle Pane On Or Off › Turn a pane on from the panel | guidance-page | And the board pane is on |  |  |
| Toggle Pane On Or Off › Turn a pane on from the panel | guidance-page | And the Story UI is on |  |  |
| Toggle Pane On Or Off › Turn a pane on from the panel | guidance-page | And the Knowledge Graph app is on |  |  |
| Toggle Pane On Or Off › Turn a pane on from the panel | guidance-page | And the File Explorer is off |  |  |
| Toggle Pane On Or Off › Turn a pane on from the panel | guidance-page | When the Person turns the File Explorer pane on in the guidance panel |  |  |
| Toggle Pane On Or Off › Turn a pane on from the panel | guidance-page | Then the File Explorer shows at the end of the row, after the Knowledge Graph app, the four panes each taking an equal share of the row |  |  |
| Toggle Pane On Or Off › Turn a pane on from the panel | guidance-page | And the pane layout keeps the File Explorer on, so it is on when the guidance page opens next time |  |  |
| Toggle Pane On Or Off › Turn a pane off from its title | guidance-page | Given the guidance panel is open on the repo abd-cdd |  |  |
| Toggle Pane On Or Off › Turn a pane off from its title | guidance-page | And that repo's session ‘graph-fixes’ is open, with Stories and Clean Engineering on |  |  |
| Toggle Pane On Or Off › Turn a pane off from its title | guidance-page | And the board pane is on, first |  |  |
| Toggle Pane On Or Off › Turn a pane off from its title | guidance-page | And the Story UI is on, second |  |  |
| Toggle Pane On Or Off › Turn a pane off from its title | guidance-page | And the Knowledge Graph app is on, third |  |  |
| Toggle Pane On Or Off › Turn a pane off from its title | guidance-page | When the Person turns the Story UI pane off from its own title |  |  |
| Toggle Pane On Or Off › Turn a pane off from its title | guidance-page | Then the Story UI leaves the row, and its switch in the guidance panel shows it off |  |  |
| Toggle Pane On Or Off › Turn a pane off from its title | guidance-page | And the board takes 4/7 of the row and the Knowledge Graph app 3/7, keeping their proportion |  |  |
| Toggle Pane On Or Off › Show a pane's app starting, then running | guidance-page | Given the guidance panel is open on the repo abd-cdd, with that repo's session ‘graph-fixes’ open |  |  |
| Toggle Pane On Or Off › Show a pane's app starting, then running | guidance-page | And the Knowledge Graph app pane is off, and its app is not running |  |  |
| Toggle Pane On Or Off › Show a pane's app starting, then running | guidance-page | When the Person turns the Knowledge Graph app pane on in the guidance panel |  |  |
| Toggle Pane On Or Off › Show a pane's app starting, then running | guidance-page | Then the Knowledge Graph app's entry in the pane bar shows a yellow dot, saying its app is starting |  |  |
| Toggle Pane On Or Off › Show a pane's app starting, then running | guidance-page | When the Knowledge Graph app finishes starting |  |  |
| Toggle Pane On Or Off › Show a pane's app starting, then running | guidance-page | Then the Knowledge Graph app's entry shows a green dot, saying its app is running, and its pane shows the graph |  |  |
| Toggle Pane On Or Off › Show a pane's app that fails to start | guidance-page | Given the guidance panel is open on the repo abd-cdd, with that repo's session ‘graph-fixes’ open |  |  |
| Toggle Pane On Or Off › Show a pane's app that fails to start | guidance-page | And the Knowledge Graph app pane is off, and its app is not running |  |  |
| Toggle Pane On Or Off › Show a pane's app that fails to start | guidance-page | And the Knowledge Graph app's start script names a port another app holds |  |  |
| Toggle Pane On Or Off › Show a pane's app that fails to start | guidance-page | When the Person turns the Knowledge Graph app pane on in the guidance panel |  |  |
| Toggle Pane On Or Off › Show a pane's app that fails to start | guidance-page | Then the Knowledge Graph app's entry in the pane bar shows a yellow dot, saying its app is starting |  |  |
| Toggle Pane On Or Off › Show a pane's app that fails to start | guidance-page | When the Knowledge Graph app fails to start |  |  |
| Toggle Pane On Or Off › Show a pane's app that fails to start | guidance-page | Then the Knowledge Graph app's entry shows a red dot, saying its app did not start |  |  |
| Toggle Pane On Or Off › Show a pane's app that fails to start | guidance-page | And the status row shows the failure icon in red, holding the failure "The Knowledge Graph app did not start" | "The Knowledge Graph app did not start" |  |
| Turn On Practice With Its Pane › Turn on Stories with the Story UI | guidance-page | Given the guidance panel is open on the repo abd-cdd |  |  |
| Turn On Practice With Its Pane › Turn on Stories with the Story UI | guidance-page | And that repo's session ‘Stories disabled’ is open, with Stories disabled |  |  |
| Turn On Practice With Its Pane › Turn on Stories with the Story UI | guidance-page | And every pane is off |  |  |
| Turn On Practice With Its Pane › Turn on Stories with the Story UI | guidance-page | When the Person turns the Story UI pane on in the guidance panel |  |  |
| Turn On Practice With Its Pane › Turn on Stories with the Story UI | guidance-page | Then the Story UI shows, alone in the row |  |  |
| Turn On Practice With Its Pane › Turn on Stories with the Story UI | guidance-page | And the session enables Stories and turns it on, as the Stories button in the guidance panel shows |  |  |
| Turn On Practice With Its Pane › Turn on Stories with the Story Explorer | guidance-page | Given the guidance panel is open on the repo abd-cdd |  |  |
| Turn On Practice With Its Pane › Turn on Stories with the Story Explorer | guidance-page | And that repo's session ‘Stories disabled’ is open, with Stories disabled |  |  |
| Turn On Practice With Its Pane › Turn on Stories with the Story Explorer | guidance-page | And every pane is off |  |  |
| Turn On Practice With Its Pane › Turn on Stories with the Story Explorer | guidance-page | When the Person turns the Story Explorer pane on in the guidance panel |  |  |
| Turn On Practice With Its Pane › Turn on Stories with the Story Explorer | guidance-page | Then the Story Explorer shows, alone in the row |  |  |
| Turn On Practice With Its Pane › Turn on Stories with the Story Explorer | guidance-page | And the session enables Stories and turns it on, as the Stories button in the guidance panel shows |  |  |
| Turn On Practice With Its Pane › Turn on no practice with a pane that shows every practice | guidance-page | Given the guidance panel is open on the repo abd-cdd |  |  |
| Turn On Practice With Its Pane › Turn on no practice with a pane that shows every practice | guidance-page | And that repo's session ‘Stories disabled’ is open, with Stories disabled |  |  |
| Turn On Practice With Its Pane › Turn on no practice with a pane that shows every practice | guidance-page | And every pane is off |  |  |
| Turn On Practice With Its Pane › Turn on no practice with a pane that shows every practice | guidance-page | When the Person turns the File Explorer pane on in the guidance panel |  |  |
| Turn On Practice With Its Pane › Turn on no practice with a pane that shows every practice | guidance-page | Then the File Explorer shows, alone in the row |  |  |
| Turn On Practice With Its Pane › Turn on no practice with a pane that shows every practice | guidance-page | But the session keeps Stories disabled, as the Stories button in the guidance panel shows, because the File Explorer shows every practice |  |  |
| Notify Panes Of Change › Tell every pane when a filter changes | guidance-page | Given the guidance panel is open on the repo abd-cdd |  |  |
| Notify Panes Of Change › Tell every pane when a filter changes | guidance-page | And that repo's session ‘filtered to Discovery’ is open, showing only Discovery work, with Stories and Clean Engineering on |  |  |
| Notify Panes Of Change › Tell every pane when a filter changes | guidance-page | And the board pane is on |  |  |
| Notify Panes Of Change › Tell every pane when a filter changes | guidance-page | And the Knowledge Graph app is on |  |  |
| Notify Panes Of Change › Tell every pane when a filter changes | guidance-page | When the Person turns the Specification stage on in the guidance panel, changing the session's filter |  |  |
| Notify Panes Of Change › Tell every pane when a filter changes | guidance-page | Then the session tells the board and the Knowledge Graph app once each that its filter changed |  |  |
| Notify Panes Of Change › Tell every pane when a filter changes | guidance-page | And the board and the Knowledge Graph app each show Discovery and Specification work, the two stages now on |  |  |
| Notify Panes Of Change › Tell every pane when a filter changes | guidance-page | But the board and the Knowledge Graph app send each other nothing |  |  |
| Notify Panes Of Change › Tell the following panes when the parent selects | guidance-page | Given the guidance panel is open on the repo abd-cdd |  |  |
| Notify Panes Of Change › Tell the following panes when the parent selects | guidance-page | And that repo's session ‘graph-fixes’ is open, with Stories and Clean Engineering on |  |  |
| Notify Panes Of Change › Tell the following panes when the parent selects | guidance-page | And the board pane is on |  |  |
| Notify Panes Of Change › Tell the following panes when the parent selects | guidance-page | And the Knowledge Graph app is on |  |  |
| Notify Panes Of Change › Tell the following panes when the parent selects | guidance-page | And the Knowledge Graph app is the parent |  |  |
| Notify Panes Of Change › Tell the following panes when the parent selects | guidance-page | And the board is synchronized with it |  |  |
| Notify Panes Of Change › Tell the following panes when the parent selects | guidance-page | When the Person selects the story Toggle Formats in the Knowledge Graph app, the parent pane |  |  |
| Notify Panes Of Change › Tell the following panes when the parent selects | guidance-page | Then the session's selection holds Toggle Formats, and the session tells the board once that its selection changed |  |  |
| Notify Panes Of Change › Tell the following panes when the parent selects | guidance-page | And the board marks the ticket graph-fixes, whose scope holds Toggle Formats |  |  |
| Notify Panes Of Change › Tell every pane when the graph is edited | guidance-page | Given the guidance panel is open on the repo abd-cdd |  |  |
| Notify Panes Of Change › Tell every pane when the graph is edited | guidance-page | And that repo's session ‘graph-fixes’ is open, with Stories and Clean Engineering on |  |  |
| Notify Panes Of Change › Tell every pane when the graph is edited | guidance-page | And the board pane is on |  |  |
| Notify Panes Of Change › Tell every pane when the graph is edited | guidance-page | And the Story UI is on, showing the story Toggle Formats |  |  |
| Notify Panes Of Change › Tell every pane when the graph is edited | guidance-page | And the Knowledge Graph app is on, showing the story Toggle Formats |  |  |
| Notify Panes Of Change › Tell every pane when the graph is edited | guidance-page | When the Person renames the story Toggle Formats to Choose Formats To Show in the story map |  |  |
| Notify Panes Of Change › Tell every pane when the graph is edited | guidance-page | Then the session tells the board, the Story UI and the Knowledge Graph app once each that the graph changed |  |  |
| Notify Panes Of Change › Tell every pane when the graph is edited | guidance-page | And the Story UI and the Knowledge Graph app show the story as Choose Formats To Show |  |  |
| Render Practice Graph In Practice Explorer › Each practice tree starts collapsed | guidance-page | Given checkout-flow's session reads its Stories and Clean Engineering files |  |  |
| Render Practice Graph In Practice Explorer › Each practice tree starts collapsed | guidance-page | When the Person opens the Knowledge Graph app |  |  |
| Render Practice Graph In Practice Explorer › Each practice tree starts collapsed | guidance-page | Then the Stories and Clean Engineering practice trees show collapsed |  |  |
| Render Practice Graph In Practice Explorer › Opening a node shows one level of its children | guidance-page | Given the Knowledge Graph app shows checkout-flow's graph with the Clean Engineering tree collapsed |  |  |
| Render Practice Graph In Practice Explorer › Opening a node shows one level of its children | guidance-page | When the Person opens Ticket |  |  |
| Render Practice Graph In Practice Explorer › Opening a node shows one level of its children | guidance-page | Then Ticket shows its operations, such as Ticket.activate and Ticket.close, and its dependsOn group, for the Board it depends on |  |  |
| Render Practice Graph In Practice Explorer › Opening a node shows one level of its children | guidance-page | But their own children stay hidden until they are opened |  |  |
| Render Practice Graph In Practice Explorer › Each node shows the mark of its kind | guidance-page | Given the Knowledge Graph app shows checkout-flow's graph with Ticket opened |  |  |
| Render Practice Graph In Practice Explorer › Each node shows the mark of its kind | guidance-page | When the Knowledge Graph app draws the Clean Engineering tree |  |  |
| Render Practice Graph In Practice Explorer › Each node shows the mark of its kind | guidance-page | Then Ticket shows the Graph app's class icon, a box with a line under its top, before its name |  |  |
| Render Practice Graph In Practice Explorer › Each node shows the mark of its kind | guidance-page | And Ticket.activate and Ticket.close show its operation icon, a pair of angle brackets, before their names |  |  |
| Render Practice Graph In Practice Explorer › Each node shows the mark of its kind | guidance-page | But no word naming a node's kind, such as class or operation, beside any of them |  |  |
| Render Practice Graph In Practice Explorer › An operation lists the operations it invokes | guidance-page | Given the Knowledge Graph app shows checkout-flow's graph with Ticket opened |  |  |
| Render Practice Graph In Practice Explorer › An operation lists the operations it invokes | guidance-page | When the Person opens Ticket.delete |  |  |
| Render Practice Graph In Practice Explorer › An operation lists the operations it invokes | guidance-page | Then Ticket.delete shows an invokes group holding Board.reread |  |  |
| Render Practice Graph In Practice Explorer › An operation lists its metrics, each with its value and its limit | guidance-page | Given the Knowledge Graph app shows checkout-flow's graph with Ticket opened, in a project whose config has a code_measures section |  |  |
| Render Practice Graph In Practice Explorer › An operation lists its metrics, each with its value and its limit | guidance-page | When the Person opens Ticket.delete and its metrics group |  |  |
| Render Practice Graph In Practice Explorer › An operation lists its metrics, each with its value and its limit | guidance-page | Then the metrics group holds the lines of Ticket.delete, 5, with the limit 50 |  |  |
| Render Practice Graph In Practice Explorer › An operation lists its metrics, each with its value and its limit | guidance-page | And the parameters Ticket.delete takes, 1, with the limit 3 |  |  |
| Render Practice Graph In Practice Explorer › Selecting a related node opens the related node alone, in its own file | guidance-page | Given Ticket.delete is selected and ticket.py is open |  |  |
| Render Practice Graph In Practice Explorer › Selecting a related node opens the related node alone, in its own file | guidance-page | When the Person selects Board.reread under Ticket.delete's invokes |  |  |
| Render Practice Graph In Practice Explorer › Selecting a related node opens the related node alone, in its own file | guidance-page | Then board.py opens at Board.reread |  |  |
| Render Practice Graph In Practice Explorer › Selecting a related node opens the related node alone, in its own file | guidance-page | But ticket.py, which holds Ticket.delete, is no longer open |  |  |
| Render Practice Graph In Practice Explorer › The Knowledge Graph app shows the practice trees the session reads: this checkout | guidance-page | Given the guidance page is open on the CDD checkout, whose checkout-flow session reads its Stories and Clean Engineering files | the CDD checkout |  |
| Render Practice Graph In Practice Explorer › The Knowledge Graph app shows the practice trees the session reads: this checkout | guidance-page | When the Person opens the Knowledge Graph app |  |  |
| Render Practice Graph In Practice Explorer › The Knowledge Graph app shows the practice trees the session reads: this checkout | guidance-page | Then the Knowledge Graph app shows the Stories and Clean Engineering practice trees |  |  |
| Render Practice Graph In Practice Explorer › The Knowledge Graph app shows the practice trees the session reads: this checkout | guidance-page | And they are the graph of the CDD checkout, whose class Ticket holds Ticket.activate, Ticket.close and Ticket.delete | the CDD checkout, Ticket.activate, Ticket.close and Ticket.delete |  |
| Render Practice Graph In Practice Explorer › The Knowledge Graph app shows the practice trees the session reads: another project | guidance-page | Given the guidance page is open on another project, whose checkout-flow session reads its Stories and Clean Engineering files | another project |  |
| Render Practice Graph In Practice Explorer › The Knowledge Graph app shows the practice trees the session reads: another project | guidance-page | When the Person opens the Knowledge Graph app |  |  |
| Render Practice Graph In Practice Explorer › The Knowledge Graph app shows the practice trees the session reads: another project | guidance-page | Then the Knowledge Graph app shows the Stories and Clean Engineering practice trees |  |  |
| Render Practice Graph In Practice Explorer › The Knowledge Graph app shows the practice trees the session reads: another project | guidance-page | And they are the graph of another project, whose class Ticket holds Ticket.close and Ticket.delete alone, not the CDD checkout's Ticket | another project, Ticket.close and Ticket.delete alone, not the CDD checkout's Ticket |  |
| Render Practice Graph In Practice Explorer › The Stories tree holds the project's story map | guidance-page | Given the project's .context holds checkout-flow's story map |  |  |
| Render Practice Graph In Practice Explorer › The Stories tree holds the project's story map | guidance-page | And an old story map is left in harness/.context/stories, from before maps moved to the project's .context |  |  |
| Render Practice Graph In Practice Explorer › The Stories tree holds the project's story map | guidance-page | When the Person opens the Knowledge Graph app |  |  |
| Render Practice Graph In Practice Explorer › The Stories tree holds the project's story map | guidance-page | Then the Stories tree holds Delete Ticket, read from .context/story-map.md |  |  |
| Render Practice Graph In Practice Explorer › The Stories tree holds the project's story map | guidance-page | And holds none of the old story map's epics |  |  |
| Render Practice Graph In Practice Explorer › The Stories tree holds a story listed only by its story test in code | guidance-page | Given the session's format filter chooses only the code formats, so of checkout-flow's Stories files the session reads only Delete Ticket's and Restore Ticket's story tests |  |  |
| Render Practice Graph In Practice Explorer › The Stories tree holds a story listed only by its story test in code | guidance-page | When the Person opens the Knowledge Graph app |  |  |
| Render Practice Graph In Practice Explorer › The Stories tree holds a story listed only by its story test in code | guidance-page | Then the Stories tree holds Manage Tickets, Remove Tickets and Delete Ticket, read from the folders the story test sits in under story_tests |  |  |
| Render Practice Graph In Practice Explorer › The Stories tree holds a story listed only by its story test in code | guidance-page | And Delete Ticket holds the scenario its story test holds |  |  |
| Render Practice Graph In Practice Explorer › The Stories tree holds a story listed only by its story test in code | guidance-page | And Restore Ticket, which has a story test but is not on the markdown map yet |  |  |
| Render Practice Graph In Practice Explorer › A story map listed with a code story test keeps every epic of the map | guidance-page | Given checkout-flow's story map holds Manage Tickets and Plan Releases, with Plan Releases' story Cut Release |  |  |
| Render Practice Graph In Practice Explorer › A story map listed with a code story test keeps every epic of the map | guidance-page | And the session reads the story map with Delete Ticket's and Restore Ticket's story tests |  |  |
| Render Practice Graph In Practice Explorer › A story map listed with a code story test keeps every epic of the map | guidance-page | When the Person opens the Knowledge Graph app |  |  |
| Render Practice Graph In Practice Explorer › A story map listed with a code story test keeps every epic of the map | guidance-page | Then the Stories tree holds Manage Tickets and Plan Releases, with Cut Release, read from the story map |  |  |
| Render Practice Graph In Practice Explorer › A story map listed with a code story test keeps every epic of the map | guidance-page | And Delete Ticket is the story map's story, holding the scenario its story test holds |  |  |
| Render Practice Graph In Practice Explorer › A story map listed with a code story test keeps every epic of the map | guidance-page | And Restore Ticket, which only its story test holds, sits under Manage Tickets and Remove Tickets, the folders its story test sits in |  |  |
| Render Practice Graph In Practice Explorer › A story map listed in markdown and drawio is read once, from its markdown | guidance-page | Given the session reads checkout-flow's story map in markdown and in drawio |  |  |
| Render Practice Graph In Practice Explorer › A story map listed in markdown and drawio is read once, from its markdown | guidance-page | When the Person opens the Knowledge Graph app |  |  |
| Render Practice Graph In Practice Explorer › A story map listed in markdown and drawio is read once, from its markdown | guidance-page | Then the Stories tree holds each story once, read from the markdown: when one thing is written in several formats, code is read before markdown and markdown before a diagram |  |  |
| Render Practice Graph In Practice Explorer › The Stories tree holds a story's scenarios listed in markdown | guidance-page | Given the session's format filter chooses only the markdown formats, and the session reads checkout-flow's story map and Delete Ticket's scenarios |  |  |
| Render Practice Graph In Practice Explorer › The Stories tree holds a story's scenarios listed in markdown | guidance-page | When the Person opens the Knowledge Graph app |  |  |
| Render Practice Graph In Practice Explorer › The Stories tree holds a story's scenarios listed in markdown | guidance-page | Then Delete Ticket holds its scenario and its steps from the scenarios file |  |  |
| Render Practice Graph In Practice Explorer › A story listed only by its story map holds its scenarios | guidance-page | Given the session reads only checkout-flow's story map, .context/story-map.md |  |  |
| Render Practice Graph In Practice Explorer › A story listed only by its story map holds its scenarios | guidance-page | But not Delete Ticket's scenarios file under story_tests |  |  |
| Render Practice Graph In Practice Explorer › A story listed only by its story map holds its scenarios | guidance-page | When the Person opens the Knowledge Graph app |  |  |
| Render Practice Graph In Practice Explorer › A story listed only by its story map holds its scenarios | guidance-page | Then Delete Ticket holds its scenario and its steps, read from its scenarios file |  |  |
| Render Practice Graph In Practice Explorer › A story map listed with only markdown chosen holds no scenario only code holds | guidance-page | Given the session's format filter chooses only the markdown formats, and the session reads checkout-flow's story map and Delete Ticket's scenarios |  |  |
| Render Practice Graph In Practice Explorer › A story map listed with only markdown chosen holds no scenario only code holds | guidance-page | When the Person opens the Knowledge Graph app |  |  |
| Render Practice Graph In Practice Explorer › A story map listed with only markdown chosen holds no scenario only code holds | guidance-page | Then Delete Ticket holds the scenario its markdown holds |  |  |
| Render Practice Graph In Practice Explorer › A story map listed with only markdown chosen holds no scenario only code holds | guidance-page | And none of the scenarios only its story tests in code hold |  |  |
| Render Practice Graph In Practice Explorer › A story map listed with only the diagram chosen holds the map alone | guidance-page | Given checkout-flow's story map is drawn in drawio beside its markdown |  |  |
| Render Practice Graph In Practice Explorer › A story map listed with only the diagram chosen holds the map alone | guidance-page | And the session's format filter chooses only the diagram formats, and the session reads the story map's drawio |  |  |
| Render Practice Graph In Practice Explorer › A story map listed with only the diagram chosen holds the map alone | guidance-page | When the Person opens the Knowledge Graph app |  |  |
| Render Practice Graph In Practice Explorer › A story map listed with only the diagram chosen holds the map alone | guidance-page | Then the Stories tree holds Manage Tickets, Remove Tickets and Delete Ticket |  |  |
| Render Practice Graph In Practice Explorer › A story map listed with only the diagram chosen holds the map alone | guidance-page | And holds no scenario |  |  |
| Render Practice Graph In Practice Explorer › A story map listed with code chosen holds its scenarios and its story tests | guidance-page | Given the session's format filter chooses the markdown and code formats, and the session reads checkout-flow's story map, Delete Ticket's scenarios and its story tests in code |  |  |
| Render Practice Graph In Practice Explorer › A story map listed with code chosen holds its scenarios and its story tests | guidance-page | When the Person opens the Knowledge Graph app |  |  |
| Render Practice Graph In Practice Explorer › A story map listed with code chosen holds its scenarios and its story tests | guidance-page | Then Delete Ticket holds the scenario its markdown holds and the scenarios only its story tests in code hold |  |  |
| Link To Other Nodes In Open Practice Explorer › Selecting a step opens its scenarios file at the step's line | guidance-page | Given the Files app shows the Stories tree of checkout-flow's story map and Delete Ticket's scenarios |  |  |
| Link To Other Nodes In Open Practice Explorer › Selecting a step opens its scenarios file at the step's line | guidance-page | When the Person selects the Given step a ticket on the board |  |  |
| Link To Other Nodes In Open Practice Explorer › Selecting a step opens its scenarios file at the step's line | guidance-page | Then the scenarios file opens at the Given's own line |  |  |
| Link To Other Nodes In Open Practice Explorer › Selecting a scenario in a Python story test spans its whole function | guidance-page | Given the Files app shows the Stories tree of Remove Tickets' shared story test |  |  |
| Link To Other Nodes In Open Practice Explorer › Selecting a scenario in a Python story test spans its whole function | guidance-page | When the Person selects the scenario a ticket is deleted |  |  |
| Link To Other Nodes In Open Practice Explorer › Selecting a scenario in a Python story test spans its whole function | guidance-page | Then the shared story test opens at lines 7 to 15, its decorator through the last line of its function |  |  |
| Link To Other Nodes In Open Practice Explorer › Selecting a step in a Python story test spans its whole function | guidance-page | Given the Files app shows the Stories tree of Remove Tickets' shared story test |  |  |
| Link To Other Nodes In Open Practice Explorer › Selecting a step in a Python story test spans its whole function | guidance-page | When the Person selects the Given step a ticket on the board |  |  |
| Link To Other Nodes In Open Practice Explorer › Selecting a step in a Python story test spans its whole function | guidance-page | Then the shared story test opens at lines 9 to 11, the Given's decorator through its function |  |  |
| Link To Other Nodes In Open Practice Explorer › Selecting a scenario opens only its own lines, not the examples module its example comes from | guidance-page | Given the Files app shows the Stories tree of Delete Ticket's story test, whose Then observes CHECKOUT_TICKET from the examples module |  |  |
| Link To Other Nodes In Open Practice Explorer › Selecting a scenario opens only its own lines, not the examples module its example comes from | guidance-page | When the Person selects the scenario a ticket on the board is deleted |  |  |
| Link To Other Nodes In Open Practice Explorer › Selecting a scenario opens only its own lines, not the examples module its example comes from | guidance-page | Then only the story test opens, at lines 7 to 19, its decorator through its Then |  |  |
| Link To Other Nodes In Open Practice Explorer › Selecting a step whose words its scenario's name holds opens only the step's function | guidance-page | Given the Files app shows the Stories tree of Delete Ticket's story test, whose scenario a ticket on the board is deleted holds the words of its Given a ticket on the board |  |  |
| Link To Other Nodes In Open Practice Explorer › Selecting a step whose words its scenario's name holds opens only the step's function | guidance-page | When the Person selects the Given step a ticket on the board |  |  |
| Link To Other Nodes In Open Practice Explorer › Selecting a step whose words its scenario's name holds opens only the step's function | guidance-page | Then only the story test opens, at lines 9 to 11, the Given's decorator through its function |  |  |
| Link To Other Nodes In Open Practice Explorer › Selecting a story in a Python story test spans its scenarios | guidance-page | Given the Files app shows the Stories tree of Remove Tickets' shared story test |  |  |
| Link To Other Nodes In Open Practice Explorer › Selecting a story in a Python story test spans its scenarios | guidance-page | When the Person selects the story Delete Ticket |  |  |
| Link To Other Nodes In Open Practice Explorer › Selecting a story in a Python story test spans its scenarios | guidance-page | Then the shared story test opens at lines 7 to 22, its first scenario through its last |  |  |
| Link To Other Nodes In Open Practice Explorer › A step in a Python story test invokes only the code it tests, never the test's own functions | guidance-page | Given the Files app shows the Stories tree of Delete Ticket's Python shared story test, whose Given calls its seed ticket_on_board, whose When calls Ticket.delete, and whose Then calls the file's own helper ticket_left |  |  |
| Link To Other Nodes In Open Practice Explorer › A step in a Python story test invokes only the code it tests, never the test's own functions | guidance-page | When the Person opens the Given, the When and the Then |  |  |
| Link To Other Nodes In Open Practice Explorer › A step in a Python story test invokes only the code it tests, never the test's own functions | guidance-page | Then the When shows an invokes group holding delete, Ticket's operation in Clean Engineering |  |  |
| Link To Other Nodes In Open Practice Explorer › A step in a Python story test invokes only the code it tests, never the test's own functions | guidance-page | But the Given and the Then show no invokes group, since the seed and the helper are the story test's own code |  |  |
| Link To Other Nodes In Open Practice Explorer › Selecting an operation a step invokes opens just that operation | guidance-page | Given the Files app shows the Stories tree of Delete Ticket's Python shared story test, its When opened to the invokes group holding delete |  |  |
| Link To Other Nodes In Open Practice Explorer › Selecting an operation a step invokes opens just that operation | guidance-page | When the Person selects delete |  |  |
| Link To Other Nodes In Open Practice Explorer › Selecting an operation a step invokes opens just that operation | guidance-page | Then ticket.py opens at lines 8 to 9, delete's own lines |  |  |
| Link To Other Nodes In Open Practice Explorer › Selecting an operation a step invokes opens just that operation | guidance-page | But the shared story test, whose When invokes delete, does not open |  |  |
| Link To Other Nodes In Open Practice Explorer › Selecting an example a step observes opens its definition | guidance-page | Given the Files app shows the Stories tree of Delete Ticket's Python shared story test, whose Then observes CHECKOUT_TICKET, imported from ticket_story_examples.py |  |  |
| Link To Other Nodes In Open Practice Explorer › Selecting an example a step observes opens its definition | guidance-page | When the Person selects CHECKOUT_TICKET in the Then's observes group |  |  |
| Link To Other Nodes In Open Practice Explorer › Selecting an example a step observes opens its definition | guidance-page | Then ticket_story_examples.py opens at line 5, where CHECKOUT_TICKET is defined |  |  |
| Link To Other Nodes In Open Practice Explorer › Selecting an example a step observes opens its definition | guidance-page | But the shared story test, whose Then observes it, does not open |  |  |
| Link To Other Nodes In Open Practice Explorer › A story test's callouts sit on the step that invokes them | guidance-page | Given the Knowledge Graph app shows checkout-flow's graph of Delete Ticket's Python shared story test, whose docstring names the class Ticket |  |  |
| Link To Other Nodes In Open Practice Explorer › A story test's callouts sit on the step that invokes them | guidance-page | When the Person views the shared story test |  |  |
| Link To Other Nodes In Open Practice Explorer › A story test's callouts sit on the step that invokes them | guidance-page | Then the line of the When that calls Ticket.delete carries a callout titled Ticket.delete, the operation it invokes |  |  |
| Link To Other Nodes In Open Practice Explorer › A story test's callouts sit on the step that invokes them | guidance-page | But the Given's line, calling only its seed, and the docstring's line carry none |  |  |
| Link To Other Nodes In Open Practice Explorer › A step in a with-block Python story test invokes the operation its block calls | guidance-page | Given the Files app shows the Stories tree of Archive Ticket's Python story test, whose with when block calls Ticket.delete on an object it holds |  |  |
| Link To Other Nodes In Open Practice Explorer › A step in a with-block Python story test invokes the operation its block calls | guidance-page | When the Person opens the When |  |  |
| Link To Other Nodes In Open Practice Explorer › A step in a with-block Python story test invokes the operation its block calls | guidance-page | Then the When shows an invokes group holding delete |  |  |
| Link To Other Nodes In Open Practice Explorer › A step's invokes are not judged while the session reads no Clean Engineering | guidance-page | Given checkout-flow works with Clean Engineering off, and Archive Ticket's Python story test's with when block calls Ticket.delete |  |  |
| Link To Other Nodes In Open Practice Explorer › A step's invokes are not judged while the session reads no Clean Engineering | guidance-page | When the Person views the story test with the rules the whole working copy breaks |  |  |
| Link To Other Nodes In Open Practice Explorer › A step's invokes are not judged while the session reads no Clean Engineering | guidance-page | Then the When carries no conforms-to-schema finding, since no operation is read for it to invoke |  |  |
| Display Node In Practice Explorer From Explorer Selection › A scenario selected in the Knowledge Graph Explorer is displayed in the Story Explorer | guidance-page | Given the Knowledge Graph Explorer is the parent and the Story Explorer is synced |  |  |
| Display Node In Practice Explorer From Explorer Selection › A scenario selected in the Knowledge Graph Explorer is displayed in the Story Explorer | guidance-page | When the Person selects the scenario Add One Book of Add Book To Cart in the Knowledge Graph Explorer |  |  |
| Display Node In Practice Explorer From Explorer Selection › A scenario selected in the Knowledge Graph Explorer is displayed in the Story Explorer | guidance-page | Then the Story Explorer shows Add One Book selected, open with its steps |  |  |
| Display Node In Practice Explorer From Explorer Selection › A story card selected in the Story Editor is displayed in the Story Explorer and the Content Viewer | guidance-page | Given the Story Editor is the parent, and the Story Explorer and the Content Viewer are synced |  |  |
| Display Node In Practice Explorer From Explorer Selection › A story card selected in the Story Editor is displayed in the Story Explorer and the Content Viewer | guidance-page | When the Person selects the story card Add Book To Cart |  |  |
| Display Node In Practice Explorer From Explorer Selection › A story card selected in the Story Editor is displayed in the Story Explorer and the Content Viewer | guidance-page | Then the Story Explorer shows Add Book To Cart selected, open with its scenarios |  |  |
| Display Node In Practice Explorer From Explorer Selection › A story card selected in the Story Editor is displayed in the Story Explorer and the Content Viewer | guidance-page | And the Content Viewer shows the story map at the line of Add Book To Cart |  |  |
| Display Node In Practice Explorer From Explorer Selection › A story card selected in the Story Editor is displayed in the Story Explorer and the Content Viewer | guidance-page | But no open file request is sent to the chat |  |  |
| Display Node In Practice Explorer From Explorer Selection › A class a step names is displayed in the Class Explorer, not drawn as a box in the Story Explorer | guidance-page | Given the Story Explorer is the parent and the Class Explorer is synced |  |  |
| Display Node In Practice Explorer From Explorer Selection › A class a step names is displayed in the Class Explorer, not drawn as a box in the Story Explorer | guidance-page | And the step the cart holds one book names the class Cart |  |  |
| Display Node In Practice Explorer From Explorer Selection › A class a step names is displayed in the Class Explorer, not drawn as a box in the Story Explorer | guidance-page | When the Person selects Cart in that step in the Story Explorer |  |  |
| Display Node In Practice Explorer From Explorer Selection › A class a step names is displayed in the Class Explorer, not drawn as a box in the Story Explorer | guidance-page | Then the Class Explorer shows the class Cart selected, open with its operations and properties |  |  |
| Display Node In Practice Explorer From Explorer Selection › A class a step names is displayed in the Class Explorer, not drawn as a box in the Story Explorer | guidance-page | But the Story Explorer draws no class box for Cart |  |  |
| Keep Open Nodes On The Pane › A pane remembers the nodes open in it | guidance-page | Given the epic Sell Books is closed in the Knowledge Graph Explorer |  |  |
| Keep Open Nodes On The Pane › A pane remembers the nodes open in it | guidance-page | When the Person opens it |  |  |
| Keep Open Nodes On The Pane › A pane remembers the nodes open in it | guidance-page | And the Person reloads the pane |  |  |
| Keep Open Nodes On The Pane › A pane remembers the nodes open in it | guidance-page | Then Sell Books is still open in the Knowledge Graph Explorer |  |  |
| Keep Open Nodes On The Pane › A pane remembers the nodes open in it | guidance-page | And it stays as it was in the File Explorer |  |  |
| Keep Open Nodes On The Pane › A lane folded in the Story Editor stays folded | guidance-page | Given the epic Sell Books is open in the Story Editor |  |  |
| Keep Open Nodes On The Pane › A lane folded in the Story Editor stays folded | guidance-page | When the Person folds it |  |  |
| Keep Open Nodes On The Pane › A lane folded in the Story Editor stays folded | guidance-page | Then the lane shows folded |  |  |
| Keep Open Nodes On The Pane › A lane folded in the Story Editor stays folded | guidance-page | And a reloaded Story Editor shows it folded |  |  |
| Keep Open Nodes On The Pane › A lane folded in the Story Editor stays folded | guidance-page | But nothing is kept in the page's localStorage |  |  |
| Walk The Increment Tree › The increments are their own view down the increment tree | guidance-page | Given the thin slice holds Increment 3 with the story Add Book To Cart |  |  |
| Walk The Increment Tree › The increments are their own view down the increment tree | guidance-page | And the guidance panel has the Specification stage selected |  |  |
| Walk The Increment Tree › The increments are their own view down the increment tree | guidance-page | When the Person opens the increment view |  |  |
| Walk The Increment Tree › The increments are their own view down the increment tree | guidance-page | Then it shows Increment 3, its stories, and under them their scenarios |  |  |
| Walk The Increment Tree › Scenarios leave the increment tree with the Specification stage | guidance-page | Given the increment view shows Increment 3 with its stories and their scenarios |  |  |
| Walk The Increment Tree › Scenarios leave the increment tree with the Specification stage | guidance-page | When the Person turns the Specification stage off in the guidance panel |  |  |
| Walk The Increment Tree › Scenarios leave the increment tree with the Specification stage | guidance-page | Then the increment view shows Increment 3 and its stories |  |  |
| Walk The Increment Tree › Scenarios leave the increment tree with the Specification stage | guidance-page | But no scenario |  |  |
| Edit Node In Practice Explorer › A node renamed in place is renamed in every pane and format | guidance-page | Given the Knowledge Graph Explorer and the Story Editor show the epic Sell Books of a story map the size of this repository's |  |  |
| Edit Node In Practice Explorer › A node renamed in place is renamed in every pane and format | guidance-page | When the Person renames Sell Books to Sell Books Online on its entry in the Knowledge Graph Explorer |  |  |
| Edit Node In Practice Explorer › A node renamed in place is renamed in every pane and format | guidance-page | Then the Knowledge Graph Explorer shows the epic Sell Books Online within one second of the rename |  |  |
| Edit Node In Practice Explorer › A node renamed in place is renamed in every pane and format | guidance-page | And the Story Editor shows Sell Books Online |  |  |
| Edit Node In Practice Explorer › A node renamed in place is renamed in every pane and format | guidance-page | And the story map and its drawing hold Sell Books Online in place of Sell Books once they are written after the answer |  |  |
| Edit Node In Practice Explorer › A node dragged before a sibling moves there | guidance-page | Given the epic Sell Books holds the stories Add Book To Cart then Gift Wrap A Book |  |  |
| Edit Node In Practice Explorer › A node dragged before a sibling moves there | guidance-page | When the Person drags Gift Wrap A Book before Add Book To Cart in the Knowledge Graph Explorer |  |  |
| Edit Node In Practice Explorer › A node dragged before a sibling moves there | guidance-page | Then every pane lists Gift Wrap A Book first under Sell Books |  |  |
| Edit Node In Practice Explorer › A node dragged before a sibling moves there | guidance-page | And the story map holds Gift Wrap A Book before Add Book To Cart |  |  |
| Edit Node In Practice Explorer › A node dropped on another parent moves under it | guidance-page | Given the epics Sell Books and Ship Books, with Gift Wrap A Book under Sell Books |  |  |
| Edit Node In Practice Explorer › A node dropped on another parent moves under it | guidance-page | When the Person drops Gift Wrap A Book on Ship Books in the Knowledge Graph Explorer |  |  |
| Edit Node In Practice Explorer › A node dropped on another parent moves under it | guidance-page | Then every pane shows Gift Wrap A Book under Ship Books |  |  |
| Edit Node In Practice Explorer › A node dropped on another parent moves under it | guidance-page | But not under Sell Books |  |  |
| Edit Node In Practice Explorer › A node removed goes with every node under it | guidance-page | Given the story Add Book To Cart holds the scenario Add One Book with its steps |  |  |
| Edit Node In Practice Explorer › A node removed goes with every node under it | guidance-page | When the Person removes Add One Book from its entry in the Knowledge Graph Explorer |  |  |
| Edit Node In Practice Explorer › A node removed goes with every node under it | guidance-page | Then no pane shows Add One Book or its steps |  |  |
| Edit Node In Practice Explorer › A node removed goes with every node under it | guidance-page | And the scenarios file of Add Book To Cart no longer holds them |  |  |
| Edit Node In Practice Explorer › An edit to a file changed by hand since it was read goes to the chat as a hand edit | guidance-page | Given the story map was changed by hand since the graph kept its text |  |  |
| Edit Node In Practice Explorer › An edit to a file changed by hand since it was read goes to the chat as a hand edit | guidance-page | When the Person renames the epic Sell Books to Sell Books Online in the Knowledge Graph Explorer |  |  |
| Edit Node In Practice Explorer › An edit to a file changed by hand since it was read goes to the chat as a hand edit | guidance-page | Then the chat that opened the session is told of the hand edit to the story map, with its difference from the kept text |  |  |
| Edit Node In Practice Explorer › An edit to a file changed by hand since it was read goes to the chat as a hand edit | guidance-page | But the story map keeps the hand edit, not overwritten by the rename |  |  |
| Edit Node In Practice Explorer › A write that fails in one format is told to the chat | guidance-page | Given the session keeps the story map active in markdown and drawio |  |  |
| Edit Node In Practice Explorer › A write that fails in one format is told to the chat | guidance-page | But the story map's drawio file cannot be written |  |  |
| Edit Node In Practice Explorer › A write that fails in one format is told to the chat | guidance-page | When the Person renames the epic Sell Books to Sell Books Online in the Knowledge Graph Explorer |  |  |
| Edit Node In Practice Explorer › A write that fails in one format is told to the chat | guidance-page | Then the chat is told the rename, the drawio format, the file and the error |  |  |
| Edit Node In Practice Explorer › A write that fails in one format is told to the chat | guidance-page | And the panes and the story map's markdown show Sell Books Online |  |  |
| Edit Stories Graph In Practice Explorer › A scenario renamed in the Story Explorer is renamed in its scenarios file | guidance-page | Given the Story Explorer shows the story Add Book To Cart with the scenario Add One Book |  |  |
| Edit Stories Graph In Practice Explorer › A scenario renamed in the Story Explorer is renamed in its scenarios file | guidance-page | When the Person renames Add One Book to Add A Single Book |  |  |
| Edit Stories Graph In Practice Explorer › A scenario renamed in the Story Explorer is renamed in its scenarios file | guidance-page | Then the Story Explorer shows Add A Single Book under Add Book To Cart |  |  |
| Edit Stories Graph In Practice Explorer › A scenario renamed in the Story Explorer is renamed in its scenarios file | guidance-page | And the scenarios file of Add Book To Cart heads the scenario Add A Single Book |  |  |
| Edit Stories Graph In Practice Explorer › A step added to a scenario is written after its last step | guidance-page | Given the scenario Add One Book ends with the Then the cart holds one book |  |  |
| Edit Stories Graph In Practice Explorer › A step added to a scenario is written after its last step | guidance-page | When the Person adds the step And the cart total is the book's price to Add One Book |  |  |
| Edit Stories Graph In Practice Explorer › A step added to a scenario is written after its last step | guidance-page | Then the Story Explorer shows the new step after the cart holds one book |  |  |
| Edit Stories Graph In Practice Explorer › A step added to a scenario is written after its last step | guidance-page | And the scenarios file holds it as the scenario's last step |  |  |
| Edit Stories Graph In Practice Explorer › A step's keyword changed in the Story Explorer is changed in its file | guidance-page | Given the scenario Add One Book holds the step And the cart total is the book's price |  |  |
| Edit Stories Graph In Practice Explorer › A step's keyword changed in the Story Explorer is changed in its file | guidance-page | When the Person changes that step's keyword to But |  |  |
| Edit Stories Graph In Practice Explorer › A step's keyword changed in the Story Explorer is changed in its file | guidance-page | Then the Story Explorer and the scenarios file show the step as But the cart total is the book's price |  |  |
| Edit Stories Graph In Practice Explorer › An example's field edited in the Story Explorer is changed in its table | guidance-page | Given the story Add Book To Cart has the example one paperback with the price 12.99 |  |  |
| Edit Stories Graph In Practice Explorer › An example's field edited in the Story Explorer is changed in its table | guidance-page | When the Person changes the price of one paperback to 14.99 |  |  |
| Edit Stories Graph In Practice Explorer › An example's field edited in the Story Explorer is changed in its table | guidance-page | Then the Story Explorer shows one paperback at 14.99 |  |  |
| Edit Stories Graph In Practice Explorer › An example's field edited in the Story Explorer is changed in its table | guidance-page | And the examples table of Add Book To Cart holds 14.99 for it |  |  |
| Edit Stories Graph In Practice Explorer › A keyword of the other kind is refused | guidance-page | Given the scenario Add One Book holds the chained line And the cart total is the book's price |  |  |
| Edit Stories Graph In Practice Explorer › A keyword of the other kind is refused | guidance-page | When the Person changes that line's keyword to When |  |  |
| Edit Stories Graph In Practice Explorer › A keyword of the other kind is refused | guidance-page | Then the Story Explorer says the edit is refused because that line takes And or But, not When |  |  |
| Edit Stories Graph In Practice Explorer › A keyword of the other kind is refused | guidance-page | But the scenarios file still holds And the cart total is the book's price |  |  |
| Edit Stories Graph In Practice Explorer › An edit of a scenario gone since the Story Explorer read it is refused | guidance-page | Given the Story Explorer shows the scenario Add One Book |  |  |
| Edit Stories Graph In Practice Explorer › An edit of a scenario gone since the Story Explorer read it is refused | guidance-page | But Add One Book was removed from the scenarios file since the Story Explorer read it |  |  |
| Edit Stories Graph In Practice Explorer › An edit of a scenario gone since the Story Explorer read it is refused | guidance-page | When the Person renames Add One Book to Add A Single Book |  |  |
| Edit Stories Graph In Practice Explorer › An edit of a scenario gone since the Story Explorer read it is refused | guidance-page | Then the Story Explorer says no scenario is at the path of Add One Book |  |  |
| Edit Stories Graph In Practice Explorer › An edit of a scenario gone since the Story Explorer read it is refused | guidance-page | But no scenario Add A Single Book is written |  |  |
| Edit Story Map In Practice Explorer › A story card renamed is renamed in the story map and its scenarios file | guidance-page | Given the Story Editor shows the story card Add Book To Cart under the epic Sell Books |  |  |
| Edit Story Map In Practice Explorer › A story card renamed is renamed in the story map and its scenarios file | guidance-page | When the Person renames the card Add A Book To The Cart |  |  |
| Edit Story Map In Practice Explorer › A story card renamed is renamed in the story map and its scenarios file | guidance-page | Then the card shows Add A Book To The Cart as the rename answers |  |  |
| Edit Story Map In Practice Explorer › A story card renamed is renamed in the story map and its scenarios file | guidance-page | And the story map and the story's scenarios file hold the new name |  |  |
| Edit Story Map In Practice Explorer › A story card's actor changed is changed on the map | guidance-page | Given the story card Add Book To Cart has the actor Person |  |  |
| Edit Story Map In Practice Explorer › A story card's actor changed is changed on the map | guidance-page | When the Person changes the card's actor to Customer |  |  |
| Edit Story Map In Practice Explorer › A story card's actor changed is changed on the map | guidance-page | Then the card shows the actor Customer |  |  |
| Edit Story Map In Practice Explorer › A story card's actor changed is changed on the map | guidance-page | And the story map writes Add Book To Cart with the actor Customer |  |  |
| Edit Story Map In Practice Explorer › A story added to an epic's lane is added to the map | guidance-page | Given the Story Editor shows the epic Sell Books with the story Add Book To Cart |  |  |
| Edit Story Map In Practice Explorer › A story added to an epic's lane is added to the map | guidance-page | When the Person adds the story Gift Wrap A Book with the actor Customer to the lane of Sell Books |  |  |
| Edit Story Map In Practice Explorer › A story added to an epic's lane is added to the map | guidance-page | Then the lane of Sell Books shows the card Gift Wrap A Book after Add Book To Cart |  |  |
| Edit Story Map In Practice Explorer › A story added to an epic's lane is added to the map | guidance-page | And the story map holds Gift Wrap A Book under Sell Books |  |  |
| Edit Story Map In Practice Explorer › An epic moved under another epic is moved on the map | guidance-page | Given the Story Editor shows the epics Sell Books and Wrap Gifts |  |  |
| Edit Story Map In Practice Explorer › An epic moved under another epic is moved on the map | guidance-page | When the Person moves Wrap Gifts under Sell Books |  |  |
| Edit Story Map In Practice Explorer › An epic moved under another epic is moved on the map | guidance-page | Then the Story Editor shows Wrap Gifts as a sub-epic of Sell Books, with its stories |  |  |
| Edit Story Map In Practice Explorer › An epic moved under another epic is moved on the map | guidance-page | And the story map holds Wrap Gifts under Sell Books |  |  |
| Edit Story Map In Practice Explorer › A story renamed to the name of another story on the map is refused | guidance-page | Given the story map holds the stories Add Book To Cart and Gift Wrap A Book |  |  |
| Edit Story Map In Practice Explorer › A story renamed to the name of another story on the map is refused | guidance-page | When the Person renames the card Gift Wrap A Book to Add Book To Cart |  |  |
| Edit Story Map In Practice Explorer › A story renamed to the name of another story on the map is refused | guidance-page | Then the Story Editor says the rename is refused because another story on the map is called Add Book To Cart |  |  |
| Edit Story Map In Practice Explorer › A story renamed to the name of another story on the map is refused | guidance-page | But the card and the story map keep Gift Wrap A Book |  |  |
| Edit Story Map In Practice Explorer › An epic moved under its own sub-epic is refused | guidance-page | Given the epic Sell Books holds the sub-epic Wrap Gifts |  |  |
| Edit Story Map In Practice Explorer › An epic moved under its own sub-epic is refused | guidance-page | When the Person moves Sell Books under Wrap Gifts |  |  |
| Edit Story Map In Practice Explorer › An epic moved under its own sub-epic is refused | guidance-page | Then the Story Editor says the move is refused because Wrap Gifts is under Sell Books |  |  |
| Edit Story Map In Practice Explorer › An epic moved under its own sub-epic is refused | guidance-page | But the story map keeps Wrap Gifts under Sell Books |  |  |
| Edit DDD Node In Practice Explorer › An aggregate added to a bounded context is written in the domain model | guidance-page | Given the Knowledge Graph Explorer shows the bounded context Sales with the aggregate Order |  |  |
| Edit DDD Node In Practice Explorer › An aggregate added to a bounded context is written in the domain model | guidance-page | When the Person adds the aggregate Cart to Sales |  |  |
| Edit DDD Node In Practice Explorer › An aggregate added to a bounded context is written in the domain model | guidance-page | Then the Knowledge Graph Explorer shows Cart under Sales |  |  |
| Edit DDD Node In Practice Explorer › An aggregate added to a bounded context is written in the domain model | guidance-page | And the domain model holds Cart in Sales |  |  |
| Edit DDD Node In Practice Explorer › An aggregate's description edited is written in the domain model | guidance-page | Given the aggregate Cart in Sales has no description |  |  |
| Edit DDD Node In Practice Explorer › An aggregate's description edited is written in the domain model | guidance-page | When the Person describes Cart as the books a customer means to buy |  |  |
| Edit DDD Node In Practice Explorer › An aggregate's description edited is written in the domain model | guidance-page | Then the Knowledge Graph Explorer and the domain model show Cart described as the books a customer means to buy |  |  |
| Edit DDD Node In Practice Explorer › A member added to a domain class is written in its class | guidance-page | Given the aggregate Cart has the root entity Cart with no operation |  |  |
| Edit DDD Node In Practice Explorer › A member added to a domain class is written in its class | guidance-page | When the Person adds the member add book(book: Book): Cart to the entity Cart |  |  |
| Edit DDD Node In Practice Explorer › A member added to a domain class is written in its class | guidance-page | Then the Knowledge Graph Explorer shows add book under the entity Cart |  |  |
| Edit DDD Node In Practice Explorer › A member added to a domain class is written in its class | guidance-page | And the domain model lists add book(book: Book): Cart among the entity's members |  |  |
| Edit UX Node In Practice Explorer › A region added to a screen is written in the UX map | guidance-page | Given the Knowledge Graph Explorer shows the screen Cart with no region |  |  |
| Edit UX Node In Practice Explorer › A region added to a screen is written in the UX map | guidance-page | When the Person adds the region Cart Lines to Cart |  |  |
| Edit UX Node In Practice Explorer › A region added to a screen is written in the UX map | guidance-page | Then the Knowledge Graph Explorer shows Cart Lines under Cart |  |  |
| Edit UX Node In Practice Explorer › A region added to a screen is written in the UX map | guidance-page | And the UX map holds Cart Lines in the screen Cart |  |  |
| Edit UX Node In Practice Explorer › A control added to a region is written in the UX map | guidance-page | Given the screen Cart holds the region Cart Lines with no control |  |  |
| Edit UX Node In Practice Explorer › A control added to a region is written in the UX map | guidance-page | When the Person adds the button Remove Line to Cart Lines |  |  |
| Edit UX Node In Practice Explorer › A control added to a region is written in the UX map | guidance-page | Then the Knowledge Graph Explorer shows the button Remove Line under Cart Lines |  |  |
| Edit UX Node In Practice Explorer › A control added to a region is written in the UX map | guidance-page | And the UX map holds Remove Line as a button of Cart Lines |  |  |
| Edit UX Node In Practice Explorer › A screen renamed is renamed in the UX map | guidance-page | Given the UX map holds the screen Cart |  |  |
| Edit UX Node In Practice Explorer › A screen renamed is renamed in the UX map | guidance-page | When the Person renames Cart to Shopping Cart |  |  |
| Edit UX Node In Practice Explorer › A screen renamed is renamed in the UX map | guidance-page | Then the Knowledge Graph Explorer and the UX map show the screen Shopping Cart with its regions |  |  |
| Edit Clean Engineering Graph In Practice Explorer › An operation added to a class box is written in the class model | guidance-page | Given the Class Explorer shows the class Cart with the operation total(): Money |  |  |
| Edit Clean Engineering Graph In Practice Explorer › An operation added to a class box is written in the class model | guidance-page | When the Person adds the operation add book(book: Book): Cart to Cart |  |  |
| Edit Clean Engineering Graph In Practice Explorer › An operation added to a class box is written in the class model | guidance-page | Then the box of Cart lists add book(book: Book): Cart after total(): Money |  |  |
| Edit Clean Engineering Graph In Practice Explorer › An operation added to a class box is written in the class model | guidance-page | And the class model lists it among the members of Cart |  |  |
| Edit Clean Engineering Graph In Practice Explorer › A member renamed in a class box is renamed in the class model | guidance-page | Given the class Cart holds the operation total(): Money |  |  |
| Edit Clean Engineering Graph In Practice Explorer › A member renamed in a class box is renamed in the class model | guidance-page | When the Person renames total to sum |  |  |
| Edit Clean Engineering Graph In Practice Explorer › A member renamed in a class box is renamed in the class model | guidance-page | Then the box of Cart and the class model show sum(): Money |  |  |
| Edit Clean Engineering Graph In Practice Explorer › A member renamed in a class box is renamed in the class model | guidance-page | But no total |  |  |
| Edit Clean Engineering Graph In Practice Explorer › A class added after another is written after it in its module | guidance-page | Given the module checkout holds the class Cart |  |  |
| Edit Clean Engineering Graph In Practice Explorer › A class added after another is written after it in its module | guidance-page | When the Person adds the class Till after Cart |  |  |
| Edit Clean Engineering Graph In Practice Explorer › A class added after another is written after it in its module | guidance-page | Then the Class Explorer shows the box of Till after Cart in checkout |  |  |
| Edit Clean Engineering Graph In Practice Explorer › A class added after another is written after it in its module | guidance-page | And the class model holds Till after Cart |  |  |
| Edit Clean Engineering Graph In Practice Explorer › A module's dependencies set are written in the class model | guidance-page | Given the module checkout depends on no module |  |  |
| Edit Clean Engineering Graph In Practice Explorer › A module's dependencies set are written in the class model | guidance-page | When the Person sets checkout to depend on catalogue |  |  |
| Edit Clean Engineering Graph In Practice Explorer › A module's dependencies set are written in the class model | guidance-page | Then the Class Explorer and the class model show checkout depending on catalogue |  |  |
| Edit Clean Engineering Graph In Practice Explorer › A member renamed after it left its class is refused | guidance-page | Given the Class Explorer shows the operation total(): Money in the box of Cart |  |  |
| Edit Clean Engineering Graph In Practice Explorer › A member renamed after it left its class is refused | guidance-page | But total was removed from Cart since the Class Explorer read it |  |  |
| Edit Clean Engineering Graph In Practice Explorer › A member renamed after it left its class is refused | guidance-page | When the Person renames total to sum |  |  |
| Edit Clean Engineering Graph In Practice Explorer › A member renamed after it left its class is refused | guidance-page | Then the Class Explorer says the rename is refused because Cart holds no member total |  |  |
| Edit Clean Engineering Graph In Practice Explorer › A member renamed after it left its class is refused | guidance-page | But the class model holds no sum |  |  |
| Edit BDD Node In Practice Explorer › A context added to a describe is written in the spec | guidance-page | Given the Knowledge Graph Explorer shows the describe Cart of the spec cart_spec.py, with no context |  |  |
| Edit BDD Node In Practice Explorer › A context added to a describe is written in the spec | guidance-page | When the Person adds the context with one book to Cart |  |  |
| Edit BDD Node In Practice Explorer › A context added to a describe is written in the spec | guidance-page | Then the Knowledge Graph Explorer shows with one book under Cart |  |  |
| Edit BDD Node In Practice Explorer › A context added to a describe is written in the spec | guidance-page | And cart_spec.py holds the context with one book inside the describe Cart |  |  |
| Edit BDD Node In Practice Explorer › An observation added to a context is written in the spec | guidance-page | Given the describe Cart holds the context with one book with no observation |  |  |
| Edit BDD Node In Practice Explorer › An observation added to a context is written in the spec | guidance-page | When the Person adds the observation should total the book's price to with one book |  |  |
| Edit BDD Node In Practice Explorer › An observation added to a context is written in the spec | guidance-page | Then the Knowledge Graph Explorer shows should total the book's price under with one book |  |  |
| Edit BDD Node In Practice Explorer › An observation added to a context is written in the spec | guidance-page | And cart_spec.py holds that it inside the context |  |  |
| Edit BDD Node In Practice Explorer › An observation renamed keeps its body | guidance-page | Given the context with one book holds the observation should total the book's price, whose body checks the total |  |  |
| Edit BDD Node In Practice Explorer › An observation renamed keeps its body | guidance-page | When the Person renames it should total the price of the book |  |  |
| Edit BDD Node In Practice Explorer › An observation renamed keeps its body | guidance-page | Then cart_spec.py names the it should total the price of the book |  |  |
| Edit BDD Node In Practice Explorer › An observation renamed keeps its body | guidance-page | And its body is as it was |  |  |
| Add An Allowed Child To A Node › Add Child To offers only the child types the schema allows | guidance-page | Given the Knowledge Graph shows the epic Sell Books |  |  |
| Add An Allowed Child To A Node › Add Child To offers only the child types the schema allows | guidance-page | When the Person opens Add Child To on the epic's entry in the hierarchy |  |  |
| Add An Allowed Child To A Node › Add Child To offers only the child types the schema allows | guidance-page | Then it offers Sub Epic and Story |  |  |
| Add An Allowed Child To A Node › Add Child To offers only the child types the schema allows | guidance-page | But nothing else |  |  |
| Add An Allowed Child To A Node › A child added goes through the practice's own operation | guidance-page | Given the Knowledge Graph shows the epic Sell Books |  |  |
| Add An Allowed Child To A Node › A child added goes through the practice's own operation | guidance-page | When the Person adds the story Gift Wrap A Book under it |  |  |
| Add An Allowed Child To A Node › A child added goes through the practice's own operation | guidance-page | Then the epic holds Gift Wrap A Book, in the graph and in the story map |  |  |
| Add An Allowed Child To A Node › A child added goes through the practice's own operation | guidance-page | And every pane shows it |  |  |
| Add An Allowed Child To A Node › A type the schema does not allow is refused | guidance-page | Given the step the cart holds one book |  |  |
| Add An Allowed Child To A Node › A type the schema does not allow is refused | guidance-page | When an add of a story under the step is asked for |  |  |
| Add An Allowed Child To A Node › A type the schema does not allow is refused | guidance-page | Then the add is refused, naming the step, the story type and the types a step allows |  |  |
| Add An Allowed Child To A Node › A type the schema does not allow is refused | guidance-page | But nothing is added |  |  |
| Add An Allowed Child To A Node › The Story Explorer adds and removes through the same operations | guidance-page | Given the Story Explorer shows the story Add Book To Cart with the scenario Add One Book |  |  |
| Add An Allowed Child To A Node › The Story Explorer adds and removes through the same operations | guidance-page | When the Person adds the scenario Add Two Books and removes the scenario Add One Book |  |  |
| Add An Allowed Child To A Node › The Story Explorer adds and removes through the same operations | guidance-page | Then the story holds Add Two Books and not Add One Book, in every pane and in its scenarios file |  |  |
| Edit A Node's Allowed Properties › A property the schema allows is saved through the practice's operation | guidance-page | Given the Knowledge Graph shows the story Add Book To Cart |  |  |
| Edit A Node's Allowed Properties › A property the schema allows is saved through the practice's operation | guidance-page | When the Person changes its actor to Customer in the detail view |  |  |
| Edit A Node's Allowed Properties › A property the schema allows is saved through the practice's operation | guidance-page | Then the story's actor is Customer in the graph, the story map and its scenarios file |  |  |
| Edit A Node's Allowed Properties › A property no operation changes shows read-only | guidance-page | Given the Knowledge Graph shows the story Add Book To Cart, whose kind no operation changes |  |  |
| Edit A Node's Allowed Properties › A property no operation changes shows read-only | guidance-page | When the Person opens the story's detail view |  |  |
| Edit A Node's Allowed Properties › A property no operation changes shows read-only | guidance-page | Then the kind shows read-only |  |  |
| Edit A Node's Allowed Properties › A property no operation changes shows read-only | guidance-page | And the actor shows editable |  |  |
| Open Any Edge In Place › Every edge of the node on a line opens in place | guidance-page | Given the story Add Book To Cart is written on its line of .context/story-map.md |  |  |
| Open Any Edge In Place › Every edge of the node on a line opens in place | guidance-page | And the story has scenarios in add_book_to_cart_story.test.md, is realized by Cart.add, and is shown on the Cart screen |  |  |
| Open Any Edge In Place › Every edge of the node on a line opens in place | guidance-page | When the Person opens .context/story-map.md in the Content Viewer |  |  |
| Open Any Edge In Place › Every edge of the node on a line opens in place | guidance-page | Then the story's line carries callouts for its scenarios, Cart.add and the Cart screen |  |  |
| Open Any Edge In Place › Every edge of the node on a line opens in place | guidance-page | And each opens the node's lines in place under the line |  |  |
| Open Any Edge In Place › A relationship the graph's filter leaves out opens nothing | guidance-page | Given the graph's filter leaves out the realized by relationship |  |  |
| Open Any Edge In Place › A relationship the graph's filter leaves out opens nothing | guidance-page | When the Content Viewer reads .context/story-map.md again |  |  |
| Open Any Edge In Place › A relationship the graph's filter leaves out opens nothing | guidance-page | Then the story's line carries callouts for its scenarios and the Cart screen |  |  |
| Open Any Edge In Place › A relationship the graph's filter leaves out opens nothing | guidance-page | But none for Cart.add |  |  |
| Follow A Callout Across Practices › Following a callout selects its node for every pane | guidance-page | Given the Content Viewer is the parent pane |  |  |
| Follow A Callout Across Practices › Following a callout selects its node for every pane | guidance-page | And the line of the story Add Book To Cart carries a callout for Cart.add |  |  |
| Follow A Callout Across Practices › Following a callout selects its node for every pane | guidance-page | And the Class Explorer follows the parent |  |  |
| Follow A Callout Across Practices › Following a callout selects its node for every pane | guidance-page | When the Person follows the callout |  |  |
| Follow A Callout Across Practices › Following a callout selects its node for every pane | guidance-page | Then cart.py opens beside the story map at Cart.add |  |  |
| Follow A Callout Across Practices › Following a callout selects its node for every pane | guidance-page | And the Class Explorer selects Cart.add |  |  |
| See Edge Callouts Beside Node Content › Label each edge of a node beside its line | guidance-page | Given the story Add Book To Cart is written on its line of .context/story-map.md |  |  |
| See Edge Callouts Beside Node Content › Label each edge of a node beside its line | guidance-page | And the story has scenarios in add_book_to_cart_story.test.md, is realized by the operation Cart.add, and is shown on the Cart screen |  |  |
| See Edge Callouts Beside Node Content › Label each edge of a node beside its line | guidance-page | When the Person opens .context/story-map.md in the Content Viewer |  |  |
| See Edge Callouts Beside Node Content › Label each edge of a node beside its line | guidance-page | Then the story's line carries a mark beside it, its node callouts closed |  |  |
| See Edge Callouts Beside Node Content › Label each edge of a node beside its line | guidance-page | And the labels after the line name each edge by its kind and the node it reaches: scenarios Add Book To Cart, realized by Cart.add, shown on Cart |  |  |
| See Edge Callouts Beside Node Content › Say beside the line what an edge names that is not there | guidance-page | Given the story Add Book To Cart is written on its line of .context/story-map.md |  |  |
| See Edge Callouts Beside Node Content › Say beside the line what an edge names that is not there | guidance-page | And the story is realized by the operation Cart.remove, which no file holds |  |  |
| See Edge Callouts Beside Node Content › Say beside the line what an edge names that is not there | guidance-page | When the Person opens .context/story-map.md in the Content Viewer |  |  |
| See Edge Callouts Beside Node Content › Say beside the line what an edge names that is not there | guidance-page | Then the story's line carries a node callout labelled realized by Cart.remove |  |  |
| See Edge Callouts Beside Node Content › Say beside the line what an edge names that is not there | guidance-page | And it says Cart.remove is not there, in place of the operation's lines |  |  |
| See Edge Callouts Beside Node Content › A node with no edges carries no callout | guidance-page | Given the story Browse Books is written on its line of .context/story-map.md |  |  |
| See Edge Callouts Beside Node Content › A node with no edges carries no callout | guidance-page | But it has no scenarios, realizes nothing and is shown on no screen |  |  |
| See Edge Callouts Beside Node Content › A node with no edges carries no callout | guidance-page | When the Person opens .context/story-map.md in the Content Viewer |  |  |
| See Edge Callouts Beside Node Content › A node with no edges carries no callout | guidance-page | Then the line of Browse Books carries no mark and no label |  |  |
| See Stories And Classes Beside Content › The callouts beside a line name the stories and classes its node reaches: a class beside a story | guidance-page | Given the story Add Book To Cart is written on its line of .context/story-map.md | the story Add Book To Cart, .context/story-map.md |  |
| See Stories And Classes Beside Content › The callouts beside a line name the stories and classes its node reaches: a class beside a story | guidance-page | And the story Add Book To Cart reaches the operation Cart.add of the class Cart by its realized by edge | the story Add Book To Cart, the operation Cart.add of the class Cart, realized by |  |
| See Stories And Classes Beside Content › The callouts beside a line name the stories and classes its node reaches: a class beside a story | guidance-page | When the Person opens .context/story-map.md in the Content Viewer | .context/story-map.md |  |
| See Stories And Classes Beside Content › The callouts beside a line name the stories and classes its node reaches: a class beside a story | guidance-page | Then the line of the story Add Book To Cart carries a node callout labelled realized by the operation Cart.add of the class Cart | the story Add Book To Cart, realized by, the operation Cart.add of the class Cart |  |
| See Stories And Classes Beside Content › The callouts beside a line name the stories and classes its node reaches: a class beside a story | guidance-page | And the callout holds the lines of the operation Cart.add of the class Cart as cart.py holds them now | the operation Cart.add of the class Cart, cart.py |  |
| See Stories And Classes Beside Content › The callouts beside a line name the stories and classes its node reaches: a class beside a step | guidance-page | Given the step the Person adds a book to the cart, which links the term Cart is written on its line of add_book_to_cart_story.test.md | the step the Person adds a book to the cart, which links the term Cart, add_book_to_cart_story.test.md |  |
| See Stories And Classes Beside Content › The callouts beside a line name the stories and classes its node reaches: a class beside a step | guidance-page | And the step the Person adds a book to the cart, which links the term Cart reaches the class Cart by its links edge | the step the Person adds a book to the cart, which links the term Cart, the class Cart, links |  |
| See Stories And Classes Beside Content › The callouts beside a line name the stories and classes its node reaches: a class beside a step | guidance-page | When the Person opens add_book_to_cart_story.test.md in the Content Viewer | add_book_to_cart_story.test.md |  |
| See Stories And Classes Beside Content › The callouts beside a line name the stories and classes its node reaches: a class beside a step | guidance-page | Then the line of the step the Person adds a book to the cart, which links the term Cart carries a node callout labelled links the class Cart | the step the Person adds a book to the cart, which links the term Cart, links, the class Cart |  |
| See Stories And Classes Beside Content › The callouts beside a line name the stories and classes its node reaches: a class beside a step | guidance-page | And the callout holds the lines of the class Cart as the heading Cart of class-model.md holds them now | the class Cart, the heading Cart of class-model.md |  |
| See Stories And Classes Beside Content › The callouts beside a line name the stories and classes its node reaches: an operation beside a code step | guidance-page | Given the When that deletes the ticket is written on its line of Delete Ticket's Python shared story test | the When that deletes the ticket, Delete Ticket's Python shared story test |  |
| See Stories And Classes Beside Content › The callouts beside a line name the stories and classes its node reaches: an operation beside a code step | guidance-page | And the When that deletes the ticket reaches the operation Ticket.delete of the class Ticket by its invokes edge | the When that deletes the ticket, the operation Ticket.delete of the class Ticket, invokes |  |
| See Stories And Classes Beside Content › The callouts beside a line name the stories and classes its node reaches: an operation beside a code step | guidance-page | When the Person opens Delete Ticket's Python shared story test in the Content Viewer | Delete Ticket's Python shared story test |  |
| See Stories And Classes Beside Content › The callouts beside a line name the stories and classes its node reaches: an operation beside a code step | guidance-page | Then the line of the When that deletes the ticket carries a node callout labelled invokes the operation Ticket.delete of the class Ticket | the When that deletes the ticket, invokes, the operation Ticket.delete of the class Ticket |  |
| See Stories And Classes Beside Content › The callouts beside a line name the stories and classes its node reaches: an operation beside a code step | guidance-page | And the callout holds the lines of the operation Ticket.delete of the class Ticket as space/kanban/ticket.py holds them now | the operation Ticket.delete of the class Ticket, space/kanban/ticket.py |  |
| See Stories And Classes Beside Content › The callouts beside a line name the stories and classes its node reaches: a story beside a screen | guidance-page | Given the screen Cart is written on its line of the UX map | the screen Cart, the UX map |  |
| See Stories And Classes Beside Content › The callouts beside a line name the stories and classes its node reaches: a story beside a screen | guidance-page | And the screen Cart reaches the story Add Book To Cart by its shows edge | the screen Cart, the story Add Book To Cart, shows |  |
| See Stories And Classes Beside Content › The callouts beside a line name the stories and classes its node reaches: a story beside a screen | guidance-page | When the Person opens the UX map in the Content Viewer | the UX map |  |
| See Stories And Classes Beside Content › The callouts beside a line name the stories and classes its node reaches: a story beside a screen | guidance-page | Then the line of the screen Cart carries a node callout labelled shows the story Add Book To Cart | the screen Cart, shows, the story Add Book To Cart |  |
| See Stories And Classes Beside Content › The callouts beside a line name the stories and classes its node reaches: a story beside a screen | guidance-page | And the callout holds the lines of the story Add Book To Cart as .context/story-map.md holds them now | the story Add Book To Cart, .context/story-map.md |  |
