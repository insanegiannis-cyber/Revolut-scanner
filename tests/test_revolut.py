import json
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch

import pandas as pd

import scanner_alerts as scanner
from revolut import availability, cost_estimate, execution_fee, market_session


class RevolutTests(TestCase):
    def test_fee_and_availability(self):
        self.assertIn('101.00 €', cost_estimate('Μετοχές', 100))
        self.assertEqual(execution_fee('Crypto', 99.99), 1.99)
        self.assertEqual(execution_fee('Crypto', 100), 2.49)
        self.assertEqual(execution_fee('Crypto', 200), 2.98)
        self.assertIn('Μη διαθέσιμο', availability('AAPL', {'AAPL': False}))
        self.assertIn('Ανεπιβεβαίωτο', availability('AAPL', {}))

    def test_holiday_and_early_close(self):
        market, opened, next_open = market_session(
            'Μετοχές', 'AAPL', pd.Timestamp('2026-11-26 16:00Z')
        )
        self.assertFalse(opened)
        self.assertIn('16:30 Ελλάδας', market)
        self.assertEqual(next_open, pd.Timestamp('2026-11-27 14:30Z'))
        self.assertFalse(market_session(
            'Μετοχές', 'AAPL', pd.Timestamp('2026-11-27 18:00Z')
        )[1])
        self.assertTrue(market_session('Crypto', 'BTC-EUR', next_open)[1])

    def test_reopening_queue_requires_current_session_and_original_zone(self):
        horizon = 'Μεσοπρόθεσμα'
        key = 'AAPL|' + horizon
        opening = pd.Timestamp('2026-12-02 14:30Z')
        times = pd.date_range(end='2026-12-01 05:00Z', periods=30, freq='D')
        analysis = pd.DataFrame({
            'Τιμή': 100, 'ATR': 2, 'Score': 90, 'RSI': 55,
            'ΜΟ αργός': 95, 'MACD': 1, 'Όγκος': 1,
        }, index=times)
        for minutes, close, expected in (
            (20, 100, None), (70, 108, 'μη έγκυρο'), (70, 100, 'Έγκυρο')
        ):
            with self.subTest(minutes=minutes, close=close):
                state = {'_market_wait_v9': {key: {
                    'cat': 'Μετοχές', 'seen': 1000, 'source': 'AAPL', 'unit': 'USD',
                    'lo': 99, 'hi': 101,
                }}, '_portfolio_v8': {'cash': 700, 'positions': {}, 'closed': []},
                    '_morning': '2026-12-02', '_names': {'AAPL': 'Apple'},
                    '_weekly_v91': '2026-11-30 00:00:00+02:00'}
                hourly = pd.DataFrame({'Close': [100, close]}, index=[
                    pd.Timestamp('2026-12-01 19:30Z'), opening,
                ])
                with (
                    patch.object(Path, 'exists', return_value=True),
                    patch.object(Path, 'read_text', return_value=json.dumps(state)),
                    patch.object(Path, 'write_text') as write,
                    patch.object(scanner.pd.Timestamp, 'now', side_effect=lambda tz: (
                        opening + pd.Timedelta(minutes=minutes)
                    ).tz_convert(tz)),
                    patch.object(scanner.time, 'time', return_value=1010),
                    patch.object(scanner, 'ASSETS', {}),
                    patch.object(scanner, 'fx_rates', return_value={}),
                    patch.object(scanner, 'fetch', side_effect=lambda s, c, p, i: (
                        (hourly if i == '1h' else analysis), 'USD', 'AAPL'
                    )),
                    patch.object(scanner, 'indicators', return_value=analysis),
                    patch.object(scanner, 'timing', return_value=('Ζώνη εισόδου', 95, 110)),
                    patch.object(scanner.yf, 'Ticker'),
                    patch.object(scanner, 'send') as send,
                    patch.dict('os.environ', {'SCAN_TEST': 'false'}),
                ):
                    scanner.main()
                saved = json.loads(write.call_args.args[0])
                self.assertEqual(saved['_portfolio_v8']['cash'], 700)
                if expected is None:
                    send.assert_not_called()
                    self.assertIn(key, saved['_market_wait_v9'])
                else:
                    send.assert_called_once()
                    self.assertIn(expected, send.call_args.args[0])
                    self.assertNotIn(key, saved['_market_wait_v9'])
