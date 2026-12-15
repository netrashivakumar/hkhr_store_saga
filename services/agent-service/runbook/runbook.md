# hkhr store runbook

## Payment failed over the limit
Orders above the payment limit fail on purpose. The limit is 1000 by default (PAYMENT_LIMIT in payment-service). The events show OrderPlaced, StockReserved, PaymentFailed, OrderFailed. No action is needed: the customer must order a smaller amount. Do not retry, because a retry fails the same way.

## Insufficient stock
If the quantity is more than the stock, inventory-service publishes StockRejected and the order fails with OrderFailed. No payment is attempted. No action is needed unless the stock should be refilled.

## Order stuck after stock reserved
The last event is StockReserved and no PaymentConfirmed or PaymentFailed follows. First check that payment-service is running (docker compose ps, or kubectl get pods). If it was stopped, start it: it processes the waiting events by itself. If everything is running, retry with republish_order_placed, which needs a human's approval. Only PENDING and STOCK_RESERVED orders can be retried.

## Order stuck in pending
The last event is OrderPlaced. Check that inventory-service is running and look at the dead_letter stream. A retry with republish_order_placed is allowed after approval.

## Was the stock released after a payment failure
Inventory-service releases the stock after PaymentFailed, but it publishes no event for it, so the events cannot prove it. Say so, and do not claim the stock is still reserved. Confirming needs inventory data.

## Duplicate events after a retry
A retry sends the whole chain twice. Payments and reservations stay at one row each, because the consumers are idempotent. The notification worker can send two confirmations. This is known and does not harm the data.

## Dead letter stream
Events that failed three times are copied to the dead_letter stream with the error text. Inspect them. A dead letter can come from a bad event or from a service that was down. Do not replay them blindly.

## Order completed successfully
The events show OrderPlaced, StockReserved, PaymentConfirmed, OrderCompleted. The order status is COMPLETED. Nothing is wrong and no action is needed.

## Order not found when checking status
The status call returns 404. Usually the order id was copied wrong, or it was mixed up with the order object (use the order_id text only). Check the id, then check that the port-forward to order-service is running. A 404 for a correct id means the order was never created: look at the order-service logs.

## Connection refused on localhost 5001
The port-forward to order-service has stopped. In PowerShell run Get-Job to see if the background job is still running, remove it, and start kubectl port-forward again for the order-service in the staging namespace. Then call the health address and expect ok.

## Pod in Error or CrashLoopBackOff
Run kubectl get pods -n staging and kubectl logs for the failing pod. Most often the service cannot reach Redis or Postgres. Wait about a minute after a restart, check the network, then run kubectl rollout restart for the deployment. Restart the port-forward afterwards.

## Redis connection closed by server
A service log shows redis error: Connection closed by server. The Upstash database may be paused, inactive, or the connection was dropped after idle time. Check that the Redis database is active, then restart the affected pod. Consumers reconnect on their own once Redis is reachable.

## Cannot connect to Redis from the laptop
The agent prints a connection or certificate error. Check that REDIS_URL is set and ends with the port, and that the address was typed at the hidden prompt without extra characters. On Windows, if the certificate is rejected, set SSL_CERT_FILE to the certifi bundle. Never print the address.

## Retry was refused
republish_order_placed only accepts orders in PENDING or STOCK_RESERVED. Orders that are COMPLETED or FAILED cannot be retried. A retry also needs human approval, and it is refused until the agent has checked that inventory-service and payment-service are running and the order is not in the dead_letter stream.

## Where the retry is recorded
Every approved or declined retry is written to the audit log, audit.jsonl, in the agent-service folder. Read the last line to see what was approved, when, and for which order.

## Agent stopped after 5 steps
The agent has a step limit of 5 to control cost. If it stops without an answer, ask a narrower question about one order, or split the question into two runs.

## Agent cost or token use is high
The summary line at the end of a run shows steps, input and output tokens, cost, seconds and tool calls. High cost usually means many steps or long tool results. Ask a narrower question and keep the order id in it.

## Agent cannot answer because the API key is missing
The agent fails at the first step with an authentication or missing key error. Set ANTHROPIC_API_KEY for the current terminal using a hidden prompt. Do not paste the key into a chat or commit it.

## Stock is too low for new orders
Inventory shows fewer items than the order quantity, so new orders fail with StockRejected. Refill the stock in the staging database with an UPDATE in the Neon SQL editor. Do this on staging only, never on production.

## Notification was not sent
The order completed but no confirmation appeared. Check that notification-worker is running and look at its logs and at the dead_letter stream. After a retry the worker may send two confirmations, which is known and harmless.

## Events are empty for an order
The events call returns nothing. Check the environment: production streams use the prod: prefix, staging streams do not. Check the order id, and check that the agent points at the same Redis as the services.

## Staging and production give different answers
The two environments use separate Kubernetes namespaces and separate Neon branches, but one shared Redis with a prod: prefix for production. Make sure the question, the order id, and the address refer to the same environment.

## Image pull error after a deploy
A pod shows ImagePullBackOff or ErrImagePull. The container image could not be pulled from GHCR, the GitHub Container Registry. Check that the image tag exists and that the pull secret is valid, then run the rollout again.

## Jenkins build failed at the Test stage
Open the failed stage log to see which service failed. Run python -m pytest -q in that service folder on the laptop to reproduce it. Services without a tests folder, such as the frontend, are skipped.

## GitHub Actions lint failed
The flake8 lint step found a style error such as a long line or an unused import. Run flake8 on that service locally, fix the lines it names, and push again.

## Render service shows Not Found
The root address of the Render agent-service returns Not Found. This is expected: the service only answers MCP requests, it has no web page. On the free plan the first request after idle time can be slow while the service wakes up.
