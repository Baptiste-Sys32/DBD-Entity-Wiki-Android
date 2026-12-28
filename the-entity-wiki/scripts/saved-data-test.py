#!/usr/bin/env python3
"""Checks that saved builds, matches and progress survive damaged records, full storage,
the crash screen and a backup round trip. Uses the server and Chrome helpers of smoke-test.py."""

import asyncio
import importlib.util
import json
import pathlib
import shutil
import subprocess
import tempfile
from http.server import ThreadingHTTPServer
from threading import Thread

import websockets

SPEC = importlib.util.spec_from_file_location("smoke_test", pathlib.Path(__file__).with_name("smoke-test.py"))
smoke = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(smoke)

BUILD = {"id": "b1", "name": "My build", "role": "Survivor", "perks": [], "tags": []}
MATCH = {"id": "m1", "role": "Survivor", "result": "Escaped"}

# Runs in the page before the app starts. Records what the app hands to Android.
NATIVE_STUB = """
  window.__saved = [];
  window.Capacitor = {
    isNativePlatform: () => true,
    getPlatform: () => 'android',
    Plugins: { BackupFile: { save: async (options) => { window.__saved.push(options); return { saved: true }; } } }
  };
"""

HELPERS = """
  const get = (key) => localStorage.getItem(key);
  const put = (key, value) => localStorage.setItem(key, typeof value === 'string' ? value : JSON.stringify(value));
  const keys = (prefix) => Object.keys(localStorage).filter((key) => key.startsWith(prefix));
  const fill = () => {
    for (let size = 1 << 20, n = 0; size >= 1; ) {
      try { localStorage.setItem('zz_fill' + n++, 'x'.repeat(size)); } catch (e) { size = size >> 1; }
    }
  };
  const until = async (test, what) => {
    for (let i = 0; i < 100; i++) {
      const value = test();
      if (value) return value;
      await new Promise((resolve) => setTimeout(resolve, 100));
    }
    throw new Error('timed out waiting for ' + what);
  };
  const button = (label) => [...document.querySelectorAll('button')].find((el) => el.textContent.trim() === label);
  const click = async (label) => (await until(() => button(label), 'button ' + label)).click();
  const dialog = () => document.querySelector('[role="alertdialog"]')?.innerText || '';
  const ready = () => until(() => document.querySelector('[data-smoke-ready]'), 'the app');
  const check = (ok, message) => { if (!ok) throw new Error(message); };
"""

SCENARIOS = [
    {
        "label": "damaged record without an earlier copy is kept",
        "setup": "put('dbd_matches_v1', '[{\"id\":\"m1\"'); put('dbd_builds_v1', [BUILD]);",
        "check": """
          await ready();
          await until(() => dialog().includes('saved matches'), 'the notice');
          const kept = keys('dbd_damaged:dbd_matches_v1:');
          check(kept.length === 1 && get(kept[0]) === '[{"id":"m1"', 'the damaged text was not kept');
          check(JSON.parse(get('dbd_builds_v1'))[0].id === 'b1', 'other records changed');
        """,
    },
    {
        "label": "damaged record goes back to the last good copy",
        "setup": "put('dbd_lastgood:dbd_builds_v1', [BUILD]); put('dbd_builds_v1', 'null');",
        "check": """
          await ready();
          await until(() => dialog().includes('went back to the copy'), 'the notice');
          check(JSON.parse(get('dbd_builds_v1'))[0].id === 'b1', 'the build was not recovered');
        """,
    },
    {
        "label": "healthy start shows no notice and makes a second copy",
        "setup": "put('dbd_builds_v1', [BUILD]);",
        "check": """
          await ready();
          await new Promise((resolve) => setTimeout(resolve, 500));
          check(!dialog(), 'unexpected notice: ' + dialog());
          check(JSON.parse(get('dbd_lastgood:dbd_builds_v1'))[0].id === 'b1', 'no second copy');
          check(!keys('dbd_damaged:').length, 'healthy data was marked as damaged');
        """,
    },
    {
        "label": "damaged record is not overwritten when storage is full",
        "view": "settings",
        "native": True,
        "setup": "put('dbd_matches_v1', '[{\"id\":\"m1\"' + ' '.repeat(5000)); fill();",
        "check": """
          await ready();
          await until(() => dialog().includes('no room'), 'the notice');
          check(get('dbd_matches_v1').startsWith('[{"id":"m1"'), 'the damaged record was overwritten');
          await click('OK');
          await click('Download Backup File');
          await until(() => dialog().includes('Backup file saved'), 'the saved message');
          const text = Object.values(JSON.parse(window.__saved[0].text).damaged)[0];
          check(text.startsWith('[{"id":"m1"'), 'the damaged text is not in the file');
          await click('OK');
          await click('Remove Unreadable Data');
          await click('Delete');
          await until(() => get('dbd_matches_v1') === '[]', 'matches to be saved again');
        """,
    },
    {
        "label": "second copies make room when storage is full",
        "setup": "put('dbd_builds_v1', [BUILD]); put('dbd_lastgood:dbd_builds_v1', JSON.stringify([BUILD]) + ' '.repeat(20000)); fill();",
        "check": """
          await ready();
          await until(() => get('dbd_worldle_v1'), 'the records to be saved');
          check(JSON.parse(get('dbd_builds_v1'))[0].id === 'b1', 'the build was lost');
        """,
    },
    {
        "label": "old achievements stay until progress is saved",
        "setup": "put('dbd_achievements_progress', { a1: true }); fill();",
        "check": """
          await ready();
          await new Promise((resolve) => setTimeout(resolve, 500));
          const saved = JSON.parse(get('dbd_progression_v1') || '{}').achievements || {};
          check(saved.a1 || get('dbd_achievements_progress'), 'the old achievements were lost');
        """,
    },
    {
        "label": "backup file goes to Android and restores",
        "view": "settings",
        "native": True,
        "setup": "put('dbd_builds_v1', [BUILD]); put('dbd_matches_v1', [MATCH]); put('dbd_notes_v1', { 'perk:x': 'note' });",
        "check": """
          await ready();
          await click('Download Backup File');
          await until(() => dialog().includes('Backup file saved'), 'the saved message');
          const { filename, text } = window.__saved[0];
          check(filename.endsWith('.json'), 'bad file name ' + filename);
          await click('OK');
          put('dbd_builds_v1', []);
          const area = document.querySelector('textarea');
          const changed = JSON.parse(text);
          changed.data.builds[0].name = 'Restored build';
          Object.getOwnPropertyDescriptor(HTMLTextAreaElement.prototype, 'value').set.call(area, JSON.stringify(changed));
          area.dispatchEvent(new Event('input', { bubbles: true }));
          await click('Restore Backup');
          await click('Restore');
          await until(() => dialog().includes('Backup restored'), 'the restored message');
          await until(() => JSON.parse(get('dbd_builds_v1'))[0]?.name === 'Restored build', 'the restored build');
          check(JSON.parse(get('dbd_matches_v1'))[0].id === 'm1', 'the match was not restored');
          check(JSON.parse(get('dbd_notes_v1'))['perk:x'] === 'note', 'the note was not restored');
        """,
    },
    {
        "label": "unreadable data goes into the backup file and can be removed",
        "view": "settings",
        "native": True,
        "setup": "put('dbd_matches_v1', '[{');",
        "check": """
          await ready();
          await click('OK');
          await click('Download Backup File');
          await click('OK');
          check(Object.values(JSON.parse(window.__saved[0].text).damaged)[0] === '[{', 'the damaged text is not in the file');
          await click('Remove Unreadable Data');
          await click('Delete');
          await until(() => !keys('dbd_damaged:').length, 'the unreadable data to be removed');
        """,
    },
    {
        "label": "crash screen saves a backup and asks before clearing",
        "view": "buildLab",
        "native": True,
        "setup": "put('dbd_builds_v1', [{ ...BUILD, tags: 5 }]); put('dbd_matches_v1', [MATCH]);",
        "check": """
          await until(() => document.body.innerText.includes('Something went wrong'), 'the crash screen');
          await click('Save a Backup File');
          await click('OK');
          const data = JSON.parse(window.__saved[0].text).data;
          check(data.builds[0].id === 'b1' && data.matches[0].id === 'm1', 'the backup is incomplete');
          await click('Clear Saved Data & Reload');
          await click('Cancel');
          check(get('dbd_builds_v1') && get('dbd_matches_v1'), 'cancel deleted data');
          await click('Clear Saved Data & Reload');
          await until(() => dialog().includes('cannot be undone'), 'the question');
        """,
    },
]


async def evaluate(ws, body, message_id):
    values = f"const BUILD = {json.dumps(BUILD)}; const MATCH = {json.dumps(MATCH)};"
    response = await smoke.cdp_send(ws, "Runtime.evaluate", {
        "expression": f"(async () => {{ {values} {HELPERS} {body} }})()",
        "awaitPromise": True,
        "returnByValue": True,
    }, message_id=message_id)
    details = response.get("result", {}).get("exceptionDetails")
    if details:
        raise RuntimeError(details.get("exception", {}).get("description") or details.get("text"))


async def run_scenario(base_url, scenario):
    async with websockets.connect(smoke.get_browser_ws_url(), max_size=None) as browser_ws:
        created = await smoke.cdp_send(browser_ws, "Target.createTarget", {"url": "about:blank"}, message_id=1)
        target_id = created["result"]["targetId"]
        async with websockets.connect(smoke.wait_for_target_ws_url(target_id), max_size=None) as ws:
            await smoke.cdp_send(ws, "Page.enable", message_id=2)
            # A data file on the same origin: storage is reachable and the app is not running.
            await smoke.cdp_send(ws, "Page.navigate", {"url": f"{base_url}/meta.js"}, message_id=3)
            await smoke.cdp_wait_for_method(ws, "Page.loadEventFired")
            await evaluate(ws, f"localStorage.clear(); {scenario['setup']}", 4)
            if scenario.get("native"):
                await smoke.cdp_send(ws, "Page.addScriptToEvaluateOnNewDocument", {"source": NATIVE_STUB}, message_id=5)
            url = f"{base_url}/index.html?view={scenario.get('view', 'home')}"
            await smoke.cdp_send(ws, "Page.navigate", {"url": url}, message_id=6)
            await smoke.cdp_wait_for_method(ws, "Page.loadEventFired")
            try:
                await evaluate(ws, scenario["check"], 7)
            except RuntimeError as error:
                raise RuntimeError(f"saved-data-test: {scenario['label']}: {error}") from None
        await smoke.cdp_send(browser_ws, "Target.closeTarget", {"targetId": target_id}, message_id=8)
    print(f"saved-data-test: passed {scenario['label']}")


def main():
    server = ThreadingHTTPServer(("127.0.0.1", 0), smoke.StaticHandler)
    base_url = f"http://127.0.0.1:{server.server_address[1]}"
    Thread(target=server.serve_forever, daemon=True).start()
    user_data_dir = tempfile.mkdtemp(prefix="entity-wiki-saved-data-")
    chrome = subprocess.Popen([
        smoke.CHROME_BIN,
        "--headless=new",
        "--disable-gpu",
        "--no-sandbox",
        f"--remote-debugging-port={smoke.DEBUG_PORT}",
        f"--user-data-dir={user_data_dir}",
        "about:blank",
    ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        smoke.wait_for_debug_port()
        for scenario in SCENARIOS:
            asyncio.run(run_scenario(base_url, scenario))
        print(f"saved-data-test: passed {len(SCENARIOS)} scenarios")
    finally:
        server.shutdown()
        server.server_close()
        chrome.terminate()
        try:
            chrome.wait(timeout=5)
        except subprocess.TimeoutExpired:
            chrome.kill()
        shutil.rmtree(user_data_dir, ignore_errors=True)


if __name__ == "__main__":
    main()
