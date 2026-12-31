#!/bin/sh
# Runs one of Forge's hooks and says so when it does not work (Forge-owned; called by the entries of settings-hooks.json).
#
#     sh run-hook.sh <event> <path of the hook> [its arguments]
#
# A hook that works is passed through: its input, its output, and its refusal of a tool call. The refusal leaves here as exit 22,
# which the entry turns into 2: `sh` itself ends with 2 when this file is damaged, and that must not refuse anything.
# A hook that does not work (it crashes, its file or a file it imports is missing, there is no python3) never blocks: this script
# exits 0 and tells the user and the session which hook it is, why, and what is not checked now. The whole error goes to stderr, which Claude Code writes into its debug log.
#
# It says so at every start of the session (also after a compaction) for the hooks that run there, and else once in a session: a
# mark lies where rules-inject.py keeps its notes. Where no mark can be made, the session's transcript is asked whether it holds
# the message; without a transcript only the start speaks. The error's text is shown only as far as it cannot quote a file's content.

event=$1 hook=$2
shift 2
name=${hook##*/}

if command -v python3 >/dev/null 2>&1; then
  exec 3>&1
  error=$(python3 -S "$hook" "$@" 2>&1 >&3 3>&-)
  code=$?
  exec 3>&-
  [ -z "$error" ] || printf '%s\n' "$error" >&2
  [ $code -ne 0 ] || exit 0
  if [ -r "$hook" ]; then
    [ $code -ne 2 ] || [ "$event" != PreToolUse ] || exit 22
    last=$(printf '%s\n' "$error" | LC_ALL=C tr -cd '\n -~' | sed '/^ *$/d' | tail -n 1)
    type=${last%%:*}
    case $last in
      SyntaxError:* | IndentationError:* | TabError:* | ModuleNotFoundError:* | NameError:* | AttributeError:*) why=$last ;;
      ImportError:*) why=${last%% (*} ;;
      *Error:\ \[Errno*\]*) rest=${last#*\]} why=${last%%\]*}]${rest%%: *} ;;  # without the path
      *) case $type in *[!A-Za-z0-9_.]*) type="" ;; esac  # the last line of a longer message is no type
        case $type in *Error | *Exception | *Expired) why=$type ;; *) why="python3 ended with code $code" ;; esac ;;
    esac
  else
    why="its file is missing or cannot be read"
  fi
else
  [ "$name" = context-guard.py ] || exit 0  # one message for all of them
  why="python3 was not found"
fi

case $name in
  context-guard.py) means="Nothing says when this session grows too large: no note, no warning, no stop." ;;
  rules-check.py) means="Nothing checks whether Forge's rules reach this session, and after a compaction a light task is not told to read its page again." ;;
  conductor-start.py) means="In an autonomous project this session was not told that a request for work goes through .claude/commands/_door.md." ;;
  rules-inject.py) means="Agents that write or review code start without the project's rules; constitution.md has them." ;;
  task-review-guard.py) means="A commit is not checked for a missing review, nor for code of a light task without the user's yes." ;;
  runner-guard.py) means="An edit is not checked: a runner, or a light task without the user's yes, could change source files." ;;
  session-model.py) means="Nobody sees which model and effort this session plans on." ;;
  nested-wait-guard.py) means="In autonomous mode a hand-back is not checked for agents and commands that still run." ;;
  *) means="What it checks is not checked." ;;
esac
[ "$why" != "python3 was not found" ] || { name="and every other hook that needs python3"; means="$means Nor do the rules reach the agents, and no commit or edit is checked."; }

said="Forge hook failed: $name"
session=$CLAUDE_CODE_SESSION_ID
state=${FORGE_RULES_STATE:-${TMPDIR:-/tmp}/forge-rules-$(id -u)}
mark="$state/$session/failed-${hook##*/}"
marked=""
if [ -n "$session" ]; then
  [ -d "$state" ] || mkdir -m 700 "$state" 2>/dev/null
  [ -d "$state/$session" ] || mkdir -m 700 "$state/$session" 2>/dev/null
  mkdir "$mark" 2>/dev/null && marked=1  # of several calls at once only one makes it
fi
if [ "$event" != SessionStart ] && [ -z "$marked" ]; then
  [ ! -d "$mark" ] && [ -n "$session" ] || exit 0
  set -- "${CLAUDE_CONFIG_DIR:-$HOME/.claude}"/projects/*/"$session".jsonl
  [ -r "$1" ] || exit 0
  ! grep -h '"type":"hook_additional_context"' "$1" "${1%.jsonl}"/subagents/*.jsonl 2>/dev/null | grep -qF "$said" || exit 0
fi

text="$said ($(printf '%s' "$why" | cut -c 1-160 | sed 's/[\\"]/\\&/g')). $means The work itself goes on."
repair="To repair it, restore .claude/hooks/forge/ from git or run Forge's update.sh for this project."
printf '{"systemMessage": "%s %s", "hookSpecificOutput": {"hookEventName": "%s", "additionalContext": "%s The user sees this message too, once; a subagent names it in its report."}}\n' \
  "$text" "$repair" "$event" "$text"
exit 0
