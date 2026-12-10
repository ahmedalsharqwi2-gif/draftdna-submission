# Air agent session: attempted, not obtained

**Status: no Air session is claimed here.** This folder records a real attempt on
2026-12-11 (Cairo) and exactly why it produced no session. The JetBrains evidence for
this project remains the real PyCharm and Junie CLI sessions in `audit_evidence/junie*`
and `docs/AI_SHOWCASE.md`. Nothing in this folder is simulated and no session is faked.

## What Air is

Air is **not a separate application**. In PyCharm 2026.3 it is a bundled plugin. The
IDE's own startup log lists it among the loaded bundled plugins:

```
Air (com.intellij.air, 263.7307.206-linux-x86_64)
```

There is no Air download, no Air installer and no Air account separate from the IDE.
You enable it in the IDE and open its Agent Sessions window from the toolbar
("New Session") or from the Air promo page.

## Environment used

- PyCharm 2026.3, build 263.7307.206, unpacked from the free tarball at
  download.jetbrains.com into `~/jb/pycharm-2026.3`.
- Free mode. No JetBrains AI subscription, no trial, no paid plan, no credits.
- Project opened: a clean clone of this repo with no `node_modules`.
- Linux container, 1,993 MB RAM, **no swap**.

## What happened

1. The IDE starts and opens the project normally
   (`1-ide-opened-project.png`).
2. Air's Agent Sessions entry point is present in the toolbar; the IDE's log reports
   `The Agent Sessions window availability is true` and
   `Agent Threads default tool window layout buildV2`.
3. Opening the Agent Sessions window (`2-air-new-session-button-visible.png` is the IDE
   with that button visible, taken seconds before the click) spawns Air's CEF
   (`cef_server`) subprocesses alongside the IDE JVM. Together they exceed the machine's
   memory and the kernel kills the IDE. Reproduced three times, including with the IDE
   heap lowered to 512 MB and the code cache to 128 MB.

The kernel log for the first kill:

```
oom-kill:constraint=CONSTRAINT_NONE,nodemask=(null),cpuset=/,mems_allowed=0,global_oom,task_memcg=/,task=java,pid=2518,uid=1000
Out of memory: Killed process 2518 (java) total-vm:6276908kB, anon-rss:1481152kB, file-rss:188kB, shmem-rss:9288kB, UID:1000 pgtables:6188kB oom_score_adj:0
```

The CEF processes in the same report held ~500 MB of reserved memory each. There is no
`hs_err` file and no Java `OutOfMemoryError`: the JVM never ran out of heap, the machine
ran out of RAM.

## The second, independent blocker

Air's built-in agent needs a JetBrains Account sign-in with an AI entitlement. The IDE log
on a fresh profile says so directly:

```
AirJbaAgreementDocumentLoader - No JetBrains Account sign-in. Cannot load the AI terms document: aiEua
AirJbAiTermsOfServiceManagerImpl - No JetBrains Account sign-in and no known AI terms version. Use aiEua 2.1
AirAvailabilityServiceKt - The license, IDE Services, the machine policy or the agent files have not answered yet, so Air keeps the stored AI flag
```

Air's own telemetry event in `air-jcp-outbox/event-logs/` records the settled login state
as `JBA_AUTH_REQUIRED`. Signing in is free; running Air's built-in agent is not. Under
this project's rules no trial and no paid plan were started, so that path was closed by
the project's own constraints, not by the tool.

Air does have a free route around this: its Agent Sessions window can host third-party
ACP agents, and its bundled ACP registry lists Junie
(`https://github.com/JetBrains/junie-acp-release`). A free Junie CLI is already installed
on this machine at `~/.local/bin/junie` and was used for the sessions in
`audit_evidence/junie3/`. Air reported `Air reads the own ACP agents of the user at
start-up: None`, and registering the local CLI as an ACP agent requires the Agent
Sessions window, which is the window that OOM-kills the IDE here. So this route was not
reachable either.

## What this means for the submission

The JetBrains-category evidence stands on what actually ran: real PyCharm inspection and
test sessions (`audit_evidence/jetbrains-*.jpg`), and real Junie CLI sessions with their
full logs (`audit_evidence/junie/`, `junie2/`, `junie3/`). `analytics/draft/opponent_prep.py`
and its tests were written in a genuine Junie CLI session whose prompt and output log are
in `audit_evidence/junie3/`. No Air session is claimed anywhere in the docs.
