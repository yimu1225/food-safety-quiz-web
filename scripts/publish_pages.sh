#!/usr/bin/env bash
set -euo pipefail

PROJECT_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$PROJECT_ROOT"

if ! git rev-parse --is-inside-work-tree >/dev/null 2>&1; then
  echo "[init] 当前目录不是 Git 仓库，正在初始化..."
  git init -b main
fi

echo "[1/4] 添加文件..."
git add .

echo "[2/4] 提交变更..."
if git diff --cached --quiet; then
  echo "没有新的可提交变更。"
else
  git commit -m "feat: update food safety quiz web"
fi

echo "[3/4] 检查远程仓库..."
if ! git remote get-url origin >/dev/null 2>&1; then
  cat <<'EOF'
未检测到 origin 远程仓库，请先执行：
  git remote add origin https://github.com/<你的用户名>/<你的仓库名>.git
然后再重新运行本脚本。
EOF
  exit 1
fi

echo "[4/4] 推送到 GitHub..."
git push -u origin main

REMOTE_URL="$(git remote get-url origin)"
if [[ "$REMOTE_URL" =~ github\.com[:/]+([^/]+)/([^/.]+)(\.git)?$ ]]; then
  USER="${BASH_REMATCH[1]}"
  REPO="${BASH_REMATCH[2]}"
  echo "发布完成。等待 1-3 分钟后访问："
  echo "https://${USER}.github.io/${REPO}/"
else
  echo "发布完成。请到仓库的 Settings -> Pages 查看最终链接。"
fi
