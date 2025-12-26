# Shopify AI Mini Analytics

Small prototype showing a Rails-style API gateway that forwards natural-language questions
to a Python AI service which generates ShopifyQL, queries Shopify (or returns mock data),
and returns human-friendly answers.

## Architecture
- `rails_api/` — lightweight API gateway exposing `POST /api/v1/questions`.
- `python_ai/` — FastAPI service implementing the LLM-powered agent and Shopify client.

## Quick start (recommended)

Prerequisites: Python 3.10+, pip, Ruby (optional for Sinatra), git

Security note: Never paste API keys into chat or commit them. Set any
secrets as environment variables (examples below). If you previously pasted
an API key in this chat, rotate it immediately.

1. Start the Python AI service:

```bash
cd python_ai
python -m venv .venv
# Windows: .venv\Scripts\activate
# Unix: source .venv/bin/activate
pip install -r requirements.txt
# Set env vars before running; example values:
# export SHOPIFY_ACCESS_TOKEN="your_shopify_token"
# export SHOPIFY_SHOP="example-store.myshopify.com"
# export OPENAI_API_KEY="sk-..."  # optional, only if you want LLM-driven ShopifyQL
uvicorn main:app --reload --port 8001
```

2. Start the Rails-style API gateway (Sinatra):

```bash
cd rails_api
bundle install
rackup -p 3000
```

3. Example request (to gateway): see `python_ai/examples.sh` for ready curl examples.

## Files of interest
- [rails_api/app.rb](rails_api/app.rb)
- [python_ai/main.py](python_ai/main.py)
- [python_ai/agent.py](python_ai/agent.py)
- [python_ai/shopify_client.py](python_ai/shopify_client.py)

## Notes
- This prototype focuses on the agent flow and integration points. The Rails requirement is represented by a small API gateway; replacing it with a full Rails API is straightforward — keep the same `/api/v1/questions` contract.
