# Files app: double 'pick the chat' toast; 'not told' toast fades

From the review of card c1448dedb9c6 (9b089e402). (1) With no chat chosen, a send or comment fails with 'Pick the chat to send to in the chat list first.' and tellChat then shows 'The chat was not told: Pick the chat...', the same words twice (file-comments-actions.ts:69,99,107; files-notices.ts tellChat ~48). Skip the second toast when the failure is already NO_CHAT_CHOSEN. (2) The 'not told' toast fades after 8 s while the failure stays in the band; consider showing 'not told' on the failure itself.
