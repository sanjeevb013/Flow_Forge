# Lumen Desk Customer Handbook

Lumen Desk is a fictional help-desk product. This handbook is sample content for the FlowForge demo knowledge base.

## Plans and pricing

Lumen Desk has three plans. The Starter plan costs 19 US dollars per agent per month and includes email ticketing, a shared inbox and up to 3 automation rules. The Growth plan costs 49 US dollars per agent per month and adds live chat, unlimited automation rules, SLA timers and reporting dashboards. The Scale plan costs 99 US dollars per agent per month and adds single sign-on, audit logs, a sandbox environment and a dedicated success manager.

Annual billing gives a 15 percent discount on every plan. Non-profit organisations and schools receive a further 20 percent discount after verification. All prices exclude local taxes.

## Free trial

Every new workspace starts with a 14-day free trial of the Growth plan. No credit card is required to start. When the trial ends the workspace moves to read-only mode until a plan is chosen. Data from the trial is kept for 30 days after it ends and is then permanently deleted.

## Refund policy

Monthly subscriptions can be cancelled at any time and remain active until the end of the paid month. Monthly payments are not refunded. Annual subscriptions can be refunded in full within 30 days of purchase. After 30 days, annual subscriptions are refunded pro rata for the unused full months, minus the 15 percent annual discount already applied. Refunds are sent to the original payment method within 7 business days.

## Support hours and response times

Email support is available on every plan from Monday to Friday, 09:00 to 18:00 Central European Time. Starter customers receive a first response within 24 business hours. Growth customers receive a first response within 8 business hours. Scale customers have 24/7 priority support with a first response within 1 hour for urgent tickets.

A ticket is urgent when the product is unavailable for all agents, when customer data may have been exposed, or when billing has charged a customer more than once.

## Escalation process

An agent escalates a ticket to Tier 2 when it is urgent, when it has been open for more than 48 hours without a resolution, or when the customer asks for a manager. Tier 2 acknowledges every escalation within 30 minutes during support hours. Security incidents skip Tier 2 and go directly to the on-call security engineer.

## Data and security

Customer data is stored in data centres in Frankfurt and Dublin. Data is encrypted at rest with AES-256 and in transit with TLS 1.3. Backups run every 6 hours and are kept for 35 days. Lumen Desk does not sell customer data and does not use ticket content to train machine learning models without written consent.

Workspace owners can export all tickets as CSV or JSON at any time from Settings, then Data, then Export. Deleting a workspace removes all data from production systems within 7 days and from backups within 35 days.

## Integrations

Lumen Desk connects to email providers over IMAP and SMTP, and offers a REST API with a limit of 600 requests per minute per workspace. Webhooks can be configured for ticket created, ticket updated and ticket solved events. The Growth and Scale plans include integrations for chat widgets and issue trackers; the Starter plan includes email and the REST API only.

## Account limits

A workspace on the Starter plan can have up to 5 agents. Growth supports up to 50 agents. Scale has no agent limit. Attachments can be up to 25 megabytes each. Automation rules run at most once per ticket update to prevent loops.
