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
