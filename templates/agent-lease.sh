#!/usr/bin/env bash
# lease.sh: a named mutex with a time limit, shared by every worktree of one git clone.
#
#   lease.sh [-C <path>] take      <name> <holder> [--ttl <seconds>] [--max <seconds>] [--meta <string>]
#   lease.sh [-C <path>] heartbeat <name> <holder>
#   lease.sh [-C <path>] renew     <name> <holder>
#   lease.sh [-C <path>] release   <name> <holder>
#   lease.sh [-C <path>] list
#
# take, heartbeat, renew and release print one line, five tab-separated fields:
#   <code> <name> <holder> <previous holder> <worktree>        ("-" when empty)
# Codes: ok, already_applied (exit 0); lease_held, lease_expired (exit 1: the lease
# says no); not_a_repo, error (exit 2: the script could not decide; a lease directory
# or record it cannot read is an error, never "no lease"; so is a clock it cannot read).
# list prints one line per live or expired lease, nine fields:
#   <name> <holder> <live|expired> <claimed-at> <heartbeat-at> <ttl> <max> <worktree> <meta>
# and nothing on stdout when it fails.
#
# A lease lives in <git common dir>/agent-leases/<encoded name>/ as numbered record
# files; the highest number is current. The encoded name has ":" as "~" and a capital
# as "+" and its lower case (item:Ab is item~+ab), so names that differ only by case
# stay apart on a filesystem that ignores case. Every change publishes the next number
# with a hard link, which fails if another process got there first, so of two
# processes changing one lease exactly one wins and the other decides again from the
# winner's record. A released lease is a record with an empty holder.
#
# Time is the machine's clock. A record dated more than its own TTL ahead of the clock
# (the clock was stepped back) is expired, so no lease outlives its limits by more
# than one TTL; within one TTL ahead it is live.
#
# This file is a contract shared by more than one plugin: the command line, the
# result line, the exit codes and the record format (format=1, below) do not change
# between copies. It reads no environment variable and no file outside the lease
# directory, and may be installed under any name. It needs bash 3.2, git, and the
# usual date, ln, mkdir, rm, sed, sort and tr.
#
# shortcut: leases are per clone, upgrade to a create-only pushed ref when sessions run on more than one machine
# shortcut: a call killed outright (SIGKILL) while publishing leaves one .tmp file that nothing reads; upgrade to sweeping old ones if they pile up
# shortcut: a released name keeps its directory (removing one races a take), so list reads one record per name ever leased, about 1 ms each; upgrade to pruning under a clone-wide lock when a clone passes tens of thousands of names

# The caller's shell options (an exported SHELLOPTS) must not change how this reads a
# directory or writes a file, any more than its environment chooses the repository.
set +e +f +k -u   # noclobber is set and cleared where the temporary record is made
shopt -u nullglob failglob dotglob nocaseglob 2>/dev/null
# nor may a function the caller exported stand in for a command this runs, the
# shell's own included (one named unset is beyond reach from in here)
unset -f cd pwd printf read git date ln mkdir rm sed sort tr \
  exit return shift local export set trap shopt break continue : [
LC_ALL=C; export LC_ALL
unset CDPATH GREP_OPTIONS GIT_DIR GIT_COMMON_DIR GIT_WORK_TREE   # the caller's environment must not choose the repository

op=""; name=""; tmp=""; sig=""
SIGS="HUP INT QUIT TERM"
trap '[ -z "$tmp" ] || rm -f "$tmp"' EXIT   # the temporary record, when a call ends early
trap 'exit 2' $SIGS

DIR_NAME="agent-leases"
DEF_TTL=900        # seconds from the last heartbeat
DEF_MAX=14400      # seconds from the take or the last renew
CEILING=86400      # no hard maximum over 24 hours
TAB="$(printf '\t')"
NL='
'

# out: the answer is decided, so a signal from here on must not change the exit code under it
out() { trap '' $SIGS; printf '%s\t%s\t%s\t%s\t%s\n' "$1" "${2:--}" "${3:--}" "${4:--}" "${5:--}"; }
# fail <code> <message>: diagnostics on stderr, a result line unless listing, exit 2.
fail() {
  printf 'lease: %s\n' "$2" >&2
  [ "$op" = list ] || out "$1" "$name" "" "" ""
  exit 2
}

valid() {   # 1 to 200 of A-Z a-z 0-9 . _ : - starting with a letter or digit
  [ "${#1}" -ge 1 ] && [ "${#1}" -le 200 ] || return 1
  case "$1" in *[!A-Za-z0-9._:-]*) return 1 ;; esac
  case "$1" in [A-Za-z0-9]*) return 0 ;; esac
  return 1
}
seconds() {   # a positive whole number of at most 6 digits
  case "$1" in ''|*[!0-9]*) return 1 ;; esac
  [ "${#1}" -le 6 ] && [ "$((10#$1))" -ge 1 ]
}

# --- arguments ------------------------------------------------------------------
dir="."
if [ "${1:-}" = "-C" ]; then
  [ $# -ge 2 ] || fail error "-C needs a path"
  dir="$2"; shift 2
fi
op="${1:-}"; [ $# -gt 0 ] && shift
holder=""; ttl="$DEF_TTL"; max="$DEF_MAX"; meta=""
case "$op" in
  take|heartbeat|renew|release)
    [ $# -ge 2 ] || { name="${1:-}"; valid "$name" || name=""; fail error "usage: $op <name> <holder>"; }
    name="$1"; holder="$2"; shift 2
    valid "$name" || { name=""; fail error "bad name: 1 to 200 of A-Z a-z 0-9 . _ : - starting with a letter or digit"; }
    valid "$holder" || fail error "bad holder: 1 to 200 of A-Z a-z 0-9 . _ : - starting with a letter or digit"
    while [ $# -gt 0 ]; do
      [ "$op" = take ] && [ $# -ge 2 ] || fail error "unexpected argument: $1"
      case "$1" in
        --ttl)  ttl="$2" ;;
        --max)  max="$2" ;;
        --meta) meta="$2" ;;
        *) fail error "unexpected argument: $1" ;;
      esac
      shift 2
    done
    seconds "$ttl" && seconds "$max" || fail error "--ttl and --max are whole seconds, at least 1"
    ttl="$((10#$ttl))"; max="$((10#$max))"
    [ "$max" -le "$CEILING" ] || fail error "--max may not exceed $CEILING seconds (24 hours)"
    [ "$ttl" -le "$max" ] || fail error "--ttl may not exceed --max"
    [ "${#meta}" -le 1000 ] || fail error "--meta is at most 1000 characters"
    case "$meta" in *"$TAB"*|*"$NL"*) fail error "--meta may not contain a tab or a newline" ;; esac
    ;;
  list) [ $# -eq 0 ] || fail error "list takes no arguments" ;;
  *) op=""; fail error "usage: lease.sh [-C <path>] take|heartbeat|renew|release <name> <holder> [options] | list" ;;
esac
enc=""
if [ "$op" != list ]; then
  enc="$(printf '%s' "$name" | sed 's/[A-Z]/+&/g' | tr 'A-Z:' 'a-z~')"
  # Without sed or tr the encoding is empty, and the record would land beside the lease
  # directories; a wrong one would send it to another name's directory. So: only what
  # an encoding can hold, and one + for each capital.
  case "$enc" in *[!a-z0-9._~+-]*) fail error "cannot encode the name (sed, tr)" ;; esac
  caps="${name//[!A-Z]/}"
  [ "${#enc}" -eq $((${#name} + ${#caps})) ] || fail error "cannot encode the name (sed, tr)"
  [ "${#enc}" -le 255 ] || { name=""; fail error "name too long on disk: at most 255 characters, counting each capital twice"; }
fi

# --- where the leases live --------------------------------------------------------
[ -d "$dir" ] || fail error "no such directory: $dir"
case "$dir" in /*) at="$dir" ;; *) at="./$dir" ;; esac   # cd reads a bare - or -P as its own
common="$(cd "$at" 2>/dev/null && g="$(git rev-parse --git-common-dir 2>/dev/null)" && cd "$g" 2>/dev/null && pwd -P)" || common=""
if [ -z "$common" ]; then
  # Never fall back to the work tree: a lease only one worktree sees is no lease.
  printf 'lease: %s is not inside a git repository\n' "$dir" >&2
  [ "$op" = list ] || out not_a_repo "$name" "" "" ""
  exit 2
fi
base="$common/$DIR_NAME"
readable() { [ -d "$1" ] && [ -r "$1" ] && [ -x "$1" ]; }
if [ -e "$base" ] || [ -L "$base" ]; then readable "$base" || fail error "cannot read $base"; fi

# --- records ----------------------------------------------------------------------
# These three start no program: list runs them once per name ever leased.

# cur_num <lease dir>: sets c_num to the highest record number, empty when there is
# none, "bad" when a record has a number that is not one.
cur_num() {
  local f n
  c_num=""
  for f in "$1"/[0-9]*; do
    n="${f##*/}"
    case "$n" in
      *[!0-9]*) continue ;;   # a stray file, or the pattern itself when nothing matched
      # 0, a leading zero, 16 digits or more: no copy writes these, and 0 means "no
      # record" below, so never read one as that
      0*|????????????????*) c_num=bad; return ;;
    esac
    if [ -z "$c_num" ] || [ "$n" -gt "$c_num" ]; then c_num="$n"; fi
  done
}

# load <lease dir>: reads the current record into r_*. Returns 1 when there is no
# lease directory or no record, 2 when the directory or the record is unreadable or
# the record is of a format this copy does not know.
load() {
  local tries=0 line n
  r_num=0
  [ -e "$1" ] || [ -L "$1" ] || return 1
  readable "$1" || return 2   # never "no lease": the caller would grant or release on a guess
  while :; do
    r_format=""; r_name=""; r_holder=""; r_claimed=""; r_beat=""; r_ttl=""; r_max=""; r_wt=""; r_meta=""
    cur_num "$1"; n="$c_num"
    [ -n "$n" ] || return 1
    [ "$n" != bad ] || return 2
    if { while IFS= read -r line || [ -n "$line" ]; do   # the last line may lack its newline
        case "${line%%=*}" in
          format) r_format="${line#*=}" ;;       name) r_name="${line#*=}" ;;
          holder) r_holder="${line#*=}" ;;       claimed_at) r_claimed="${line#*=}" ;;
          heartbeat_at) r_beat="${line#*=}" ;;   ttl) r_ttl="${line#*=}" ;;
          max) r_max="${line#*=}" ;;             worktree) r_wt="${line#*=}" ;;
          meta) r_meta="${line#*=}" ;;
        esac
      done < "$1/$n"; } 2>/dev/null; then
      # Believe it only if its number is still the highest. Between choosing the number
      # and opening it, a newer record may have replaced this one and a call that lost
      # a publish may have put its own record under the freed number.
      cur_num "$1"; [ "$c_num" = "$n" ] && break
    fi
    tries=$((tries + 1)); [ "$tries" -lt 20 ] || return 2   # replaced under us: look again
  done
  r_num="$n"
  [ "$r_format" = 1 ] || return 2
  case "$r_claimed$r_beat$r_ttl$r_max" in ''|*[!0-9]*) return 2 ;; esac
  [ -n "$r_claimed" ] && [ -n "$r_beat" ] && [ -n "$r_ttl" ] && [ -n "$r_max" ] || return 2
  # times a clock can show and limits a take can set, so the sums below cannot overflow
  [ "${#r_claimed}" -le 12 ] && [ "${#r_beat}" -le 12 ] && [ "${#r_ttl}" -le 6 ] && [ "${#r_max}" -le 6 ] || return 2
  r_claimed=$((10#$r_claimed)); r_beat=$((10#$r_beat)); r_ttl=$((10#$r_ttl)); r_max=$((10#$r_max))
  return 0
}

# clock: sets now. A decision made without the time could take a live lease for expired.
clock() {
  now="$(date +%s 2>/dev/null)" || now=""
  case "$now" in ''|*[!0-9]*|?????????????*) fail error "cannot read the clock (date +%s)" ;; esac
  now=$((10#$now))
}

# state: sets st to none (no record), released, live or expired, from r_* and $now.
# The last two tests are the clock rule in the header.
state() {
  if [ "$r_num" -eq 0 ]; then st=none
  elif [ -z "$r_holder" ]; then st=released
  elif [ $((now - r_beat)) -ge "$r_ttl" ] || [ $((now - r_claimed)) -ge "$r_max" ] \
    || [ $((r_beat - now)) -gt "$r_ttl" ] || [ $((r_claimed - now)) -gt "$r_ttl" ]; then st=expired
  else st=live; fi
}

# publish <lease dir>: writes w_* as record r_num+1. Returns 0 when it is published
# and current, 1 when another process won and the caller must decide again.
publish() {
  local d="$1" n=$((r_num + 1)) f i=0
  [ "${#n}" -le 15 ] || fail error "the record number in $d is at its limit"   # cur_num reads no more
  # A fresh file no other process has: two processes can share a PID (containers on
  # one clone), so the name alone does not make it ours; creating it with noclobber
  # does, because that fails when the file exists, and the next name is a random one.
  # The shell creates it, so the umask decides who may read the record.
  f="$d/.tmp.$$"
  while :; do
    # A signal waits until the file's name is kept, so the call it ends removes the file.
    trap 'sig=1' $SIGS
    set -C; { printf '' > "$f"; } 2>/dev/null && tmp="$f"; set +C
    trap 'exit 2' $SIGS
    [ -z "$sig" ] || exit 2
    [ -z "$tmp" ] || break
    i=$((i + 1)); [ "$i" -lt 20 ] || fail error "cannot write under $d"
    f="$d/.tmp.$$.$RANDOM$RANDOM"
  done
  printf 'format=1\nname=%s\nholder=%s\nclaimed_at=%s\nheartbeat_at=%s\nttl=%s\nmax=%s\nworktree=%s\nmeta=%s\n' \
    "$name" "$w_holder" "$w_claimed" "$w_beat" "$w_ttl" "$w_max" "$w_wt" "$w_meta" > "$tmp" 2>/dev/null \
    || fail error "cannot write under $d"
  if ! ln "$tmp" "$d/$n" 2>/dev/null; then rm -f "$tmp"; tmp=""; return 1; fi
  rm -f "$tmp"; tmp=""
  # If the record we read was replaced twice before our link, its successor's number
  # was free again and the link succeeded on a stale read. A higher number then
  # exists, so this record is not current and never will be: take it away, so that no
  # reader finds it under that number, and decide again.
  cur_num "$d"
  if [ "$c_num" != "$n" ]; then
    case "$c_num" in ''|bad) ;; *) rm -f "$d/$n" ;; esac
    return 1
  fi
  for f in "$d"/[0-9]*; do
    f="${f##*/}"; case "$f" in *[!0-9]*) continue ;; esac
    [ "$f" -lt "$n" ] && rm -f "$d/$f"
  done
  return 0
}

# --- list ---------------------------------------------------------------------------
if [ "$op" = list ]; then
  clock
  lines=""
  for d in "$base"/*; do
    load "$d"; rc=$?
    [ "$rc" -eq 1 ] && continue   # no record, or the pattern itself when there are no names
    [ "$rc" -eq 0 ] || fail error "unreadable lease directory or record, or a format this copy does not know, in $d"
    state
    case "$st" in live|expired) ;; *) continue ;; esac
    lines="$lines$r_name$TAB$r_holder$TAB$st$TAB$r_claimed$TAB$r_beat$TAB$r_ttl$TAB$r_max$TAB$r_wt$TAB$r_meta$NL"
  done
  if [ -n "$lines" ]; then
    sorted="$(printf '%s' "$lines" | sort)" && [ -n "$sorted" ] || fail error "cannot sort the list"
    trap '' $SIGS; printf '%s\n' "$sorted"   # as in out
  fi
  exit 0
fi

# --- take, heartbeat, renew, release ---------------------------------------------
d="$base/$enc"
if [ "$op" = take ]; then
  wt="$(cd "$at" && git rev-parse --show-toplevel 2>/dev/null)" || wt=""
  # it goes into the record and the result line, one line and one field each
  case "$wt" in *"$TAB"*|*"$NL"*) fail error "the worktree path has a tab or a newline" ;; esac
  mkdir -p "$d" 2>/dev/null || fail error "cannot create $d"
fi

attempt=0; held=0
while :; do
  attempt=$((attempt + 1))
  [ "$attempt" -le 50 ] || fail error "could not publish a record under $d in 50 tries (many calls at once, or no hard links here?)"
  load "$d"; rc=$?
  [ "$rc" -eq 2 ] && fail error "unreadable lease directory or record, or a format this copy does not know, in $d"
  # One directory, two names: a copy with another encoding, or an edited record.
  [ "$rc" -eq 0 ] && [ "$r_name" != "$name" ] && fail error "the record in $d is for another name: $r_name"
  clock
  state
  case "$op" in
    take)
      if [ "$st" = live ]; then
        if [ "$r_holder" = "$holder" ]; then out already_applied "$name" "$holder" "" "$r_wt"; exit 0; fi
        out lease_held "$name" "$r_holder" "" "$r_wt"; exit 1
      fi
      prev=""; [ "$st" = expired ] && prev="$r_holder"
      w_holder="$holder"; w_claimed="$now"; w_beat="$now"; w_ttl="$ttl"; w_max="$max"; w_wt="$wt"; w_meta="$meta"
      if publish "$d"; then out ok "$name" "$holder" "$prev" "$wt"; exit 0; fi
      ;;
    heartbeat|renew)
      case "$st" in none|released) out lease_expired "$name" "" "" ""; exit 1 ;; esac
      if [ "$r_holder" != "$holder" ]; then out lease_held "$name" "$r_holder" "" "$r_wt"; exit 1; fi
      # Never revive: an expired lease may already be someone else's to take.
      if [ "$st" = expired ]; then out lease_expired "$name" "$r_holder" "" "$r_wt"; exit 1; fi
      w_holder="$r_holder"; w_claimed="$r_claimed"; w_beat="$now"; w_ttl="$r_ttl"; w_max="$r_max"; w_wt="$r_wt"; w_meta="$r_meta"
      [ "$op" = renew ] && w_claimed="$now"
      if publish "$d"; then out ok "$name" "$holder" "" "$r_wt"; exit 0; fi
      ;;
    release)
      case "$st" in none|released)
        # held: this call's release was published and others' changes followed it
        if [ "$held" -eq 1 ]; then out ok "$name" "" "" ""; exit 0; fi
        out already_applied "$name" "" "" ""; exit 0 ;;
      esac
      if [ "$r_holder" != "$holder" ]; then
        # The caller held it when this call began and another has it now: the release
        # was published and then followed by a take, or a takeover got in first.
        # Either way the caller no longer holds it, which is what it asked for.
        if [ "$held" -eq 1 ]; then out ok "$name" "$r_holder" "" "$r_wt"; exit 0; fi
        out lease_held "$name" "$r_holder" "" "$r_wt"; exit 1
      fi
      held=1
      w_holder=""; w_claimed="$r_claimed"; w_beat="$r_beat"; w_ttl="$r_ttl"; w_max="$r_max"; w_wt="$r_wt"; w_meta="$r_meta"
      if publish "$d"; then out ok "$name" "" "" ""; exit 0; fi
      ;;
  esac
done
