// v51: when the camera is denied, the message must match where the app runs.
// A browser has an address bar (lock icon); the Play app (TWA) and home-screen installs do not.
const { test, expect } = require('@playwright/test');
const { prepare } = require('./helpers');

// Playwright WebKit on Windows has no navigator.mediaDevices, so it shows the 'noCam' text instead.
test.skip(({ browserName }) => browserName === 'webkit', 'no mediaDevices in Windows WebKit');

for (const lang of ['ko', 'en']) {
  test(`denied in a browser points to the address bar (${lang})`, async ({ page }) => {
    await prepare(page, lang);
    await expect(page.locator('#fbMsg')).toContainText(lang === 'ko' ? '자물쇠' : 'lock icon');
  });

  test(`denied in the Play app points to App info (${lang})`, async ({ page }) => {
    // The TWA opens with an android-app:// referrer; the app remembers it for the session.
    await page.addInitScript(() => sessionStorage.setItem('drape.twa', '1'));
    await prepare(page, lang);
    const msg = page.locator('#fbMsg');
    await expect(msg).toContainText(lang === 'ko' ? '앱 정보' : 'App info');
    await expect(msg).not.toContainText(lang === 'ko' ? '자물쇠' : 'lock icon');
  });
}
