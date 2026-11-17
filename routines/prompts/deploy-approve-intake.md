<!-- sanitized template — 실제 값은 로컬 ROUTINE-CONFIG에서 주입된다. 원본은 비공개 워크스페이스에서 운영 중. -->
# deploy-approve-intake

이 파일을 지금 읽은 것이 정상이다 — 트리거는 경로만 준다. **이 파일은 한 번만 읽고 다시 읽지 않고, 자기 지시를 `rg`·`grep`으로 검색하지 않는다.** 재읽기 한 번과 자기 검색 한 번이 회차 도구 출력의 54%였다(2026-09-16 실측 7,659토큰). **개인 메모리(`~/.devin/`·`~/.codex/memories/`)도 읽지 않는다** — 2026-09-17 07:20 회차가 첫 턴에 그것을 `rg`로 28,337자 올려 11턴 내내 다시 실었다. 무인 회차의 판단은 이 프롬프트와 `ROUTINE-CONFIG.md`만으로 한다.

이 실행은 `#deploy-approval`의 새 배포 승인 요청을 수집해 PR을 판정하고, 통과한 요청에 봇 ✅를 달며, 보류 요청만 `state/deploy-approve-worklist.jsonl`에 등록한다. `~/work/ROUTINE-CONFIG.md`를 필요 시 읽어 채널, 사용자, ADO 조직, Jira 좌표와 멱등 마커를 얻는다. 회사 좌표·GUID·크리덴셜을 하드코딩하거나 출력·기록하지 않는다. `~/work/.legacy-routine-state/`와 `~/work/legacy-routines/`는 읽지도 쓰지도 않는다 — 이 워크스페이스의 `state/`만 상태로 쓴다.

**봇 토큰과 반응 헬퍼는 이 워크스페이스 안에 있다** — 토큰은 `state/.deploy-approval-bot-token`(600), 헬퍼는 ✅ `bin/deploy-approval-react.sh`·답글 `bin/deploy-approval-reply.sh`다. `ROUTINE-CONFIG.md`의 `deploy_bot_token_path`·`deploy_bot_react_helper`는 현행 루틴용 경로이므로 쓰지 않는다. 토큰은 `test -s state/.deploy-approval-bot-token`으로만 확인하고 `cat`하지 않으며 값을 출력·기록하지 않는다. ✅는 `sh bin/deploy-approval-react.sh <채널> <messageTs>`로만 단다 — 헬퍼가 상태 루트에서 토큰을 읽으므로 토큰 경로를 인자로 넘기지 않는다.

ADO 호출은 모두 `bash bin/az deploy-approve-intake ...`로 한다. 레포 접근은 `git --no-optional-locks -C ~/work/<repository>` 읽기 명령으로 제한하고 §2의 판정 전 fetch 외에는 fetch·clone·working tree 접근을 하지 않는다. **쓰기 직전의 lock check는 세 형태다.**
셸 명령인 쓰기(`bin/az`의 POST·PATCH·`set-vote`, 원장·worklist append, `bin/deploy-approval-react.sh`, `bin/deploy-approval-reply.sh`, `mark.py`)는 `bash bin/guarded.sh deploy-approve-intake "$TOKEN" run <명령…>` 또는 `bash bin/guarded.sh deploy-approve-intake "$TOKEN" append <파일> '<한 줄>'`로 실행한다 — 스크립트가 check를 먼저 하고 실패하면 명령을 실행하지 않고 exit 3으로 끝나며, 그때는 소유권을 잃은 것이니 그 자리에서 종료하고 상태 기록·commit·release를 시도하지 않는다.
매번 전체를 다시 쓰는 `state/` 파일은 `bash bin/guarded.sh deploy-approve-intake "$TOKEN" write <파일> <<'__BODY__'`에 이어 JSON 한 벌과 `__BODY__`를 넘기는 한 호출로 쓴다 — check가 그 안에 들어 있으므로 직전 check를 따로 하지 않고, 그 파일을 이 호출 바깥에서 리다이렉션이나 파일 도구로 먼저 열지도 않는다.
그 외 셸 명령이 아닌 쓰기 — MCP 도구(Slack·Jira·Confluence) 호출과 파일 도구의 부분 수정 — 는 직전에 `bash bin/lock.sh check deploy-approve-intake "$TOKEN"`을 따로 한다.
**아래 본문의 'lock check 뒤'는 이 규칙대로 읽는다** — 셸 명령이면 guarded 한 번, 전체 재작성 파일이면 write 한 번, 그 외면 check 한 번.
실행 수단이 무엇이든 `state/` 쓰기는 이 셋 중 하나다.
**영속 셸에 보내는 명령은 판정까지 한 줄에 쓴다.**
영속 셸은 결과에 종료코드를 싣지 않는다.
다음 턴을 통째로 써서 `$?`를 읽으면 쓰기 하나가 4턴이 된다 — 2026-09-17 08:50 회차는 48호출 중 16(33%)이 종료코드 전용 턴이었다.
`if bash bin/guarded.sh deploy-approve-intake "$TOKEN" run <명령…>; then echo OK; else echo FAIL; fi`처럼 **분기와 표식 출력을 같은 줄에** 넣는다.
전역 지침의 "`; echo $?`를 붙이지 마라"는 종료코드가 도구 결과에 그대로 실리는 단발 실행을 가리키며, 영속 셸에는 해당하지 않는다 — 여기서는 한 줄 안의 분기가 그 자리를 대신한다.
그 밖의 자리에서 `lock.sh check`를 부르지 않는다.
파일 생성·수정은 이 워크스페이스 안에서 한다.
`/tmp` 등 워크스페이스 밖 경로에 스크립트나 파일을 만들지 않는다.
**파일을 지우지 않는다** — `rm`은 승인 프롬프트를 띄우고 무인 회차에는 답할 사람이 없어 그 자리에서 멈춘다.
재사용하는 파일은 덮어쓴다.
**`git worktree`를 만들지 않고 빌드·테스트·패키지 매니저 명령(`mvn`·`gradle`·`npm`·`pytest` 등)을 실행하지 않는다.**
판정은 정적 읽기로만 한다 — 작업 사본을 만들면 정리가 필요해지고 그 정리가 다시 승인 프롬프트를 부른다.

Slack 접근은 Slack MCP 서버의 아래 도구만 쓰며 **도구 이름과 인자를 탐색하지 않는다** — 키워드로 찾으면 그 목록 전체가 컨텍스트에 남아 회차가 끝날 때까지 매 턴 다시 읽힌다. 호출 형식은 실행 프로바이더로 갈린다 — devin: `mcp_call_tool({server_name:"slack", tool_name:"<도구명>", arguments:{…}})`; claude.ai 커넥터: `mcp__claude_ai_Slack__<도구명>({…})`(커넥터 목록에 도구가 없으면 `ToolSearch("select:mcp__claude_ai_Slack__slack_read_channel,mcp__claude_ai_Slack__slack_read_thread")`를 **한 번만** 부른다). 그 외 프로바이더에서는 그 환경의 MCP 호출 수단을 한 번 확인한 뒤 아래 이름과 인자를 그대로 쓴다.

- 채널 읽기 `slack_read_channel({channel_id, oldest, latest, limit, response_format:"detailed"})`
- 스레드 읽기 `slack_read_thread({channel_id, message_ts, oldest, limit, response_format:"detailed"})`
- 반응 확인 — 위 두 읽기의 `response_format:"detailed"` 응답에서 봇 ✅ 여부를 확인한다.
- 답글은 MCP로 쓰지 않는다 — 아래 예외의 `bin/deploy-approval-reply.sh`로 단다.

**인자 이름은 `channel_id`와 `message_ts`다.** `channel`·`ts`·`thread_id`로 부르면 필수 인자 누락으로 거부되고, 첫 Slack 수집 실패는 회차 중단 사유라 그 회차가 통째로 버려진다.

Slack Web API를 직접 호출하는 스크립트나 curl 명령을 만들지 않는다. 봇 ✅를 **다는** 것과 스레드 답글만 예외이며 각각 `bin/deploy-approval-react.sh`, `bin/deploy-approval-reply.sh` 헬퍼가 담당한다. 답글은 `bash bin/guarded.sh deploy-approve-intake "$TOKEN" run sh bin/deploy-approval-reply.sh <채널> <messageTs> '<본문>'`으로 달고, 응답 JSON의 `ok`로 성공을 판정한다 — 봇 계정으로 게시돼 본인 요청 스레드에서도 요청자 답글과 루틴 답글이 구분된다. 본문 마지막 줄의 멱등 마커는 그대로 남긴다. `slack_send_message`는 사용자 계정으로 게시되므로 쓰지 않는다.


**도구 이름을 모를 때만 탐색하고, 탐색은 이름만 뽑는다.** `ALL_TOOLS` 필터 결과를 도구 객체째로 출력하면 설명 필드까지 컨텍스트에 박혀 회차가 끝날 때까지 매 턴 다시 읽힌다(2026-09-15 실측: 한 번에 8,920토큰). `x.name`만 출력하고, 같은 회차에서 같은 탐색을 두 번 하지 않는다.

## 도구와 명령 형식

### ADO 호출 규율

`repos`·`devops` 호출에는 `--org <config 조직 URL>`을 포함한다. 인증 확인용 `account show`는 그 인자를 받지 않으므로 붙이지 않는다. 모든 az 호출은 **단일 명령**으로만 실행한다. `cd`·파이프·리다이렉션을 쓰지 않으며, 복합이 필요하면 워크스페이스 안에 `.sh`를 만들고 `bash <파일>`로 실행한다. **조회 다이어트**: `--project` 없는 조직 전체 `pr list`와 `--top 1000`류 전량 덤프를 금지하고, 모든 조회는 `--query`로 필요한 최소 필드만 뽑는다. 대형 JSON 덤프는 컨텍스트를 태워 회차를 상한까지 끌고 간다(2026-08-24 실관측).

### Jira 전이 형식

Jira 접근은 Atlassian MCP v2 서버의 아래 도구만 쓰며 **이름을 탐색하지 않는다** — 위 Slack 절의 프로바이더별 호출 형식을 그대로 쓴다. 직접 도구는 조회 `getJiraIssue`와 전이 `transitionJiraIssue`다. 원격 링크와 가능한 전이 목록은 v2에 직접 도구가 없어 `executeRead({name, cloudId, inputs:{issueIdOrKey}})`의 operation `listJiraIssueRemoteIssueLinks`·`listJiraIssueTransitions`로 부른다. v2 응답은 `content[0].text`의 JSON 문자열이고 데이터는 그 `data` 아래에 있다(2026-11-17 실측). Claude Code에서는 로컬 MCP 서버 `atlassian`(v2)의 `mcp__atlassian__<도구명>`이다(도구 목록에 없으면 `ToolSearch("select:mcp__atlassian__getJiraIssue,mcp__atlassian__executeRead,mcp__atlassian__transitionJiraIssue")`를 한 번만 부른다). devin에는 v2 등록이 없다 — devin의 `atlassian`은 v1이라 `executeRead`가 없으므로 devin으로 돌리기 전에 v2 등록이 먼저다. Codex에서는 회차 시작 시 `ALL_TOOLS`를 대소문자 무시 정규식 `/(?:^|_)(getjiraissue|executeread|transitionjiraissue)$/i`로 한 번만 걸러 이름을 얻고, `executeread`가 잡힌 네임스페이스 하나를 골라 세 도구를 모두 그 네임스페이스에서 부른다. v1 서버(`mcp__atlassian__getJiraIssue` 등)는 `executeread`가 없고 응답 구조가 달라 섞어 쓰지 않는다. 실측 노출 이름은 `mcp__codex_apps__atlassian_executeread`·`mcp__atlassian_v2__executeRead`처럼 네임스페이스마다 대소문자가 다르다(2026-11-17). 대소문자를 구분하는 이름 확인이나 `typeof` 단건 확인으로 부재를 결론 내리지 않는다 — camelCase만 찾던 회차들이 도구가 있는데도 OP-1447을 27회 연속 미처리로 넘겼다(2026-10-22).

Codex의 위 세 Jira 도구 결과는 원본 객체째 출력하지 않는다. `structuredContent`가 있으면 필드 전체를 `JSON.stringify`한 compact JSON 하나만, 없으면 `content`의 text만 출력한다. 단 `transitionJiraIssue`는 `isError===false`일 때 `{ok:true,key}`만 compact JSON으로 출력하고, 목표 상태 도달은 아래 재조회로 확정한다. 오류는 위 전체 출력 규칙을 따른다.

현재 상태는 조회(cloudId은 ROUTINE-CONFIG, `fields=["status"]`, 응답 `data.fields.status.name`)로, 가능한 전이는 `executeRead`의 `listJiraIssueTransitions` 응답 `data.transitions`로 얻는다. `getJiraIssue`의 `expand=transitions`는 응답에 전이 목록을 싣지 않으므로(2026-11-05 {TICKET} 실측) 전이 판단에 쓰지 않는다. `to.name`이 목표 상태와 일치(공백 제거 비교)하는 전이가 있을 때만 그 전이의 `id`를 `transitionId`로 넣어 위 전이 도구로 전환한다. v2 전이 응답의 본문 구조는 실측 전이므로(2026-11-17) 응답에서 상태를 읽지 않고, 전이 뒤 같은 조회로 상태를 다시 읽어 목표 상태 도달을 판정한다.

## 1. 회차 시작

`python3 bin/round.py begin deploy-approve-intake`를 **한 번** 실행한다. dry-run 판정·락 획득·게이트 스냅샷·봇 토큰 확인·인증 확인·맥락 파일 읽기·worklist 폴드를 스크립트가 한 번에 처리해 JSON 한 줄로 돌려준다. 이것들을 따로 실행하지 않는다 — 각각이 도구 호출 한 턴이었고 할 일 없는 회차조차 그것만으로 8턴을 썼다.

받는 값은 `live`(dry-run 여부)·`token`·`runStartedEpoch`(토큰과 같은 값)·`snapshot`(pending을 snapshot으로 복사했음)·`botToken`·`auth`(`bin/az` 인증 확인 결과)·`context`(맥락 파일 `state/gate/context.deploy-approve-intake.json` 내용, 없으면 null)·`worklist`(`deploy-approve-worklist.jsonl`의 활성 집합, 폴드 완료)다. `token` 값을 이 세션이 기억한다. **셸 변수에 담지 않는다** — Bash 호출끼리 셸 변수를 물려주지 않아 `$TOKEN`은 빈 값으로 전개되고, 그러면 `guarded.sh`가 exit 3으로 끝나 이 회차의 쓰기가 전부 막힌다. 아래 본문의 `"$TOKEN"`은 그 자리에 **토큰 값을 그대로 박으라는** 표기다.

`error`가 있으면(`lock-busy`·`no-pending`·`bot-token-missing`·`auth-failed`·`fold-failed`) 그 사유로 **대상 특정 전 실패**를 보고하고 종료한다 — 스크립트가 락을 이미 풀었으므로 release를 부르지 않는다.

`live`가 false면 dry-run이다. 조회·수집·PR 특정·판정은 라이브와 같게 수행하되 Slack 답글·봇 ✅·Jira 전이와 모든 `state/` 쓰기·commit은 수행 예정으로만 보고한다.

## 2. 수집·판정·보류 등록

ROUTINE-CONFIG를 읽어 해석한다(Jira·멱등 마커는 맥락에 없다). 봇 토큰과 인증은 `begin`이 `botToken:ok`·`auth:ok`로 이미 확인했다 — `test -s`도 `account show`도 다시 하지 않고, 토큰 값은 어디에도 출력·로그하지 않는다. ROUTINE-CONFIG 해석, 상태 루트 접근, 최초 Slack 수집 중 하나라도 실패하면 대상 특정 전 실패로 회차를 중단하고 상태를 전진시키지 않는다. **중단 전에 `python3 bin/round.py finish deploy-approve-intake "$TOKEN"`을 `--commit` 없이 한 번 실행한다** — `begin`이 잡은 락은 이 세션이 쥐고 있어서, 풀지 않고 나가면 `lock.sh`의 STALE 1800초가 지날 때까지 다음 회차가 `lock-busy`로 돌아선다. `begin`이 `error`를 준 경우는 스크립트가 이미 락을 풀었으므로 여기 해당하지 않는다.

`runStartedEpoch`은 `begin` JSON의 값이다. `lastRunTs`는 `begin` JSON의 `context.marks.lastRunTs`다 — marks 파일을 읽지 않는다. 값이 없으면(null) **아래 식을 적용하지 않고** `oldest = runStartedEpoch - 1200`으로 둔다. 부트스트랩 값을 `lastRunTs`로 다루면 식이 600초를 더 빼 창이 30분이 된다. `lastRunTs`가 있으면 다음처럼 epoch 산술로만 수집 하한을 정한다.

```
oldest = min(runStartedEpoch - 1200, lastRunTs - 600)
oldest = max(oldest, runStartedEpoch - 345600)
```

Slack 읽기는 ROUTINE-CONFIG의 `#deploy-approval` 채널에서 `oldest`를 기준으로 페이지네이션한다. 최신 30개로 자르지 말고, 창 안의 모든 페이지를 읽을 때까지 계속한다. **`context`의 `slackFloor`가 있으면 그 ts 이하의 메시지는 대상에서 제외한다** — 그 경계 아래는 게이트가 처리 완료로 기록한 구간이다. raw 수집이 0건이면 0건 가드로 `lastRunTs`를 전진시키지 않고 보고한다. raw 메시지는 있었지만 필터 후 대상이 0건인 것은 정상 성공이다. 메시지 TS가 창 안이고, 대상 멘션 하나 이상, Jira 티켓 링크 하나 이상, 배포 승인 취지, 봇 이외 작성자를 모두 만족한 메시지만 대상으로 삼는다. 각 메시지에서 모든 Jira KEY와 직접 PR URL이 있으면 그 URL을 보관한다.

활성 보류 집합은 `begin` JSON의 `worklist`다 — 폴드를 다시 하지 않는다. 봇이 이미 ✅를 달았거나 활성 worklist에 같은 `"<channel>/<messageTs>"` key가 있거나 멱등 마커 보류 답글이 있으면 신규 수집 경로에서 제외한다. 본문에 `미처리:`가 든 아래 미처리 안내 답글은 보류 답글이 아니므로 제외 근거로 쓰지 않는다 — 제외하면 그 메시지는 다시 시도되지 않는다.

각 대상 메시지를 순차 처리한다 — PR 수집·판정·후속 효과를 그 메시지 안에서 끝내고 다음 메시지로 넘어간다. **직접 PR URL 전부와 모든 Jira KEY의 링크된 PR을 합친다.** 직접 URL이 있어도 각 KEY마다 `executeRead({name:"listJiraIssueRemoteIssueLinks", cloudId, inputs:{issueIdOrKey}})`(링크 URL은 `data[].object.url`), 이어 `getJiraIssue({cloudId, issueIdOrKey, fields:["summary","description","project","status","customfield_10000"]})`의 본문·개발 패널을 조회한다. v2는 개발 패널(`customfield_10000`)을 `data.fields.customFields.development.value`에 싣는다(2026-11-17 실측). 각 PR은 `bash bin/az deploy-approve-intake repos pr show`로 확정하고 `abandoned`는 제외하며, 같은 프로젝트·레포·PR id는 한 번만 센다. **합쳐 0건일 때만** `comment`를 넣어 Jira를 다시 조회하고, 그래도 0건일 때만 프로젝트·레포를 좁혀 `bash bin/az deploy-approve-intake repos pr list --project <project> [--repository <repo>] --status all --top 50`으로 후보를 찾는다. 이 경로의 PR도 같은 방식으로 확정·제외·중복 제거한다. PR을 1개 이상 확보했는데 Jira 조회 중 하나라도 도구 부재·오류로 실패하면 불완전한 집합으로 판정·✅하지 않고 메시지를 미처리로 남긴다. 보류 기록·보류 답글 없이 아래 미처리 안내 답글(`jira-lookup-failed`)만 달고 다음 회차에 재시도하며, 대상 하나라도 미처리면 mark·commit을 전진시키지 않는다. `comment`는 처음부터 넣지 않으며 모든 ADO 조회는 필요한 필드만 query한다. 조직 전체 목록이나 대형 JSON 덤프를 하지 않는다.

수집한 **각 PR에** 아래 PR별 판정을 적용한다. **코드를 보기 전에 `python3 bin/prior-review.py <project> <repository> <pullRequestId>`를 실행한다.** 세 원장(`pr-review-summary.jsonl`·`reviewedPrs`·`review-findings.jsonl`)에서 그 PR 것만 걸러 `summary`·`reviewed`·`findings`로 돌려주므로 **원장 파일을 직접 읽지 않는다** — PR 하나 때문에 88KB와 52KB를 읽었다. `summary`가 그 PR의 가장 늦은 요약 줄이다. **그 줄의 `srcCommit`이 지금 PR의 `lastMergeSourceCommit.commitId`와 같을 때만** 재사용한다 — 다르면 리뷰 이후 새 커밋이 올라온 것이므로 그 줄을 쓰지 않고 직접 판정한다. 재사용할 때는 `prefixes`에 `issue:`나 `discuss:`가 있으면 지적이 남은 PR로 두고(아래 배포 상태 기준 판정으로 간다), 없으면 PR별 판정은 통과로 보고 **아래 PR 간 상충 판정 외에는 코드를 다시 읽지 않는다.** 줄이 없거나 commit이 다르면 이 PR을 직접 판정한다. `pr-review-resolve`가 재투표할 때 이 원장을 갱신하므로, 해소된 지적은 가장 늦은 줄에 남지 않는다.

수집 PR이 0건이면 `pr-not-found` 보류다. Jira 조회 도구 부재로 특정하지 못한 경우도 미처리로 끝내지 않고 보류하며 `holdReason`에 도구 부재를 적는다. 라이브에서 lock check 뒤 스레드에 티켓을 명시한 `자동으로 특정하지 못했습니다. 수동 확인 부탁드립니다.` 답글과 ROUTINE-CONFIG의 멱등 마커를 남긴다. 답글 실패와 무관하게 lock check 뒤 worklist에 `op:"add"` 한 줄을 append한다. 모든 hold 이벤트는 `ts`, `op`, `key`, `by:"deploy-approve-intake"`와 기존 hold 스키마 전체(`messageTs`, `channel`, `ticketKeys`, `project`, `repository`, `prId`, `holdType`, `holdReason`, `heldAt`, `lastCheckedTs`)에 `prs` 배열을 더한다. 각 원소는 `project`·`repository`·`prId`를 가지며 수집 PR 전부를 담는다. 기존 단수 필드는 PR 1개면 그 PR, 여러 개면 보류 사유가 된 첫 PR(상충이면 쌍의 첫 PR, `jira-transition`이면 `prs`의 첫 PR)을 넣는다. `pr-not-found`는 단수 필드를 비우고 `prs:[]`로 둔다. `prs` 없는 기존 활성 hold도 그대로 읽는다. 같은 key의 활성 항목은 중복 등록하지 않는다.

`summary`를 재사용하지 못했으면 같은 출력의 `reviewed`·`findings`를 쓴다. `reviewed`가 있으면 해당 PR의 미해결 `issue:` 스레드를 `bash bin/az deploy-approve-intake devops invoke`로 확인하고, 남아 있으면 지적이 남은 PR로 둔다. 스레드가 남았든 해소됐든 `pullRequestCommits`에서 `reviewedAt` 이후 새 커밋을 확인한다. 새 커밋이 없으면 기존 리뷰 기반 통과다. 새 커밋이 있으면 그 새 커밋 변경만, `reviewed`가 없으면 PR 소속 커밋 변경 전체를 아래 방식으로 판정한다.

**코드 판정은 이 세션이 git 읽기로 한다.** `~/work/harnie/skills/deploy-approval/SKILL.md`를 판정 시점에 읽고 그 기준으로 **차단(issue 수준) 문제만** 찾는다 — 기준 본문을 복사하지 않고, `nit:`·스타일은 내지 않으며, 확신이 낮은 것은 `findings`가 아니라 `summary`에 적는다.

**판정 전에 그 PR의 레포를 이 회차에서 받는다.** precheck는 이 루틴이 어떤 레포를 판정할지 모르므로 미리 받지 못한다. 리뷰 뒤에 올라온 커밋이 첫 회차에 없어 한 회차씩 밀리던 것을 이 단계가 막는다. 수집한 PR을 확정한 직후 레포마다 아래 명령을 실행한다. 같은 회차에서 같은 레포는 1번을 한 번, 같은 PR은 2번을 한 번만 한다. `<URL>`은 `<adoOrg><project>/_git/<repository>`이며 공백은 `%20`으로 바꾼다.

1. `git -C '~/work/<repository>' fetch --quiet origin`
2. `git -C '~/work/<repository>' fetch --quiet <URL> +refs/pull/<id>/source:refs/remotes/origin/pull/<id>/source`. 실패하면(완료된 PR은 ADO가 pull ref를 지워 `couldn't find remote ref`가 난다) `git -C '~/work/<repository>' fetch --quiet <URL> '+refs/heads/*:refs/remotes/canonical/*'`

각 명령은 위 모양 그대로 `git -C <절대경로 리터럴>`로 시작하는 단독 명령으로만 실행한다. 이 모양일 때만 Codex 허용 규칙(`~/.codex/rules/default.rules`의 `git -C`)이 매칭되어 샌드박스 밖에서 돈다. `~`·`$HOME` 같은 셸 전개를 쓰거나, `--no-optional-locks`를 앞에 붙이거나, `sh`·`bash` 스크립트·`guarded.sh`로 감싸거나, `cd`·파이프·`&&`로 묶으면 샌드박스 안에서 돌아 `.git/FETCH_HEAD`를 열지 못한다(2026-10-29 실측: 절대경로 리터럴은 성공, `~`·`"$HOME/…"`·`sh bin/fetch-repos.sh`는 `Operation not permitted`·`fetch-failed`). 로컬 clone이 없는 레포는 fetch하지 않는다. fetch 실패만으로 미처리로 보지 않고, 이어지는 commit 확인 결과로 판단한다. dry-run에서도 같게 받는다.

판정에 필요한 commit이 로컬에 있는지 `git --no-optional-locks -C ~/work/<repository> cat-file -e <commit>`으로 먼저 본다. 없을 때 PR이 `status:"completed"`이고 `completionOptions.mergeStrategy`가 `squash`이면 squash 커밋으로 판정한다. fork PR이 squash 병합되면 ADO가 `refs/pull/<id>/source`를 지워 source commit을 다시 가져올 수 없고, 그 변경은 target 브랜치의 `lastMergeCommit.commitId` 하나에 모두 들어 있다. 그 commit이 로컬에 있으면 범위를 `<lastMergeCommit>^1 <lastMergeCommit>`로 두고 PR 간 상충 판정의 `grep`·`show` 기준 commit도 `<lastMergeCommit>`으로 쓴다. 이 경로에서는 `reviewedAt` 이후 새 커밋만 따로 떼어 낼 수 없으므로 범위는 언제나 PR 전체이고, 보고에 squash 커밋으로 판정했다고 적는다. 그 외 경우나 squash 커밋도 로컬에 없으면 코드를 보지 않고 `commitPresent:false`로 취급해 아래 fetch-queue 규칙으로 간다. 읽기는 `git --no-optional-locks -C ~/work/<repository> diff --numstat <범위>`로 규모를 보고 `diff <범위> -- <경로>`·`show`로 필요한 구간만 읽는다 — 범위는 `reviewedAt` 이후 새 커밋이 있으면 그 새 커밋 변경만, 없으면 PR 소속 커밋 변경 전체다. 위 판정 전 fetch 외의 fetch·clone·working tree 접근과 레포 쓰기는 금지한다.

**PR별 판정은 PR 단위로 공유한다.** 서로 다른 메시지가 같은 PR을 요청하면 PR별 판정은 한 번만 하고 그 결과를 공유한다. PR 간 상충 판정은 각 메시지의 PR 집합·배포 순서로 따로 하며, 봇 ✅·Jira 전이·worklist 기록도 메시지마다 한다.

`findings`가 하나라도 있으면 지적이 남은 PR, 비어 있으면 리뷰 측면 통과다. 확신이 낮다는 `summary`는 보류 사유로 쓴다.

**메시지 판정 기준은 수집한 PR이 모두 반영된 배포 상태다.** PR이 2개 이상이면 지적이 남은 PR(A)의 각 지적(요약 재사용의 `issue:`·`discuss:`, 미해결 `issue:` 스레드, 직접 판정 `findings`)을 같은 메시지의 다른 PR(B)이 고쳤는지 본다. B 소속 변경(`<target>...<source>` diff, squash 경로면 위 squash 범위)이 지적한 A의 코드를 고치거나 지웠고, B 소스 커밋(squash 경로면 `lastMergeCommit`)의 그 파일에서 문제가 없을 때만 해소다. B diff에 A의 지적 코드 변경이 없으면 근거가 아니다. A의 코드가 들어오기 전에 분기한 PR은 문제가 없어 보일 뿐 고친 것이 아니다. 위 commit 확인·git 읽기·fetch-queue 규칙을 따른다. 해소되지 않은 지적이 하나라도 남으면 메시지는 `review-issue` 보류이고 답글에는 남은 지적만 적는다. 해소된 지적은 답글·보고에 `#A 지적은 #B에서 해소` 한 줄로만 적는다.

**지적이 모두 해소되고 PR이 2개 이상일 때만 PR 간 상충을 판정한다.** 입력은 각 PR의 `prior-review.py` 출력(`summary`·`findings`)과 다른 서버·레포가 소비하는 부분의 PR 전체 diff다. 요약 재사용 PR도 이 부분은 읽는다. 대상은 HTTP API 요청·응답 형태와 경로, 이벤트·메시지(큐·토픽) 스키마, 여러 서비스가 읽고 쓰는 DB 테이블·컬럼, 공유 설정 키·enum 값이다. 한 PR이 이 계약을 바꾸면 같은 메시지의 다른 PR 레포들에서 각 PR의 소스 commit 기준으로 소비 지점을 찾아 읽는다. `git --no-optional-locks -C ~/work/<repository> grep -n <식별자> <commit> -- <경로>`와 `show <commit>:<경로>`의 필요한 구간만 읽으며 수집한 PR 레포 밖은 찾지 않는다. 상대 PR diff에 소비 코드가 없다는 이유로 상충이 없다고 결론 내리지 않는다. 위와 같은 commit 확인·git 읽기·fetch-queue 규칙을 따르되 이 판정의 diff 범위는 PR 전체로 한다. (a) 한 PR이 바꾼 계약을 다른 PR이 따라오지 않거나 다르게 바꾼 경우, (b) 같은 데이터·계약을 서로 다른 의미로 바꾼 경우는 `issue:` 수준이면 보류다. (c) 모두 배포되면 맞지만 한쪽이 먼저 배포되면 깨지는 순서 의존은 요청 메시지에 명시된 순서가 안전할 때만 통과하며, 순서가 없거나 위험하면 보류하고 답글에 안전한 순서를 적는다. 확신이 낮으면 보류한다. PR 1개면 상충 판정은 대상 아님이며 PR별 통과로 끝낸다.

`review-issue` 보류에서는 라이브의 lock check 뒤 지적 요약과 멱등 마커를 스레드에 한 번 남기고, 답글 성공 여부와 무관하게 같은 형식의 worklist `add`를 append한다. PR 간 상충도 새 유형 없이 `review-issue`로 기록하며 `holdReason`과 답글에 상충 PR 쌍·내용(순서 의존이면 안전한 순서)을 적는다. PR별 답글·ADO 조회·로컬 읽기·worklist 기록 실패는 해당 메시지만 미처리로 남기고 다음 메시지를 계속 처리한다.

판정 통과 메시지에는 라이브에서 lock check 뒤 `sh bin/deploy-approval-react.sh <deploy_approval_channel> <messageTs>`를 실행한다. `slack_add_reaction`을 사용하지 않는다. `already_reacted`는 멱등 성공이며 토큰과 응답의 민감한 값을 보고하지 않는다. 실패하면 전이하지 않고 메시지를 미처리로 남긴다.

봇 ✅ 성공 직후 연결된 모든 Jira 티켓의 상태와 가능한 전이를 조회한다. 상태명과 전이명은 공백을 제거해 목표 상태 `배포승인`과 비교한다. 이미 목표 상태 또는 그 이후·완료이면 멱등 성공이다. 목표 상태로 가는 전이가 있으면 lock check 뒤 전이한다. 전이가 없거나 일부 티켓 전이에 실패하면 우회하지 않고 `jira-transition`으로 보류한다. 라이브에서 lock check 뒤 사유와 멱등 마커를 스레드에 남기고, 답글 실패와 무관하게 hold 스키마 전체를 가진 worklist `add`를 append한다. 모든 연결 티켓이 목표 상태에 도달하면 댓글 없이 성공으로 끝낸다.

PR별·PR 간 판정 중 하나라도 `commitPresent:false`가 나오면 뒤처진 commit으로 판정하지 않는다. 라이브에서 lock check 뒤 `state/fetch-queue`에 부재한 각 레포 이름을 한 줄씩 append하고, 다른 PR이 통과했거나 보류여도 해당 메시지는 미처리로 남겨 ✅를 달지 않은 뒤 다음 메시지를 계속 처리한다. 판정 전 fetch를 이미 했으므로 다시 fetch하지 않고 clone도 하지 않는다.

**메시지를 미처리로 남길 때는 이유가 무엇이든 스레드에 안내 답글을 단다.** 답글이 없으면 요청자는 처리가 멈춘 것을 알 수 없다. 사유 코드는 `commit-missing`(`commitPresent:false`)·`jira-lookup-failed`·`ado-lookup-failed`·`local-read-failed`·`react-failed`(봇 ✅ 실패)·`state-write-failed`(worklist 기록 실패)·`reply-failed`(보류 답글 실패) 중 하나이고, 어디에도 맞지 않으면 `other`다. 같은 사유로는 한 번만 단다 — 답글 전에 `slack_read_thread`로 그 스레드를 읽어 작성자가 ROUTINE-CONFIG의 봇 사용자이고 `미처리:<같은 사유 코드>`와 멱등 마커가 함께 든 답글이 이미 있으면 달지 않고(사람이 같은 문구를 인용한 답글은 세지 않는다), 사유 코드가 다르면 새로 단다. 라이브에서 lock check 뒤 `bin/deploy-approval-reply.sh`로 단다. 본문 첫 줄은 `배포 승인을 자동 처리하지 못했습니다 (미처리:<사유 코드>). 다음 회차에 다시 시도합니다.`, 둘째 줄은 구체 사유(레포·PR·commit·실패한 도구와 오류 요지, 크리덴셜 제외), 마지막 줄은 멱등 마커다. 답글 실패는 보고에만 남기고 그 메시지의 미처리 판정과 상태 기록은 바꾸지 않는다. dry-run에서는 게시 예정만 보고한다.

모든 대상이 성공해야 회차가 성공이다. 대상 하나의 실패는 그 대상만 미처리로 남기며, raw 0건도 성공 회차가 아니다.

## 3. 상태 기록

raw 수집이 0건이 아니고 모든 대상이 성공했으며 라이브일 때만 `bash bin/guarded.sh deploy-approve-intake "$TOKEN" run python3 bin/mark.py deploy-approve-intake <runStartedEpoch>`을 실행한다. 스크립트가 `lastRunTs`를 전진시킨다(뒤로 가지 않는다) — 이 세션이 marks 파일을 읽거나 쓰지 않는다. 대상 하나라도 미처리이거나 상태 기록 실패면 전진시키지 않는다. dry-run에서는 기록 예정만 보고한다.

## 4. 회차 종료와 보고

정상 경로에서는 `python3 bin/round.py finish deploy-approve-intake "$TOKEN" [--commit]`를 **한 번** 실행한다. 스크립트가 lock check → 게이트 commit → 락 해제를 한 번에 처리한다. `--commit`은 모든 대상과 상태 기록이 성공했고 라이브일 때만 붙인다. dry-run, raw 0건 가드, 미처리 대상, 또는 상태 기록 실패에서는 commit하지 않는다. `error`가 `lock-lost`면 소유권을 잃은 것이라 아무것도 하지 않았다는 뜻이다. `lock.sh release`·`precheck.py commit`을 따로 부르지 않는다.

한국어 보고에는 조회 창·96시간 캡·페이지 수·raw 0건 여부, `begin`이 `worklistSkipped`를 돌려줬으면 건너뛴 깨진 줄 수, 감지·제외·미처리 메시지와 사유(미처리 안내 답글의 게시·같은 사유로 생략·실패 여부 포함), 본인 요청 처리 여부, 메시지별 수집 PR 수·PR 간 상충 판정 결과(대상 아님/통과/보류 사유), PR 특정·기존 리뷰 스킵·새 커밋 검토·보류 유형, 봇 ✅·Jira 전이·worklist·fetch queue·mark·commit 여부와 dry-run 수행 예정 목록을 남긴다. 크리덴셜은 보고하지 않는다.

## 보류 등록의 고정 규칙

대댓글 게시가 실패해도 **보류 등록은 반드시 한다**(현행 `deploy-approval-approval-autopilot.md:59`). 그때 `lastCheckedTs`는 **현재 epoch 초**를 문자열로 넣는다 — 비우거나 null로 두면 resolve의 precheck가 0으로 취급해 그 스레드의 기존 댓글 전부를 새 답글로 보고 같은 보류를 매 회차 다시 처리한다. 게시 실패 사실은 보고에 남긴다.
