import re
import asyncio
from typing import Dict, Any
from shopify_client import execute_shopifyql
import os

try:
    import openai
except Exception:
    openai = None


class Agent:
    """Agent that uses a small rule-based fallback plus optional LLM
    (OpenAI) to generate or validate ShopifyQL. The LLM is used only when
    the environment variable `OPENAI_API_KEY` is set; the key must be set
    as an environment variable (do NOT paste keys into chat or commit them).
    """

    async def handle_question(self, store_id: str, question: str) -> Dict[str, Any]:
        intent = self.classify_intent(question)
        time_range = self.extract_timeframe(question)

        # If OpenAI key present and openai package available, ask LLM to produce
        # or refine ShopifyQL. Otherwise, use deterministic generator.
        openai_key = os.getenv('OPENAI_API_KEY')
        if openai_key and openai:
            query = await self.llm_generate_shopifyql(question, intent, time_range)
        else:
            query = self.generate_shopifyql(intent, question, time_range)

        # Execute query (real or mocked depending on env)
        token = os.getenv('SHOPIFY_ACCESS_TOKEN')
        data = await execute_shopifyql(store_id, token, query)

        answer, confidence = self.postprocess(intent, question, time_range, data)
        return {"answer": answer, "confidence": confidence, "query": query, "raw": data}

    def classify_intent(self, question: str) -> str:
        q = question.lower()
        if any(k in q for k in ['inventory', 'stock', 'reorder', 'out of stock']):
            return 'inventory'
        if any(k in q for k in ['top', 'selling', 'best seller']):
            return 'sales'
        if any(k in q for k in ['repeat', 'returning', 'repeat customers', 'repeat orders']):
            return 'customers'
        return 'unknown'

    def extract_timeframe(self, question: str) -> str:
        # naive timeframe extraction
        m = re.search(r'last (\d+) days', question.lower())
        if m:
            return f"{m.group(1)}d"
        if 'last week' in question.lower() or 'week' in question.lower():
            return '7d'
        if 'next month' in question.lower():
            return '30d'
        return '30d'

    async def llm_generate_shopifyql(self, question: str, intent: str, time_range: str) -> str:
        """Use the LLM to generate or refine a ShopifyQL query.

        This runs an OpenAI ChatCompletion in a thread to avoid blocking the
        event loop. The prompt asks for a compact, syntactically-correct
        ShopifyQL statement only (no explanation) so it can be executed.
        """
        prompt = (
            "You are an assistant that translates merchant questions into a single, "
            "executable ShopifyQL query. Output only the ShopifyQL query string, "
            "without additional commentary. If data is missing, return an empty string.\n\n"
            f"Question: {question}\n"
            f"Intent: {intent}\n"
            f"TimeRange: {time_range}\n"
            "Constraints: Use FROM/SELECT/SINCE/ORDER/BY/LIMIT as appropriate."
        )

        def call_openai():
            openai.api_key = os.getenv('OPENAI_API_KEY')
            resp = openai.ChatCompletion.create(
                model=os.getenv('OPENAI_MODEL', 'gpt-4o-mini'),
                messages=[{"role": "user", "content": prompt}],
                max_tokens=256,
                temperature=0.0,
            )
            return resp

        try:
            response = await asyncio.to_thread(call_openai)
            text = response['choices'][0]['message']['content'].strip()
            # Basic sanitization: ensure it starts with FROM
            if text.upper().startswith('FROM'):
                return text
            # If LLM returned an explanation, try to extract a FROM… line
            for line in text.splitlines():
                if line.strip().upper().startswith('FROM'):
                    return line.strip()
            # Fallback to rule-based generator
            return self.generate_shopifyql(intent, question, time_range)
        except Exception:
            return self.generate_shopifyql(intent, question, time_range)

    def generate_shopifyql(self, intent: str, question: str, time_range: str) -> str:
        # Generate a simple ShopifyQL-like string as deterministic fallback.
        if intent == 'sales':
            if 'top' in question.lower():
                return f"FROM products SELECT product_title, sum(line_items.quantity) AS total_sold SINCE -{time_range} ORDER BY total_sold DESC LIMIT 5"
            return f"FROM orders SELECT sum(total_price) AS revenue SINCE -{time_range}"
        if intent == 'inventory':
            if 'out of stock' in question.lower() or 'likely to go out' in question.lower():
                return f"FROM inventory_levels SELECT sku, available_quantity, incoming_quantity SINCE -{time_range}"
            return f"FROM inventory_levels SELECT sku, available_quantity SINCE -{time_range}"
        if intent == 'customers':
            return f"FROM customers SELECT customer_id, count(orders) AS order_count SINCE -{time_range} WHERE order_count > 1"
        return f"FROM orders SELECT count(*) AS orders_count SINCE -{time_range}"

    def postprocess(self, intent: str, question: str, time_range: str, data: Any):
        # Convert raw data (mock or real) into a simple business-friendly answer
        if intent == 'sales':
            items = data.get('rows', []) if isinstance(data, dict) else []
            if not items:
                return ("I couldn't find sales data for that period.", "low")
            lines = []
            for row in items:
                title = row.get('product_title') or row.get('title') or 'Unknown'
                qty = row.get('total_sold') or row.get('quantity') or 0
                lines.append(f"{title}: {qty} units")
            return ("Top products:\n" + "\n".join(lines), "medium")

        if intent == 'inventory':
            rows = data.get('rows', []) if isinstance(data, dict) else []
            if not rows:
                return ("No inventory data available.", "low")
            low_stock = [r for r in rows if r.get('available_quantity', 0) < 10]
            if low_stock:
                products = ', '.join([r.get('sku') or r.get('title') or 'item' for r in low_stock])
                return (f"Products likely low in stock soon: {products}", "medium")
            return ("No products are predicted to run out in the next period.", "medium")

        if intent == 'customers':
            rows = data.get('rows', []) if isinstance(data, dict) else []
            if not rows:
                return ("No repeat customers found in that timeframe.", "medium")
            customers = [str(r.get('customer_id')) for r in rows]
            return (f"Repeat customers found: {', '.join(customers)}", "medium")

        return ("I couldn't interpret the request.", "low")
