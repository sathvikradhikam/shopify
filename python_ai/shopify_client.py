import os
import httpx
import asyncio
from typing import Any, Dict


async def execute_shopifyql(shop: str, token: str, query: str) -> Dict[str, Any]:
    """Execute ShopifyQL-like query. If `token` is provided, attempt a real
    request; otherwise return mocked data appropriate to the query.
    """
    # Simple mock behavior for development/demo
    q = query.lower()
    if not token:
        # Mock responses for common query patterns
        if 'from products' in q and 'order by' in q:
            return {
                'rows': [
                    {'product_title': 'Widget A', 'total_sold': 120},
                    {'product_title': 'Widget B', 'total_sold': 95},
                    {'product_title': 'Widget C', 'total_sold': 60},
                    {'product_title': 'Widget D', 'total_sold': 45},
                    {'product_title': 'Widget E', 'total_sold': 30},
                ]
            }
        if 'from inventory_levels' in q:
            return {'rows': [
                {'sku': 'SKU-001', 'available_quantity': 5, 'incoming_quantity': 0},
                {'sku': 'SKU-002', 'available_quantity': 50, 'incoming_quantity': 20},
            ]}
        if 'from customers' in q:
            return {'rows': [{'customer_id': 123, 'order_count': 3}, {'customer_id': 456, 'order_count': 2}]}
        return {'rows': []}

    # Real Shopify Admin GraphQL POST (best-effort). In production you'd convert
    # ShopifyQL to an Analytics API request or use the GraphQL Admin API properly.
    url = f"https://{shop}/admin/api/2025-07/graphql.json"
    headers = {
        'X-Shopify-Access-Token': token,
        'Content-Type': 'application/json'
    }
    # As a safe default, run a simple shop query to validate credentials
    graphql_query = '{ shop { name myshopifyDomain } }'
    async with httpx.AsyncClient(timeout=20) as client:
        try:
            r = await client.post(url, headers=headers, json={'query': graphql_query})
            r.raise_for_status()
            return {'shopify_graphql': r.json()}
        except Exception as e:
            return {'error': 'shopify_request_failed', 'details': str(e)}
