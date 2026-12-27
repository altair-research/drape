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

// v55: after allowing the camera in settings and coming back, the app retries by itself.
test('coming back after allowing the camera turns it on without "Try again"', async ({ page }) => {
  await page.addInitScript(() => sessionStorage.setItem('drape.twa', '1'));
  await prepare(page, 'ko');
  await expect(page.locator('#fbMsg')).toContainText('앱 정보');
  await page.evaluate(() => {
    const c = document.createElement('canvas'); c.width = 640; c.height = 480;
    const ctx = c.getContext('2d'); ctx.fillStyle = '#c99'; ctx.fillRect(0, 0, 640, 480);
    const stream = c.captureStream(5);
    Object.defineProperty(navigator.mediaDevices, 'getUserMedia', { configurable: true, value: () => Promise.resolve(stream) });
    Object.defineProperty(navigator, 'permissions', { configurable: true, value: { query: () => Promise.resolve({ state: 'granted' }) } });
    document.dispatchEvent(new Event('visibilitychange'));
  });
  await expect(page.locator('#stage')).not.toHaveClass(/blocked/);
});

test('coming back while still denied keeps the same message', async ({ page }) => {
  await page.addInitScript(() => sessionStorage.setItem('drape.twa', '1'));
  await prepare(page, 'ko');
  await page.evaluate(() => {
    Object.defineProperty(navigator, 'permissions', { configurable: true, value: { query: () => Promise.resolve({ state: 'denied' }) } });
    document.dispatchEvent(new Event('visibilitychange'));
  });
  await page.waitForTimeout(800);
  await expect(page.locator('#stage')).toHaveClass(/blocked/);
  await expect(page.locator('#fbMsg')).toContainText('앱 정보');
});

// v56: in a browser, coming back to the tab must not pop the permission prompt again unless it is already granted.
test('browser: coming back while permission is not granted does not ask again', async ({ page }) => {
  await prepare(page, 'ko');
  const calls = await page.evaluate(async () => {
    let n = 0;
    Object.defineProperty(navigator.mediaDevices, 'getUserMedia', { configurable: true,
      value: () => { n++; return Promise.reject(new DOMException('x', 'NotAllowedError')); } });
    Object.defineProperty(navigator, 'permissions', { configurable: true, value: { query: () => Promise.resolve({ state: 'prompt' }) } });
    document.dispatchEvent(new Event('visibilitychange'));
    await new Promise(r => setTimeout(r, 800));
    return n;
  });
  expect(calls).toBe(0);
  await expect(page.locator('#fbMsg')).toContainText('자물쇠');
});
