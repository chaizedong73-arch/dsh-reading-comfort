/**
 * dsh-reading-comfort —— 宿主半边
 * ----------------------------------------------------------------------------
 * 做两件事:
 *   ① 往页面注入一份**启动快照**:comfort.css 的当前内容 + 一段永不变化的引导脚本
 *   ② 注册路由,把 comfort.css / runtime.js / logo.png 原样吐出来
 *
 * 引导脚本每次页面加载都去路由拉最新文件 —— 所以**第一次装完重启一次之后,
 * 改 CSS 也好、改 runtime.js 也好、换 logo 也好,都只要刷新页面**。
 *
 * ── 血泪教训 ──────────────────────────────────────────────────────────────
 * 一开始这里用的是 `const ws = ctx.get('webServer')`,结果**三条路由一个都没注册上**
 * (实测 HTTP 全 404),表现是:
 *   · 头像里的 logo.png 加载不了 → 只剩一个纯色圆
 *   · 热加载脚本拉不到 CSS → 所有 CSS 改动都只在重启后生效
 * `ctx.get` 只在服务**已经就绪**时才有值;本插件 apply 的时机拿不到。
 * 正确写法是 `ctx.inject(['webServer'], child => ...)`,晚到就晚接。
 * 这是 dsh-video-skin 在这台机器上跑通的形式,照抄。
 * ──────────────────────────────────────────────────────────────────────────
 *
 * 其它契约要点(与 dsh-video-skin / dsh-posterflow-ai 一致):
 *   ① `webserver/index-inject` 的订阅**必须同步注册** —— 注入表只在宿主启动时
 *      收集一次,迟到的回调拿到的是已经定稿的表。
 *   ② 行按**数组顺序**应用,没有"按 kind 排序"这回事 —— style 必须在 script 之前。
 *   ③ **绝不能用 `kind:'script-src'`**:桌面壳对它 `await loadScript(src)`,失败即
 *      reject,会把 __DSH_BOOT_READY__ 打掉导致整个应用起不来。这里只用
 *      `kind:'script'`(createElement + textContent,不可能失败)。
 */
import { readFileSync, writeFileSync, mkdirSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { dirname, join } from 'node:path'

/** 插件名 —— 必须与包名一致,否则 loader 只 warn 后跳过 */
export const name = 'dsh-reading-comfort'

/** 没有必需服务:webServer 是可选能力,由下面的 ctx.inject 等待 */
export const inject = []

const HERE = dirname(fileURLToPath(import.meta.url))

/** 热更新用的 style 元素 id */
const STYLE_ID = 'dsrc-live-style'

/** 路由前缀 */
const ROUTE_PREFIX = '/dsh-reading-comfort/'

/**
 * 随包提供、并对页面开放的文件。
 * `binary: true` 的按 Buffer 读,不能走 utf8 —— 否则 PNG 会被改坏。
 */
const ASSETS = [
  ['comfort.css', 'text/css; charset=utf-8'],
  ['runtime.js', 'text/javascript; charset=utf-8'],
  ['logo.png', 'image/png']
]

/** 最近一次成功读到的内容,读盘失败时兜底 */
const lastGood = new Map()

function readRaw(file) {
  try {
    const buf = readFileSync(join(HERE, file))
    if (buf.length > 0) lastGood.set(file, buf)
    return buf
  } catch {
    return lastGood.get(file) ?? Buffer.alloc(0)
  }
}

function readText(file) {
  const buf = readRaw(file)
  return buf.length > 0 ? buf.toString('utf8') : ''
}

/**
 * 页面侧引导脚本。
 *
 * ★ 这段文本会被写进启动快照,所以**故意写得极简、且不打算再改** ——
 *   所有会变化的逻辑都放在 runtime.js 里,由它去路由拉。
 */
const BOOTSTRAP = [
  '(function(){try{',
  'var B=' + JSON.stringify(ROUTE_PREFIX) + ';',
  'var SID=' + JSON.stringify(STYLE_ID) + ';',
  'function put(t){',
  'var el=document.getElementById(SID);',
  'if(!el){el=document.createElement("style");el.id=SID;(document.head||document.documentElement).appendChild(el);}',
  'if(el.textContent!==t)el.textContent=t;',
  '}',
  'function run(code){var s=document.createElement("script");s.textContent=code;(document.body||document.documentElement).appendChild(s);}',
  'function get(p){return fetch(B+p+"?t="+Date.now(),{cache:"no-store"}).then(function(r){return r.ok?r.text():null;})["catch"](function(){return null;});}',
  'function boot(){',
  'get("comfort.css").then(function(t){if(t&&t.length)put(t);});',
  'get("runtime.js").then(function(t){if(t&&t.length){try{run(t);}catch(e){}}});',
  '}',
  'if(document.readyState==="loading")document.addEventListener("DOMContentLoaded",boot);else boot();',
  '}catch(e){}})();'
].join('')

/**
 * 插件主体。
 *
 * @param {import("cordis").Context} ctx
 */
export function apply(ctx) {
  // ── ① 注入行:必须**同步**注册,不能等任何服务就绪 ──
  ctx.on('webserver/index-inject', (table) => {
    if (!Array.isArray(table)) return
    try {
      const css = readText('comfort.css')
      if (css) table.push({ kind: 'style', text: css })
      table.push({ kind: 'script', placement: 'body', text: BOOTSTRAP })
    } catch {
      // 注入行生成失败只是"没有样式",绝不能让索引渲染失败
    }
  })

  // ── ② 路由:晚到就晚接,不阻塞 apply ──
  ctx.inject(['webServer'], (child) => {
    child.effect(() => {
      /** @type {Array<() => void>} */
      const disposers = []

      for (const [file, mime] of ASSETS) {
        disposers.push(child.webServer.register({
          kind: 'exact',
          path: ROUTE_PREFIX + file,
          handler: (_req, res) => {
            const body = readRaw(file)
            res.writeHead(200, {
              'Content-Type': mime,
              'Content-Length': body.length,
              'Cache-Control': 'no-store'
            })
            res.end(body)
          }
        }))
      }

      // ── 诊断通道:页面把真实 DOM 结构 POST 回来,落盘成 JSON ──
      // 只用来"看清结构",对界面没有任何影响。拿到结构后可以把这一段删掉。
      disposers.push(child.webServer.register({
        kind: 'exact',
        path: ROUTE_PREFIX + 'dom-dump',
        handler: (req, res) => {
          if (req.method !== 'POST') {
            res.writeHead(405, { 'Content-Type': 'text/plain' })
            res.end('POST only')
            return
          }
          const chunks = []
          let size = 0
          req.on('data', (c) => {
            size += c.length
            if (size > 4 * 1024 * 1024) { req.destroy(); return }
            chunks.push(c)
          })
          req.on('end', () => {
            try {
              const text = Buffer.concat(chunks).toString('utf8')
              const out = join(HERE, '_dom-dump.json')
              writeFileSync(out, text, 'utf8')
              res.writeHead(200, { 'Content-Type': 'text/plain' })
              res.end('ok ' + text.length)
            } catch (error) {
              res.writeHead(500, { 'Content-Type': 'text/plain' })
              res.end(String(error && error.message))
            }
          })
        }
      }))

      return () => {
        for (const dispose of disposers) {
          try { dispose() } catch { /* 忽略 */ }
        }
      }
    })

    try {
      child.logger.info(`[${name}] 路由已就绪:${ROUTE_PREFIX}{comfort.css,runtime.js,logo.png,dom-dump}`)
    } catch {}
  })
}
