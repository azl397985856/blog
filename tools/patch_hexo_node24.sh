#!/bin/bash
# hexo 博客在 node >=23 下的兼容 patch:
# hexo-front-matter 0.2.3 用 util.isDate (node 23+ 移除) → 全量 generate 出 0 字节文件。
# 此脚本把它替换为独立实现。node_modules 重装后需重跑本脚本。
set -e
cd "$(dirname "$0")/../node_modules"
for f in _hexo-front-matter@0.2.3@hexo-front-matter/lib/front_matter.js \
         hexo-front-matter/lib/front_matter.js; do
  if [ -f "$f" ] && grep -q "var isDate = util.isDate;" "$f"; then
    sed -i.bak 's|var isDate = util.isDate;|var isDate = util.isDate \|\| function(v){ return v instanceof Date \|\| Object.prototype.toString.call(v) === "[object Date]"; };|' "$f"
    echo "patched: $f"
  fi
done
echo "done"

# 修复 2: hexo 3.9 pipeStream 的 'close' 提前 resolve 问题 (node 新版流销毁时序变化)
# → CacheStream 在数据流完前被 getCache() → 写出 0 字节文件。close 不再触发 resolve。
for f in _hexo@3.9.0@hexo/lib/plugins/console/generate.js \
         hexo/lib/plugins/console/generate.js; do
  if [ -f "$f" ] && grep -q "stream.on('close', resolve);" "$f"; then
    sed -i.bak2 "s|stream.on('close', resolve);|// close 不再 resolve (node 新版流时序: close 可能早于 finish, 提前 resolve 会写出 0 字节文件)|" "$f"
    echo "patched: $f"
  fi
done

# 修复 3: Node 14+ 流 autoDestroy 在 CacheStream finish 后调用 destroy()，
# 而 destroy() 会清空 _cache → fs.writeFile(getCache()) 写出 0 字节文件（全站根因）。
# 修复: destroy 改为 no-op（缓冲区必须在 fs.writeFile 消费前保留）。
for f in _hexo@3.9.0@hexo/lib/plugins/console/generate.js \
         hexo/lib/plugins/console/generate.js; do
  if [ -f "$f" ] && grep -q "CacheStream.prototype.destroy" "$f"; then
    python3 - "$f" << 'PY_inner'
import sys
p = sys.argv[1]
s = open(p, encoding="utf-8").read()
old = """CacheStream.prototype.destroy = function() {
  this._cache.length = 0;
};"""
new = """CacheStream.prototype.destroy = function() {
  // Node 14+ autoDestroy 会在 fs.writeFile 前调用本方法, 清空 _cache 会导致全站 0 字节
};"""
if "autoDestroy" not in s:
    assert s.count(old) == 1, "fix3: 锚点不匹配"
    s = s.replace(old, new)
    s = s.replace("fs.writeFile(dest, cacheStream.getCache())", "fs.writeFile(dest, cacheStream.getCache())")
    open(p, "w", encoding="utf-8").write(s)
    print("patched(fix3):", p)
PY_inner
  fi
done
echo "done"
