#!/usr/bin/env python3
# sanitized template — 실제 값은 로컬 ROUTINE-CONFIG에서 주입된다.
"""구간 안 회차의 사고 신호와 한도 상태를 한 번에 낸다.

usage: token-incidents.py [<시작> [<끝>]]
       시작·끝은 epoch 또는 'YYYY-MM-DD HH:MM'. 생략하면 전체·현재.

세 가지를 본다.

- **회차 목록** — 시각·automation·턴·입력. 턴이 비정상으로 적으면 죽은 회차다.
- **실패 신호** — 회차 출력에 뜬 문자열을 센다. `pr-session.sh`의 종료 사유
  (`timeout`·`no-session`·`send-failed`·`boot-timeout`)와 셸 실패다. 신호마다
  그 신호가 처음 뜬 회차(시각·automation·전사 파일)를 같이 낸다.
- **한도** — codex 주간 한도와 크레딧 잔액·구간 소모.

2026-09-17에 이 셋이 동시에 터졌다. 회차 하나가 `bin/round.py`를 bash로 불러
죽었고(`command not found`), 워커가 2시간 동안 전부 거절했고, 그 거절을
`ask`가 20분씩 기다려 회차 입력의 절반을 썼다. 하나만 봐서는 원인이 안 보인다.
"""
import collections
import datetime
import glob
import json
import os
import re
import sys

CODEX = os.path.expanduser("~/.codex/sessions/*/*/*/*.jsonl")
CODEX_ARCHIVED = os.path.expanduser("~/.codex/archived_sessions/*.jsonl")
CLAUDE = os.path.expanduser("~/.claude/projects/-Users-<user>-work-orca-automations/*.jsonl")
ROOT = "~/work/orca-automations"
# 회차를 여는 트리거 문장이다. 파일명이 automation 이름이다. Claude 회차는
# 이 첫 입력으로 잡는다 — codex의 `round.py begin` 실행 대조와 같은 역할이다.
TRIGGER = re.compile(r"prompts/([a-z0-9-]+)\.md 를 읽고 그 지시를 지금 그대로 수행하라")
# 회차는 시작 명령을 **실행한** 세션이다. 도구호출 인자 전체를 보면 안 된다 —
# 파일 쓰기도 같은 도구의 인자로 오므로, 그 명령줄이 본문에 든 패치를 적용한
# 개발 세션이 회차가 된다(2026-09-10 12:22·12:27 두 세션이 그렇게 잡혔고 그날
# 실제 RUN은 0건이다). 셸 명령만 꺼내 **명령 경계**에서 대조한다 — 따옴표 안에
# 든 `grep "bin/round.py begin" prompts/` 같은 것은 걸리지 않는다.
# 실행된 셸 입력은 두 자리로 온다 — 단발 실행의 `cmd`와 영속 셸에 보내는
# `write_stdin`의 `chars`다(영속 셸은 커밋 `15d75f4`가 들였다). `chars`를 빼면
# 영속 셸을 쓰는 회차가 통째로 빠진다(09-17 08:50 deploy 회차 실측). 키는
# `{"cmd":"…"}`(JSON)과 `cmd: "…"`(다중행) 두 표기로 오고, 앞의 것은 키가
# 따옴표에 싸여 있어 리터럴 `cmd:`로는 안 잡힌다.
SHELL_INPUT = re.compile(r'"?(?:cmd|chars)"?\s*:\s*"((?:[^"\\]|\\.)*)"')
# 명령 경계에서만 대조한다 — 따옴표 안에 든 `grep "bin/round.py begin" prompts/`
# 같은 것이 걸리지 않게. 영속 셸 입력은 `if <명령>; then …` 형태로도 오므로
# 그 앞자리도 경계로 본다.
ROUND_CALL = re.compile(
    r"(?:^|[;&|(]\s*|\b(?:if|then|else|do)\s+)"
    r"(?:(?:python3?|bash|sh)\s+)?bin/(?:round\.py begin|lock\.sh acquire)\s+([a-z-]+)",
    re.M,
)

# `pr-session.sh`가 내는 종료 사유와, 셸이 내는 실패다. 앞의 넷은 그 스크립트가
# `echo`로 한 줄에 내는 값이라 **줄 전체가 그 낱말일 때만** 센다 — 부분 일치로
# 세면 스크립트 본문을 `cat`한 출력이나 `PR_SESSION_TIMEOUT_MS` 같은 이름이
# 그대로 사고로 잡힌다. 스크립트의 `echo`를 고치면 여기도 같이 고쳐야 한다.
FAILURES = [
    ("ask timeout", re.compile(r"^timeout$", re.M)),
    ("ask no-session", re.compile(r"^no-session$", re.M)),
    ("ask send-failed", re.compile(r"^send-failed$", re.M)),
    ("ask boot-timeout", re.compile(r"^boot-timeout$", re.M)),
    ("command not found", re.compile(r"command not found$", re.M)),
    ("lock 상실(exit 3)", re.compile(r"^guarded: lock lost", re.M)),
]


def moment(raw, default):
    if raw is None:
        return default
    if str(raw).isdigit():
        return float(raw)
    return datetime.datetime.strptime(raw, "%Y-%m-%d %H:%M").timestamp()


def stamp_of(entry):
    raw = entry.get("timestamp")
    if not raw:
        return None
    try:
        return datetime.datetime.fromisoformat(raw.replace("Z", "+00:00")).timestamp()
    except Exception:
        return None


def matched(pattern, label):
    """스캔 대상을 돌려준다. 하나도 없으면 조용한 0 대신 경고를 낸다."""
    paths = glob.glob(pattern)
    if not paths:
        print(f"경고: {label} 전사 glob이 0건이다 — {pattern}", file=sys.stderr)
    return paths


def codex_paths():
    """codex는 끝난 세션을 `archived_sessions/`로 옮긴다. 옮기는 도중 양쪽에 같은
    파일명이 보이면 `sessions/` 쪽 하나만 센다."""
    paths = {}
    for path in matched(CODEX_ARCHIVED, "codex 보관") + matched(CODEX, "codex"):
        paths[os.path.basename(path)] = path
    return list(paths.values())


def session_cwd(path):
    for line in open(path):
        if '"cwd"' not in line:
            continue
        try:
            cwd = json.loads(line).get("payload", {}).get("cwd")
        except Exception:
            cwd = None
        if cwd:
            return cwd
    return None


def output_text(output):
    """도구 결과에서 실제 출력 문자열을 꺼낸다.

    결과는 `[{"type": "input_text", "text": ...}, …]`이거나 문자열이다. 리스트를
    `str()`로 찍으면 줄바꿈이 `\\n` 표기로 남아 줄 단위 대조가 전부 빗나간다.
    """
    if isinstance(output, list):
        return "\n".join(
            part.get("text", "") for part in output if isinstance(part, dict)
        )
    return output if isinstance(output, str) else str(output)


def claude_output_text(entry):
    """Claude의 도구 결과는 user 엔트리의 tool_result 블록으로 온다."""
    content = (entry.get("message") or {}).get("content")
    if not isinstance(content, list):
        return ""
    parts = []
    for block in content:
        if not isinstance(block, dict) or block.get("type") != "tool_result":
            continue
        parts.append(output_text(block.get("content")))
    return "\n".join(parts)









def round_automation(payload):
    """도구호출이 **실행한** 회차 시작 명령의 automation을 꺼낸다. 없으면 None."""
    if payload.get("type") not in ("function_call", "custom_tool_call"):
        return None
    arguments = str(payload.get("arguments") or payload.get("input") or "")
    for command in SHELL_INPUT.findall(arguments):
        found = ROUND_CALL.search(command)
        if found:
            return found.group(1)
    return None


def rounds_codex(since, until):
    out = []
    failures = collections.Counter()
    detail = []
    for path in sorted(codex_paths()):
        if os.path.getmtime(path) < since:
            continue
        if session_cwd(path) != ROOT:
            continue
        automation = None
        started = None
        turns = 0
        tokens = 0
        at = None
        # 실패 신호는 회차의 것만 센다. 세션이 회차인지는 끝까지 읽어야 알 수
        # 있으므로 일단 세션별로 모으고 회차로 판명될 때만 합친다.
        seen = collections.Counter()
        seen_at = {}
        for line in open(path):
            try:
                entry = json.loads(line)
            except Exception:
                continue
            payload = entry.get("payload", {})
            # 회차 식별은 구간 밖에서도 본다 — 자정을 넘긴 회차의 시작 명령이
            # 구간 앞에 있어도 그 세션은 회차다. 금액만 구간 안으로 자른다.
            automation = automation or round_automation(payload)
            at = stamp_of(entry) or at
            if at is None or not (since <= at < until):
                continue
            if payload.get("type") == "token_count":
                try:
                    last = payload["info"]["last_token_usage"]
                except Exception:
                    continue
                if started is None:
                    started = at
                turns += 1
                tokens += last["input_tokens"]
            elif payload.get("type") in ("function_call_output", "custom_tool_call_output"):
                text = output_text(payload.get("output"))
                for name, pattern in FAILURES:
                    if pattern.search(text):
                        seen[name] += 1
                        seen_at.setdefault(name, at)
        if not automation:
            continue
        failures.update(seen)
        for name, count in seen.items():
            detail.append((name, seen_at[name], automation + "(codex)", count, os.path.basename(path)))
        if turns:
            out.append((started, automation + "(codex)", turns, tokens))
    return out, failures, detail


def rounds_claude(since, until):
    """Claude 회차는 트리거 첫 입력으로 잡고, 실패는 tool_result 본문에서 센다."""
    out = []
    failures = collections.Counter()
    detail = []
    for path in sorted(matched(CLAUDE, "claude")):
        if os.path.getmtime(path) < since:
            continue
        automation = None
        opener = None
        started = None
        turns = 0
        tokens = 0
        seen = collections.Counter()
        seen_at = {}
        for line in open(path):
            try:
                entry = json.loads(line)
            except Exception:
                continue
            if opener is None:
                # 첫 user 텍스트만 트리거로 본다 — 이후 입력에 그 문장이 와도
                # 사람 세션이다(회차 식별 계약은 첫 사용자 입력).
                opener = first_user_text(entry)
                if opener is not None:
                    found = TRIGGER.search(opener)
                    if found:
                        automation = found.group(1)
            at = stamp_of(entry)
            if at is None or not (since <= at < until):
                continue
            if entry.get("type") == "assistant":
                usage = (entry.get("message") or {}).get("usage")
                if not usage:
                    continue
                if started is None:
                    started = at
                turns += 1
                tokens += (
                    usage.get("input_tokens", 0)
                    + usage.get("cache_creation_input_tokens", 0)
                    + usage.get("cache_read_input_tokens", 0)
                )
            elif entry.get("type") == "user":
                text = claude_output_text(entry)
                for name, pattern in FAILURES:
                    if pattern.search(text):
                        seen[name] += 1
                        seen_at.setdefault(name, at)
        if not automation:
            continue
        failures.update(seen)
        for name, count in seen.items():
            detail.append((name, seen_at[name], automation + "(claude)", count, os.path.basename(path)))
        if turns:
            out.append((started, automation + "(claude)", turns, tokens))
    return out, failures, detail




def first_user_text(entry):
    if entry.get("type") != "user":
        return None
    content = (entry.get("message") or {}).get("content")
    if isinstance(content, list):
        content = "".join(c.get("text", "") for c in content if isinstance(c, dict))
    if not isinstance(content, str):
        return None
    content = content.strip()
    return content if content and not content.startswith("<") else None




def limits(since, until):
    """가장 최근 `rate_limits` 기록과 구간 양 끝의 크레딧 잔액."""
    seen = []
    for path in codex_paths():
        if os.path.getmtime(path) < since:
            continue
        for line in open(path):
            if '"rate_limits"' not in line:
                continue
            try:
                entry = json.loads(line)
            except Exception:
                continue
            at = stamp_of(entry)
            if at is None or not (since <= at < until):
                continue
            balance = re.search(r'"balance":"([0-9.]+)"', line)
            used = re.search(r'"used_percent":([0-9.]+)', line)
            resets = re.search(r'"resets_at":(\d+)', line)
            if balance and used and resets:
                seen.append((at, float(balance.group(1)), float(used.group(1)), int(resets.group(1))))
    seen.sort()
    return seen


def main(argv):
    since = moment(argv[1] if len(argv) > 1 else None, 0.0)
    until = moment(argv[2] if len(argv) > 2 else None, 2.0e10)

    listed, failures, detail = rounds_codex(since, until)
    for provider_rounds in (rounds_claude,):
        more, more_failures, more_detail = provider_rounds(since, until)
        listed += more
        failures.update(more_failures)
        detail += more_detail
    listed.sort()
    print(f"\n회차 {len(listed)}건")
    for started, automation, turns, tokens in listed:
        clock = datetime.datetime.fromtimestamp(started).strftime("%H:%M")
        print(f"  {clock}  {automation:30}턴 {turns:>4}  입력 {tokens:>12,}")

    print(f"\n실패 신호")
    if failures:
        by_name = collections.defaultdict(list)
        for name, at, label, count, transcript in detail:
            by_name[name].append((at, label, count, transcript))
        for name, count in failures.most_common():
            occ = sorted(by_name[name])
            where = ", ".join(
                f"{datetime.datetime.fromtimestamp(at).strftime('%H:%M')} {label} {os.path.splitext(tid)[0]}"
                + (f"×{n}" if n > 1 else "")
                for at, label, n, tid in occ
            )
            print(f"  {name:24}{count:>5}  — {where}")
    else:
        print("  없음")

    seen = limits(since, until)
    print("\n한도·크레딧")
    if seen:
        first, last = seen[0], seen[-1]
        reset_at = datetime.datetime.fromtimestamp(last[3]).strftime("%Y-%m-%d %H:%M")
        print(f"  주간 한도 {last[2]:.1f}% 사용, 리셋 {reset_at}")
        print(f"  크레딧 {first[1]:.2f} → {last[1]:.2f} (구간 소모 {first[1] - last[1]:.2f})")
    else:
        print("  구간 안 기록 없음")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
