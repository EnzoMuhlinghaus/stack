#!/bin/sh
# Link every skill of this checkout where agents look for skills:
#   ~/.agents/skills/<name>        -> <checkout>/skills/<name>  (Codex, the skills CLI, Orca)
#   ~/.claude/skills/<name>        -> ~/.agents/skills/<name>   (Claude Code)
#   ~/.gemini/config/skills/<name> -> <checkout>/skills/<name>  (Gemini CLI, when it has a config folder)
# Safe to run again: it replaces its own links, never a real file or folder,
# and removes links it made for skills that no longer exist.
# Override the folders with AGENTS_SKILLS_DIR, CLAUDE_SKILLS_DIR and
# GEMINI_SKILLS_DIR.
set -eu

here=$(cd "$(dirname "$0")" && pwd -P)
agents=${AGENTS_SKILLS_DIR:-$HOME/.agents/skills}
claude=${CLAUDE_SKILLS_DIR:-$HOME/.claude/skills}

# The Gemini CLI reads skills from its own config folder. Link there when that
# folder exists, or when GEMINI_SKILLS_DIR names the folder to use.
gemini=
if [ -n "${GEMINI_SKILLS_DIR:-}" ]; then
  gemini=$GEMINI_SKILLS_DIR
elif [ -d "$HOME/.gemini/config" ]; then
  gemini=$HOME/.gemini/config/skills
fi

mkdir -p "$agents" "$claude"
if [ -n "$gemini" ]; then
  mkdir -p "$gemini"
fi

link() { # link <target> <path>
  if [ -e "$2" ] && [ ! -L "$2" ]; then
    echo "skip $2: a real file or folder is there" >&2
    return
  fi
  ln -sfn "$1" "$2"
}

for dir in "$here"/skills/*/; do
  name=$(basename "$dir")
  link "$here/skills/$name" "$agents/$name"
  link "$agents/$name" "$claude/$name"
  if [ -n "$gemini" ]; then
    link "$here/skills/$name" "$gemini/$name"
  fi
done

# Drop broken links that point into this checkout or the agents folder.
clean() { # clean <folder>
  for path in "$1"/*; do
    [ -L "$path" ] && [ ! -e "$path" ] || continue
    case $(readlink "$path") in
      "$here"/skills/* | "$agents"/*) rm "$path" && echo "removed $path" ;;
    esac
  done
}

clean "$agents"
clean "$claude"
if [ -n "$gemini" ]; then
  clean "$gemini"
fi

count=$(ls -d "$here"/skills/*/ | wc -l | tr -d ' ')
echo "linked $count skills into $agents and $claude"
if [ -n "$gemini" ]; then
  echo "linked $count skills into $gemini"
fi
