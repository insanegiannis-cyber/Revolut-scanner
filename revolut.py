"""Revolut Standard (Greece) estimates and regular exchange sessions."""

import json
import logging
import os

import exchange_calendars as xc
import pandas as pd

ATHENS = 'Europe/Athens'
EXCHANGES = {'DE': 'XETR', 'L': 'XLON', 'AS': 'XAMS', 'PA': 'XPAR'}


def market_session(category, symbol, now):
    """Return display status, open flag and current/next regular session open."""
    if category == 'Crypto':
        return 'Crypto 24/7 · ωράριο αγοράς', True, None
    suffix = symbol.rpartition('.')[2] if '.' in symbol else ''
    exchange = EXCHANGES.get(suffix) if suffix else (
        'XNYS' if category == 'Μετοχές' else None
    )
    if exchange is None:
        return 'Άγνωστο χρηματιστήριο', False, None
    try:
        calendar = xc.get_calendar(exchange)
        minute = now.floor('min')
        if calendar.is_open_on_minute(minute):
            session = calendar.minute_to_session(minute)
            return f'Ανοιχτή · {exchange}', True, calendar.session_open(session)
        opening = calendar.next_open(minute)
        local = opening.tz_convert(ATHENS)
        return f'Κλειστή · {exchange} · άνοιγμα {local:%d/%m %H:%M} Ελλάδας', False, opening
    except (ValueError, KeyError) as error:
        logging.warning('Calendar %s unavailable: %s', exchange, type(error).__name__)
        return 'Ωράριο μη επιβεβαιωμένο', False, None


def session_closes(bars, opening, now):
    """Use only fully observed hourly closes from the requested session."""
    if bars.empty:
        return bars.Close
    stamps = pd.to_datetime(bars.index, utc=True)
    return bars.loc[
        (stamps >= opening) & (stamps + pd.Timedelta(hours=1) <= now), 'Close'
    ].sort_index()


def availability_catalog():
    try:
        data = json.loads(os.getenv('REVOLUT_AVAILABILITY') or '{}')
        if isinstance(data, dict):
            return data
    except ValueError:
        pass
    logging.warning('Invalid REVOLUT_AVAILABILITY JSON object')
    return {}


def availability(symbol, catalog):
    status = catalog.get(symbol)
    if status is True:
        return 'Διαθέσιμο · καταχώριση από την εφαρμογή'
    if status is False:
        return 'Μη διαθέσιμο · καταχώριση από την εφαρμογή'
    if symbol in {'SUSHI-EUR', 'IS3N.DE'}:
        return 'Παλαιότερη καταχώριση · έλεγξε ξανά στη Revolut'
    return 'Ανεπιβεβαίωτο · αναζήτησε στην εφαρμογή Revolut'


def execution_fee(category, amount):
    # Revolut Greece Standard, regular orders. Selected ETP plans can differ.
    if category in {'Μετοχές', 'ETF', 'Εμπορεύματα'}:
        return 1.0
    if category != 'Crypto':
        return None
    # https://www.revolut.com/en-GR/legal/exchangingcryptocurrenciespersonalfees/
    minimum = next((fee for ceiling, fee in (
        (2, amount / 2), (5, .99), (25, 1.49), (100, 1.99),
        (150, 2.49), (200, 2.99),
    ) if amount < ceiling), 0)
    return round(max(minimum, amount * .0149), 2)


def cost_estimate(category, amount):
    fee = execution_fee(category, amount)
    if fee is None:
        return 'Revolut Standard · προμήθεια άγνωστη για αυτή την κατηγορία.'
    text = (f'Standard · αγορά αξίας {amount:.2f} € + προμήθεια {fee:.2f} €'
            f' = {amount + fee:.2f} € · πώληση ίδιας αξίας {fee:.2f} € προμήθεια')
    if category == 'ETF':
        text += ' · Επιλεγμένες αγορές μέσω Investment Plan μπορεί να έχουν 0 € προμήθεια.'
    return text + ' · FX, spread και λοιπές χρεώσεις στην προεπισκόπηση Revolut.'
