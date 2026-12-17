#!/bin/bash
# publish.sh "message": one clean snapshot commit on the public review branch. Leaves out .agent (private notes), hides the user folder name, stops on anything that looks like a key. Never pushes local history.
set -e; B=review/brain-finds-food; git fetch -q origin "$B"; P=$(git rev-parse FETCH_HEAD)
ID=(-c user.name="$(git log -1 --format=%an)" -c user.email="$(git log -1 --format=%ae)")
export GIT_INDEX_FILE="$(git rev-parse --absolute-git-dir)/publish.index"; rm -f "$GIT_INDEX_FILE"; git read-tree HEAD; git rm -rq --cached --ignore-unmatch .agent
git update-index --add --cacheinfo "100644,$(git hash-object -w "${GUARD:?path of guard.py}"),runs/rate-fit/cool/guard.py"
N=$(basename "$HOME")
git grep --cached -lIiE "users[\\\\/]+$N" | while read -r f; do h=$(git cat-file blob ":$f" | sed -E "s#(C:|/c)[\\\\/]+[Uu]sers[\\\\/]+$N#~#g" | git hash-object -w --stdin); m=$(git ls-files -s "$f" | cut -d' ' -f1); git update-index --cacheinfo "$m,$h,$f"; done
T=$(git write-tree); unset GIT_INDEX_FILE
if git ls-tree -r --name-only "$T" | grep -q '^\.agent'; then echo "STOP: private notes"; exit 1; fi
if git grep -qIiE "\b$N\b|[@]gmail" "$T"; then echo "STOP: personal name"; git grep -lIiE "\b$N\b|[@]gmail" "$T"; exit 1; fi
if git grep -nIE '(sk-[A-Za-z0-9_-]{16,}|ghp_[A-Za-z0-9]{20}|gho_[A-Za-z0-9]{20}|github_pat_[A-Za-z0-9]|AKIA[0-9A-Z]{16}|BEGIN [A-Z ]*PRIVATE KEY|AIza[A-Za-z0-9_-]{30})' "$T" -- . ':!runs/brain-audit/publish.sh'; then echo "STOP: key"; exit 1; fi
C=$(printf '%s [skip ci]\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\n' "$1" | git "${ID[@]}" commit-tree "$T" -p "$P"); git diff --stat "$P" "$C" | tail -15
git push origin "$C:refs/heads/$B" 2>&1 | tail -1
