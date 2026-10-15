/**
 * 极简 asar 提取器 —— 从 app.asar 里按文件名匹配导出文件。
 * 用法: node extract-asar.mjs <asar路径> <匹配正则> <输出目录>
 */
import { openSync, readSync, closeSync, writeFileSync, mkdirSync } from 'node:fs'
import { join, dirname, basename } from 'node:path'

const [asarPath, pattern, outDir] = process.argv.slice(2)
if (!asarPath || !pattern || !outDir) {
  console.error('usage: node extract-asar.mjs <asar> <regex> <outdir>')
  process.exit(1)
}

const fd = openSync(asarPath, 'r')
const head = Buffer.alloc(16)
readSync(fd, head, 0, 16, 0)

const pickleSize = head.readUInt32LE(4)
const jsonSize = head.readUInt32LE(12)

const jsonBuf = Buffer.alloc(jsonSize)
readSync(fd, jsonBuf, 0, jsonSize, 16)
const header = JSON.parse(jsonBuf.toString('utf8'))

// 文件数据区的起点
const baseOffset = 8 + pickleSize

const re = new RegExp(pattern, 'i')
const found = []

function walk(node, prefix) {
  for (const [name, entry] of Object.entries(node.files ?? {})) {
    const full = prefix ? prefix + '/' + name : name
    if (entry.files) {
      walk(entry, full)
    } else if (re.test(full)) {
      found.push({ path: full, offset: Number(entry.offset), size: entry.size })
    }
  }
}
walk(header, '')

console.log('matched: ' + found.length)
mkdirSync(outDir, { recursive: true })

for (const f of found) {
  const buf = Buffer.alloc(f.size)
  readSync(fd, buf, 0, f.size, baseOffset + f.offset)
  const safe = f.path.replace(/[\\/]/g, '__')
  const out = join(outDir, safe)
  writeFileSync(out, buf)
  console.log(String(f.size).padStart(9) + '  ' + f.path)
}

closeSync(fd)
