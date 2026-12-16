#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""博客一键发布（给 agent 用）。目标：一次调用，几行输出。

流程：
  1. 找出自上次部署后改过的文章。没有改动就直接退出，不构建。
  2. 调 ./deploy.sh（增量 generate → 0 字节门禁 → deploy），全部输出写进日志。
  3. 推送前核对：改动文章的生成页面里，确实找得到这次新写的文字。
     这一步由 deploy.sh 在"门禁之后、deploy 之前"调用本脚本的 --pre-check 完成。
  4. 部署后等线上刷新，用同样的文字核对线上页面（最长约 12 分钟）。

用法：
  python3 tools/publish.py                发布并验证线上
  python3 tools/publish.py --dry-run      只看会发布什么，不构建
  python3 tools/publish.py --no-wait      只发布，不等线上刷新（不推荐）
  python3 tools/publish.py --verify-only  不发布，只核对上一次部署是否已在线上
退出码：0 成功；1 构建或部署失败（含推送前核对未通过）；3 已推送但超时未见线上刷新
"""
import html
import os
import re
import subprocess
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
POSTS = os.path.join(ROOT, 'source', '_posts')
PUBLIC = os.path.join(ROOT, 'public')
DEPLOY_DIR = os.path.join(ROOT, '.deploy_git')
DGIT = ['git', '--git-dir', os.path.join(DEPLOY_DIR, '.git'), '--work-tree', DEPLOY_DIR]
LIVE_TIMEOUT = 720   # 线上刷新最长等多久（秒）
POLL = 15            # 每隔多久探一次线上
LOG = os.path.join(tempfile.gettempdir(), 'blog-publish.log')

# 这些行是文章的元信息，不会原样出现在页面上，不拿来核对
FRONTMATTER = re.compile(r'^(---|title|date|updated|tags|categories|permalink|photos|link|image|excerpt|comments)\s*:')


def sh(cmd, timeout=1800):
    """跑一条命令，返回 (返回码, 标准输出+标准错误)。

    超时按失败处理（返回 124），不抛异常：线上偶尔一个页面卡住，不该让脚本在推送成功后崩掉。
    """
    try:
        r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, errors='replace', timeout=timeout)
    except subprocess.TimeoutExpired:
        return 124, ''
    return r.returncode, r.stdout + r.stderr


def say(msg):
    print('[publish] ' + msg, flush=True)


def fmt(sec):
    return '%d分%02d秒' % (sec // 60, sec % 60)


def config(key):
    with open(os.path.join(ROOT, '_config.yml'), encoding='utf-8') as f:
        m = re.search(r'^%s:\s*(\S+)' % re.escape(key), f.read(), re.M)
    return m.group(1) if m else ''


def last_deploy_ts():
    code, out = sh(DGIT + ['log', '-1', '--format=%ct'])
    try:
        return int(out.strip())
    except ValueError:
        return 0


def squash(s):
    """只留字母、数字、汉字：去掉标点、空白、引号，抵消渲染时引号弯直、空格之类的差别。"""
    return re.sub(r'[\W_]+', '', s, flags=re.UNICODE)


def page_text(src):
    """网页 → 纯文本（去 script/style/标签，还原实体）。"""
    src = re.sub(r'(?is)<(script|style)\b.*?</\1>', ' ', src)
    src = re.sub(r'(?s)<[^>]+>', '', src)
    return squash(html.unescape(src))


def page_path(file):
    """文章文件 → (站点内路径，不含 /blog；本地 public 里的页面文件)。"""
    stem = os.path.splitext(os.path.basename(file))[0]
    with open(file, encoding='utf-8') as f:
        head = f.read(4000)
    m = re.search(r'^date:\s*(\d{4})-(\d{2})-(\d{2})', head, re.M)
    if m:
        y, mo, d = m.groups()
    else:
        y, mo, d = ['%02d' % x for x in time.localtime(os.path.getmtime(file))[:3]]
    rel = config('permalink')
    for k, v in ((':year', y), (':month', mo), (':day', d), (':title', stem), (':name', stem)):
        rel = rel.replace(k, v)
    rel = re.sub(r':[a-z_]+', stem, rel)  # 其余占位符兜底
    if rel.endswith('/'):
        return rel, os.path.join(PUBLIC, rel.strip('/'), 'index.html')
    return rel, os.path.join(PUBLIC, rel)


def changed_posts(t0):
    out = []
    for name in sorted(os.listdir(POSTS)):
        f = os.path.join(POSTS, name)
        if name.endswith('.md') and os.path.isfile(f) and os.path.getmtime(f) > t0:
            out.append(f)
    return out


def added_lines(file, t0):
    """这篇文章自上次部署以来新写的行：未提交的改动 + 上次部署之后的提交；新文章取全文。"""
    if sh(['git', 'status', '--porcelain', '--', file])[1].strip().startswith('??'):
        with open(file, encoding='utf-8') as f:
            return f.read().split('\n')
    lines = []
    out = sh(['git', 'diff', 'HEAD', '--', file])[1]
    lines += [ln[1:] for ln in out.split('\n') if ln.startswith('+') and not ln.startswith('+++')]
    for h in sh(['git', 'log', '--since=@%d' % t0, '--format=%H', '--', file])[1].split():
        out = sh(['git', 'show', '--format=', '--unified=0', h, '--', file])[1]
        lines += [ln[1:] for ln in out.split('\n') if ln.startswith('+') and not ln.startswith('+++')]
    return lines


IMG = re.compile(r'!\[[^\]]*\]\([^)]*\)')       # 图片：alt 和地址都不显示在页面上
DEST = re.compile(r'\]\([^)]*\)')                # 链接的 (地址 "title")：不显示在页面上
LIST = re.compile(r'^\s*(?:[-*+]|\d+[.)])\s+')   # 列表符号和编号由渲染器生成


def fragments(lines, limit=12):
    """从新写的行里挑出渲染后应当原样出现在页面上的文字片段。

    按行内联标记（粗体、链接、表格竖线等）切开，每行取最长的一段纯文字。
    含 & \\ { < 的段落渲染后会变形，不取。
    链接地址、title、图片 alt、列表编号在页面上不可见，先去掉再取；
    否则只改了链接的文章会被误判成没更新。
    """
    best = []
    for ln in lines:
        if not ln.strip() or FRONTMATTER.match(ln):
            continue
        ln = LIST.sub('', IMG.sub('', DEST.sub(']', ln)))
        segs = [s for s in re.split(r'[*`\[\]()#|>]+', ln) if not re.search(r'[&\\{<]', s)]
        segs = [squash(s) for s in segs]
        segs = [s for s in segs if len(s) >= 6]
        if segs:
            best.append(max(segs, key=len))
    if len(best) > limit:  # 太多就等距取样，头尾都保留
        step = (len(best) - 1) / float(limit - 1)
        best = [best[int(round(i * step))] for i in range(limit)]
    return best


def new_sentences(old_html, new_html, limit=12):
    """比较新旧两个渲染页面，取出新页面里多出来的句子（只给 --verify-only 用）。"""
    def sentences(src):
        src = re.sub(r'(?is)<(script|style)\b.*?</\1>', ' ', src)
        src = html.unescape(re.sub(r'(?s)<[^>]+>', '', src))
        return [squash(s) for s in re.split(r'[。！？；!?;\n]', src)]
    old = set(sentences(old_html))
    fresh = [s for s in sentences(new_html) if len(s) >= 6 and s not in old]
    return fresh[:limit] if len(fresh) <= limit else fresh[::max(1, len(fresh) // limit)][:limit]


def missing(frags, text):
    """返回没找到的片段。只丢一两处算渲染差异，不算没上线。"""
    miss = [x for x in frags if x not in text]
    if len(miss) >= 2 or (frags and len(miss) == len(frags)):
        return miss
    return []


def pre_check(posts):
    """推送前核对（由 deploy.sh 调用）。脚本自身出错一律放行，只在发现页面没更新时拦下。"""
    try:
        bad = []
        for f in posts:
            rel, page = page_path(f)
            frags = fragments(added_lines(f, last_deploy_ts()))
            if not frags:
                continue
            if not os.path.isfile(page):
                say('警告：找不到 %s 的生成页面（%s），这篇没核对' % (os.path.basename(f), rel))
                continue
            with open(page, encoding='utf-8') as fh:
                miss = missing(frags, page_text(fh.read()))
            if miss:
                bad.append('%s 的生成页面里找不到 %d/%d 处新写的文字，页面可能没重新生成，例如「%s」'
                           % (os.path.basename(f), len(miss), len(frags), miss[0]))
        if bad:
            for b in bad:
                say('推送前核对未通过：' + b)
            return 1
        say('推送前核对通过')
        return 0
    except Exception as e:  # 脚本自身出错不拦部署
        say('推送前核对脚本出错，已放行：%r' % e)
        return 0


def verify_live(items):
    """等线上刷新。items: [(路径, 片段列表)]。返回 (是否全部上线, 等待秒数, 未上线的清单)。"""
    base = config('url').rstrip('/')
    deadline = time.time() + LIVE_TIMEOUT
    waited = 0
    while True:
        pending = []
        for rel, frags in items:
            url = '%s/%s?_=%d' % (base, rel.lstrip('/'), int(time.time()))
            code, out = sh(['curl', '-sL', '-m', '25', url], timeout=40)
            if code != 0 or len(out) < 20000:   # 抓到的明显不是正文页（如 404 页），按没找到处理
                miss = frags
            else:
                miss = missing(frags, page_text(out))
            if miss:
                pending.append('%s（还差 %d/%d 处）' % (rel, len(miss), len(frags)))
        if not pending:
            return True, waited, []
        if time.time() >= deadline:
            return False, waited, pending
        time.sleep(POLL)
        waited += POLL


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else ''
    t0 = last_deploy_ts()
    posts = changed_posts(t0)

    if mode == '--pre-check':
        return pre_check(posts)

    if mode == '--verify-only':
        items = []
        t_prev = int(sh(DGIT + ['log', '-2', '--format=%ct'])[1].split()[-1])
        for f in changed_posts(t_prev):
            rel, _ = page_path(f)
            page = rel.strip('/') + '/index.html'
            old = sh(DGIT + ['show', 'HEAD~1:' + page])[1]
            new = sh(DGIT + ['show', 'HEAD:' + page])[1]
            frags = new_sentences(old, new) if new else []
            if frags:
                items.append((rel, frags))
        if not items:
            say('上一次部署没有改文章，没什么可核对。')
            return 0
        ok, waited, pending = verify_live(items)
        say('上一次部署%s（等待 %s）' % ('已在线上' if ok else '还没在线上看到：' + '；'.join(pending), fmt(waited)))
        return 0 if ok else 3

    other = bool(sh(['git', 'status', '--porcelain', '--', 'source', 'themes', '_config.yml'])[1].strip())
    if not posts and not other:
        say('上次部署之后没有改动，不发布。')
        return 0
    names = ['%s → /%s' % (os.path.basename(p)[:-3], page_path(p)[0]) for p in posts]
    say('待发布：%s' % ('；'.join(names) if names else '文章之外的主题/配置改动'))
    if mode == '--dry-run':
        return 0

    if sh(['pgrep', '-f', '[d]eploy.sh'])[1].strip():
        say('已经有一个 deploy.sh 在跑，这次不重复发布。')
        return 1

    start = time.time()
    with open(LOG, 'w', encoding='utf-8') as log:
        r = subprocess.run(['./deploy.sh'], cwd=ROOT, stdout=log, stderr=subprocess.STDOUT)
    if r.returncode != 0:
        say('deploy.sh 失败（退出码 %d，用时 %s），日志最后几行：' % (r.returncode, fmt(time.time() - start)))
        with open(LOG, encoding='utf-8', errors='replace') as fh:
            print('\n'.join(fh.read().rstrip().split('\n')[-12:]))
        return 1
    say('已构建并推送（用时 %s）。' % fmt(time.time() - start))
    if mode == '--no-wait':
        return 0

    items = []
    for f in posts:
        frags = fragments(added_lines(f, t0))
        if frags:
            items.append((page_path(f)[0], frags))
    if not items:
        say('没有可核对的文字，跳过线上验证。')
        return 0
    ok, waited, pending = verify_live(items)
    if ok:
        say('线上验证通过（等待 %s，共核对 %d 处新写的文字）。' % (fmt(waited), sum(len(x[1]) for x in items)))
        return 0
    say('已推送，但等了 %s 线上还是旧页面（CDN 缓存或传播延迟，过几分钟再看）：' % fmt(waited))
    for p in pending:
        say('  ' + p)
    return 3


if __name__ == '__main__':
    sys.exit(main())
