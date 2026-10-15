/**
 * dsh-reading-comfort —— 页面侧运行时(通过路由热加载,改完刷新即可)
 * ----------------------------------------------------------------------------
 * 本文件跑在页面里,不依赖宿主重启。改完刷新页面即生效。
 *
 * 目前做两件事:
 *   ① 给"已完成,用时 X"那一行打标记 [data-dsrc-head="1"]
 *      —— 按**文字内容**匹配,不靠会变的类名 hash
 *   ② 把真实 DOM 结构 POST 回 /dsh-reading-comfort/dom-dump
 *      —— 诊断用,拿到结构后可以删掉
 */
(function () {
  'use strict'

  var HEAD_RE = /(已完成[\s\S]{0,24}用时|Completed in\s)/
  var timer = null

  /* ───────────────────────── ① 标记回答头 ───────────────────────── */

  function markHeads() {
    var nodes = document.getElementsByTagName('button')
    for (var i = 0; i < nodes.length; i++) {
      var el = nodes[i]
      if (el.getAttribute('data-dsrc-head')) continue
      var text = el.textContent || ''
      if (text.length > 90) continue
      if (HEAD_RE.test(text)) el.setAttribute('data-dsrc-head', '1')
    }
  }

  function scheduleMark() {
    if (timer) return
    timer = setTimeout(function () {
      timer = null
      try { markHeads() } catch (e) { /* 忽略 */ }
    }, 400)
  }

  /* ───────────────────────── ② DOM 结构导出 ───────────────────────── */

  var SKIP = { SCRIPT: 1, STYLE: 1, LINK: 1, META: 1, NOSCRIPT: 1, SVG: 1, PATH: 1 }

  function interestingAttrs(el) {
    var out = null
    var attrs = el.attributes
    for (var i = 0; i < attrs.length; i++) {
      var n = attrs[i].name
      if (n === 'class' || n === 'style' || n === 'id') continue
      if (n.length > 40) continue
      var v = attrs[i].value
      if (v && v.length > 60) v = v.slice(0, 60) + '…'
      ;(out || (out = {}))[n] = v
    }
    return out
  }

  function cls(el) {
    var c = el.getAttribute('class')
    if (!c) return null
    return c.length > 160 ? c.slice(0, 160) + '…' : c
  }

  var budget = 0

  function walk(el, depth) {
    if (budget <= 0 || depth > 14) return null
    if (SKIP[el.tagName]) return null
    budget--

    var node = { t: el.tagName.toLowerCase() }
    var c = cls(el)
    if (c) node.c = c
    var r = el.getAttribute && el.getAttribute('role')
    if (r) node.role = r
    var a = interestingAttrs(el)
    if (a) node.a = a

    // 叶子节点记一点文字
    var kids = []
    var onlyText = true
    for (var i = 0; i < el.childNodes.length; i++) {
      var ch = el.childNodes[i]
      if (ch.nodeType === 3) {
        var t = (ch.nodeValue || '').replace(/\s+/g, ' ').trim()
        if (t) node.text = (node.text ? node.text + ' ' : '') + t.slice(0, 80)
      } else if (ch.nodeType === 1) {
        onlyText = false
        kids.push(ch)
      }
    }
    if (node.text && node.text.length > 120) node.text = node.text.slice(0, 120) + '…'

    if (!onlyText && kids.length) {
      var children = []
      for (var j = 0; j < kids.length; j++) {
        var w = walk(kids[j], depth + 1)
        if (w) children.push(w)
      }
      if (children.length) node.k = children
      delete node.text
    }

    // 只保留有信息量的节点
    if (!node.c && !node.a && !node.k && !node.text && !node.role) {
      if (el.children.length === 0) return null
    }
    return node
  }

  function dumpDom() {
    if (budget > 0) return
    budget = 4000
    try {
      var payload = {
        href: location.href,
        title: document.title,
        size: [window.innerWidth, window.innerHeight],
        dpr: window.devicePixelRatio,
        tree: walk(document.body, 0)
      }
      var body = JSON.stringify(payload)
      fetch('/dsh-reading-comfort/dom-dump', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: body
      }).catch(function () { /* 忽略 */ })
    } catch (e) { /* 忽略 */ }
  }

  /* ───────────────────────── 启动 ───────────────────────── */

  function start() {
    markHeads()
    dumpDom()
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', start)
  } else {
    start()
  }

  // 界面是流式渲染的,过一会儿再导一次,拿更完整的结构
  setTimeout(function () { try { budget = 0; dumpDom() } catch (e) {} }, 4000)

  // 只观察 childList —— 本脚本自己打的属性不会触发,不存在自激循环
  try {
    var mo = new MutationObserver(scheduleMark)
    mo.observe(document.documentElement, { childList: true, subtree: true })
  } catch (e) { /* 忽略 */ }
})()
