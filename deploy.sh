#!/bin/bash
# ============================================================
# 博客部署包装 (2026-11-06)
# 背景: hexo 3.9 + 新 node 的全量 generate 会静默产出 0 字节文件
# (渲染正常但 CacheStream/pipeStream 时序 bug, 详见 memory)。
# 本脚本固化已验证的可靠路径:
#   1. 先跑 patch (hexo-front-matter isDate, node>=23 必需)
#   2. 增量 generate (缓存有效时正常)
#   3. 门禁: 0 字节文件数必须为 0
#   4. 门禁失败 → 自动回退 .deploy_git 快照 + 强制覆盖 source 新文件
#   5. hexo deploy + 最终线上无关本地验证
# 用法: ./deploy.sh   (在博客根目录)
# ============================================================
set -e
cd "$(dirname "$0")"

# node >=23 需要 isDate patch (幂等)
bash tools/patch_hexo_node24.sh

echo "=== generate (增量) ==="
# nice: 降低构建进程的调度优先级，发布时界面不被卡住 (2026-12-16)
nice -n 19 npx hexo generate 2>&1 | grep -E "ERROR|FATAL" && {
  echo "!! generate 有 ERROR, 中止 (先解决错误或手动回退)"
  exit 1
} || true

echo "=== asset 补拷 (source/files → public/files) ==="
mkdir -p public/files
if [ -d source/files ]; then
  find source/files -type f | while read src; do
    rel="${src#source/}"
    dst="public/$rel"
    if [ ! -f "$dst" ] || ! cmp -s "$src" "$dst"; then
      mkdir -p "$(dirname "$dst")"
      cp "$src" "$dst"
      echo "  updated: $rel"
    fi
  done
fi

echo "=== 门禁 ==="
TOTAL=$(find public -type f | wc -l | tr -d ' ')
EMPTY=$(find public -size 0 | grep -v '\.git' | wc -l | tr -d ' ')
echo "总文件: $TOTAL, 0 字节文件: $EMPTY"
if [ "$TOTAL" -lt 500 ]; then
  echo "!! 门禁失败: public 文件数少于 500 ($TOTAL), generate 可能整体失败, 中止"
  exit 1
fi
if [ "$EMPTY" != "0" ]; then
  echo "!! 门禁失败: public 存在空文件, 回退 .deploy_git 快照"
  rm -rf public
  cp -R .deploy_git/. public/
  rm -rf public/.git
  EMPTY=$(find public -size 0 | grep -v '\.git' | wc -l | tr -d ' ')
  echo "回退后 0 字节: $EMPTY"
  [ "$EMPTY" = "0" ] || { echo "!! 回退后仍有空文件, 中止"; exit 1; }
  # 回退后再补 asset (快照可能是旧的)
  find source/files -type f | while read src; do
    rel="${src#source/}"
    dst="public/$rel"
    if [ ! -f "$dst" ] || ! cmp -s "$src" "$dst"; then
      mkdir -p "$(dirname "$dst")"
      cp "$src" "$dst"
      echo "  restored: $rel"
    fi
  done
fi

# 推送前内容核对 (2026-12-08): 改动过的文章必须真的重新生成了才推送
if [ -f tools/publish.py ]; then
  python3 tools/publish.py --pre-check || exit 1
fi

echo "=== deploy ==="
nice -n 19 npx hexo deploy 2>&1 | tail -1
echo "✅ 完成。线上传播延迟 2-3 分钟 (GitHub Pages), lucifer CDN max-age 600s。"
