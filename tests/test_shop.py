import tempfile
import unittest
import json
from pathlib import Path

from app import create_app


class ShopTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.app = create_app(f"sqlite:///{Path(self.temp.name) / 'test.db'}")
        self.client = self.app.test_client()

    def tearDown(self):
        self.app.extensions['demo']['engine'].dispose()
        self.temp.cleanup()

    def state(self):
        return self.client.get('/api/state').get_json()

    def test_checkout_stock_price_and_duplicate_request(self):
        product = self.state()['products'][0]
        body = {'request_id': 'checkout-test-01', 'items': [
            {'product_id': product['id'], 'quantity': 2, 'unit_cents': 1}]}
        first = self.client.post('/api/orders', json=body)
        self.assertEqual(first.status_code, 201)
        self.assertEqual(first.json['total_cents'], product['price_cents'] * 2)
        self.assertEqual(self.client.post('/api/orders', json=body).status_code, 200)
        state = self.state()
        self.assertEqual(state['metrics']['orders'], 1)
        updated = next(p for p in state['products'] if p['id'] == product['id'])
        self.assertEqual(updated['stock'], product['stock'] - 2)

    def test_invalid_and_excessive_quantity_are_atomic(self):
        product = self.state()['products'][0]
        for quantity in [0, -2, 1.5, True, 1000, '2']:
            response = self.client.post('/api/orders', json={'request_id':'bad-quantity',
                'items':[{'product_id':product['id'], 'quantity':quantity}]})
            self.assertEqual(response.status_code, 400)
        # Repeated product lines must be checked against their combined demand.
        qty = min(999, product['stock'])
        response = self.client.post('/api/orders', json={'request_id':'combined-stock',
            'items':[{'product_id':product['id'], 'quantity':qty}] * 24})
        self.assertEqual(response.status_code, 400)
        self.assertEqual(self.state()['metrics']['orders'], 0)
        self.assertEqual(self.state()['products'][0]['stock'], product['stock'])

    def advance_http(self):
        dataset = json.loads((Path(__file__).resolve().parents[1] / 'data/demo.json').read_text())
        position = self.state()['simulation']['position']
        if position < len(dataset['events']):
            return self.client.post('/api/ingest', json=dataset['events'][position])

    def test_simulation_pause_completion_and_reset(self):
        initial_stock = self.state()['metrics']['stock']
        self.assertEqual(self.client.post('/api/simulation', json={'action':'start'}).status_code, 200)
        self.advance_http()
        state = self.state()
        self.assertEqual(state['simulation']['position'], 1)
        self.assertEqual(state['metrics']['orders'], 1)
        self.assertGreater(state['metrics']['revenue_cents'], 0)
        self.assertLess(state['metrics']['stock'], initial_stock)
        self.client.post('/api/simulation', json={'action':'pause'})
        self.advance_http()
        self.assertEqual(self.state()['simulation']['position'], 1)
        self.client.post('/api/simulation', json={'action':'start'})
        for _ in range(120):
            self.advance_http()
        completed = self.state()
        self.assertEqual(completed['simulation']['position'], 120)
        self.assertEqual(completed['metrics']['orders'], 120)
        dataset = json.loads((Path(__file__).resolve().parents[1] / 'data/demo.json').read_text())
        expected_units = sum(item['quantity'] for event in dataset['events'] for item in event['items'])
        expected_revenue = sum(item['quantity'] * item['unit_cents'] for event in dataset['events'] for item in event['items'])
        self.assertEqual(completed['metrics']['units'], expected_units)
        self.assertEqual(completed['metrics']['revenue_cents'], expected_revenue)
        self.assertEqual(completed['metrics']['stock'], initial_stock - expected_units)
        self.assertFalse(completed['simulation']['running'])
        self.assertEqual(self.client.post('/api/simulation', json={'action':'start'}).status_code, 400)
        self.client.post('/api/simulation', json={'action':'reset'})
        state = self.state()
        self.assertEqual(state['metrics']['orders'], 0)
        self.assertEqual(state['metrics']['units'], 0)
        self.assertEqual(state['metrics']['revenue_cents'], 0)
        self.assertEqual(state['metrics']['stock'], initial_stock)
        self.assertEqual(state['simulation']['position'], 0)

    def test_real_http_sender_and_duplicate_delivery(self):
        import threading
        from werkzeug.serving import make_server
        from scripts.send_orders import send_next, request_json
        dataset = json.loads((Path(__file__).resolve().parents[1] / 'data/demo.json').read_text())
        server = make_server('127.0.0.1', 0, self.app, threaded=True)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        url = f'http://127.0.0.1:{server.server_port}'
        try:
            self.assertFalse(send_next(url, dataset['events']))
            self.client.post('/api/simulation', json={'action':'start'})
            # Starting the panel alone never inserts a simulated order.
            self.assertEqual(self.state()['metrics']['orders'], 0)
            self.assertTrue(send_next(url, dataset['events']))
            state = self.state()
            self.assertEqual(state['simulation']['position'], 1)
            status, result = request_json(url + '/api/ingest', dataset['events'][0])
            self.assertEqual(status, 200)
            self.assertTrue(result['duplicate'])
            self.assertEqual(self.state()['metrics'], state['metrics'])
            bad = dict(dataset['events'][1], country='tampered')
            self.assertEqual(self.client.post('/api/ingest', json=bad).status_code, 409)
            self.assertEqual(self.state()['metrics'], state['metrics'])
        finally:
            server.shutdown()
            thread.join(timeout=5)
            server.server_close()

    def test_malformed_requests(self):
        for body in [None, [], 'bad', {}, {'items':[]}, {'items':[True], 'request_id':'invalid-item'}]:
            self.assertEqual(self.client.post('/api/orders', json=body).status_code, 400)
        self.assertEqual(self.client.post('/api/simulation', json=[]).status_code, 400)


if __name__ == '__main__':
    unittest.main()
