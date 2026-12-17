"""把文章里的 Python 代码块真的跑一遍，和文章里贴的运行结果逐行比对。

python 代码块结束后 5 行之内出现的 ```text 代码块，算作它的运行结果。

用法：
    python3 tools/check_post_code.py source/_posts/web3-pos.md
    python3 tools/check_post_code.py source/_posts/web3-pos.md --repo ../web3-lab/pos

带 --repo 时多做一件事：检查每段代码在那个目录里有一个逐字一致的文件。
全部一致返回 0，否则返回 1。
"""
import argparse
import subprocess
import sys
import tempfile
from pathlib import Path

FENCE = "```"
OUTPUT_LANGS = ("", "text")
NEARBY = 5     # 代码块结束后这么多行以内贴的，才算它的运行结果


def blocks(lines):
    """返回 [(语言, 起始行号, 内容行)]，起始行号是开头的 ``` 所在的行（从 1 数）"""
    result, i = [], 0
    while i < len(lines):
        if lines[i].startswith(FENCE):
            lang = lines[i][len(FENCE):].strip().lower()
            start = i + 1
            i += 1
            while i < len(lines) and not lines[i].startswith(FENCE):
                i += 1
            result.append((lang, start, lines[start:i]))
        i += 1
    return result


def normalize(text):
    return [line.rstrip() for line in text.strip("\n").splitlines()]


def run_code(code):
    """把一段代码交给一个新的 Python 进程跑，返回它的结果"""
    return subprocess.run([sys.executable, "-I", "-X", "utf8", "-"], input="\n".join(code),
                          capture_output=True, text=True, encoding="utf-8", cwd=tempfile.gettempdir())


def same_file_in_repo(code, repo):
    """返回仓库里和这段代码逐字一致的文件名，没有返回 None"""
    for path in sorted(repo.glob("*.py")):
        if normalize(path.read_text(encoding="utf-8")) == normalize("\n".join(code)):
            return path.name
    return None


def check(post, repo):
    numbered = blocks(post.read_text(encoding="utf-8").splitlines())
    failures, found = 0, 0
    for index, (lang, start, code) in enumerate(numbered):
        if lang != "python":
            continue
        found += 1
        label = f"第 {found} 段代码（第 {start} 行）"
        following = numbered[index + 1] if index + 1 < len(numbered) else None
        has_output = (following and following[0] in OUTPUT_LANGS
                      and following[1] <= start + len(code) + 1 + NEARBY)
        run = run_code(code)
        if run.returncode != 0:
            failures += 1
            print(f"{label}：运行出错\n{run.stderr.strip()}")
        elif not has_output:
            print(f"{label}：能跑，文章里没贴运行结果")
        elif normalize("\n".join(following[2])) == normalize(run.stdout):
            print(f"{label}：输出和文章一致")
        else:
            failures += 1
            print(f"{label}：输出和文章不一致\n--- 文章里贴的\n" + "\n".join(normalize("\n".join(following[2])))
                  + "\n--- 实际跑出来\n" + "\n".join(normalize(run.stdout)))
        if repo:
            same = same_file_in_repo(code, repo)
            if same:
                print(f"    仓库里逐字一致的文件：{same}")
            else:
                failures += 1
                print(f"    仓库里没有逐字一致的文件")
    if not found:
        print("文章里没有 python 代码块")
    return failures


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("post", type=Path)
    parser.add_argument("--repo", type=Path, help="和文章代码逐字比对的目录")
    args = parser.parse_args()
    if not args.post.is_file():
        sys.exit(f"找不到文章：{args.post}")
    print(f"检查 {args.post}")
    failures = check(args.post, args.repo)
    print("全部一致" if not failures else f"有 {failures} 处不一致")
    sys.exit(1 if failures else 0)
