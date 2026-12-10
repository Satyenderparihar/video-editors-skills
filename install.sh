#!/usr/bin/env bash
set -e

REPO_DIR="$(cd "$(dirname "$0")" && pwd)"
SKILLS_DIR="${HOME}/.gemini/config/skills"

mkdir -p "${SKILLS_DIR}"
ln -sfn "${REPO_DIR}/skills/video-editor" "${SKILLS_DIR}/video-editor"

echo "✅ Installed 'video-editor' skill to ${SKILLS_DIR}/video-editor"
