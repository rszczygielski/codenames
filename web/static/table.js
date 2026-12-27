class InteractiveWordTable {
  constructor(options) {
    this.el = options;
    this.storageKey = options.storageKey || "codenames_table_state_v1";
    this.onCardClick = options.onCardClick || null; // Hook for future Variant 2 (/game)
    this.maxTokens = 9;
    this.activeCardIndex = null;
    this.undoStack = [];

    this.state = this._loadState() || this._createFreshState(
      "duet",
      options.initialWordlist,
      options.initialWords
    );
  }

  init() {
    this._bindEvents();
    this.render();
  }

  _createFreshState(mode, wordlist, words) {
    return {
      mode,
      wordlist,
      words: [...words],
      cards: words.map(() => ({ cover: null, neutralA: false, neutralB: false })),
      duetTokens: this.maxTokens,
    };
  }

  _loadState() {
    try {
      const raw = localStorage.getItem(this.storageKey);
      if (!raw) return null;
      const parsed = JSON.parse(raw);
      if (
        Array.isArray(parsed.words) &&
        parsed.words.length === 25 &&
        Array.isArray(parsed.cards) &&
        parsed.cards.length === 25
      ) {
        return parsed;
      }
    } catch (_) {
      // Ignore malformed localStorage entries
    }
    return null;
  }

  _saveState() {
    try {
      localStorage.setItem(this.storageKey, JSON.stringify(this.state));
    } catch (_) {
      // Ignore storage quota errors
    }
  }

  _pushUndo() {
    this.undoStack.push(JSON.parse(JSON.stringify(this.state)));
    if (this.undoStack.length > 30) {
      this.undoStack.shift();
    }
  }

  _bindEvents() {
    this.el.modeBtnEls.forEach((btn) => {
      btn.addEventListener("click", () => {
        const nextMode = btn.dataset.mode;
        if (nextMode === this.state.mode) return;
        this._pushUndo();
        this.state.mode = nextMode;
        this.state.cards = this.state.words.map(() => ({
          cover: null,
          neutralA: false,
          neutralB: false,
        }));
        this.state.duetTokens = this.maxTokens;
        this._saveState();
        this.render();
      });
    });

    this.el.undoBtnEl.addEventListener("click", () => {
      if (this.undoStack.length === 0) return;
      this.state = this.undoStack.pop();
      this._saveState();
      this.render();
    });

    this.el.clearMarksBtnEl.addEventListener("click", () => {
      this._pushUndo();
      this.state.cards = this.state.words.map(() => ({
        cover: null,
        neutralA: false,
        neutralB: false,
      }));
      this.state.duetTokens = this.maxTokens;
      this._saveState();
      this.render();
    });

    this.el.newBoardBtnEl.addEventListener("click", () => this.fetchNewBoard());

    this.el.fullscreenBtnEl.addEventListener("click", () => {
      if (!document.fullscreenElement) {
        document.documentElement.requestFullscreen?.();
      } else {
        document.exitFullscreen?.();
      }
    });

    this.el.tokenUseBtnEl.addEventListener("click", () => this._adjustTokens(-1));
    this.el.tokenAddBtnEl.addEventListener("click", () => this._adjustTokens(1));
    this.el.tokenResetBtnEl.addEventListener("click", () => {
      this._pushUndo();
      this.state.duetTokens = this.maxTokens;
      this._saveState();
      this.render();
    });

    this.el.modalCloseEl.addEventListener("click", () => this._closeModal());
    this.el.modalEl.addEventListener("click", (evt) => {
      if (evt.target === this.el.modalEl) this._closeModal();
    });
    document.addEventListener("keydown", (evt) => {
      if (evt.key === "Escape") this._closeModal();
    });
  }

  _adjustTokens(delta) {
    const next = Math.max(0, Math.min(12, this.state.duetTokens + delta));
    if (next === this.state.duetTokens) return;
    this._pushUndo();
    this.state.duetTokens = next;
    this._saveState();
    this.render();
  }

  async fetchNewBoard() {
    const wordlist = this.el.wordlistSelectEl.value || this.state.wordlist;
    this.el.newBoardBtnEl.disabled = true;
    try {
      const url = `${this.el.apiNewUrl}?wordlist=${encodeURIComponent(wordlist)}`;
      const response = await fetch(url);
      const data = await response.json();
      if (!response.ok) {
        alert(data.error || "Failed to generate a new board.");
        return;
      }
      this._pushUndo();
      this.state = this._createFreshState(this.state.mode, data.source, data.words);
      this._saveState();
      this.render();
    } catch (err) {
      alert("Network error while fetching a new board.");
    } finally {
      this.el.newBoardBtnEl.disabled = false;
    }
  }

  render() {
    this._renderToolbar();
    this._renderTokens();
    this._renderGrid();
  }

  _renderToolbar() {
    this.el.modeBtnEls.forEach((btn) => {
      btn.classList.toggle("active", btn.dataset.mode === this.state.mode);
    });
    if (this.el.wordlistSelectEl.tagName === "SELECT" && this.state.wordlist) {
      this.el.wordlistSelectEl.value = this.state.wordlist;
    }
    this.el.undoBtnEl.disabled = this.undoStack.length === 0;

    const counts = { red: 0, blue: 0, green: 0, neutral: 0, assassin: 0 };
    for (const card of this.state.cards) {
      if (card.cover && counts[card.cover] !== undefined) {
        counts[card.cover] += 1;
      }
    }

    this.el.statsEl.replaceChildren();
    if (this.state.mode === "duet") {
      this._appendStat(`Agents: ${counts.green} / 15`, "green");
      this._appendStat(`Assassins: ${counts.assassin}`, "red");
    } else {
      this._appendStat(`Red: ${counts.red}`, "red");
      this._appendStat(`Blue: ${counts.blue}`, "blue");
      this._appendStat(`Neutral: ${counts.neutral}`, "neutral");
    }
  }

  _appendStat(text, cls) {
    const span = document.createElement("span");
    span.className = `stat-pill ${cls}`;
    span.textContent = text;
    this.el.statsEl.appendChild(span);
  }

  _renderTokens() {
    const isDuet = this.state.mode === "duet";
    this.el.tokensBarEl.classList.toggle("hidden", !isDuet);
    if (!isDuet) return;

    this.el.tokensDotsEl.replaceChildren();
    const totalDots = Math.max(this.maxTokens, this.state.duetTokens);
    for (let i = 0; i < totalDots; i += 1) {
      const dot = document.createElement("button");
      dot.type = "button";
      const isAvailable = i < this.state.duetTokens;
      dot.className = `token-dot ${isAvailable ? "" : "spent"}`;
      dot.title = isAvailable ? "Spend 1 time token" : "Restore 1 time token";
      dot.addEventListener("click", () => this._adjustTokens(isAvailable ? -1 : 1));
      this.el.tokensDotsEl.appendChild(dot);
    }
  }

  _renderGrid() {
    this.el.gridEl.replaceChildren();

    this.state.words.forEach((word, idx) => {
      const cardState = this.state.cards[idx];
      const card = document.createElement("button");
      card.type = "button";
      card.className = "word-card";
      if (cardState.cover) {
        card.classList.add(`cover-${cardState.cover}`);
      }

      const isLong = word.length > 11;

      const topHalf = document.createElement("span");
      topHalf.className = `word-half word-top${isLong ? " word-long" : ""}`;
      topHalf.textContent = word;

      const divider = document.createElement("span");
      divider.className = "word-divider";

      const bottomHalf = document.createElement("span");
      bottomHalf.className = `word-half word-bottom${isLong ? " word-long" : ""}`;
      bottomHalf.textContent = word;

      card.append(topHalf, divider, bottomHalf);

      if (cardState.cover === "assassin") {
        const badge = document.createElement("span");
        badge.className = "cover-badge";
        badge.textContent = "X";
        card.appendChild(badge);
      }

      // In Duet mode, neutral tokens sit on the player's edge so the word stays readable
      if (this.state.mode === "duet" && !cardState.cover) {
        if (cardState.neutralB) {
          const tagB = document.createElement("span");
          tagB.className = "neutral-tag neutral-tag-b";
          tagB.textContent = "NEUTRAL B";
          card.appendChild(tagB);
        }
        if (cardState.neutralA) {
          const tagA = document.createElement("span");
          tagA.className = "neutral-tag neutral-tag-a";
          tagA.textContent = "NEUTRAL A";
          card.appendChild(tagA);
        }
      }

      card.addEventListener("click", () => {
        if (this.onCardClick) {
          this.onCardClick(idx, word, cardState);
        } else {
          this._openModal(idx);
        }
      });

      this.el.gridEl.appendChild(card);
    });
  }

  _openModal(idx) {
    this.activeCardIndex = idx;
    const word = this.state.words[idx];
    const cardState = this.state.cards[idx];

    this.el.modalTitleEl.textContent = word;
    this.el.modalActionsEl.replaceChildren();

    if (this.state.mode === "duet") {
      this._addModalBtn("Green Agent", "green", () => this._setCover(idx, "green"));
      this._addModalBtn("Assassin (X)", "assassin", () => this._setCover(idx, "assassin"));
      this._addModalBtn(
        cardState.neutralA ? "Remove Neutral A" : "Neutral (Side A)",
        `neutral-side ${cardState.neutralA ? "active-toggle" : ""}`,
        () => this._toggleDuetNeutral(idx, "neutralA")
      );
      this._addModalBtn(
        cardState.neutralB ? "Remove Neutral B" : "Neutral (Side B)",
        `neutral-side ${cardState.neutralB ? "active-toggle" : ""}`,
        () => this._toggleDuetNeutral(idx, "neutralB")
      );
      this._addModalBtn("Clear Card", "clear full-width", () => this._clearCard(idx));
    } else {
      this._addModalBtn("Red Team", "red", () => this._setCover(idx, "red"));
      this._addModalBtn("Blue Team", "blue", () => this._setCover(idx, "blue"));
      this._addModalBtn("Neutral", "neutral", () => this._setCover(idx, "neutral"));
      this._addModalBtn("Assassin (X)", "assassin", () => this._setCover(idx, "assassin"));
      this._addModalBtn("Clear Card", "clear full-width", () => this._clearCard(idx));
    }

    this.el.modalEl.classList.remove("hidden");
  }

  _addModalBtn(label, className, handler) {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = `action-btn ${className}`;
    btn.textContent = label;
    btn.addEventListener("click", () => {
      handler();
      this._closeModal();
    });
    this.el.modalActionsEl.appendChild(btn);
  }

  _setCover(idx, cover) {
    this._pushUndo();
    this.state.cards[idx] = { cover, neutralA: false, neutralB: false };
    this._saveState();
    this.render();
  }

  _toggleDuetNeutral(idx, field) {
    this._pushUndo();
    const card = this.state.cards[idx];
    card.cover = null;
    card[field] = !card[field];
    this._saveState();
    this.render();
  }

  _clearCard(idx) {
    this._pushUndo();
    this.state.cards[idx] = { cover: null, neutralA: false, neutralB: false };
    this._saveState();
    this.render();
  }

  _closeModal() {
    this.activeCardIndex = null;
    this.el.modalEl.classList.add("hidden");
  }
}

