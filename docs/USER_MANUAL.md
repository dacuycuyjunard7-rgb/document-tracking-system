# DocTrack User Manual (Lab 63)

## Signing in
Open the site and sign in with the username and password your administrator gave you. There is no public
sign-up. After 5 wrong passwords an account locks for 15 minutes (an administrator can unlock it sooner).

## Roles
| Role | What you can do |
|---|---|
| Administrator | Everything, including users, roles, departments, employees, approval levels |
| Document Clerk | Register, route, release, complete and archive documents; manage senders, receivers, document types; reports |
| Sender | Register documents for yourself |
| Receiver / Office Staff | See and receive documents routed to your office; route/review documents your office holds |
| Approver / Department Head | Decide the approval level assigned to your role (Department Heads: only their own office's documents) |
| Management | Read-only dashboards and reports |

## Everyday tasks
1. **Register a document** — *Documents → + Register*. Fill in type, sender, subject, priority, confidentiality, and optionally attach a PDF/DOCX/XLSX/JPG/PNG (max 10 MB). The number `DOC-YYYY-00001` is assigned automatically.
2. **Route it** — open the document → *Route*. Choose the destination office (and person), a due date and the purpose.
3. **Receive it** — the receiving office opens the document → *Receive & acknowledge*, or *Return* / *Reject* with remarks.
4. **Review and submit for approval** — *Start review*, then *Submit for approval*.
5. **Approve** — approvers see the document under *Approvals*; choose Approve, Return for revision, Request information, or Reject (comments are required for all but Approve). Levels are decided in order.
6. **Release** — after every level approves, the clerk opens the document → *Release*, picks the destination, and a release number `REL-YYYY-00001` is issued. The receiving office can *Acknowledge*.
7. **Complete / Archive** — the clerk marks a released document completed, later archives it.

## Tracking
Every document page shows its status, files, approvals, routing history, release history, and a full timeline. *Documents* lets you search and filter by number, subject, type, department, status, priority, sender, receiver and dates. The bell icon lists notifications (new document, approval needed, returned, approved, released, overdue).

## Reports
*Reports* (Clerk, Department Head, Management, Administrator): Inventory, Routing, Approval, Release, Performance. Use *Export CSV* or *Print / Save as PDF*.

## Messages you may see
"Access denied" — you are not allowed to open that page (the attempt is logged). "Cannot move to …" — that status change is not allowed from the current status. "Cannot release …" — approvals are incomplete or the document was rejected.
