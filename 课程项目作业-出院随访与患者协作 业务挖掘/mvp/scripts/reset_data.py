"""把演示数据恢复到仓库种子状态。

用途：本地手工试用 / 演示后，followups.json 可能被写入记录，审计日志也会累积。
本脚本用 git 恢复种子任务数据，并删除本地审计日志（审计日志不入库）。

用法：cd mvp && python scripts/reset_data.py
"""
import os
import subprocess
import sys

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FOLLOWUP_FILE = os.path.join(BASE_DIR, "data", "followups.json")
AUDIT_FILE = os.path.join(BASE_DIR, "data", "audit.jsonl")


def main() -> int:
    try:
        subprocess.run(["git", "checkout", "--", "data/followups.json"],
                       cwd=BASE_DIR, check=True)
    except (subprocess.CalledProcessError, FileNotFoundError) as exc:
        print("恢复 followups.json 失败（需在 git 仓库内运行）：%s" % exc)
        return 1
    if os.path.exists(AUDIT_FILE):
        os.remove(AUDIT_FILE)
    print("已恢复 data/followups.json；已清空 data/audit.jsonl")
    return 0


if __name__ == "__main__":
    sys.exit(main())
