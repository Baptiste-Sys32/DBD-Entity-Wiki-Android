#!/usr/bin/env python3
"""Checks that Back goes where the user expects, plus small interface fixes.
Uses the page helpers of saved-data-test.py."""

import importlib.util
import json
import pathlib
import re

SPEC = importlib.util.spec_from_file_location("saved_data_test", pathlib.Path(__file__).with_name("saved-data-test.py"))
runner = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(runner)

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATABASE = json.loads((ROOT / "content" / "database.json").read_text())
KILLER_A, KILLER_B = DATABASE["killers"][:2]
PERK = next(perk for perk in DATABASE["perks"] if perk["name"] == "Barbecue & Chili")

runner.NAME = "navigation-test"
# Stands in for Android: records exits and pack checks, and lets a test press Back or open an app link.
# Waits of 2 seconds or more run 100 times faster, so the pack checks finish quickly.
runner.NATIVE_STUB = """
  window.__exits = 0;
  window.__packChecks = 0;
  window.__listeners = {};
  const realSetTimeout = window.setTimeout.bind(window);
  const realSetInterval = window.setInterval.bind(window);
  window.setTimeout = (run, wait, ...rest) => realSetTimeout(run, wait >= 2000 ? wait / 100 : wait, ...rest);
  window.setInterval = (run, wait, ...rest) => realSetInterval(run, wait >= 2000 ? wait / 100 : wait, ...rest);
  window.Capacitor = {
    isNativePlatform: () => true,
    getPlatform: () => 'android',
    Plugins: {
      App: {
        addListener: async (name, run) => { window.__listeners[name] = run; return { remove() {} }; },
        exitApp: () => { window.__exits += 1; }
      },
      CosmeticsAssetPack: {
        getStatus: async () => { window.__packChecks += 1; return { supported: true, status: 'missing', isReady: false }; }
      }
    }
  };
"""
runner.HELPERS += f"""
  const A = {json.dumps(KILLER_A["id"])}, B = {json.dumps(KILLER_B["id"])}, PERK = {json.dumps(PERK["id"])};
""" + """
  const pause = () => new Promise((resolve) => setTimeout(resolve, 150));
  const view = () => document.querySelector('[data-smoke-ready]').dataset.smokeView;
  const profile = () => document.querySelector('[data-smoke-profile]')?.dataset.smokeProfile;
  const phoneBack = async () => { window.__listeners.backButton(); await pause(); };
  const arrow = async () => { document.querySelector('main button[aria-label="Back"]').click(); await pause(); };
  const tool = async (label) => { document.querySelector(`.apptoolbar button[aria-label="${label}"]`).click(); await pause(); };
  const link = async (query) => { window.__listeners.appUrlOpen({ url: 'app://open?' + query }); await pause(); };
  const at = (expected, step) => check(view() === expected, `${step}: expected ${expected}, got ${view()}`);
  const start = async () => { await ready(); await until(() => window.__listeners.backButton && window.__listeners.appUrlOpen, 'the listeners'); };
"""

runner.SCENARIOS = [
    {
        "label": "Back returns to the first of two characters",
        "check": """
          await start();
          await link('view=profile&characterId=' + A);
          document.querySelector('[data-smoke-profile]').scrollTop = 300;
          await link('view=profile&characterId=' + B);
          check(profile() === B, 'the second character did not open');
          check(document.querySelector('[data-smoke-profile]').scrollTop === 0, 'the second character opened part way down');
          await phoneBack();
          check(profile() === A, 'Back skipped the first character');
          await phoneBack();
          at('home', 'second Back');
          await phoneBack();
          check(window.__exits === 1, 'Back on Home should leave the app');
        """,
    },
    {
        "label": "the on-screen arrow does not leave the page in the history",
        "check": """
          await start();
          await link('view=killers');
          await tool('Settings');
          await arrow();
          at('killers', 'arrow');
          await arrow();
          at('home', 'second arrow');
          await phoneBack();
          check(window.__exits === 1, 'Back reopened ' + view());
        """,
    },
    {
        "label": "opening the same page again adds no step",
        "check": """
          await start();
          await tool('Settings');
          await tool('Settings');
          await link('view=profile&characterId=' + A);
          await link('view=profile&characterId=' + A + '&section=lore');
          await phoneBack();
          at('settings', 'Back');
          await phoneBack();
          at('home', 'second Back');
        """,
    },
    {
        "label": "a page the app starts on goes to Home before it exits",
        "view": "settings",
        "check": """
          await start();
          await arrow();
          at('home', 'arrow');
          check(window.__exits === 0, 'the arrow closed the app');
          await phoneBack();
          check(window.__exits === 1, 'Back on Home should leave the app');
        """,
    },
    {
        "label": "the list link above an article opens that list",
        "check": """
          await start();
          await link('view=perk&perkId=' + PERK);
          await click('Perks');
          await pause();
          at('perks', 'the Perks link');
          await link('view=perk&perkId=' + PERK);
          await click('Perks');
          await pause();
          at('perks', 'the Perks link again');
          await phoneBack();
          check(view() === 'perk', 'the list was in the history twice');
        """,
    },
    {
        "label": "Back closes an open layer first",
        "view": "buildLab",
        "check": """
          await start();
          document.querySelector('button[title="Controls & Tips"]').click();
          await until(() => button('Got it'), 'the tips');
          await phoneBack();
          check(!button('Got it'), 'the tips stayed open');
          at('buildLab', 'Back on the tips');
          await click('New Build');
          await until(() => button('Cancel'), 'the form');
          await phoneBack();
          check(!button('Cancel'), 'the form stayed open');
          at('buildLab', 'Back on the form');
          await tool('Sections');
          await phoneBack();
          check(!document.querySelector('.cx-drawer--open'), 'the drawer stayed open');
          at('buildLab', 'Back on the drawer');
          await tool('Search');
          [...document.querySelectorAll('button')].find((el) => el.textContent.includes('Import Build')).click();
          await until(() => document.querySelector('.dlg textarea'), 'the import window');
          await phoneBack();
          check(!document.querySelector('.dlg textarea'), 'the import window stayed open');
          at('home', 'Back on the import window');
        """,
    },
    {
        "label": "Back answers a question with Cancel",
        "view": "buildLab",
        "setup": "put('dbd_builds_v1', [BUILD]); put('dbd_settings_v1', { settingsVersion: 2, showTemplates: false });",
        "check": """
          await start();
          await click('Delete');
          await until(dialog, 'the question');
          await phoneBack();
          check(!dialog(), 'the question stayed open');
          at('buildLab', 'Back on the question');
          check(JSON.parse(get('dbd_builds_v1')).length === 1, 'Back deleted the build');
        """,
    },
    {
        "label": "a missing cosmetics pack is not checked forever",
        "check": """
          await start();
          await new Promise((resolve) => setTimeout(resolve, 1900));
          const checks = window.__packChecks;
          check(checks > 2 && checks < 12, checks + ' checks');
          await new Promise((resolve) => setTimeout(resolve, 1500));
          check(window.__packChecks === checks, 'the checks go on');
        """,
    },
    {
        "label": "Barbecue & Chili shows its matching perks",
        "check": """
          await start();
          await link('view=perk&perkId=' + PERK);
          check(document.body.innerText.toLowerCase().includes('works well with'), 'no matching perks');
        """,
    },
]
for scenario in runner.SCENARIOS:
    scenario["native"] = True
    scenario.setdefault("setup", "")


def check_synergy_names():
    html = (ROOT / "web" / "index.html").read_text()
    block = re.search(r"const PERK_SYNERGIES = (\{.*?\n    \});", html, re.S).group(1)
    names = {perk["name"] for perk in DATABASE["perks"]}
    listed = json.loads(block)
    unknown = sorted({name for key, values in listed.items() for name in [key, *values]} - names)
    if unknown:
        raise RuntimeError(f"navigation-test: matching-perk names that are not perks: {', '.join(unknown)}")
    print(f"navigation-test: passed all {len(listed)} matching-perk entries use real perk names")


if __name__ == "__main__":
    check_synergy_names()
    runner.main()
