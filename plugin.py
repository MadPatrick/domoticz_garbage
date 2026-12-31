#!/usr/bin/env python
# -*- coding: utf-8 -*-
#
# GarbageCalendar - Domoticz Python Plugin
# Retrieves garbage pickup schedules and updates a Domoticz Text device.

"""
<plugin key="GarbageCalendar" name="Garbage Calendar" author="MadPatrick" version="1.4.3"
    externallink="https://github.com/MadPatrick/Domoticz_Garbage">
    <description>
        <h2>Garbage Calendar</h2>
        <p><strong>Version:</strong> 1.4.3</p>
        <p>Retrieves your waste collection calendar and displays the upcoming collection dates in a Domoticz text device.</p>
        <h3>Configuration</h3>
        <p>Choose the <strong>Provider</strong> that matches your municipality. The <strong>Extra</strong> field's meaning depends on the selected provider:</p>
        <table style="border-collapse:collapse; margin:6px 0 12px 0;">
            <tbody>
            <tr>
                <th style="text-align:left; padding:3px 16px 3px 0; border-bottom:1px solid #999;">Provider</th>
                <th style="text-align:left; padding:3px 0; border-bottom:1px solid #999;">Extra field value</th>
            </tr>
            <tr>
                <td style="padding:3px 16px 3px 0;">opzet / opzet_api</td>
                <td style="padding:3px 0;">hostname (e.g. inzamelkalender.hvcgroep.nl)</td>
            </tr>
            <tr>
                <td style="padding:3px 16px 3px 0;">ximmio</td>
                <td style="padding:3px 0;">Company code (open municipality website, press F12, search controller.js for companyCode)</td>
            </tr>
            <tr>
                <td style="padding:3px 16px 3px 0;">recycleapp-be</td>
                <td style="padding:3px 0;">street name</td>
            </tr>
            <tr>
                <td style="padding:3px 16px 3px 0;">burgerportaal</td>
                <td style="padding:3px 0;">BPName (assen / bar / rmn)</td>
            </tr>
            <tr>
                <td style="padding:3px 16px 3px 0;">csv_file</td>
                <td style="padding:3px 0;">full path to the CSV file</td>
            </tr>
            <tr>
                <td style="padding:3px 16px 3px 0;">afvalinfo</td>
                <td style="padding:3px 0;">municipality name (e.g. sliedrecht, papendrecht)</td>
            </tr>
            <tr>
                <td style="padding:3px 16px 3px 0;">reinis</td>
                <td style="padding:3px 0;">leave empty (optional: calendar link from reinis.nl/kalender, Toevoegen aan agenda &gt; Link kopi&#235;ren)</td>
            </tr>
            <tr>
                <td style="padding:3px 16px 3px 0;">mijnafvalwijzer / mijnafvalwijzer_api</td>
                <td style="padding:3px 0;">optional hostname override</td>
            </tr>
            <tr>
                <td style="padding:3px 16px 3px 0;">other providers</td>
                <td style="padding:3px 0;">leave empty</td>
            </tr>
            </tbody>
        </table>
    </description>
    <params>
        <param field="Provider" label="Provider" width="280px" required="true" default="2">
            <description>
                <h4 style="margin:4px 0 6px 0;">Provider</h4>
            </description>
            <options>
                <option label="1 - mijnafvalwijzer (HTML)" value="1" />
                <option label="2 - mijnafvalwijzer_api" value="2" default="true" />
                <option label="3 - ximmio" value="3" />
                <option label="4 - rova_api" value="4" />
                <option label="5 - rd4_api" value="5" />
                <option label="6 - opzet (iCal)" value="6" />
                <option label="7 - opzet_api" value="7" />
                <option label="8 - recycleapp-be (BE)" value="8" />
                <option label="9 - omrin *" value="9" />
                <option label="10 - burgerportaal" value="10" />
                <option label="11 - rmn (= 10 with rmn)" value="11" />
                <option label="12 - deafvalapp" value="12" />
                <option label="13 - zuidlimburg" value="13" />
                <option label="14 - montferland" value="14" />
                <option label="15 - csv_file" value="15" />
                <option label="16 - afvalinfo (NL)" value="16" />
                <option label="17 - reinis (NL)" value="17" />
                <option label="18 - hvc_api (HVC Groep)" value="18" />
            </options>
        </param>
        <param field="ExtraValue" label="Extra" width="300px" default="">
            <description><br/>Hostname / Street / BPName / Companycode / CSV-pad / City(afvalinfo) - depends on the selected provider, see the table above.</description>
        </param>
        <param field="Zipcode" label="Zipcode" width="100px" required="false" default="">
            <description>
                <h4 style="margin:14px 0 6px 0; border-top:1px solid #ccc; padding-top:8px;">Address</h4>
            </description>
        </param>
        <param field="HouseNumber" label="House number" width="75px" required="false" default="" />
        <param field="Suffix" label="Suffix" width="75px" required="false" default="" />
        <param field="Notification" label="Notification" width="100px">
            <description>
                <h4 style="margin:14px 0 6px 0; border-top:1px solid #ccc; padding-top:8px;">Notification</h4>
            </description>
            <options>
                <option label="No" value="false" default="true"/>
                <option label="Yes" value="true"/>
            </options>
        </param>
        <param field="EnableDebug" type="boolean" label="Debug logging" default="">
            <description>
                <h4 style="margin:14px 0 6px 0; border-top:1px solid #ccc; padding-top:8px;">Logging</h4>
            </description>
        </param>
    </params>
</plugin>
"""

import Domoticz
import json
import re
import os
import shutil
import base64
import hashlib
import html
import datetime
import urllib.request
import urllib.parse
import urllib.error
import threading
from typing import List, Dict, Optional, Callable, Any, Tuple

# --------------------------------------------------------------------------------------------
# config.txt helper
# --------------------------------------------------------------------------------------------

_PLUGIN_DIR = os.path.dirname(os.path.abspath(__file__))
_CONFIG_FILE = os.path.join(_PLUGIN_DIR, 'config.txt')
# config.txt is the user's own file and not part of the repository, so
# 'git pull' never touches it. It is created from this example on first start.
_CONFIG_EXAMPLE_FILE = os.path.join(_PLUGIN_DIR, 'config.example.txt')

_CONFIG_DEFAULTS: Dict[str, str] = {
    'UpdateTime':    '02:30',
    'ShowEvents':    '3',
    'TodayTime':     '14:00',
    'TomorrowTime':  '16:00',
    'NotifyTime':      '07:00',
    'NotifyLevel':     '1',
    'NotifySubSystem': '',
    'LabelToday':    'Today',
    'LabelTomorrow': 'Tomorrow',
    'LabelNoData':   'No collection data available',
}


def _read_config() -> Dict[str, str]:
    """Read config.txt and return key=value mapping (with defaults as fallback)."""
    cfg = dict(_CONFIG_DEFAULTS)
    if not os.path.isfile(_CONFIG_FILE) and os.path.isfile(_CONFIG_EXAMPLE_FILE):
        try:
            shutil.copyfile(_CONFIG_EXAMPLE_FILE, _CONFIG_FILE)
            Domoticz.Log('[GC] config.txt created from config.example.txt')
        except OSError as exc:
            Domoticz.Error(f'[GC] Could not create config.txt from config.example.txt: {exc}')
    try:
        with open(_CONFIG_FILE, 'r', encoding='utf-8') as fh:
            for line in fh:
                line = line.strip()
                if not line or line.startswith('#'):
                    continue
                if '=' in line:
                    key, _, val = line.partition('=')
                    cfg[key.strip()] = val.strip()
    except FileNotFoundError:
        pass
    except OSError as exc:
        try:
            Domoticz.Error(f'[GC] Could not read config.txt: {exc}')
        except Exception:
            pass
    return cfg


def _parse_hhmm_to_min(val: str, default: int) -> int:
    """Translate 'HH:MM' string to minutes past midnight; returns *default* on errors."""
    try:
        h_s, m_s = val.strip().split(':')
        return int(h_s) * 60 + int(m_s)
    except (ValueError, AttributeError):
        return default


# --------------------------------------------------------------------------------------------
# Dutch date/time helpers
# --------------------------------------------------------------------------------------------

DUTCH_WEEKDAYS_SHORT = ['ma', 'di', 'wo', 'do', 'vr', 'za', 'zo']
DUTCH_MONTHS_SHORT = ['', 'jan', 'feb', 'mrt', 'apr', 'mei', 'jun', 'jul', 'aug', 'sep', 'okt', 'nov', 'dec']

# --------------------------------------------------------------------------------------------
# Waste type aliases
# --------------------------------------------------------------------------------------------

# First match wins. PMD comes before 'karton', because "Plastic, metaal en
# drankkartons" (and drink cartons on their own) are PMD, not paper.
TYPE_ALIASES = [
    ('groente',    'GFT'),
    ('gft',        'GFT'),
    ('pmd',        'PMD'),
    ('plastic',    'PMD'),
    ('drankkarton', 'PMD'),
    ('oud papier', 'Papier'),
    ('papier',     'Papier'),
    ('karton',     'Papier'),
    ('restafval',  'Restafval'),
    ('glas',       'Glas'),
    ('textiel',    'Textiel'),
    ('kerstbomen', 'Kerstbomen'),
]

# Maps canonical display names to HTML entity icon + coloured label.
# Uses HTML entities + inline style so Domoticz Text devices render them correctly,
# just like other Domoticz plugins that use styled HTML in sValue.
WASTE_ICONS: Dict[str, str] = {
    'GFT':        "<span style='color:#4caf50;'>GFT</span>",
    'Papier':     "<span style='color:#2196f3;'>Papier</span>",
    'Restafval':  "<span style='color:#607d8b;'>Restafval</span>",
    'PMD':        "<span style='color:#ff9800;'>PMD</span>",
    'Glas':       "<span style='color:#00bcd4;'>Glas</span>",
    'Textiel':    "<span style='color:#9c27b0;'>Textiel</span>",
    'Kerstbomen': "<span style='color:#388e3c;'>Kerst</span>",
}


def apply_type_alias(gtype: str) -> str:
    lower = gtype.lower()
    for key, alias in TYPE_ALIASES:
        if key in lower:
            return alias
    return gtype


INPUT_MONTHS: Dict[str, int] = {
    'jan': 1, 'feb': 2, 'mrt': 3, 'maa': 3, 'mar': 3,
    'apr': 4, 'mei': 5, 'may': 5, 'jun': 6, 'jul': 7,
    'aug': 8, 'sep': 9, 'okt': 10, 'oct': 10, 'nov': 11, 'dec': 12,
}


def month_from_name(name: str) -> Optional[int]:
    """Month number for a short or full (Dutch/English) month name.

    Matches on the first three letters, so 'nov', 'november', 'maart'
    and 'mrt' all work.
    """
    return INPUT_MONTHS.get((name or '').strip().lower().rstrip('.')[:3])


def format_date(d: datetime.date) -> str:
    """Short Dutch date for the Calendar device, e.g. 'di 25 nov'."""
    return f'{DUTCH_WEEKDAYS_SHORT[d.weekday()]} {d.day:02d} {DUTCH_MONTHS_SHORT[d.month]}'


def parse_iso_date(s: str) -> Optional[datetime.date]:
    if not s:
        return None
    m = re.match(r'(\d{4})-(\d{2})-(\d{2})', s)
    if m:
        try:
            return datetime.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
        except ValueError:
            pass
    return None


def parse_compact_date(s: str) -> Optional[datetime.date]:
    m = re.match(r'^(\d{4})(\d{2})(\d{2})$', s)
    if m:
        try:
            return datetime.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
        except ValueError:
            pass
    return None


def parse_dutch_date(s: str) -> Optional[datetime.date]:
    parts = s.strip().split()
    today = datetime.date.today()
    try:
        if len(parts) == 3:
            if parts[2].isdigit() and len(parts[2]) == 4:
                dd, mm_str, yyyy = int(parts[0]), parts[1].lower(), int(parts[2])
            else:
                dd, mm_str, yyyy = int(parts[1]), parts[2].lower(), today.year
            mm = month_from_name(mm_str)
            if mm:
                d = datetime.date(yyyy, mm, dd)
                if d < today and len(parts[2]) != 4:
                    d = datetime.date(yyyy + 1, mm, dd)
                return d
        elif len(parts) == 2:
            dd, mm_str = int(parts[0]), parts[1].lower()
            mm = month_from_name(mm_str)
            if mm:
                d = datetime.date(today.year, mm, dd)
                if d < today:
                    d = datetime.date(today.year + 1, mm, dd)
                return d
    except (ValueError, TypeError):
        pass
    return None


# --------------------------------------------------------------------------------------------
# HTTP helpers
# --------------------------------------------------------------------------------------------

DEFAULT_HEADERS = {'User-Agent': 'Garbage Calendar-DomoticzPlugin/1.0'}

# Per-request timeout. Domoticz waits about 10 s for plugin threads on stop,
# so a request in progress must end within BasePlugin.STOP_JOIN_SECS.
HTTP_TIMEOUT_SECS = 8

# Set by BasePlugin.onStop so a fetch that is still running skips its
# remaining requests instead of keeping Domoticz waiting.
STOP_EVENT = threading.Event()


def _log_http_error(msg: str) -> None:
    try:
        Domoticz.Error(msg)
    except Exception:
        pass


def _http_request_status(req: urllib.request.Request, timeout: int) -> Tuple[int, str]:
    """(HTTP status, body) for *req*. Status 0 means no answer at all
    (network error, timeout, stopping); the body is then empty."""
    url = req.full_url
    if STOP_EVENT.is_set():
        return 0, ''
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status, resp.read().decode('utf-8', errors='replace')
    except urllib.error.HTTPError as e:
        _log_http_error(f'HTTP {e.code} for {url_for_log(url)}: {e.reason}')
        try:
            body = e.read().decode('utf-8', errors='replace')
        except Exception:
            body = ''
        return e.code, body
    except Exception as e:
        _log_http_error(f'Request failed for {url_for_log(url)}: {e}')
        return 0, ''


def _http_request(req: urllib.request.Request, timeout: int) -> str:
    status, body = _http_request_status(req, timeout)
    return body if 200 <= status < 300 else ''


def http_get(url: str, headers: Optional[Dict] = None, timeout: int = HTTP_TIMEOUT_SECS) -> str:
    merged = {**DEFAULT_HEADERS, **(headers or {})}
    return _http_request(urllib.request.Request(url, headers=merged), timeout)


def http_post(url: str, data: bytes, headers: Optional[Dict] = None, timeout: int = HTTP_TIMEOUT_SECS) -> str:
    merged = {**DEFAULT_HEADERS, **(headers or {})}
    return _http_request(urllib.request.Request(url, data=data, headers=merged, method='POST'), timeout)


# --------------------------------------------------------------------------------------------
# Log redaction helper - many provider modules embed the user's postcode/house
# number (and, for a couple of modules, a hardcoded password) directly in the
# request URL. Those values are personal / credential data and must never be
# written verbatim to the Domoticz log, even though the real values are still
# needed for the actual outgoing HTTP request.
# --------------------------------------------------------------------------------------------

# Query-string parameter names (case-insensitive, exact match) whose value is
# masked before a URL is logged.
_REDACT_QUERY_KEYS = {
    'password', 'apikey', 'api_key', 'key', 'secret', 'token', 'refresh_token',
    'authorization',
    'postcode', 'postalcode', 'postal_code', 'zipcode', 'zip_code', 'zipcodeid', 'pc',
    'huisnummer', 'housenumber', 'house_number', 'house_number_extension',
    'housenumberaddition', 'housenumbersuffix', 'huisnr', 'nr', 'toevoeging',
    'addition', 'huisletter',
}


def redact_url(url: str, *extra_values: str) -> str:
    """Return *url* with sensitive values masked, safe to write to the log.

    Masks the value of any query-string parameter whose name matches
    ``_REDACT_QUERY_KEYS`` (passwords, API keys, postcode/house number and
    similar), and additionally masks any literal occurrence of
    *extra_values* (e.g. the raw zipcode/house number used for this
    request) anywhere in the URL - this also covers values embedded in the
    URL path rather than the query string. The original, unredacted *url*
    is unaffected - only use the return value for logging.
    """
    if not url:
        return url
    try:
        parsed = urllib.parse.urlsplit(url)
        if parsed.query:
            pairs = urllib.parse.parse_qsl(parsed.query, keep_blank_values=True)
            redacted_pairs = [
                (k, '***' if k.lower() in _REDACT_QUERY_KEYS else v)
                for k, v in pairs
            ]
            url = urllib.parse.urlunsplit((
                parsed.scheme, parsed.netloc, parsed.path,
                urllib.parse.urlencode(redacted_pairs, safe='*'), parsed.fragment,
            ))
    except Exception:
        pass
    for value in (*extra_values, *_LOG_REDACT_VALUES):
        if value:
            url = url.replace(value, '***')
    return url


# Address values of the running hardware instance (zipcode, house number
# with suffix, ...). Set once in BasePlugin.onStart; redact_url() and
# url_for_log() mask them everywhere, also when they sit in the URL path.
_LOG_REDACT_VALUES: List[str] = []
# All configured values, also the short ones; only matched against whole
# URL path segments.
_LOG_REDACT_SEGMENTS: set = set()


def set_log_redact_values(*values: str) -> None:
    _LOG_REDACT_VALUES.clear()
    _LOG_REDACT_SEGMENTS.clear()
    for v in values:
        v = (v or '').strip()
        if v:
            _LOG_REDACT_SEGMENTS.add(v.lower())
        # Very short values (a 1-digit house number) would mask random
        # characters all over the URL; path segments are handled in
        # url_for_log() instead.
        if len(v) >= 3 and v not in _LOG_REDACT_VALUES:
            _LOG_REDACT_VALUES.append(v)
    # Longest first, so '1234AB' is masked before a shorter overlapping value.
    _LOG_REDACT_VALUES.sort(key=len, reverse=True)


def url_for_log(url: str) -> str:
    """Compact, privacy-safe form of *url* for error messages.

    Drops the query string entirely (it may hold API keys, passwords,
    tokens or address data) and masks path segments that contain the
    configured address values.
    """
    try:
        parsed = urllib.parse.urlsplit(url)
    except Exception:
        return '<url>'
    segments = []
    for seg in parsed.path.split('/'):
        if seg and (seg.lower() in _LOG_REDACT_SEGMENTS or seg.isdigit()
                    or any(v in seg for v in _LOG_REDACT_VALUES)):
            seg = '***'
        segments.append(seg)
    path = '/'.join(segments)
    suffix = '?...' if parsed.query else ''
    return f'{parsed.scheme}://{parsed.netloc}{path}{suffix}'


# --------------------------------------------------------------------------------------------
# Shared parsers
# --------------------------------------------------------------------------------------------

def parse_ical_events(ical: str, today: datetime.date, strip_suffix: str = '') -> List[Dict]:
    """Parse all-day VEVENTs from an iCal feed into calendar entries.

    Handles folded lines (RFC 5545), DTSTART with or without parameters
    and escaped ',' / ';' in SUMMARY. *strip_suffix* (a regex) is removed
    from the end of each SUMMARY, e.g. a whitespace + 'inzameling' pattern.
    """
    text = re.sub(r'\r?\n[ \t]', '', ical)
    results = []
    for block in re.findall(r'BEGIN:VEVENT(.*?)END:VEVENT', text, re.DOTALL):
        m_date = re.search(r'^DTSTART[^:\r\n]*:(\d{8})', block, re.MULTILINE)
        m_sum = re.search(r'^SUMMARY[^:\r\n]*:(.*)$', block, re.MULTILINE)
        if not m_date or not m_sum:
            continue
        d = parse_compact_date(m_date.group(1))
        gtype = re.sub(r'\\([,;\\])', r'\1', m_sum.group(1)).strip()
        if strip_suffix:
            gtype = re.sub(strip_suffix + '$', '', gtype, flags=re.IGNORECASE).strip()
        if d and d >= today and gtype:
            results.append({'type': gtype, 'date': d})
    results.sort(key=lambda x: x['date'])
    return results


def pick_opzet_bag_id(records: Any, housenrsuf: str) -> Tuple[str, bool]:
    """Choose the right bagId from an Opzet/HVC address lookup.

    Returns (bag_id, exact). Matches the suffix against 'huisletter',
    'toevoeging' or both combined (case-insensitive). Without a suffix the
    first address without huisletter/toevoeging wins. If nothing matches,
    the first record is used and *exact* is False so the caller can warn.
    """
    if not isinstance(records, list):
        return '', False
    wanted = (housenrsuf or '').strip().lower().lstrip('-')
    candidates = [r for r in records if isinstance(r, dict) and (r.get('bagId') or r.get('bagid'))]
    if not candidates:
        return '', False

    def bag(r):
        return str(r.get('bagId') or r.get('bagid'))

    for r in candidates:
        letter = str(r.get('huisletter') or '').strip().lower()
        addition = str(r.get('toevoeging') or '').strip().lower()
        if wanted in (letter, addition, letter + addition):
            if wanted or (not letter and not addition):
                return bag(r), True
    return bag(candidates[0]), len(candidates) == 1 and not wanted


# --------------------------------------------------------------------------------------------
# Base module class
# --------------------------------------------------------------------------------------------

class GarbageModule:
    name = 'base'

    def fetch(self, zipcode: str, housenr: str, housenrsuf: str, extra: str) -> List[Dict]:
        raise NotImplementedError

    def _log(self, msg: str) -> None:
        try:
            Domoticz.Log(f'[GC/{self.name}] {msg}')
        except Exception:
            pass

    def _debug(self, msg: str) -> None:
        try:
            Domoticz.Debug(f'[GC/{self.name}] {msg}')
        except Exception:
            pass

    def _error(self, msg: str) -> None:
        try:
            Domoticz.Error(f'[GC/{self.name}] {msg}')
        except Exception:
            pass

    @staticmethod
    def _make_entry(gtype: str, d: datetime.date) -> Dict:
        return {'type': gtype, 'date': d}

    def _fetch_yearly(
        self,
        url_for_year: Callable[[int], str],
        parse_records: Callable[[Any, datetime.date], List[Dict]],
        log_fn: Optional[Callable[[str], None]] = None,
        max_results: int = 10,
    ) -> List[Dict]:
        """Shared scaffolding for providers that fetch a calendar year-by-year:
        build a URL per year via url_for_year(year), GET it, JSON-decode the
        body, hand the parsed JSON to parse_records(parsed, today) to extract
        this provider's entries, stop early once max_results entries have
        been collected across years, then sort by date.

        Providers differ enough in URL shape, JSON container shape and
        per-record field names that only this common fetch/decode/sort
        scaffold is shared - each provider's own parse_records callback still
        owns its specific parsing, so behaviour per provider is unchanged.
        """
        if log_fn is None:
            log_fn = self._log
        today = datetime.date.today()
        results: List[Dict] = []
        seen = set()
        for year in [today.year, today.year + 1]:
            url = url_for_year(year)
            log_fn(f'GET {redact_url(url)}')
            raw = http_get(url)
            if not raw:
                self._debug(f'No data for {year}')
                continue
            try:
                parsed = json.loads(raw)
            except json.JSONDecodeError as e:
                self._error(f'JSON error in calendar for {year}: {e}')
                continue
            # Some providers (e.g. HVC Groep) also return the first weeks
            # of the next year in this year's calendar, and the last weeks
            # of this year in next year's calendar. Skip entries that were
            # already collected so they don't show up twice.
            for entry in parse_records(parsed, today):
                key = (entry.get('type', '').strip().lower(), entry.get('date'))
                if key in seen:
                    continue
                seen.add(key)
                results.append(entry)
            if len(results) >= max_results:
                break
        results.sort(key=lambda x: x['date'])
        return results


# --------------------------------------------------------------------------------------------
# Module 1: m_mijnafvalwijzer  (HTML scraping)
# --------------------------------------------------------------------------------------------

class MijnAfvalwijzerModule(GarbageModule):
    name = 'MijnAfvalwijzer'

    def fetch(self, zipcode, housenr, housenrsuf, extra):
        host = extra.strip() if extra.strip() else 'www.mijnafvalwijzer.nl'
        url = f'https://{host}/nl/{zipcode}/{housenr}{housenrsuf}'
        self._log(f'GET {redact_url(url, zipcode, f"{housenr}{housenrsuf}")}')
        html = http_get(url)
        if not html:
            self._error('Empty response')
            return []

        html = re.sub(r'<img\s+src="data:image[^"]*">', '', html)

        start = html.find('href="#waste')
        if start == -1:
            start = html.find('ITEMS layout -->')
        if start == -1:
            self._error('Calendar section not found in HTML')
            return []

        end = html.find('<!-- DESKTOP/TABLET VIEW:', start)
        if end == -1:
            end = start + 120000
        section = html[start:min(end, len(html))]

        today = datetime.date.today()
        results = []
        for block in re.finditer(r'<a\s[^>]*href="#waste-.*?</a>', section, re.DOTALL):
            txt = block.group(0)
            m_type = re.search(r'href="#waste-([^"]+)"', txt)
            m_date = re.search(r'class="span-line-break">(.*?)</span>', txt, re.DOTALL)
            if not m_type or not m_date:
                continue
            gtype = m_type.group(1).strip()
            dstr = re.sub(r'\s+', ' ', m_date.group(1)).strip()
            d = parse_dutch_date(dstr)
            if d and d >= today:
                results.append(self._make_entry(gtype, d))

        results.sort(key=lambda x: x['date'])
        return results


# --------------------------------------------------------------------------------------------
# Module 2: m_mijnafvalwijzer_api  (JSON API)
# --------------------------------------------------------------------------------------------

class MijnAfvalwijzerApiModule(GarbageModule):
    name = 'MijnAfvalwijzerAPI'
    # Public, app-level API key extracted from MijnAfvalwijzer's own Android app
    # (not a per-user credential - every install of that app ships this same
    # value). Rotating or hiding it here would not add any real protection,
    # since it's already public in the app itself.
    _API_KEY = '5ef443e778f41c4f75c69459eea6e6ae0c2d92de729aa0fc61653815fbd6a8ca'

    def fetch(self, zipcode, housenr, housenrsuf, extra):
        host = extra.strip() if extra.strip() else 'api.mijnafvalwijzer.nl'
        today = datetime.date.today()
        year = today.year
        url = (
            f'https://{host}/webservices/appsinput/'
            f'?apikey={self._API_KEY}&method=postcodecheck'
            f'&postcode={zipcode}&street=&huisnummer={housenr}'
            f'&toevoeging={housenrsuf or ""}'
            f'&app_name=afvalwijzer&platform=phone&mobiletype=android'
            f'&afvaldata={year}-01-01&version=58&langs=nl'
        )
        self._log(f'GET {redact_url(url)}')
        raw = http_get(url)
        if not raw:
            self._error('Empty response')
            return []
        try:
            jdata = json.loads(raw)
        except json.JSONDecodeError as e:
            self._error(f'JSON error: {e}')
            return []

        results = []
        for key in ['ophaaldagen', 'ophaaldagenNext']:
            section = jdata.get(key, {})
            if not isinstance(section, dict):
                continue
            for record in section.get('data', []):
                if not isinstance(record, dict):
                    continue
                gtype = record.get('type', '')
                d = parse_iso_date(record.get('date', ''))
                if d and d >= today:
                    results.append(self._make_entry(gtype, d))

        results.sort(key=lambda x: x['date'])
        return results


# --------------------------------------------------------------------------------------------
# Module 3: m_ximmio
# --------------------------------------------------------------------------------------------

class XimmioModule(GarbageModule):
    name = 'Ximmio'
    _HOST = 'https://wasteapi.ximmio.com'

    def fetch(self, zipcode, housenr, housenrsuf, extra):
        companycode = extra.strip()
        if not companycode:
            self._error('Companycode is required (use the Extra field)')
            return []

        today = datetime.date.today()
        webhost = self._HOST
        unique_id = ''

        post_data = urllib.parse.urlencode({
            'companyCode': companycode,
            'postCode': zipcode,
            'houseNumber': housenr,
            'houseNumberAddition': housenrsuf or '',
        }).encode()
        raw = http_post(f'{webhost}/api/FetchAdress', post_data,
                        headers={'Content-Type': 'application/x-www-form-urlencoded'})
        try:
            adata = json.loads(raw) if raw else {}
        except json.JSONDecodeError:
            adata = {}
        datalist = adata.get('dataList') if isinstance(adata, dict) else None
        if datalist and isinstance(datalist, list) and isinstance(datalist[0], dict):
            unique_id = datalist[0].get('UniqueId', '')

        if not unique_id:
            self._error('Could not retrieve UniqueId - check Zipcode, Housenr and Companycode')
            return []

        self._debug(f'UniqueId: {unique_id}')
        start_date = today.strftime('%Y-%m-%d')
        end_date = (today + datetime.timedelta(days=365)).strftime('%Y-%m-%d')
        post_data = urllib.parse.urlencode({
            'companyCode': companycode,
            'uniqueAddressID': unique_id,
            'startDate': start_date,
            'endDate': end_date,
        }).encode()
        raw = http_post(f'{webhost}/api/GetCalendar', post_data,
                        headers={'Content-Type': 'application/x-www-form-urlencoded'})
        if not raw or raw.strip().startswith('[]'):
            self._error('Could not retrieve calendar')
            return []
        try:
            cdata = json.loads(raw)
        except json.JSONDecodeError:
            self._error('Calendar JSON parse error')
            return []

        if not isinstance(cdata, dict):
            self._error('Unexpected calendar response format')
            return []
        results = []
        for record in cdata.get('dataList') or []:
            if not isinstance(record, dict):
                continue
            gtype = record.get('_pickupTypeText', '')
            for dstr in record.get('pickupDates') or []:
                d = parse_iso_date(dstr)
                if d and d >= today:
                    results.append(self._make_entry(gtype, d))

        results.sort(key=lambda x: x['date'])
        return results


# --------------------------------------------------------------------------------------------
# Module 4: m_rova_api
# --------------------------------------------------------------------------------------------

class RovaApiModule(GarbageModule):
    name = 'RovaAPI'

    def fetch(self, zipcode, housenr, housenrsuf, extra):
        def url_for_year(year):
            return (
                f'https://www.rova.nl/api/waste-calendar/year'
                f'?postalcode={zipcode}&houseNumber={housenr}'
                f'&addition={housenrsuf or ""}&year={year}'
            )

        def parse_records(items, today):
            entries = []
            if not isinstance(items, list):
                return entries
            for record in items:
                if not isinstance(record, dict):
                    continue
                waste_type = record.get('wasteType', {}) or {}
                gtype = waste_type.get('code', '') if isinstance(waste_type, dict) else ''
                d = parse_iso_date(record.get('date', ''))
                if d and d >= today:
                    entries.append(self._make_entry(gtype, d))
            return entries

        return self._fetch_yearly(url_for_year, parse_records)


# --------------------------------------------------------------------------------------------
# Module 5: m_rd4_api
# --------------------------------------------------------------------------------------------

class Rd4ApiModule(GarbageModule):
    name = 'RD4API'

    def fetch(self, zipcode, housenr, housenrsuf, extra):
        def url_for_year(year):
            return (
                f'https://data.rd4.nl/api/v1/waste-calendar'
                f'?postal_code={zipcode}&house_number={housenr}'
                f'&house_number_extension={housenrsuf or ""}&year={year}'
            )

        def parse_records(jdata, today):
            entries = []
            data = jdata.get('data') if isinstance(jdata, dict) else None
            outer = data.get('items', [[]]) if isinstance(data, dict) else []
            items = outer[0] if outer and isinstance(outer, list) else []
            if not isinstance(items, list):
                return entries
            for record in items:
                if not isinstance(record, dict):
                    continue
                gtype = record.get('type', '')
                d = parse_iso_date(record.get('date', ''))
                if d and d >= today:
                    entries.append(self._make_entry(gtype, d))
            return entries

        return self._fetch_yearly(url_for_year, parse_records)


# --------------------------------------------------------------------------------------------
# Module 6: m_opzet  (iCal)
# --------------------------------------------------------------------------------------------

class OpzetModule(GarbageModule):
    name = 'Opzet'

    def _get_bag_id(self, hostname: str, zipcode: str, housenr: str, housenrsuf: str) -> str:
        url = f'https://{hostname}/rest/adressen/{zipcode}-{housenr}'
        self._debug(f'GET {redact_url(url, zipcode, housenr)}')
        raw = http_get(url)
        if not raw or raw.strip().startswith('[]'):
            self._error('Empty or [] address response')
            return ''
        try:
            adata = json.loads(raw)
        except json.JSONDecodeError:
            self._error('Address JSON parse error')
            return ''
        return self._pick_bag_id(adata, housenrsuf)

    def _pick_bag_id(self, adata, housenrsuf: str) -> str:
        bag_id, exact = pick_opzet_bag_id(adata, housenrsuf)
        if bag_id and not exact:
            self._error(
                'No address in the lookup matches the Suffix exactly - using the first result. '
                'Check the Suffix field if the calendar looks wrong.'
            )
        return bag_id

    def fetch(self, zipcode, housenr, housenrsuf, extra):
        hostname = extra.strip()
        if not hostname:
            self._error('Hostname required (use the Extra field)')
            return []

        today = datetime.date.today()
        bag_id = self._get_bag_id(hostname, zipcode, housenr, housenrsuf)
        if not bag_id:
            self._error('No bagId found - check Zipcode, Housenr and Hostname')
            return []
        self._debug(f'bagId: {bag_id}')

        url = f'https://{hostname}/ical/{bag_id}'
        self._debug(f'GET {url_for_log(url)}')
        ical = http_get(url)
        if not ical:
            self._error('Empty iCal response')
            return []

        return parse_ical_events(ical, today)


# --------------------------------------------------------------------------------------------
# Module 7: m_opzet_api  (REST API)
# --------------------------------------------------------------------------------------------

class OpzetApiModule(OpzetModule):
    name = 'OpzetAPI'

    def fetch(self, zipcode, housenr, housenrsuf, extra):
        hostname = extra.strip()
        if not hostname:
            self._error('Hostname required (use the Extra field)')
            return []

        bag_id = self._get_bag_id(hostname, zipcode, housenr, housenrsuf)
        if not bag_id:
            self._error('No bagId found - check Zipcode, Housenr and Hostname')
            return []
        self._debug(f'bagId: {bag_id}')

        raw_types = http_get(f'https://{hostname}/rest/adressen/{bag_id}/afvalstromen')
        type_map: Dict[int, str] = {}
        if raw_types:
            try:
                for item in json.loads(raw_types):
                    if isinstance(item, dict):
                        type_map[item.get('id')] = item.get('title', '')
            except json.JSONDecodeError:
                pass

        def url_for_year(year):
            return f'https://{hostname}/rest/adressen/{bag_id}/kalender/{year}'

        def parse_records(cal_data, today):
            entries = []
            if not isinstance(cal_data, list):
                return entries
            for record in cal_data:
                if not isinstance(record, dict):
                    continue
                type_id = record.get('afvalstroom_id')
                dstr = record.get('ophaaldatum')
                if not dstr:
                    continue
                gtype = type_map.get(type_id, str(type_id) if type_id is not None else '')
                d = parse_iso_date(dstr)
                if d and d >= today:
                    entries.append(self._make_entry(gtype, d))
            return entries

        return self._fetch_yearly(url_for_year, parse_records, log_fn=self._debug)


# --------------------------------------------------------------------------------------------
# Module 8: m_recycleapp-be
# --------------------------------------------------------------------------------------------

class RecycleAppBeModule(GarbageModule):
    name = 'RecycleApp.be'
    _BASE_URL = 'https://api.fostplus.be/recycle-public/app/v1'
    # Public, app-level API secret extracted from the RecyclApp mobile app
    # (not a per-user credential - every install of that app ships this same
    # value). Rotating or hiding it here would not add any real protection,
    # since it's already public in the app itself.
    _SECRET = (
        'Op2tDi2pBmh1wzeC5TaN2U3knZan7ATcfOQgxh4vqC0mDKmnPP2qzoQusmInpglfIkxx8SZrasBqi5zgMSvy'
        'HggK9j6xCQNQ8xwPFY2o03GCcQfcXVOyKsvGWLze7iwcfcgk2Ujpl0dmrt3hSJMCDqzAlvTrsvAEiaSzC9hK'
        'RwhijQAFHuFIhJssnHtDSB76vnFQeTCCvwVB27DjSVpDmq8fWQKEmjEncdLqIsRnfxLcOjGIVwX5V0LBntVbe'
        'iBvcjyKF2nQ08rIxqHHGXNJ6SbnAmTgsPTg7k6Ejqa7dVfTmGtEPdftezDbuEc8DdK66KDecqnxwOOPSJIN0z'
        'aJ6k2Ye2tgMSxxf16gxAmaOUqHS0i7dtG5PgPSINti3qlDdw6DTKEPni7X0rxM'
    )

    def fetch(self, zipcode, housenr, housenrsuf, extra):
        street = extra.strip()
        if not street:
            self._error('Street name required (use the Extra field)')
            return []

        today = datetime.date.today()
        base_headers = {'x-secret': self._SECRET, 'x-consumer': 'recycleapp.be'}

        raw = http_get(f'{self._BASE_URL}/access-token', headers=base_headers)
        if not raw:
            self._error('Could not get access token')
            return []
        try:
            jtoken = json.loads(raw)
        except json.JSONDecodeError:
            self._error('Access token JSON parse error')
            return []
        access_token = jtoken.get('accessToken', '') if isinstance(jtoken, dict) else ''
        if not access_token:
            self._error('Empty access token')
            return []

        auth_headers = {**base_headers, 'Authorization': access_token}

        raw = http_get(f'{self._BASE_URL}/zipcodes?q={urllib.parse.quote(zipcode)}',
                       headers=auth_headers)
        postcode_id = self._first_item_id(raw)
        if not postcode_id:
            self._error('Could not get postcode_id - check Zipcode')
            return []

        raw = http_get(
            f'{self._BASE_URL}/streets?q={urllib.parse.quote(street)}&zipcodes={postcode_id}',
            headers=auth_headers,
        )
        street_id = self._first_item_id(raw)
        if not street_id:
            self._error('Could not get street_id - check the street name in the Extra field')
            return []

        start = today.strftime('%Y-%m-%d')
        end = (today + datetime.timedelta(days=180)).strftime('%Y-%m-%d')
        url = (
            f'{self._BASE_URL}/collections'
            f'?zipcodeId={postcode_id}&streetId={street_id}'
            f'&houseNumber={housenr}&fromDate={start}&untilDate={end}&size=100'
        )
        self._log(f'GET {redact_url(url)}')
        raw = http_get(url, headers=auth_headers)
        try:
            cdata = json.loads(raw)
        except json.JSONDecodeError:
            self._error('Calendar JSON parse error')
            return []
        if not isinstance(cdata, dict):
            self._error('Unexpected calendar response format')
            return []

        results = []
        for item in cdata.get('items') or []:
            if not isinstance(item, dict):
                continue
            fraction = item.get('fraction') or {}
            name = fraction.get('name') if isinstance(fraction, dict) else None
            gtype = name.get('nl', '') if isinstance(name, dict) else ''
            d = parse_iso_date(item.get('timestamp', ''))
            if d and d >= today:
                results.append(self._make_entry(gtype, d))

        results.sort(key=lambda x: x['date'])
        return results

    @staticmethod
    def _first_item_id(raw: str) -> str:
        try:
            jdata = json.loads(raw) if raw else {}
        except json.JSONDecodeError:
            return ''
        items = jdata.get('items') if isinstance(jdata, dict) else None
        if isinstance(items, list) and items and isinstance(items[0], dict):
            return str(items[0].get('id', '') or '')
        return ''


# --------------------------------------------------------------------------------------------
# Module 9: m_omrin
# --------------------------------------------------------------------------------------------

class OmrinModule(GarbageModule):
    name = 'Omrin'

    def fetch(self, zipcode, housenr, housenrsuf, extra):
        try:
            import uuid
            from cryptography.hazmat.primitives.asymmetric import padding as asym_padding
            from cryptography.hazmat.primitives import serialization
            from cryptography.hazmat.backends import default_backend
        except ImportError:
            self._error(
                "The 'cryptography' package is required for the omrin module. "
                "Install with: pip3 install cryptography"
            )
            return []

        today = datetime.date.today()
        app_id = str(uuid.uuid4())
        thnr = housenr + (housenrsuf or '')

        token_body = json.dumps({
            'AppId': app_id, 'AppVersion': '', 'OsVersion': '', 'Platform': 'HomeAssistant',
        })
        raw = http_post(
            'https://api-omrin.freed.nl/Account/GetToken/',
            token_body.encode(),
            headers={'Content-Type': 'application/json'},
        )
        if not raw:
            self._error('Could not get token')
            return []
        try:
            jtoken = json.loads(raw)
        except json.JSONDecodeError:
            self._error('Token JSON parse error')
            return []

        public_key_b64 = jtoken.get('PublicKey', '') if isinstance(jtoken, dict) else ''
        if not public_key_b64:
            self._error('No PublicKey in token response')
            return []

        pem_key = f'-----BEGIN PUBLIC KEY-----\n{public_key_b64}\n-----END PUBLIC KEY-----\n'
        try:
            pub_key = serialization.load_pem_public_key(pem_key.encode(), backend=default_backend())
        except Exception as e:
            self._error(f'Failed to load public key: {e}')
            return []

        request_body = json.dumps({
            'a': False, 'Email': None, 'Password': None,
            'PostalCode': zipcode, 'HouseNumber': thnr,
        })
        try:
            encrypted = pub_key.encrypt(request_body.encode(), asym_padding.PKCS1v15())
        except Exception as e:
            self._error(f'Encryption failed: {e}')
            return []

        encrypted_b64 = base64.b64encode(encrypted).decode()
        raw = http_post(
            f'https://api-omrin.freed.nl/Account/FetchAccount/{app_id}',
            f'"{encrypted_b64}"'.encode(),
            headers={'Content-Type': 'application/x-www-form-urlencoded'},
        )
        if not raw:
            self._error('Empty FetchAccount response')
            return []
        try:
            jdata = json.loads(raw)
        except json.JSONDecodeError:
            self._error('FetchAccount JSON parse error')
            return []
        if not isinstance(jdata, dict):
            self._error('Unexpected FetchAccount response format')
            return []

        results = []
        for key in ['CalendarV2', 'CalendarHomeV2']:
            for record in jdata.get(key) or []:
                if not isinstance(record, dict):
                    continue
                gtype = record.get('Omschrijving', '')
                d = parse_iso_date(record.get('Datum', ''))
                if d and d >= today:
                    results.append(self._make_entry(gtype, d))

        results.sort(key=lambda x: x['date'])
        return results


# --------------------------------------------------------------------------------------------
# Module 10: m_burgerportaal
# --------------------------------------------------------------------------------------------

class BurgerportaalModule(GarbageModule):
    name = 'Burgerportaal'
    # Public Firebase Web API key extracted from Burgerportaal's own web/app
    # client (not a per-user credential or a backend secret - Firebase Web API
    # keys identify the Firebase project, not the caller, and are commonly
    # embedded in every client of an app). Rotating or hiding it here would
    # not add any real protection, since it's already public in that client.
    _FIREBASE_KEY = 'AIzaSyA6NkRqJypTfP-cjWzrZNFJzPUbBaGjOdk'
    _BP_CODES: Dict[str, str] = {
        'assen': '138204213565303512',
        'bar':   '138204213564933497',
        'rmn':   '138204213564933597',
    }
    _GCF_BASE = 'https://europe-west3-burgerportaal-production.cloudfunctions.net/exposed'

    def __init__(self, token_file: Optional[str] = None):
        _plugin_dir = os.path.dirname(os.path.abspath(__file__))
        self._token_file = token_file or os.path.join(_plugin_dir, 'gc_burgerportaal_token.txt')

    def fetch(self, zipcode, housenr, housenrsuf, extra):
        bp_name = extra.strip().lower()
        if bp_name not in self._BP_CODES:
            self._error(f'BPName "{bp_name}" not supported. Use: assen / bar / rmn')
            return []
        org_id = self._BP_CODES[bp_name]
        return self._fetch_for_org(zipcode, housenr, housenrsuf, org_id)

    def _fetch_for_org(self, zipcode, housenr, housenrsuf, org_id):
        today = datetime.date.today()
        thnr = housenr + (housenrsuf or '')
        id_token = self._get_id_token()
        if not id_token:
            return []

        url = f'{self._GCF_BASE}/organisations/{org_id}/address?zipcode={zipcode.upper()}&housenumber={thnr}'
        self._debug(f'GET {redact_url(url)}')
        raw = http_get(url, headers={'authorization': id_token})
        try:
            adata = json.loads(raw)
        except json.JSONDecodeError:
            self._error('Could not get addressId')
            return []
        address_id = ''
        if isinstance(adata, list) and adata and isinstance(adata[0], dict):
            address_id = adata[0].get('addressId', '')

        if not address_id:
            self._error('Empty addressId')
            return []

        url2 = f'{self._GCF_BASE}/organisations/{org_id}/address/{address_id}/calendar'
        self._debug(f'GET {url_for_log(url2)}')
        raw2 = http_get(url2, headers={'authorization': id_token})
        try:
            cal = json.loads(raw2)
        except json.JSONDecodeError:
            self._error('Calendar JSON parse error')
            return []

        if not isinstance(cal, list):
            self._error('Unexpected calendar response format')
            return []
        results = []
        for record in cal:
            if not isinstance(record, dict):
                continue
            gtype = record.get('fraction', '')
            d = parse_iso_date(record.get('collectionDate', ''))
            if d and d >= today:
                results.append(self._make_entry(gtype, d))

        results.sort(key=lambda x: x['date'])
        return results

    def _get_id_token(self):
        refresh_token = self._load_refresh_token()
        if len(refresh_token) >= 200:
            return self._refresh_id_token(refresh_token)
        return self._signup_and_get_token()

    def _load_refresh_token(self):
        try:
            with open(self._token_file, 'r') as f:
                return f.read().strip()
        except Exception:
            return ''

    def _save_refresh_token(self, token):
        try:
            with open(self._token_file, 'w') as f:
                f.write(token)
        except Exception:
            return
        try:
            os.chmod(self._token_file, 0o600)
        except OSError as exc:
            self._debug(f'Could not restrict permissions on {self._token_file}: {exc}')

    def _signup_and_get_token(self):
        url = (f'https://www.googleapis.com/identitytoolkit/v3/relyingparty/'
               f'signupNewUser?key={self._FIREBASE_KEY}')
        raw = http_post(url, b'', headers={'Content-Length': '0'})
        try:
            data = json.loads(raw)
            if not isinstance(data, dict):
                raise json.JSONDecodeError('not an object', raw, 0)
            id_token = data.get('idToken', '')
            refresh_token = data.get('refreshToken', '')
            if refresh_token:
                self._save_refresh_token(refresh_token)
            return id_token
        except json.JSONDecodeError:
            self._error('Could not get Firebase signup token')
            return ''

    def _refresh_id_token(self, refresh_token):
        url = f'https://securetoken.googleapis.com/v1/token?key={self._FIREBASE_KEY}'
        post_data = f'grant_type=refresh_token&refresh_token={urllib.parse.quote(refresh_token)}'.encode()
        req = urllib.request.Request(
            url, data=post_data, method='POST',
            headers={**DEFAULT_HEADERS, 'Content-Type': 'application/x-www-form-urlencoded'},
        )
        status, raw = _http_request_status(req, HTTP_TIMEOUT_SECS)
        if status == 0 or status >= 500:
            # No answer or a server problem: keep the stored token and try
            # again on the next fetch instead of signing up a new user.
            self._debug(f'Token refresh failed (status {status}), keeping the stored token')
            return ''
        if status != 200:
            # 400/401/403: Firebase refused the refresh token itself.
            self._log('Stored Burgerportaal token was refused, signing in again')
            return self._signup_and_get_token()
        try:
            data = json.loads(raw)
        except json.JSONDecodeError:
            return ''
        if not isinstance(data, dict):
            return ''
        new_refresh = data.get('refresh_token', '')
        if new_refresh:
            self._save_refresh_token(new_refresh)
        return data.get('id_token', '')


# --------------------------------------------------------------------------------------------
# Module 11: rmn (alias)
# --------------------------------------------------------------------------------------------

# Provider 11 is the same as Burgerportaal (10) with BPName "rmn". It stays
# selectable for existing hardware, but BasePlugin.onStart maps it to 10.


# --------------------------------------------------------------------------------------------
# Module 12: m_deafvalapp
# --------------------------------------------------------------------------------------------

class DeAfvalAppModule(GarbageModule):
    name = 'DeAfvalApp'

    def fetch(self, zipcode, housenr, housenrsuf, extra):
        today = datetime.date.today()
        url = (
            f'https://dataservice.deafvalapp.nl/dataservice/DataServiceServlet'
            f'?service=OPHAALSCHEMA&land=NL&postcode={zipcode}'
            f'&straatId=0&huisnr={housenr}{housenrsuf or ""}'
        )
        self._log(f'GET {redact_url(url)}')
        raw = http_get(url)
        if not raw:
            self._error('Empty response')
            return []

        results = []
        for line in raw.splitlines():
            parts = line.strip().split(';')
            if len(parts) < 2:
                continue
            gtype = parts[0].strip()
            if not gtype or gtype.lower() == 'garbagedate':
                continue
            for dstr in parts[1:]:
                dstr = dstr.strip()
                if not dstr:
                    continue
                m = re.match(r'(\d+)-(\d+)-(\d{4})', dstr)
                if m:
                    try:
                        d = datetime.date(int(m.group(3)), int(m.group(2)), int(m.group(1)))
                        if d >= today:
                            results.append(self._make_entry(gtype, d))
                    except ValueError:
                        pass

        results.sort(key=lambda x: x['date'])
        return results


# --------------------------------------------------------------------------------------------
# Module 13: m_zuidlimburg
# --------------------------------------------------------------------------------------------

class ZuidLimburgModule(GarbageModule):
    name = 'ZuidLimburg'

    def fetch(self, zipcode, housenr, housenrsuf, extra):
        today = datetime.date.today()
        url = (
            f'https://www.rd4info.nl/NSI/Burger/Aspx/afvalkalender_public_text.aspx'
            f'?pc={zipcode}&nr={housenr}{housenrsuf or ""}&t'
        )
        self._log(f'GET {redact_url(url)}')
        html = http_get(url)
        if not html:
            self._error('Empty response')
            return []

        m = re.search(r'<div id="Afvalkalender1_pnlAfvalKalender">(.*?)</div>', html, re.DOTALL)
        if not m:
            self._error('Could not find calendar section in HTML')
            return []
        section = m.group(1)

        results = []
        for row in re.finditer(r'<td>.*?\s+(.*?)</td><td>(.*?)</td>', section, re.DOTALL):
            dstr = re.sub(r'\s+', ' ', row.group(1)).strip()
            gtype = row.group(2).strip()
            d = self._parse_date(dstr, today)
            if d and d >= today:
                results.append(self._make_entry(gtype, d))

        results.sort(key=lambda x: x['date'])
        return results

    @staticmethod
    def _parse_date(s, today):
        parts = s.strip().split()
        try:
            if len(parts) >= 2:
                dd = int(parts[0])
                mm = month_from_name(parts[1])
                has_year = len(parts) > 2 and parts[-1].isdigit() and len(parts[-1]) == 4
                yyyy = int(parts[-1]) if has_year else today.year
                if mm:
                    d = datetime.date(yyyy, mm, dd)
                    if not has_year and d < today:
                        d = datetime.date(yyyy + 1, mm, dd)
                    return d
        except (ValueError, TypeError):
            pass
        return None


# --------------------------------------------------------------------------------------------
# Module 14: m_montferland
# --------------------------------------------------------------------------------------------

class MontferlandModule(GarbageModule):
    name = 'Montferland'
    _BASE = 'https://afvalwijzer.afvaloverzicht.nl'
    _PWD = urllib.parse.quote('gsd$2014')

    def fetch(self, zipcode, housenr, housenrsuf, extra):
        today = datetime.date.today()

        url = (
            f'{self._BASE}/Login.ashx?Username=GSD&Password={self._PWD}'
            f'&Postcode={zipcode}&Huisnummer={housenr}&Toevoeging={housenrsuf or ""}'
        )
        self._log(f'GET {redact_url(url)}')
        raw = http_get(url)
        if not raw or raw.strip().startswith('[]'):
            self._error('Could not get address info - check Zipcode/Housenr')
            return []
        try:
            adata = json.loads(raw)
        except json.JSONDecodeError:
            self._error('Address JSON parse error')
            return []
        if not isinstance(adata, list) or not adata or not isinstance(adata[0], dict):
            self._error('Unexpected address response format')
            return []
        adres_id = adata[0].get('AdresID', '')
        admin_id = adata[0].get('AdministratieID', '')
        if not adres_id or not admin_id:
            self._error('No AdresID or AdministratieID in response')
            return []

        date_str = urllib.parse.quote(today.strftime('%d/%m/%Y 01:00:00 AM'))

        def url_for_year(year):
            return (
                f'{self._BASE}/OphaalDatums.ashx?ADM_ID={admin_id}'
                f'&Username=GSD&Password={self._PWD}'
                f'&ADR_ID={adres_id}&Jaar={year}&Date={date_str}'
            )

        def parse_records(items, today):
            entries = []
            if not isinstance(items, list):
                return entries
            for record in items:
                if not isinstance(record, dict):
                    continue
                gtype = record.get('Soort', '')
                d = parse_iso_date(record.get('Datum', ''))
                if d and d >= today:
                    entries.append(self._make_entry(gtype, d))
            return entries

        return self._fetch_yearly(url_for_year, parse_records)


# --------------------------------------------------------------------------------------------
# Module 15: m_csv_file
# --------------------------------------------------------------------------------------------

class CsvFileModule(GarbageModule):
    name = 'CSV-bestand'

    def fetch(self, zipcode, housenr, housenrsuf, extra):
        csv_path = extra.strip()
        if not csv_path:
            self._error('CSV file path required (use the Extra field)')
            return []
        if not os.path.isfile(csv_path):
            self._error(f'CSV file not found: {csv_path}')
            return []

        today = datetime.date.today()
        try:
            with open(csv_path, 'r', encoding='utf-8') as f:
                content = f.read()
        except OSError as e:
            self._error(f'Could not read CSV file: {e}')
            return []

        results = []
        for line in content.splitlines():
            parts = line.strip().split(';')
            if len(parts) < 2:
                continue
            dstr = parts[0].strip()
            gtype = parts[1].strip()
            if not gtype or dstr.lower() == 'garbagedate':
                continue
            m = re.match(r'(\d+)-(\d+)-(\d{4})', dstr)
            if m:
                try:
                    d = datetime.date(int(m.group(3)), int(m.group(2)), int(m.group(1)))
                    if d >= today:
                        results.append(self._make_entry(gtype, d))
                except ValueError:
                    pass

        results.sort(key=lambda x: x['date'])
        return results


# --------------------------------------------------------------------------------------------
# Module 16: m_afvalinfo
# --------------------------------------------------------------------------------------------

class AfvalInfoModule(GarbageModule):
    name = 'AfvalInfo'
    _BASE = 'https://trashapi.azurewebsites.net/trash'

    def fetch(self, zipcode, housenr, housenrsuf, extra):
        gemeente = extra.strip()
        if not gemeente:
            self._error('Municipality name required (use the Extra field, e.g. "sliedrecht")')
            return []

        today = datetime.date.today()
        params = urllib.parse.urlencode({
            'Location': gemeente,
            'ZipCode': zipcode,
            'HouseNumber': housenr,
            'HouseNumberSuffix': housenrsuf or '',
        })
        url = f'{self._BASE}?{params}'
        self._log(f'GET {redact_url(url)}')
        raw = http_get(url)
        if not raw:
            self._error('Empty response')
            return []
        try:
            items = json.loads(raw)
        except json.JSONDecodeError as e:
            self._error(f'JSON error: {e}')
            return []

        if not isinstance(items, list):
            self._error('Unexpected response format (expected a JSON array)')
            return []

        results = []
        for item in items:
            if not isinstance(item, dict):
                continue
            gtype = item.get('nameType', '')
            if not gtype:
                continue
            for dstr in item.get('pickupDates', []):
                d = parse_iso_date(dstr)
                if d and d >= today:
                    results.append(self._make_entry(gtype, d))

        results.sort(key=lambda x: x['date'])
        return results


# --------------------------------------------------------------------------------------------
# Module 17: m_reinis
# --------------------------------------------------------------------------------------------

class ReinisModule(GarbageModule):
    """Reinis (Voorne aan Zee, Nissewaard, ...).

    Reinis replaced its Opzet-based site in 2026 with a new platform
    (Scoop, a Next.js site). The old /adressen/<postcode>:<huisnr> endpoint
    now returns 404.

    Flow (no user action needed, only Zipcode and House number):
      1. GET  /postcode  and the JS chunks it loads, to find the id of the
         Next.js server action "ensureAnonSessionAction". The id changes
         when Reinis deploys a new build, so it is looked up every time.
      2. POST /postcode  with header Next-Action: <id> and body
         [{"postcode":..,"huisnummer":..,"toev":..}]  -> sets the anonymous
         session cookies (scoop_at, scoop_rt), bound to that address.
      3. GET  /api/proxy/addresses/lookup?postcode=..&huisnummer=..&toevoeging=..
         -> data.address.id
      4. GET  /api/proxy/pickups/ical-subscription?addressId=<id>
         (needs the session cookie)  -> data.url  (tokenised iCal feed)
      5. GET  <iCal feed>  (public, token in the URL)

    If this ever fails, the "Abonnementslink" from reinis.nl/kalender ->
    "Toevoegen aan agenda" can still be pasted in the Extra field; the plugin
    then reads that iCal feed directly.
    """
    name = 'Reinis'
    _BASE = 'https://reinis.nl'
    _ACTION_NAME = 'ensureAnonSessionAction'
    _ACTION_RE = re.compile(
        r'createServerReference\)\("([0-9a-f]{20,})"[^)]{0,200}?"ensureAnonSessionAction"')
    _CHUNK_RE = re.compile(r'/_next/static/chunks/[A-Za-z0-9_.~-]+\.js')

    def __init__(self) -> None:
        super().__init__()
        self._ical_url = ''
        self._ical_key = ''

    @staticmethod
    def _session_opener():
        import http.cookiejar
        jar = http.cookiejar.CookieJar()
        return urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))

    def _session_get(self, opener, url: str, data: Optional[bytes] = None,
                     headers: Optional[Dict] = None) -> str:
        if STOP_EVENT.is_set():
            return ''
        req = urllib.request.Request(
            url, data=data,
            headers={**DEFAULT_HEADERS, 'Accept': 'application/json, text/html', **(headers or {})},
            method='POST' if data is not None else 'GET')
        try:
            with opener.open(req, timeout=HTTP_TIMEOUT_SECS) as resp:
                return resp.read().decode('utf-8', errors='replace')
        except urllib.error.HTTPError as e:
            self._debug(f'HTTP {e.code} for {url.split("?")[0]}')
            return ''
        except Exception as e:
            self._debug(f'Request failed for {url.split("?")[0]}: {e}')
            return ''

    def _find_session_action_id(self, opener) -> str:
        page = self._session_get(opener, f'{self._BASE}/postcode')
        m = self._ACTION_RE.search(page)
        if m:
            return m.group(1)
        for chunk in dict.fromkeys(self._CHUNK_RE.findall(page)):
            js = self._session_get(opener, self._BASE + chunk)
            if self._ACTION_NAME in js:
                m = self._ACTION_RE.search(js)
                if m:
                    return m.group(1)
        return ''

    def _start_session(self, opener, zipcode: str, housenr: str, housenrsuf: str) -> bool:
        action_id = self._find_session_action_id(opener)
        if not action_id:
            self._debug('Reinis session action not found on /postcode')
            return False
        self._debug(f'Reinis session action: {action_id}')
        args = {'postcode': zipcode.replace(' ', '').upper(), 'huisnummer': housenr, 'toev': housenrsuf or ''}
        self._session_get(
            opener, f'{self._BASE}/postcode',
            data=json.dumps([args]).encode('utf-8'),
            headers={'Next-Action': action_id, 'Accept': 'text/x-component',
                     'Content-Type': 'text/plain;charset=UTF-8'},
        )
        return True

    def _lookup_address_id(self, opener, zipcode: str, housenr: str, housenrsuf: str) -> str:
        query = urllib.parse.urlencode({
            'postcode': zipcode.replace(' ', '').upper(),
            'huisnummer': housenr,
            'toevoeging': housenrsuf or '',
        })
        url = f'{self._BASE}/api/proxy/addresses/lookup?{query}'
        self._debug(f'GET {redact_url(url, zipcode, housenr, housenrsuf)}')
        raw = self._session_get(opener, url)
        if not raw:
            self._error('Empty address lookup response - check Zipcode and Housenr')
            return ''
        try:
            jdata = json.loads(raw)
        except json.JSONDecodeError:
            self._error('Address lookup JSON parse error')
            return ''
        if not isinstance(jdata, dict):
            self._error('Unexpected address lookup response format')
            return ''
        data = jdata.get('data') if isinstance(jdata.get('data'), dict) else {}
        error = jdata.get('error') if isinstance(jdata.get('error'), dict) else {}
        address = data.get('address') if isinstance(data.get('address'), dict) else {}
        if not address.get('id'):
            reason = data.get('reason') or error.get('code')
            self._error(f'Address not found at Reinis ({reason or "no id"}) - check Zipcode, Housenr and Suffix')
            return ''
        return address['id']

    def _resolve_ical_url(self, zipcode: str, housenr: str, housenrsuf: str) -> str:
        opener = self._session_opener()
        # Start an anonymous session for this address (sets the session cookie).
        self._start_session(opener, zipcode, housenr, housenrsuf)
        address_id = self._lookup_address_id(opener, zipcode, housenr, housenrsuf)
        if not address_id:
            return ''
        self._debug(f'addressId: {address_id}')
        raw = self._session_get(
            opener,
            f'{self._BASE}/api/proxy/pickups/ical-subscription?addressId={urllib.parse.quote(address_id)}',
        )
        try:
            jdata = json.loads(raw) if raw else {}
        except json.JSONDecodeError:
            jdata = {}
        data = jdata.get('data') if isinstance(jdata, dict) else None
        url = data.get('url', '') if isinstance(data, dict) else ''
        if not url:
            self._error(
                'Could not get the Reinis calendar link automatically. As a workaround: open '
                'reinis.nl/kalender, enter your address, click "Toevoegen aan agenda" -> "Link kopiëren" '
                'and paste that link in the Extra field (the link does not expire).'
            )
        return url

    def fetch(self, zipcode, housenr, housenrsuf, extra):
        extra = (extra or '').strip()
        if extra.lower().startswith('webcal://'):
            extra = 'https://' + extra[len('webcal://'):]

        if extra.lower().startswith('http'):
            ical_url = extra
        else:
            key = f'{zipcode}|{housenr}|{housenrsuf}'
            if not self._ical_url or self._ical_key != key:
                self._ical_url = self._resolve_ical_url(zipcode, housenr, housenrsuf)
                self._ical_key = key
            ical_url = self._ical_url
        if not ical_url:
            return []

        self._debug(f'GET {ical_url.split("?")[0]}')
        ical = http_get(ical_url)
        if not ical or 'BEGIN:VCALENDAR' not in ical:
            self._error('Empty or invalid iCal response from Reinis')
            # Force a fresh calendar link next time.
            self._ical_url = ''
            return []
        return parse_ical_events(ical, datetime.date.today(), strip_suffix=r'\s+inzameling')


# --------------------------------------------------------------------------------------------
# Module 18: hvc_api  (HVC Groep inzamelkalender)
# --------------------------------------------------------------------------------------------

class HvcGroepModule(OpzetApiModule):
    """HVC Groep inzamelkalender.

    HVC gebruikt de Opzet-engine maar met afwijkende URL-structuur:
      bagId:    GET /adressen/<postcode>:<huisnr>        (geen /rest/ prefix)
      kalender: GET /rest/adressen/<bagId>/kalender/<year>
      stromen:  GET /rest/adressen/<bagId>/afvalstromen
    """
    name = 'HVC Groep'
    _HOSTNAME = 'inzamelkalender.hvcgroep.nl'

    def _get_bag_id(self, hostname, zipcode, housenr, housenrsuf):
        # HVC gebruikt /adressen/ (zonder /rest/) en dubbele punt als separator
        addr = f'{zipcode}:{housenr}'
        if housenrsuf:
            addr += f':{housenrsuf}'
        url = f'https://{hostname}/adressen/{addr}'
        self._debug(f'GET {redact_url(url, zipcode, housenr, housenrsuf)}')
        raw = http_get(url)
        if not raw or raw.strip().startswith('[]'):
            self._error('Empty or [] address response - check Zipcode, Housenr and Suffix')
            return ''
        try:
            adata = json.loads(raw)
        except json.JSONDecodeError:
            self._error('Address JSON parse error')
            self._debug(f'Address response: {raw[:200]!r}')
            return ''
        if not isinstance(adata, list) or not adata:
            self._error('Unexpected address response format')
            self._debug(f'Address response: {raw[:200]!r}')
            return ''
        bag_id = self._pick_bag_id(adata, housenrsuf)
        if not bag_id:
            first = adata[0] if isinstance(adata[0], dict) else {}
            self._error(f'bagId missing in response keys: {list(first.keys())}')
        return bag_id

    def fetch(self, zipcode, housenr, housenrsuf, extra):
        return super().fetch(zipcode, housenr, housenrsuf, self._HOSTNAME)


# --------------------------------------------------------------------------------------------
# Module registry
# --------------------------------------------------------------------------------------------

MODULES: Dict[str, GarbageModule] = {
    '1':  MijnAfvalwijzerModule(),
    '2':  MijnAfvalwijzerApiModule(),
    '3':  XimmioModule(),
    '4':  RovaApiModule(),
    '5':  Rd4ApiModule(),
    '6':  OpzetModule(),
    '7':  OpzetApiModule(),
    '8':  RecycleAppBeModule(),
    '9':  OmrinModule(),
    '10': BurgerportaalModule(),
    '12': DeAfvalAppModule(),
    '13': ZuidLimburgModule(),
    '14': MontferlandModule(),
    '15': CsvFileModule(),
    '16': AfvalInfoModule(),
    '17': ReinisModule(),
    '18': HvcGroepModule(),
}

# --------------------------------------------------------------------------------------------
# Domoticz Plugin class
# --------------------------------------------------------------------------------------------

class BasePlugin:
    UNIT_TEXT   = 1  # Garbage Calendar text-device
    UNIT_NOTIFY = 2  # Garbage notification device
    HEARTBEAT_SECS = 30
    # Minimum time between retries of a failing fetch (empty result or
    # exception), so a persistently failing remote site is not hammered
    # every single 30s heartbeat.
    FETCH_RETRY_BACKOFF_SECS = 20 * 60
    # How long onStop waits for a running fetch. Domoticz itself gives up
    # on plugin threads after ~10 s, so stay below that (and above
    # HTTP_TIMEOUT_SECS, so a request in progress can finish).
    STOP_JOIN_SECS = 9

    def __init__(self):
        self._module: Optional[GarbageModule] = None
        self._zipcode = ''
        self._housenr = ''
        self._housenrsuf = ''
        self._extra = ''
        self._show_events = 3
        self._update_hour = 2
        self._update_min = 30
        self._today_to_min = 14 * 60
        self._tomorrow_until_min = 16 * 60
        self._notify_enabled = False
        self._notify_time_min = 7 * 60
        self._notify_level = 1
        self._notify_subsystem = ''
        self._notify_sent_date: Optional[datetime.date] = None
        self._last_fetch_date: Optional[datetime.date] = None
        self._last_failed_fetch_time: Optional[datetime.datetime] = None
        self._cached_results: List[Dict] = []
        self._fetching = False
        self._thread: Optional[threading.Thread] = None
        self._lock = threading.Lock()
        self._cache_file = ''
        self._cache_key = ''
        # Set by the fetch thread; the cache file is written on the main
        # thread only (onHeartbeat), so two writers never share the tmp file.
        self._cache_dirty = False
        self.imageID = -1
        self._label_today = _CONFIG_DEFAULTS['LabelToday']
        self._label_tomorrow = _CONFIG_DEFAULTS['LabelTomorrow']
        self._label_nodata = _CONFIG_DEFAULTS['LabelNoData']

    @staticmethod
    def _param(field, default=''):
        """A hardware setting, or *default* when it is empty."""
        raw = Parameters.get(field, '')
        if raw is None or str(raw).strip() == '':
            return default
        return str(raw).strip()

    def _read_boolean_parameter(self, field, default=False):
        raw = Parameters.get(field, "true" if default else "false")
        return str(raw).strip().lower() in ("true", "1", "yes", "on")

    def onStart(self):
        STOP_EVENT.clear()
        Domoticz.Heartbeat(self.HEARTBEAT_SECS)

        if self._read_boolean_parameter('EnableDebug', False):
            Domoticz.Debugging(1)
            Domoticz.Log('Debug logging enabled')

        module_key = self._param('Provider', '2')
        # A postcode typed as '1234 AB' would put a space in the request URL,
        # which urllib refuses (InvalidURL), so normalise it to '1234AB'.
        self._zipcode = self._param('Zipcode').replace(' ', '').upper()
        self._housenr = self._param('HouseNumber').replace(' ', '')
        self._housenrsuf = self._param('Suffix').replace(' ', '')
        self._extra = self._param('ExtraValue')
        if module_key == '11':
            # Former separate "rmn" provider: Burgerportaal with BPName rmn.
            module_key, self._extra = '10', 'rmn'
            Domoticz.Log('Provider 11 (rmn) is handled as 10 (burgerportaal) with BPName "rmn".')

        # Mask this instance's address everywhere it could end up in the log.
        set_log_redact_values(
            self._zipcode,
            self._zipcode.replace(' ', ''),
            self._zipcode.replace(' ', '').upper(),
            self._zipcode.replace(' ', '').lower(),
            self._housenr,
            f'{self._housenr}{self._housenrsuf}',
        )

        cfg = _read_config()

        try:
            self._show_events = max(1, int(cfg['ShowEvents'] or '3'))
        except ValueError:
            self._show_events = 3

        update_min = _parse_hhmm_to_min(cfg['UpdateTime'], 2 * 60 + 30)
        self._update_hour = update_min // 60
        self._update_min = update_min % 60

        self._today_to_min = _parse_hhmm_to_min(cfg['TodayTime'], 14 * 60)
        self._tomorrow_until_min = _parse_hhmm_to_min(cfg['TomorrowTime'], 16 * 60)
        self._notify_enabled = self._param('Notification', 'false').lower() == 'true'
        if self._notify_enabled and not hasattr(Domoticz, 'SendNotification'):
            Domoticz.Error(
                'Notification is enabled, but this Domoticz version has no Domoticz.SendNotification() '
                'for plugins - notifications are disabled. The Container device still works.'
            )
            self._notify_enabled = False
        self._notify_time_min = _parse_hhmm_to_min(cfg['NotifyTime'], 7 * 60)
        try:
            self._notify_level = max(-2, min(2, int(cfg['NotifyLevel'] or '1')))
        except ValueError:
            self._notify_level = 1
        self._notify_subsystem = cfg['NotifySubSystem'].strip()

        self._label_today = cfg['LabelToday'] or _CONFIG_DEFAULTS['LabelToday']
        self._label_tomorrow = cfg['LabelTomorrow'] or _CONFIG_DEFAULTS['LabelTomorrow']
        self._label_nodata = cfg['LabelNoData'] or _CONFIG_DEFAULTS['LabelNoData']

        try:
            # The zip file on disk keeps its historical short name, but the
            # icon's Base (in icons.txt, used as the Images dict key) must
            # start with this plugin's key ("GarbageCalendar") - Domoticz
            # only loads a plugin's pre-existing custom icons into Images at
            # startup when Base LIKE '<PluginKey>%'.
            if "GarbageCalendar" not in Images:
                Domoticz.Image("Garbage.zip").Create()
            if "GarbageCalendar" in Images:
                self.imageID = Images["GarbageCalendar"].ID
            else:
                Domoticz.Error("Unable to load icon pack 'Garbage.zip'")
        except Exception as e:
            Domoticz.Error(f"Error loading icon pack 'Garbage': {e}")

        self._module = MODULES.get(module_key)
        if not self._module:
            Domoticz.Error(f'Unknown module key: "{module_key}". Check Provider parameter.')
            return

        Domoticz.Log(
            f'Garbage Calendar started | module: {self._module.name} | '
            f'address: {"set" if self._zipcode and self._housenr else "not set"} | '
            f'refresh at: {self._update_hour:02d}:{self._update_min:02d} | '
            f'events: {self._show_events} | '
            f'today until: {self._today_to_min // 60:02d}:{self._today_to_min % 60:02d} | '
            f'tomorrow from: {self._tomorrow_until_min // 60:02d}:{self._tomorrow_until_min % 60:02d} | '
            f'notification: {"on" if self._notify_enabled else "off"}'
            + (f' at {self._notify_time_min // 60:02d}:{self._notify_time_min % 60:02d}'
               + (f' subsystem: {self._notify_subsystem}' if self._notify_subsystem else '')
               if self._notify_enabled else '')
        )

        if self.UNIT_TEXT not in Devices:
            self._create_text_device()
            Domoticz.Log('Text device "Calendar" created')

        if self.UNIT_NOTIFY not in Devices:
            self._create_notify_device()
            Domoticz.Log('Text device "Container" created')

        self._apply_icon_to_existing_devices()

        # Restore the last known calendar so the devices show data straight
        # away, even when the provider is unreachable right after a restart.
        hardware_id = str(Parameters.get('HardwareID', '') or '0')
        self._cache_file = os.path.join(_PLUGIN_DIR, f'gc_cache_{hardware_id}.json')
        self._cache_key = hashlib.sha256(
            f'{module_key}|{self._zipcode}|{self._housenr}|{self._housenrsuf}|{self._extra}'.encode('utf-8')
        ).hexdigest()
        self._load_cache()
        self._update_device()

        self._trigger_fetch()

    def onStop(self):
        STOP_EVENT.set()
        thread = self._thread
        if thread is not None and thread.is_alive():
            Domoticz.Log('Waiting for running fetch to finish...')
            thread.join(timeout=self.STOP_JOIN_SECS)
            if thread.is_alive():
                Domoticz.Error('Fetch thread did not stop in time')
        Domoticz.Log('Garbage Calendar stopped')

    def onHeartbeat(self):
        if not self._module:
            return

        now = datetime.datetime.now()
        today = now.date()

        with self._lock:
            already_fetched_today = (self._last_fetch_date == today)
            last_failed = self._last_failed_fetch_time
            cache_dirty = self._cache_dirty
            self._cache_dirty = False
        if cache_dirty:
            self._save_cache()

        # Always refresh the devices from the cache: the Today/Tomorrow
        # labels and the notification depend on the clock, not only on new
        # data. _update_device only writes when the text actually changes,
        # and this is the (main/callback) thread that may touch Devices[...].
        self._update_device()

        if not already_fetched_today:
            past_update_time = (
                now.hour > self._update_hour or
                (now.hour == self._update_hour and now.minute >= self._update_min)
            )
            if past_update_time:
                if (
                    last_failed is not None and
                    (now - last_failed).total_seconds() < self.FETCH_RETRY_BACKOFF_SECS
                ):
                    return
                self._trigger_fetch()

    def _create_text_device(self):
        image_kwarg = {'Image': self.imageID} if self.imageID >= 0 else {}
        Domoticz.Device(Name='Calendar', Unit=self.UNIT_TEXT,
                        TypeName='Text', Used=1, **image_kwarg).Create()

    def _create_notify_device(self):
        image_kwarg = {'Image': self.imageID} if self.imageID >= 0 else {}
        Domoticz.Device(Name='Container', Unit=self.UNIT_NOTIFY,
                        TypeName='Text', Used=1, **image_kwarg).Create()

    def _apply_icon_to_existing_devices(self):
        """Give devices created before the icon pack loaded the plugin icon."""
        if self.imageID < 0:
            return
        for unit in (self.UNIT_TEXT, self.UNIT_NOTIFY):
            # Only devices that still have the default icon (0): an icon the
            # user picked is kept.
            if unit in Devices and Devices[unit].Image == 0:
                Devices[unit].Update(nValue=Devices[unit].nValue,
                                     sValue=Devices[unit].sValue,
                                     Image=self.imageID)

    # ----------------------------------------------------------------------------------------
    # Cache (last good calendar + date of the last notification), per hardware instance
    # ----------------------------------------------------------------------------------------

    def _load_cache(self):
        try:
            with open(self._cache_file, 'r', encoding='utf-8') as fh:
                data = json.load(fh)
        except FileNotFoundError:
            return
        except (OSError, ValueError) as exc:
            Domoticz.Debug(f'[GC] Could not read cache: {exc}')
            return
        if not isinstance(data, dict) or data.get('key') != self._cache_key:
            Domoticz.Debug('[GC] Cache belongs to other settings - ignored')
            return
        results = []
        for item in data.get('results') or []:
            if not isinstance(item, dict):
                continue
            d = parse_iso_date(str(item.get('date', '')))
            if d:
                results.append({'type': str(item.get('type', '')), 'date': d})
        results.sort(key=lambda x: x['date'])
        with self._lock:
            self._cached_results = results
        self._notify_sent_date = parse_iso_date(str(data.get('notify_sent', '') or ''))
        Domoticz.Debug(f'[GC] Restored {len(results)} cached event(s)')

    def _save_cache(self):
        if not self._cache_file:
            return
        with self._lock:
            results = list(self._cached_results)
        data = {
            'key': self._cache_key,
            'results': [{'type': r['type'], 'date': r['date'].isoformat()} for r in results],
            'notify_sent': self._notify_sent_date.isoformat() if self._notify_sent_date else '',
        }
        tmp = self._cache_file + '.tmp'
        try:
            with open(tmp, 'w', encoding='utf-8') as fh:
                json.dump(data, fh)
            os.replace(tmp, self._cache_file)
        except OSError as exc:
            Domoticz.Debug(f'[GC] Could not write cache: {exc}')

    # ----------------------------------------------------------------------------------------
    # Fetching (background thread)
    # ----------------------------------------------------------------------------------------

    def _trigger_fetch(self):
        with self._lock:
            if self._fetching:
                return
            self._fetching = True
        self._thread = threading.Thread(target=self._do_fetch, name='GarbageFetch', daemon=True)
        self._thread.start()

    def _do_fetch(self):
        # Runs in a background threading.Thread (see _trigger_fetch). It does
        # ONLY the network fetch/parsing and hands the outcome back through
        # _cached_results/_last_fetch_date/_last_failed_fetch_time - it must
        # NEVER touch Devices[...] or call Domoticz.SendNotification()
        # itself, since those are not safe to use outside Domoticz's own
        # callback thread. onHeartbeat (main thread) picks the new data up.
        name = self._module.name
        try:
            Domoticz.Log(f'Fetching calendar data from {name}...')
            results = self._module.fetch(
                self._zipcode,
                self._housenr,
                self._housenrsuf,
                self._extra,
            )
            if STOP_EVENT.is_set():
                return
            with self._lock:
                if results:
                    # A genuinely non-empty, successfully parsed result -
                    # this counts as "fetched today" so we don't retry
                    # until the next scheduled UpdateTime.
                    self._cached_results = results
                    self._last_fetch_date = datetime.date.today()
                    self._last_failed_fetch_time = None
                    self._cache_dirty = True
                else:
                    # An empty result can't be distinguished here from a
                    # silently-swallowed HTTP/parse failure inside the
                    # module, so treat it like a failure: don't mark today
                    # as fetched and record the failure time so the
                    # retry-backoff in onHeartbeat applies. Keep whatever
                    # was cached previously.
                    self._last_failed_fetch_time = datetime.datetime.now()
            if results:
                Domoticz.Log(f'Fetch complete: {len(results)} upcoming event(s) found')
            else:
                Domoticz.Error(
                    f'Fetch from {name} returned no upcoming events - keeping the previous '
                    f'calendar, retrying in {self.FETCH_RETRY_BACKOFF_SECS // 60} minutes'
                )
        except Exception as e:
            Domoticz.Error(f'Fetch error ({name}): {type(e).__name__}: {e}')
            with self._lock:
                self._last_failed_fetch_time = datetime.datetime.now()
        finally:
            with self._lock:
                self._fetching = False

    # ----------------------------------------------------------------------------------------
    # Devices and notification (main thread only)
    # ----------------------------------------------------------------------------------------

    def _update_device(self):
        today = datetime.date.today()

        with self._lock:
            future = [r for r in self._cached_results if r['date'] >= today]

        # Pass the full future list to the notify helper before slicing for display
        self._update_notify_devices(future)

        future = future[:self._show_events]

        if not future:
            text = self._label_nodata
        else:
            lines = []
            tomorrow = today + datetime.timedelta(days=1)
            for r in future:
                if r['date'] == today:
                    date_str = self._label_today
                elif r['date'] == tomorrow:
                    date_str = self._label_tomorrow
                else:
                    date_str = format_date(r['date'])
                display_type = apply_type_alias(r['type'])
                date_str = html.escape(date_str)

                date_cell = (
                    "<span style='color:#969696;font-weight:bold;'>"
                    f"{date_str}"
                    "</span>"
                )

                # Coloured label only: the Domoticz dashboard strips <img>
                # tags from a Text device, so provider icons can't be shown.
                icon_cell = WASTE_ICONS.get(
                    display_type,
                    f"<span style='color:#999;'>{html.escape(display_type)}</span>"
                )

                # One compact row per pickup, right-aligned like the value of
                # every other device: the date, then the waste type in a
                # fixed-width, right-aligned column so the types line up, just
                # like on the Devices page. No calendar icon and no stretched
                # row, so the row is only as wide as its text.
                lines.append(
                    "<div style='white-space:nowrap;'>"
                    f"{date_cell}"
                    "<span style='display:inline-block;min-width:5em;"
                    f"padding-left:0.4em;text-align:right;'>{icon_cell}</span>"
                    "</div>"
                )

            # One block for the whole list, with inline styles only, so it
            # can't restyle any other tile. On the mobile dashboard all devices
            # of a section share one table, so a wide value here would widen
            # the value column for every row; short rows avoid that.
            # overflow:hidden keeps it next to the floated device image on the
            # Devices page instead of letting the last lines slide under it.
            text = (
                "<div style='display:block;overflow:hidden;"
                "text-align:right;line-height:1.5;'>"
                + ''.join(lines)
                + "</div>"
            )

        if self.UNIT_TEXT not in Devices:
            self._create_text_device()

        if Devices[self.UNIT_TEXT].sValue != text:
            Devices[self.UNIT_TEXT].Update(nValue=0, sValue=text)

    @staticmethod
    def _types_on(future: List[Dict], day: datetime.date) -> str:
        """All waste types collected on *day*, e.g. 'GFT + PMD' (empty if none)."""
        types: List[str] = []
        for entry in future:
            if entry['date'] > day:
                break
            if entry['date'] == day:
                t = apply_type_alias(entry['type'])
                if t and t not in types:
                    types.append(t)
        return ' + '.join(types)

    def _send_notify_if_needed(self, today_types: str, tomorrow_types: str) -> None:
        """Send a Domoticz notification (e-mail / push) at the configured NotifyTime."""
        if not self._notify_enabled:
            return

        now = datetime.datetime.now()
        today = now.date()
        current_minutes = now.hour * 60 + now.minute

        if current_minutes < self._notify_time_min:
            return
        if self._notify_sent_date == today:
            return

        if today_types:
            subject = f'{self._label_today}: {today_types}'
        elif tomorrow_types:
            subject = f'{self._label_tomorrow}: {tomorrow_types}'
        else:
            return

        # Mark as handled first, so a failing notification is not retried
        # (and logged) every 30 s heartbeat for the rest of the day.
        self._notify_sent_date = today
        try:
            kwargs = {
                'Subject':  subject,
                'Body':     subject,
                'Priority': self._notify_level,
            }
            if self._notify_subsystem:
                kwargs['SubSystem'] = self._notify_subsystem
            Domoticz.SendNotification(**kwargs)
            Domoticz.Log(f'[GC] Notificatie verstuurd: {subject}')
        except Exception as exc:
            Domoticz.Error(f'[GC] Notificatie versturen mislukt: {type(exc).__name__}: {exc}')
        self._save_cache()

    def _update_notify_devices(self, future: List[Dict]) -> None:
        now = datetime.datetime.now()
        today = now.date()
        tomorrow = today + datetime.timedelta(days=1)
        current_minutes = now.hour * 60 + now.minute

        today_types = self._types_on(future, today)
        tomorrow_types = self._types_on(future, tomorrow)
        today_html = html.escape(today_types)
        tomorrow_html = html.escape(tomorrow_types)

        # Emoji variant
        ICON = "<span style='font-size:1.5em;'>&#x267B;&#xFE0F;</span>"

        notify_text = ''
        if today_types and current_minutes < self._today_to_min:
            notify_text = (f"{ICON} <span style='color:#969696;'>{html.escape(self._label_today)} : </span> "
                           f"{today_html}")
        elif tomorrow_types and current_minutes >= self._tomorrow_until_min:
            notify_text = (f"{ICON} <span style='color:#969696;'>{html.escape(self._label_tomorrow)} : </span> "
                           f"{tomorrow_html}")

        if self.UNIT_NOTIFY not in Devices:
            self._create_notify_device()
        if Devices[self.UNIT_NOTIFY].sValue != notify_text:
            Devices[self.UNIT_NOTIFY].Update(nValue=0, sValue=notify_text)

        self._send_notify_if_needed(today_types, tomorrow_types)


# --------------------------------------------------------------------------------------------------------------------------------------------------------
# Domoticz module-level callbacks
# --------------------------------------------------------------------------------------------------------------------------------------------------------

_plugin = BasePlugin()

def onStart():
    _plugin.onStart()

def onStop():
    _plugin.onStop()

def onHeartbeat():
    _plugin.onHeartbeat()
