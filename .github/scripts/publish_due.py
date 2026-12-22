"""예약 서평 공개 (.github/workflows/scheduled-publish.yml 이 실행).
원고는 scheduled/<폴더> 브랜치의 reviews/<폴더>/ 에 두고, review.md 머리말에
publish_at: 2026-12-19T07:00 (한국 시간) 을 적는다. 시간이 되면 main 으로 옮겨 빌드·푸시한다.
곧(WAIT_MIN분 안에) 공개할 글이 있으면 그 시각까지 기다린다. 취소는 브랜치를 지우면 된다."""
import os, re, subprocess, sys, time
from datetime import datetime, timedelta, timezone

KST = timezone(timedelta(hours=9))
WAIT_MIN = int(os.environ.get("WAIT_MIN", "345"))


def git(*a, check=True):
    r = subprocess.run(["git", *a], capture_output=True, text=True)
    if check and r.returncode:
        sys.exit(f"git {' '.join(a)} 실패: {r.stderr}")
    return r.stdout if r.returncode == 0 else None


def plans():
    """아직 main 에 없는 예약 원고 [(공개 시각, 폴더)]"""
    git("fetch", "-q", "--prune", "origin", "+refs/heads/*:refs/remotes/origin/*")
    out = []
    for ref in git("for-each-ref", "--format=%(refname:short)", "refs/remotes/origin/scheduled/").split():
        slug = ref.split("/", 2)[2]
        if not re.fullmatch(r"[a-z0-9-]+", slug) or git("cat-file", "-e", f"origin/main:reviews/{slug}/review.md", check=False) is not None:
            continue
        md = git("show", f"{ref}:reviews/{slug}/review.md", check=False)
        m = md and re.search(r"^publish_at:\s*(\S+)\s*$", md.split("---", 2)[1], re.M)
        if m:
            t = datetime.fromisoformat(m.group(1))
            out.append((t if t.tzinfo else t.replace(tzinfo=KST), slug))
    return sorted(out)


now = lambda: datetime.now(KST)
todo = plans()
print("예약:", [(t.isoformat(), s) for t, s in todo] or "없음", flush=True)
if todo and timedelta(0) < todo[0][0] - now() <= timedelta(minutes=WAIT_MIN):
    sec = (todo[0][0] - now()).total_seconds()
    print(f"{int(sec)}초 기다림", flush=True)
    time.sleep(sec + 1)
    todo = plans()  # 기다리는 동안 취소·변경됐을 수 있다
due = [s for t, s in todo if t <= now()]
if not due:
    print("지금 공개할 글 없음")
    sys.exit()

for attempt in range(3):
    git("checkout", "-q", "-f", "-B", "main", "origin/main")
    for s in due:
        git("checkout", f"origin/scheduled/{s}", "--", f"reviews/{s}")
    subprocess.run([sys.executable, "build.py"], check=True)
    for s in due:
        if not os.path.exists(f"site/{s}/index.html"):
            sys.exit(f"{s}: 빌드 결과가 없음")
    git("add", "-A")
    git("commit", "-q", "-m", "scheduled review: " + " ".join(due))
    if git("push", "-q", "origin", "HEAD:main", check=False) is not None:
        print("공개:", due)
        sys.exit()
    time.sleep(10)
    git("fetch", "-q", "origin", "+refs/heads/*:refs/remotes/origin/*")
sys.exit("push 실패")
