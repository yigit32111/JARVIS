import { test, expect } from './bridge'
test('responsive console and live metrics', async ({ page }) => {
  const errors: string[] = []
  page.on('pageerror', (e) => errors.push(e.message))
  await page.goto('/')
  await expect(page.getByText('Sistem çevrimiçi')).toBeVisible()
  await expect(page.locator('.cpu strong')).toContainText('%')
  await page.waitForTimeout(1800)
  for (const [width, height] of [
    [1440, 900],
    [1024, 768],
    [768, 1024],
    [390, 844],
    [320, 690],
  ]) {
    await page.setViewportSize({ width, height })
    await page.waitForTimeout(300)
    await expect(page.locator('.mic')).toBeVisible()
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(width)
    if (width > 850)
      expect(await page.evaluate(() => document.documentElement.scrollHeight)).toBeLessThanOrEqual(
        height,
      )
    await page.screenshot({ path: '../../artifacts/view-' + width + '.png', fullPage: true })
  }
  expect(errors).toEqual([])
})
test('recycle bin requires explicit approval and can be rejected', async ({ page }) => {
  await page.goto('/')
  const input = page.getByLabel('Komut', { exact: true })
  await input.fill('Jarvis, çöp kutusunu temizle.')
  await input.press('Enter')
  await expect(page.locator('.approve')).toContainText('kalıcı olarak silinecek')
  await expect(page.getByText('Kalıcı olarak boşalt')).toBeVisible()
  await page.getByText('Reddet').click()
  await expect(page.locator('.approve')).toHaveCount(0)
})
test('conversation, approval and stop', async ({ page }) => {
  await page.goto('/')
  await page.getByText('Sistem durumunu göster').click()
  await expect(page.locator('.bubble').last()).toContainText('CPU')
  const input = page.getByLabel('Komut', { exact: true })
  await input.fill('/yaz örnek.txt | test')
  await input.press('Enter')
  await page.getByText('Bir kez onayla').click()
  await expect(page.locator('.bubble').last()).toContainText('doğrulandı')
  await page.getByText('Acil durdur').click()
  await expect(page.getByTitle('Gönder')).toBeDisabled()
  await page.getByText('Kilidi aç').click()
  await page.getByTitle('Ayarlar').click()
  await expect(page.getByLabel('API anahtarı')).toBeVisible()
  await page.getByText('Kaydet', { exact: true }).click()
  await page.getByText('Hafıza', { exact: true }).click()
  await page.getByLabel('Bilgi').fill('test notu')
  await page.getByText('Kaydet', { exact: true }).click()
  await expect(page.getByText('test notu')).toBeVisible()
  await page.keyboard.press('Escape')
  await page.getByTitle('Görev ekle').click()
  await page.locator('dialog textarea').fill('/hatırlat Test')
  await page.locator('input[type=datetime-local]').fill('2030-01-01T12:00')
  await page.getByText('Görev oluştur').click()
  await page.locator('.tasks .row').click()
  await page.locator('dialog').getByText('Duraklat').click()
  await page.locator('dialog').getByText('Sürdür').click()
  await page.locator('dialog').getByText('İptal et').click()
  await expect(page.locator('dialog')).toContainText('İptal edildi')
})

test.use({
  launchOptions: { args: ['--use-fake-device-for-media-stream', '--use-fake-ui-for-media-stream'] },
})
test('Windows voice preview plays and completes without a paid request', async ({ page, calls }) => {
  test.skip(process.env.JARVIS_TEST_WINDOWS_TTS !== '1', 'Requires a Turkish voice installed in Windows')
  let cloud = false
  calls.set('speech', () => {
    cloud = true
    return { error: 'unexpected cloud request' }
  })
  await page.goto('/')
  await page.getByTitle('Ayarlar').click()
  await page.getByLabel('Ses kaynağı').selectOption('browser')
  await page.getByText('Sesi dene', { exact: true }).click()
  await expect(page.locator('.status')).toHaveText('Konuşuyorum')
  await expect(page.locator('.status')).toHaveText('Komut bekliyor')
  expect(cloud).toBe(false)
})
test.describe('synthetic audio', () => {
  test('capture, transcribe, play and interrupt with F4', async ({ page, calls }) => {
    let wav: Buffer | undefined
    calls.set('transcribe', (message) => {
      wav = Buffer.from(message.data, 'base64')
      return { data: { text: '/saat' } }
    })
    calls.set('speech', (message) => {
      expect(message.data.voice).toEqual('Charon')
      return { audio: wav!.toString('base64'), mime: 'audio/wav' }
    })
    await page.goto('/')
    await page.getByTitle('Ayarlar').click()
    await page.getByLabel('API anahtarı').fill('sk-or-TESTEXAMPLEONLY12345')
    await page.getByLabel('Ses kaynağı').selectOption('cloud')
    await page.getByText('Kaydet', { exact: true }).click()
    await expect(page.locator('.provider')).toContainText('openrouter/free')
    page.on('dialog', (d) => d.accept())
    await page.locator('.mic').click()
    await expect(page.locator('.status')).toHaveText('Dinliyorum')
    await page.waitForTimeout(1600)
    await page.locator('.mic').click()
    await expect(page.locator('.user').last()).toHaveText('/saat')
    expect(wav?.toString('ascii', 0, 4)).toBe('RIFF')
    expect(wav?.readUInt32LE(24)).toBe(16000)
    await page.locator('.read').last().click()
    await expect(page.locator('.status')).toHaveText('Konuşuyorum')
    await page.keyboard.press('F4')
    await expect(page.locator('.status')).toHaveText('Komut bekliyor')
  })
})
