# Guidance panel card still says Fix goes to the opening chat

From card 327a0824dc2a: space/guidance_panel/.context/module-context.md line 47, the 'Failures and Fix' paragraph, still says Fix sends to 'the chat that opened the page'; the code sends through fixSending.send to the chat chosen for messages. Prose only. Also FilesPage still opens a published board through ChatClientGenerated.send('submit') (files-page.ts:530), not a failure, so outside FixSending.tell_failure.
