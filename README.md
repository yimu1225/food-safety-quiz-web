# 食品安全题库刷题网页（独立项目）

这个目录是独立项目，不依赖 `airsim_rl` 仓库。

## 目录说明

- `index.html`：网页入口
- `styles.css`：样式
- `app.js`：刷题逻辑
- `questions-data.js`：题库数据（网页直接加载）
- `questions.json`：结构化题库（便于二次处理）
- `scripts/build_questions.py`：从 `.docx` 重新生成题库
- `.github/workflows/deploy-pages.yml`：GitHub Pages 自动发布

## 本地使用

直接双击 `index.html` 即可。

## 长期稳定链接（GitHub Pages）

推荐用这个独立目录创建一个新的 GitHub 仓库并发布。

### 一键发布（推荐）

1. 先在 GitHub 新建一个空仓库（例如 `food-safety-quiz`）。
2. 在本目录执行：

```bash
cd "/mnt/d/Users/35281/Desktop/食品安全刷题网页"
git remote add origin https://github.com/<你的用户名>/<你的仓库名>.git
bash ./scripts/publish_pages.sh
```

3. 到 GitHub 仓库 `Settings -> Pages`，确认 Source 为 `GitHub Actions`。
4. 等待 1-3 分钟，访问固定链接：

`https://<你的用户名>.github.io/<你的仓库名>/`

后续你再更新题库并推送，链接不变。

## 题库更新

如果你替换了新的 Word 文档，执行：

```bash
python ./scripts/build_questions.py "你的docx路径.docx" \
  -o ./questions.json \
  --js-output ./questions-data.js
```

然后刷新网页即可。
