(function () {
  const dataset = window.QUESTION_DATA;

  const els = {
    metaInfo: document.getElementById("metaInfo"),
    typeFilter: document.getElementById("typeFilter"),
    shuffleToggle: document.getElementById("shuffleToggle"),
    startBtn: document.getElementById("startBtn"),
    roundCount: document.getElementById("roundCount"),
    answeredCount: document.getElementById("answeredCount"),
    correctCount: document.getElementById("correctCount"),
    accuracy: document.getElementById("accuracy"),
    prevBtn: document.getElementById("prevBtn"),
    nextBtn: document.getElementById("nextBtn"),
    revealBtn: document.getElementById("revealBtn"),
    typeBadge: document.getElementById("typeBadge"),
    positionText: document.getElementById("positionText"),
    questionText: document.getElementById("questionText"),
    optionsForm: document.getElementById("optionsForm"),
    feedback: document.getElementById("feedback"),
  };

  const typeName = {
    single: "单选题",
    multiple: "多选题",
    judge: "判断题",
  };

  const state = {
    all: [],
    round: [],
    index: 0,
    answers: new Map(),
    checked: new Set(),
    revealed: new Set(),
    correctCount: 0,
    lastJudgeMessage: "",
  };

  function normalizeKeys(arr) {
    return [...new Set(arr.map((x) => String(x).toUpperCase()))].sort().join("|");
  }

  function shuffleArray(input) {
    const arr = [...input];
    for (let i = arr.length - 1; i > 0; i -= 1) {
      const j = Math.floor(Math.random() * (i + 1));
      [arr[i], arr[j]] = [arr[j], arr[i]];
    }
    return arr;
  }

  function currentQuestion() {
    return state.round[state.index] || null;
  }

  function getSelectedKeys(questionId) {
    return state.answers.get(questionId) || [];
  }

  function setFeedback(text, mode) {
    els.feedback.textContent = text;
    els.feedback.className = "feedback";
    if (mode) {
      els.feedback.classList.add(mode);
    }
  }

  function answerText(question) {
    const byKey = new Map(question.options.map((o) => [o.key, o.text]));
    return question.answer
      .map((key) => `${key} ${byKey.get(key) || ""}`.trim())
      .join("；");
  }

  function isCorrect(question, selected) {
    return normalizeKeys(question.answer) === normalizeKeys(selected);
  }

  function selectedFromForm() {
    return [...els.optionsForm.querySelectorAll("input:checked")].map((el) => el.value);
  }

  function renderStats() {
    const answered = state.checked.size;
    const accuracy = answered ? `${Math.round((state.correctCount / answered) * 100)}%` : "0%";

    els.roundCount.textContent = String(state.round.length);
    els.answeredCount.textContent = String(answered);
    els.correctCount.textContent = String(state.correctCount);
    els.accuracy.textContent = accuracy;
  }

  function renderOptions(question) {
    els.optionsForm.innerHTML = "";

    const selected = getSelectedKeys(question.id);
    const locked = state.checked.has(question.id);
    const showAnswer = state.revealed.has(question.id) || locked;

    const inputType = question.type === "multiple" ? "checkbox" : "radio";
    const inputName = inputType === "radio" ? `q_${question.id}` : `q_${question.id}_${Date.now()}`;

    question.options.forEach((opt) => {
      const wrap = document.createElement("label");
      wrap.className = "option-item";

      const input = document.createElement("input");
      input.type = inputType;
      input.name = inputName;
      input.value = opt.key;
      input.checked = selected.includes(opt.key);
      input.disabled = locked;
      input.addEventListener("change", () => {
        state.lastJudgeMessage = "";
        state.answers.set(question.id, selectedFromForm());
      });

      const content = document.createElement("span");
      content.className = "option-label";
      const key = document.createElement("span");
      key.className = "option-key";
      key.textContent = `${opt.key}.`;
      content.appendChild(key);
      content.appendChild(document.createTextNode(opt.text));

      const isAnswer = question.answer.includes(opt.key);
      const isSelected = selected.includes(opt.key);

      if (showAnswer && isAnswer) {
        wrap.classList.add("correct");
      }

      if (locked && isSelected && !isAnswer) {
        wrap.classList.add("wrong");
      }

      if (showAnswer) {
        const tags = document.createElement("span");
        tags.className = "option-tags";

        if (isAnswer) {
          const tag = document.createElement("span");
          tag.className = "tag right";
          tag.textContent = "正确答案";
          tags.appendChild(tag);
        }

        if (locked && isSelected && !isAnswer) {
          const tag = document.createElement("span");
          tag.className = "tag wrong";
          tag.textContent = "你的选择（错误）";
          tags.appendChild(tag);
        }

        if (locked && isSelected && isAnswer) {
          const tag = document.createElement("span");
          tag.className = "tag me";
          tag.textContent = "你的选择";
          tags.appendChild(tag);
        }

        if (tags.childNodes.length > 0) {
          content.appendChild(document.createTextNode(" "));
          content.appendChild(tags);
        }
      }

      wrap.appendChild(input);
      wrap.appendChild(content);
      els.optionsForm.appendChild(wrap);
    });
  }

  function renderQuestion() {
    renderStats();

    const q = currentQuestion();
    if (!q) {
      els.typeBadge.textContent = "-";
      els.positionText.textContent = "0 / 0";
      els.questionText.textContent = "当前筛选下没有题目，请调整题型后重新开始。";
      els.optionsForm.innerHTML = "";
      setFeedback("请选择题型并点击“开始/重置本轮”。", "tip");
      els.prevBtn.disabled = true;
      els.nextBtn.disabled = true;
      els.nextBtn.textContent = "下一题";
      els.revealBtn.disabled = true;
      return;
    }

    els.typeBadge.textContent = `${typeName[q.type]} #${q.number}`;
    els.positionText.textContent = `${state.index + 1} / ${state.round.length}`;
    els.questionText.textContent = q.question;

    els.prevBtn.disabled = state.index <= 0;
    els.nextBtn.disabled = false;
    els.nextBtn.textContent =
      state.index >= state.round.length - 1 ? "完成判题" : "下一题";
    els.revealBtn.disabled = false;

    renderOptions(q);

    const selected = getSelectedKeys(q.id);
    if (state.checked.has(q.id)) {
      const ok = isCorrect(q, selected);
      const msg = ok
        ? `本题判定：回答正确。标准答案：${answerText(q)}`
        : `本题判定：回答错误。你的答案：${selected.join("、") || "未作答"}；标准答案：${answerText(q)}`;
      setFeedback(msg, ok ? "ok" : "bad");
      return;
    }

    if (state.revealed.has(q.id)) {
      setFeedback(`标准答案：${answerText(q)}`, "tip");
      return;
    }

    if (state.lastJudgeMessage) {
      setFeedback(`${state.lastJudgeMessage}。当前题请作答后点击“下一题”自动判题。`, "tip");
      return;
    }

    setFeedback("作答后点击“下一题”。", "tip");
  }

  function gradeQuestion(question, selected) {
    state.answers.set(question.id, selected);

    if (!state.checked.has(question.id)) {
      state.checked.add(question.id);
      if (isCorrect(question, selected)) {
        state.correctCount += 1;
      }
    }

    state.revealed.add(question.id);
    const ok = isCorrect(question, selected);
    const selectedText = selected.length ? selected.join("、") : "未作答";
    const message = ok
      ? `上一题回答正确，正确答案：${answerText(question)}`
      : `上一题回答错误，你的答案：${selectedText}，正确答案：${answerText(question)}`;

    return { ok, message };
  }

  function startRound() {
    const filter = els.typeFilter.value;
    const filtered =
      filter === "all" ? [...state.all] : state.all.filter((q) => q.type === filter);

    state.round = els.shuffleToggle.checked ? shuffleArray(filtered) : filtered;
    state.index = 0;
    state.answers = new Map();
    state.checked = new Set();
    state.revealed = new Set();
    state.correctCount = 0;
    state.lastJudgeMessage = "";

    renderQuestion();
  }

  function move(offset) {
    if (offset < 0) {
      state.lastJudgeMessage = "";
      const prev = state.index + offset;
      if (prev < 0) {
        return;
      }
      state.index = prev;
      renderQuestion();
      return;
    }

    const q = currentQuestion();
    if (!q) {
      return;
    }

    const next = state.index + 1;

    // 第一次点击“下一题”先判题：答对立即跳转，答错停留当前题。
    if (!state.checked.has(q.id)) {
      const selected = selectedFromForm();
      const result = gradeQuestion(q, selected);

      if (result.ok) {
        state.lastJudgeMessage = result.message;
        if (next < state.round.length) {
          state.index = next;
        }
      } else {
        state.lastJudgeMessage = "";
      }

      renderQuestion();
      return;
    }

    // 已判过的题，再点“下一题”才真正跳转。
    state.lastJudgeMessage = "";
    if (next < state.round.length) {
      state.index = next;
    }
    renderQuestion();
  }

  function revealCurrent() {
    const q = currentQuestion();
    if (!q) {
      return;
    }
    state.revealed.add(q.id);
    renderQuestion();
  }

  function init() {
    if (!dataset || !Array.isArray(dataset.questions) || dataset.questions.length === 0) {
      els.metaInfo.textContent = "题库数据加载失败，请检查 questions-data.js。";
      setFeedback("题库数据不可用。", "bad");
      els.revealBtn.disabled = true;
      els.prevBtn.disabled = true;
      els.nextBtn.disabled = true;
      return;
    }

    state.all = dataset.questions;
    const stats = dataset.meta && dataset.meta.stats ? dataset.meta.stats : {};

    els.metaInfo.textContent = `共 ${stats.total || state.all.length} 题（单选 ${stats.single || 0} / 多选 ${stats.multiple || 0} / 判断 ${stats.judge || 0}）`;

    els.startBtn.addEventListener("click", startRound);
    els.prevBtn.addEventListener("click", () => move(-1));
    els.nextBtn.addEventListener("click", () => move(1));
    els.revealBtn.addEventListener("click", revealCurrent);

    startRound();
  }

  init();
})();
