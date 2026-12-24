import { test as base, expect } from '@playwright/test'
import { spawn } from 'node:child_process'
import { createInterface } from 'node:readline'
import { resolve, sep } from 'node:path'

type Message = { id: string; method: string; path: string; data: any }
type Handler = (message: Message) => unknown
export const test = base.extend<{ calls: Map<string, Handler> }>({
  calls: async ({}, use) => {
    await use(new Map())
  },
  page: async ({ page, calls }, use, testInfo) => {
    // Use the same pipes as the desktop host, isolated from any user profile.
    const root = resolve('../..')
    const child = spawn(
      resolve(root, '.venv/Scripts/python.exe'),
      [
        '-B',
        '-X',
        'utf8',
        '-c',
        [
          'import asyncio, os',
          'from pathlib import Path',
          'from desktop.host import serve, Settings',
          'from jarvis import windows, folders',
          'fixture=Path(os.environ["TEST_HOME"]) / "folders"',
          '[(fixture/p/"Projeler").mkdir(parents=True,exist_ok=True) for p in ("A","B")]',
          'folders.roots=lambda: {"home":fixture}',
          'folders.open_directory=lambda path: "Seçilen " + path.parent.name',
          'from unittest.mock import Mock, AsyncMock',
          'from jarvis import desktop,overview',
          'from jarvis.models import Router',
          'import httpx',
          'from contextlib import nullcontext',
          'Router.connection=lambda self: nullcontext(httpx.AsyncClient(transport=httpx.MockTransport(lambda req: httpx.Response(200,content=bytes(48000),headers={"content-type":"audio/pcm;rate=24000"}))))',
          'desktop.screenshot=AsyncMock(return_value="dGVzdA==")',
          'Router.chat=AsyncMock(return_value="Kare analiz edildi")',
          'overview.inspect=AsyncMock(return_value=("Bir pencere", [dict(app="Edge",tabs=["Örnek sekme"],minimized=True)]))',
          'windows.recycle = Mock(side_effect=AssertionError("Unexpected recycle action"))',
          'asyncio.run(serve(Settings(home=Path(os.environ["TEST_HOME"]),key="")))',
        ].join('; '),
      ],
      {
        cwd: root,
        windowsHide: true,
        env: { ...process.env, TEST_HOME: testInfo.outputPath('profile') },
      },
    )
    const lines = createInterface({ input: child.stdout })
    const startup = new Promise<void>((ready, fail) => {
      child.once('error', fail)
      child.once('exit', (code) => fail(Error('JARVIS closed during startup: ' + code)))
      lines.once('line', (line) => {
        if (line === 'JARVIS_READY') ready()
        else fail(Error('Invalid JARVIS handshake'))
      })
    })
    const waiting = new Map<string, (v: unknown) => void>()
    child.stderr.on('data', (s) => process.stderr.write(s))
    lines.on('line', (line) => {
      if (line === 'JARVIS_READY') return
      const reply = JSON.parse(line)
      if (reply.pcm) {
        void page.evaluate((chunk) => (window as any).streamChunk(chunk), reply).catch(() => {})
        return
      }
      waiting.get(reply.id)?.(reply)
      waiting.delete(reply.id)
    })
    await page.exposeFunction('desktopTestMessage', async (message: Message) => {
      const mock = calls.get(message.path.split('?')[0])
      if (mock) return { id: message.id, ...((await mock(message)) as object) }
      return new Promise((resolve) => {
        waiting.set(message.id, resolve)
        child.stdin.write(JSON.stringify(message) + '\n')
      })
    })
    await page.addInitScript(() => {
      const bus = new EventTarget()
      ;(window as any).streamChunk = (data: any) => {
        ;(window as any).pcmCount = ((window as any).pcmCount ?? 0) + 1
        bus.dispatchEvent(new MessageEvent('message', { data }))
      }
      Object.defineProperty((window as any).chrome, 'webview', {
        value: {
          addEventListener: bus.addEventListener.bind(bus),
          postMessage: (m: Message) =>
            (window as any)
              .desktopTestMessage(m)
              .then((data: any) => bus.dispatchEvent(new MessageEvent('message', { data }))),
        },
      })
    })
    const dir = resolve('dist')
    await page.route('**/*', async (route) => {
      const url = new URL(route.request().url())
      const file = resolve(dir, url.pathname === '/' ? 'index.html' : url.pathname.slice(1))
      if (url.origin !== 'https://jarvis.invalid' || !file.startsWith(dir + sep)) return route.abort()
      await route.fulfill({ path: file })
    })
    try {
      await startup
      await use(page)
    } finally {
      child.stdin.end()
      for (const finish of waiting.values()) finish({ error: 'closed' })
      waiting.clear()
      await page.close()
      if (child.exitCode === null)
        await new Promise<void>((resolve) => {
          const timeout = setTimeout(() => child.kill(), 6000)
          child.once('exit', () => {
            clearTimeout(timeout)
            resolve()
          })
        })
    }
  },
})
export { expect }
