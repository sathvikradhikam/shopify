from fastapi.testclient import TestClient
from main import app

def run():
    client = TestClient(app)
    resp = client.post('/ask', json={
        'store_id': 'example-store.myshopify.com',
        'question': 'What were my top 5 selling products last week?'
    })
    print('status_code:', resp.status_code)
    print(resp.json())

if __name__ == '__main__':
    run()
