Description:
1. Group size is capped at 500 members; beyond that show "Group is full"
2. Note: this is a P1 risk, to be handled in the S1 iteration
3. Rule: pagination starts from page 1/3
4. Rule: takes effect daily from 10/30
5. Rule: hidden when the asset is a UI element
8. Rule: raise the cap 2 times
9. Rule: applies on 5G networks
10. Rule: {N}/{M} attempts left
1. The button lights up after a phone number is entered
2. On tap, check in order:
   a. 1-Format check: whether the number matches the selected country's numbering rules
      i. Invalid: inline error "Invalid phone number"
      i. Valid: go to the next check
3. ≥ 5 times within 1 hour: block, cool down for 24 hours, show "Too many attempts. Try again in {minutes} minutes"
4. Note: consistent with mainstream instant messaging products
11. "{nickname} unsent a message"; Apple and Google sign-in are not affected
12. Tapping a quote block jumps to the original message and highlights it
1. Rule: when 9/30 images are selected, the count shows on the send button
2. Rule: the campaign ends at 10/30 23:59
3. Rule: upload progress shows as 30/60
4. Rule: the hit area matches the previous button
5. Note: batch unsend is planned for the Q2 iteration
8. Rule: hidden when the signature is signal
9. Rule: playback speed options 1.5x and 2x
11. Rule: group size cap is 2 000 members
12. Rule: supports Sign in with Apple and Google sign-in
13. Rule: visible to users at level G2 and above
14. Rule: available for membership tier B1
15. Rule: tapping "OK" closes the dialog
16. Rule: red packets expire after 24 hours; unread chats show a red dot
17. Rule: the toggle is grayed out while offline
18. Rule: file size up to 2 GB; the summary shows at most 2 lines
19. The export includes AI2, pay-04 and AGE12 as labels.

## Role view summary
| A member sees a confirmation (per Q2 recommendation). |

## Invite members

### 1 Invite dialog
1. The owner can open the invite dialog.
2. The owner can invite members.
3. Tapping the row selects the member.
   1. This nested item does not count toward the card limit.
4. Tapping it again deselects the member.
5. Confirming sends the invite.
6. Closing after confirmation returns to the list.
7. Closing before confirmation clears the selection.
8. Closing after a failure keeps the selection.

### 2 Invite status
1. Pending invites can be viewed in the list.
2. Selecting an invite opens its details.
3. Sending an invite adds it to the list.
4. Canceling an invite removes it.
5. An accepted invite displays its status.
6. An expired invite displays its status.
7. A declined invite displays its status.
8. A failed send can be retried.
9. Tapping Back returns to the list.

## Risks
- Duplicate notifications | blocks launch | Q1
- Delivery receipts provide evidence that two alerts reached the same user.
