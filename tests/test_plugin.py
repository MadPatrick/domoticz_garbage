"""Unit tests for the Garbage Calendar plugin, against a fake Domoticz.

Run from the repository root:  python3 -m unittest discover -s tests -v
No extra packages are needed. The plugin is copied to a temporary folder
for each test, because it writes config.txt and its cache next to plugin.py.
"""
import builtins
import datetime
import importlib.util
import json
import os
import shutil
import sys
import tempfile
import unittest

TESTS_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_DIR = os.path.dirname(TESTS_DIR)
sys.path.insert(0, TESTS_DIR)

import Domoticz  # noqa: E402  (the fake module in this folder)

TODAY = datetime.date.today()


def load_plugin(folder):
    spec = importlib.util.spec_from_file_location("garbage_plugin", os.path.join(folder, "plugin.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def ddmmyyyy(days_from_today):
    d = TODAY + datetime.timedelta(days=days_from_today)
    return f"{d.day:02d}-{d.month:02d}-{d.year}"


class PluginTestCase(unittest.TestCase):

    def setUp(self):
        Domoticz.reset()
        self.folder = tempfile.mkdtemp()
        for name in ("plugin.py", "config.example.txt", "Garbage.zip"):
            shutil.copy(os.path.join(REPO_DIR, name), self.folder)
        self.csv = os.path.join(self.folder, "calendar.csv")
        self.write_csv([(0, "GFT"), (1, "PMD"), (1, "Papier"), (5, "Restafval")])
        builtins.Parameters = {
            "Provider": "15", "ExtraValue": self.csv, "Zipcode": "1234AB", "HouseNumber": "5",
            "Suffix": "", "Notification": "true", "EnableDebug": "false", "HardwareID": "3",
        }
        self.plugin = load_plugin(self.folder)
        self.p = self.plugin._plugin

    def tearDown(self):
        self.plugin.onStop()
        shutil.rmtree(self.folder, ignore_errors=True)

    def write_csv(self, rows):
        with open(self.csv, "w", encoding="utf-8") as fh:
            for offset, waste in rows:
                fh.write(f"{ddmmyyyy(offset)};{waste}\n")

    def start(self):
        self.plugin.onStart()
        self.p._thread.join(5)
        self.plugin.onHeartbeat()


class StartAndDevicesTest(PluginTestCase):

    def test_config_created_from_example(self):
        self.start()
        self.assertTrue(os.path.isfile(os.path.join(self.folder, "config.txt")))
        self.assertEqual(self.p._label_today, "Vandaag")
        self.assertEqual(self.p._today_to_min, 14 * 60)

    def test_calendar_device(self):
        self.start()
        text = Devices[1].sValue
        self.assertIn("Vandaag", text)
        self.assertIn("Morgen", text)
        self.assertIn("GFT", text)
        self.assertNotIn("<img", text)
        self.assertEqual(Devices[1].Image, 7)

    def test_calendar_layout_is_compact_without_icon(self):
        # Issue #31: no calendar icon and no stretched flex row, so the value
        # stays narrow and right-aligned like the other dashboard tiles.
        self.start()
        text = Devices[1].sValue
        self.assertNotIn("&#128197;", text)
        self.assertNotIn("\U0001F4C5", text)
        self.assertNotIn("display:flex", text)
        self.assertNotIn("space-between", text)
        self.assertNotIn("<style", text)
        self.assertNotIn("class=", text)
        self.assertTrue(text.startswith("<div style='display:block;overflow:hidden;text-align:right;"))
        self.assertEqual(text.count("<div style='white-space:nowrap;'>"), min(4, self.p._show_events))
        # Waste type flush right in its column, the same as the normal layout.
        self.assertIn("min-width:5em;padding-left:0.4em;text-align:right;'>", text)
        self.assertNotIn("text-align:left", text)

    def test_calendar_rows_keep_date_before_type(self):
        self.start()
        text = Devices[1].sValue
        self.assertLess(text.index("Vandaag"), text.index("GFT"))
        self.assertLess(text.index("Morgen"), text.index("PMD"))

    def test_fetch_thread_never_touches_devices(self):
        self.start()
        self.assertEqual(Domoticz.OFF_THREAD, [])

    def test_cache_written_on_main_thread(self):
        self.plugin.onStart()
        self.p._thread.join(5)
        self.assertFalse(os.path.exists(self.p._cache_file))  # not by the fetch thread
        self.plugin.onHeartbeat()
        with open(self.p._cache_file, encoding="utf-8") as fh:
            cache = json.load(fh)
        self.assertEqual(len(cache["results"]), 4)
        self.assertTrue(all(set(r) == {"type", "date"} for r in cache["results"]))

    def test_cache_restored_when_provider_fails(self):
        self.start()
        self.plugin.onStop()
        os.remove(self.csv)   # provider now "unreachable"
        Domoticz.reset()
        plugin2 = load_plugin(self.folder)
        plugin2.onStart()
        plugin2._plugin._thread.join(5)
        plugin2.onHeartbeat()
        self.assertIn("GFT", Devices[1].sValue)
        plugin2.onStop()

    def test_old_cache_with_icon_url_still_loads(self):
        self.plugin.onStart()
        self.p._thread.join(5)
        with open(self.p._cache_file, "w", encoding="utf-8") as fh:
            json.dump({"key": self.p._cache_key, "notify_sent": "",
                       "results": [{"type": "GFT", "date": TODAY.isoformat(), "icon_url": "https://x/y.png"}]}, fh)
        self.p._load_cache()
        self.assertEqual(self.p._cached_results, [{"type": "GFT", "date": TODAY}])


class ProviderSettingsTest(PluginTestCase):

    def test_provider_11_is_burgerportaal_with_rmn(self):
        calls = []
        self.plugin.MODULES['10'].fetch = lambda *args: calls.append(args) or []
        builtins.Parameters.update({"Provider": "11", "ExtraValue": ""})
        self.plugin.onStart()
        self.p._thread.join(5)
        self.assertIs(self.p._module, self.plugin.MODULES['10'])
        self.assertEqual(calls, [("1234AB", "5", "", "rmn")])

    def test_old_mode_fields_are_not_used_any_more(self):
        builtins.Parameters = {"Provider": "15", "ExtraValue": self.csv, "Mode2": "9999ZZ",
                               "Mode3": "1", "HardwareID": "3"}
        self.plugin.onStart()
        self.p._thread.join(5)
        self.assertEqual(self.p._zipcode, "")
        self.assertEqual(self.p._housenr, "")


    def test_postcode_with_space_is_normalised(self):
        calls = []
        self.plugin.MODULES['15'].fetch = lambda *args: calls.append(args) or []
        builtins.Parameters.update({"Zipcode": "1234 ab", "HouseNumber": " 5", "Suffix": " A"})
        self.plugin.onStart()
        self.p._thread.join(5)
        self.assertEqual(calls, [("1234AB", "5", "A", self.csv)])


class ContainerAndNotificationTest(PluginTestCase):

    def test_two_types_tomorrow_are_combined(self):
        self.write_csv([(1, "PMD"), (1, "Papier")])
        self.start()
        self.p._tomorrow_until_min = 0
        self.plugin.onHeartbeat()
        self.assertIn("PMD + Papier", Devices[2].sValue)

    def test_waste_types_are_escaped(self):
        self.write_csv([(0, "Grof & <Vuil>"), (1, "Grof & <Vuil>")])
        self.start()
        self.p._tomorrow_until_min = 0
        self.plugin.onHeartbeat()
        self.assertIn("Grof &amp; &lt;Vuil&gt;", Devices[1].sValue)
        self.assertNotIn("<Vuil>", Devices[1].sValue)
        self.assertNotIn("<Vuil>", Devices[2].sValue)

    def test_container_text_is_not_white(self):
        self.start()
        self.p._today_to_min = 24 * 60
        self.plugin.onHeartbeat()
        self.assertIn("Vandaag", Devices[2].sValue)
        self.assertNotIn("color:white", Devices[2].sValue)

    def test_notification_sent_once_per_day(self):
        self.start()
        self.p._notify_time_min = 0
        self.plugin.onHeartbeat()
        self.plugin.onHeartbeat()
        self.assertEqual(len(Domoticz.NOTIFICATIONS), 1)
        self.assertEqual(Domoticz.NOTIFICATIONS[0]["Subject"], "Vandaag: GFT")


class IconTest(PluginTestCase):

    def test_icon_chosen_by_user_is_kept(self):
        self.start()
        self.plugin.onStop()
        Devices[1].Image = 42   # picked by the user in Domoticz
        plugin2 = load_plugin(self.folder)
        plugin2.onStart()
        plugin2._plugin._thread.join(5)
        self.assertEqual(Devices[1].Image, 42)
        plugin2.onStop()


class HelperTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        Domoticz.reset()
        cls.folder = tempfile.mkdtemp()
        shutil.copy(os.path.join(REPO_DIR, "plugin.py"), cls.folder)
        cls.m = load_plugin(cls.folder)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.folder, ignore_errors=True)

    def test_format_date(self):
        self.assertEqual(self.m.format_date(datetime.date(2026, 11, 24)), "di 24 nov")

    def test_month_names(self):
        for name, month in (("nov", 11), ("november", 11), ("maart", 3), ("mrt", 3), ("Mei.", 5)):
            self.assertEqual(self.m.month_from_name(name), month, name)

    def test_parse_dutch_date(self):
        year = TODAY.year + 1
        self.assertEqual(self.m.parse_dutch_date(f"25 november {year}"), datetime.date(year, 11, 25))
        d = self.m.parse_dutch_date("dinsdag 25 november")
        self.assertEqual((d.month, d.day), (11, 25))
        self.assertGreaterEqual(d, TODAY)

    def test_type_alias(self):
        self.assertEqual(self.m.apply_type_alias("Groente-, fruit- en tuinafval"), "GFT")
        self.assertEqual(self.m.apply_type_alias("Plastic, metaal en drankkartons"), "PMD")
        self.assertEqual(self.m.apply_type_alias("Oud papier en karton"), "Papier")
        self.assertEqual(self.m.apply_type_alias("Drankkartons"), "PMD")
        self.assertEqual(self.m.apply_type_alias("Iets anders"), "Iets anders")

    def test_url_for_log_hides_address_and_query(self):
        self.m.set_log_redact_values("1234AB", "5")
        logged = self.m.url_for_log("https://host/nl/1234AB/5?apikey=secret")
        self.assertNotIn("1234AB", logged)
        self.assertNotIn("secret", logged)
        self.assertTrue(logged.startswith("https://host/nl/"))

    def test_redact_url(self):
        self.m.set_log_redact_values()
        self.assertEqual(self.m.redact_url("https://h/p?postcode=1234AB&x=1"), "https://h/p?postcode=***&x=1")

    def test_pick_opzet_bag_id(self):
        records = [{"bagId": "1", "huisletter": "A"}, {"bagId": "2"}, {"bagId": "3", "toevoeging": "bis"}]
        self.assertEqual(self.m.pick_opzet_bag_id(records, ""), ("2", True))
        self.assertEqual(self.m.pick_opzet_bag_id(records, "a"), ("1", True))
        self.assertEqual(self.m.pick_opzet_bag_id(records, "BIS"), ("3", True))
        self.assertEqual(self.m.pick_opzet_bag_id(records, "Z"), ("1", False))

    def test_parse_ical_events(self):
        d = TODAY + datetime.timedelta(days=3)
        ical = ("BEGIN:VCALENDAR\r\nBEGIN:VEVENT\r\nDTSTART;VALUE=DATE:" + d.strftime("%Y%m%d") +
                "\r\nSUMMARY:GFT\r\n  inzameling\r\nEND:VEVENT\r\nBEGIN:VEVENT\r\nDTSTART:20000101\r\n"
                "SUMMARY:Oud\r\nEND:VEVENT\r\nEND:VCALENDAR\r\n")
        events = self.m.parse_ical_events(ical, TODAY, strip_suffix=r"\s+inzameling")
        self.assertEqual(events, [{"type": "GFT", "date": d}])

    def test_opzet_api_without_icons(self):
        day = (TODAY + datetime.timedelta(days=2)).isoformat()

        def fake_get(url, headers=None, timeout=0):
            if "/rest/adressen/1234AB-5" in url:
                return json.dumps([{"bagId": "0123"}])
            if url.endswith("/afvalstromen"):
                return json.dumps([{"id": 1, "title": "GFT", "icon": "/gft.png"}])
            if url.endswith(f"/kalender/{TODAY.year}"):
                return json.dumps([{"afvalstroom_id": 1, "ophaaldatum": day}])
            return ""

        original = self.m.http_get
        self.m.http_get = fake_get
        try:
            result = self.m.OpzetApiModule().fetch("1234AB", "5", "", "host.example")
        finally:
            self.m.http_get = original
        self.assertEqual(result, [{"type": "GFT", "date": TODAY + datetime.timedelta(days=2)}])

    def test_pickups_around_new_year_are_not_doubled(self):
        # Issue #37: HVC also returns the first weeks of next year in this
        # year's calendar, so both years hold the same pickup.
        day = (TODAY + datetime.timedelta(days=2)).isoformat()

        def fake_get(url, headers=None, timeout=0):
            if "/rest/adressen/1234AB-5" in url:
                return json.dumps([{"bagId": "0123"}])
            if url.endswith("/afvalstromen"):
                return json.dumps([{"id": 1, "title": "GFT"}])
            if "/kalender/" in url:
                return json.dumps([{"afvalstroom_id": 1, "ophaaldatum": day}])
            return ""

        original = self.m.http_get
        self.m.http_get = fake_get
        try:
            result = self.m.OpzetApiModule().fetch("1234AB", "5", "", "host.example")
        finally:
            self.m.http_get = original
        self.assertEqual(len(result), 1)

    def _burgerportaal_refresh(self, status, body):
        module = self.m.BurgerportaalModule(token_file=os.path.join(self.folder, "token.txt"))
        signups = []
        module._signup_and_get_token = lambda: signups.append(1) or "new-id"
        original = self.m._http_request_status
        self.m._http_request_status = lambda req, timeout: (status, body)
        try:
            token = module._refresh_id_token("x" * 250)
        finally:
            self.m._http_request_status = original
        return token, signups

    def test_burgerportaal_keeps_token_on_network_error(self):
        self.assertEqual(self._burgerportaal_refresh(0, ""), ("", []))
        self.assertEqual(self._burgerportaal_refresh(503, ""), ("", []))

    def test_burgerportaal_signs_in_again_when_token_is_refused(self):
        self.assertEqual(self._burgerportaal_refresh(400, '{"error": {"message": "INVALID_REFRESH_TOKEN"}}'),
                         ("new-id", [1]))

    def test_burgerportaal_refresh_ok(self):
        token, signups = self._burgerportaal_refresh(200, '{"id_token": "abc", "refresh_token": "' + "r" * 250 + '"}')
        self.assertEqual((token, signups), ("abc", []))

    def test_reinis_without_link_starts_anonymous_session(self):
        day = (TODAY + datetime.timedelta(days=2)).strftime("%Y%m%d")
        ical = ("BEGIN:VCALENDAR\nBEGIN:VEVENT\nDTSTART;VALUE=DATE:" + day +
                "\nSUMMARY:GFT inzameling\nEND:VEVENT\nEND:VCALENDAR\n")
        calls = []
        module = self.m.ReinisModule()

        def fake_session_get(opener, url, data=None, headers=None):
            calls.append((url, data, headers))
            if url.endswith("/postcode") and data is None:
                return '<script src="/_next/static/chunks/abc.js"></script>'
            if url.endswith("/abc.js"):
                return ('let t=(0,r.createServerReference)("40e9e910c92ad2df3a6e7323c73dc0a3658eb0fb12",'
                        'r.callServer,void 0,r.findSourceMapURL,"ensureAnonSessionAction");')
            if url.endswith("/postcode"):
                return "0:{}"
            if "/addresses/lookup" in url:
                return json.dumps({"ok": True, "data": {"address": {"id": "addr-1"}}})
            if "/ical-subscription" in url:
                return json.dumps({"ok": True, "data": {"url": "https://reinis.example/ical/addr-1?token=x"}})
            return ""

        module._session_get = fake_session_get
        original = self.m.http_get
        self.m.http_get = lambda url, headers=None, timeout=0: ical
        try:
            result = module.fetch("3221 lw", "18", "", "")
        finally:
            self.m.http_get = original
        self.assertEqual([r["type"] for r in result], ["GFT"])
        action = [c for c in calls if c[1] is not None][0]
        self.assertEqual(action[2]["Next-Action"], "40e9e910c92ad2df3a6e7323c73dc0a3658eb0fb12")
        self.assertEqual(json.loads(action[1]), [{"postcode": "3221LW", "huisnummer": "18", "toev": ""}])

    def test_every_provider_is_registered(self):
        # 11 (rmn) is an alias of 10, handled in onStart.
        expected = [str(i) for i in range(1, 19) if i != 11]
        self.assertEqual(sorted(self.m.MODULES, key=int), expected)


if __name__ == "__main__":
    unittest.main()
