#!/usr/bin/env bash
# Example requests for the Shopify AI Mini Analytics prototype

echo "Query via Python AI service directly (no gateway):"
curl -s -X POST http://localhost:8001/ask \
  -H 'Content-Type: application/json' \
  -d '{"store_id":"example-store.myshopify.com","question":"What were my top 5 selling products last week?"}' | jq

echo "\nQuery via Sinatra gateway (rails_api):"
curl -s -X POST http://localhost:3000/api/v1/questions \
  -H 'Content-Type: application/json' \
  -d '{"store_id":"example-store.myshopify.com","question":"Which products are likely to go out of stock in 7 days?"}' | jq
