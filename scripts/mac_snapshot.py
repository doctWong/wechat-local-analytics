"""Publish a new private snapshot only after a successful offline copy."""
import argparse
import datetime
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import sys

DEFAULT = Path.home() / "Library/Containers/com.tencent.xinWeChat/Data/Documents/xwechat_files"
MARK = ".wetrace-offline-copy.json"


def check_closed():
    result = subprocess.run(["/usr/bin/pgrep", "-x", "WeChat|Weixin|微信"],
                            stdout=subprocess.DEVNULL)
    if result.returncode != 1:
        raise ValueError("微信仍在运行或无法确认进程状态。请用 ⌘Q 完全退出微信后重试。")


def inventory(folder):
    files = {}
    for directory, dirs, names in os.walk(folder, onerror=raise_error):
        parent = Path(directory)
        for name in dirs + names:
            path = parent / name
            if path.is_symlink():
                raise ValueError("数据库目录含符号链接，停止复制")
            st = path.stat()
            files[path] = st.st_size, st.st_mtime_ns, st.st_ino
    if not any(p.suffix == ".db" and p.is_file() for p in files):
        raise ValueError("未找到 .db 文件")
    return files


def raise_error(error):
    raise error


def snapshot(source, dest):
    check_closed()
    source = source.expanduser().resolve(strict=True)
    db = source / "db_storage"
    dest = dest.expanduser().absolute()
    if dest.is_symlink() or dest.resolve().is_relative_to(source) or db.is_symlink():
        raise ValueError("拒绝符号链接或嵌套目标")
    if dest.exists():
        raise ValueError("目标已存在，为保留原副本，请指定新的 WETRACE_OFFLINE_DB_ROOT")
    before = inventory(db)
    dest.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        stage = Path(tmp) / "snapshot"
        stage.mkdir(mode=0o700)
        shutil.copytree(db, stage / "db_storage", symlinks=True)
        check_closed()
        if before != inventory(db):
            raise ValueError("复制期间数据库发生变化，请重试")
        inventory(stage / "db_storage")
        marker = dict(format_version=1, status="complete", source_account_root=str(source),
                      created_at=datetime.datetime.now().astimezone().isoformat())
        (stage / MARK).write_text(json.dumps(marker), encoding="utf8")
        stage.rename(dest)
    print("已创建离线副本", dest)


def choose_account(base, suffix=None):
    accounts = sorted(p for p in base.iterdir() if (p / "db_storage").is_dir())
    if not accounts:
        raise ValueError(f"{base} 下没有数据库，请用 ./wetrace snapshot 指定账号目录")
    if suffix:
        matches = [p for p in accounts if p.name.split("_")[-1] == suffix]
        if len(matches) != 1:
            raise ValueError("尾号未匹配唯一账号，请指定完整目录")
        return matches[0]
    if len(accounts) == 1:
        return accounts[0]
    print("发现多个微信账号，请选择要复制的账号：", file=sys.stderr)
    for i, account in enumerate(accounts, 1):
        info = [Path(root, f).lstat() for root, _, files in
                os.walk(account / "db_storage", onerror=raise_error) for f in files]
        size = sum(st.st_size for st in info) / 1024**2
        latest = datetime.datetime.fromtimestamp(max(st.st_mtime for st in info)).strftime("%Y-%m-%d %H:%M") if info else "空目录"
        print(f"{i}. 尾号 {account.name[-4:]}  {size:.1f} MiB  {latest}", file=sys.stderr)
    if not sys.stdin.isatty():
        raise ValueError("请使用 ./wetrace snapshot --suffix 尾号")
    choice = input("输入序号，回车取消：").strip()
    if choice not in map(str, range(1, len(accounts)+1)):
        raise ValueError("未选择有效账号，已取消")
    return accounts[int(choice)-1]


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    group = parser.add_mutually_exclusive_group()
    group.add_argument("account", nargs="?", type=Path)
    group.add_argument("--suffix")
    args = parser.parse_args()
    try:
        if not args.account:
            args.account = choose_account(DEFAULT, args.suffix)
        snapshot(args.account, Path(os.environ["WETRACE_OFFLINE_DB_ROOT"]))
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
