/* ==========================================================================
   Lumiva — UI interactions
   Phase-one prototype: every AI action is a local demo preview.
   ========================================================================== */
(function () {
  "use strict";

  const $ = (selector, scope = document) => scope.querySelector(selector);
  const $$ = (selector, scope = document) => Array.from(scope.querySelectorAll(selector));

  function renderIcons() {
    if (window.lucide && typeof window.lucide.createIcons === "function") {
      window.lucide.createIcons({ attrs: { "stroke-width": 1.8 } });
    }
  }

  /* ---------------------------------------------------------------------
     Toasts
     --------------------------------------------------------------------- */
  const TOAST_STYLES = {
    success: { icon: "check-circle-2", tile: "tone-mint" },
    info: { icon: "info", tile: "tone-sky" },
    warning: { icon: "circle-alert", tile: "tone-amber" },
    error: { icon: "circle-alert", tile: "tone-rose" },
  };

  function toast(message, tone = "success") {
    const root = $("#toast-root");
    if (!root) return;
    const style = TOAST_STYLES[tone] || TOAST_STYLES.info;
    const node = document.createElement("div");
    node.className = "toast";
    node.setAttribute("role", "status");
    node.innerHTML = `
      <span class="icon-tile-sm ${style.tile} mt-0.5"><i data-lucide="${style.icon}" class="h-4 w-4"></i></span>
      <p class="flex-1 pt-0.5 text-[12px] font-semibold leading-5 text-ink">${escapeHtml(message)}</p>
      <button type="button" class="icon-btn-sm -mr-1 mt-0.5" aria-label="Dismiss">
        <i data-lucide="x" class="h-3.5 w-3.5"></i>
      </button>`;
    root.appendChild(node);
    renderIcons();

    const remove = () => {
      node.classList.add("is-leaving");
      setTimeout(() => node.remove(), 260);
    };
    node.querySelector("button").addEventListener("click", remove);
    setTimeout(remove, 4800);
  }

  window.lumivaToast = toast;

  function escapeHtml(value) {
    return String(value)
      .replaceAll("&", "&amp;")
      .replaceAll("<", "&lt;")
      .replaceAll(">", "&gt;")
      .replaceAll('"', "&quot;")
      .replaceAll("'", "&#039;");
  }

  /* ---------------------------------------------------------------------
     Server-side flash messages
     --------------------------------------------------------------------- */
  function flushServerMessages() {
    const messages = window.LUMIVA_SERVER_MESSAGES;
    if (!Array.isArray(messages)) return;
    messages.forEach((message, index) => {
      const tone = ["success", "error", "warning", "info"].includes(message.level)
        ? message.level
        : "info";
      setTimeout(() => toast(message.text, tone), index * 260);
    });
  }

  /* ---------------------------------------------------------------------
     Mobile sidebar
     --------------------------------------------------------------------- */
  function initSidebar() {
    const sidebar = $("#app-sidebar");
    const overlay = $("[data-sidebar-overlay]");
    if (!sidebar || !overlay) return;

    const openButtons = $$("[data-sidebar-toggle]");
    const closeButtons = $$("[data-sidebar-close]");

    const open = () => {
      sidebar.classList.remove("-translate-x-full");
      sidebar.classList.add("translate-x-0");
      overlay.classList.remove("hidden");
      document.body.classList.add("overflow-hidden");
      openButtons.forEach((button) => button.setAttribute("aria-expanded", "true"));
    };

    const close = () => {
      sidebar.classList.add("-translate-x-full");
      sidebar.classList.remove("translate-x-0");
      overlay.classList.add("hidden");
      document.body.classList.remove("overflow-hidden");
      openButtons.forEach((button) => button.setAttribute("aria-expanded", "false"));
    };

    openButtons.forEach((button) => button.addEventListener("click", open));
    closeButtons.forEach((button) => button.addEventListener("click", close));
    overlay.addEventListener("click", close);

    window.addEventListener("resize", () => {
      if (window.innerWidth >= 1024) close();
    });

    document.addEventListener("keydown", (event) => {
      if (event.key === "Escape") close();
    });
  }

  /* ---------------------------------------------------------------------
     Public mobile menu
     --------------------------------------------------------------------- */
  function initPublicMenu() {
    const toggle = $("[data-public-menu-toggle]");
    const menu = $("#public-mobile-menu");
    if (!toggle || !menu) return;

    const icon = $("[data-menu-icon]", toggle);
    const setIcon = (isOpen) => {
      if (!icon) return;
      const holder = document.createElement("i");
      holder.setAttribute("data-lucide", isOpen ? "x" : "menu");
      holder.className = "h-5 w-5";
      holder.setAttribute("data-menu-icon", "");
      icon.replaceWith(holder);
      renderIcons();
    };

    toggle.addEventListener("click", () => {
      const isOpen = menu.classList.toggle("hidden") === false;
      toggle.setAttribute("aria-expanded", String(isOpen));
      setIcon(isOpen);
    });

    $$("a", menu).forEach((link) => {
      link.addEventListener("click", () => {
        menu.classList.add("hidden");
        toggle.setAttribute("aria-expanded", "false");
      });
    });
  }

  /* ---------------------------------------------------------------------
     Dropdowns
     --------------------------------------------------------------------- */
  function initDropdowns() {
    const dropdowns = $$("[data-dropdown]");
    if (!dropdowns.length) return;

    const closeAll = (except) => {
      dropdowns.forEach((dropdown) => {
        if (dropdown === except) return;
        dropdown.querySelector("[data-dropdown-menu]")?.classList.remove("is-open");
        dropdown.querySelector("[data-dropdown-trigger]")?.setAttribute("aria-expanded", "false");
      });
    };

    dropdowns.forEach((dropdown) => {
      const trigger = $("[data-dropdown-trigger]", dropdown);
      const menu = $("[data-dropdown-menu]", dropdown);
      if (!trigger || !menu) return;

      trigger.addEventListener("click", (event) => {
        event.stopPropagation();
        const isOpen = menu.classList.contains("is-open");
        closeAll(dropdown);
        menu.classList.toggle("is-open", !isOpen);
        trigger.setAttribute("aria-expanded", String(!isOpen));
      });

      menu.addEventListener("click", (event) => event.stopPropagation());
    });

    document.addEventListener("click", () => closeAll());
    document.addEventListener("keydown", (event) => {
      if (event.key === "Escape") closeAll();
    });

    const markRead = $("[data-mark-read]");
    if (markRead) {
      markRead.addEventListener("click", () => {
        $("[data-notification-dot]")?.remove();
        toast("All caught up. Notifications marked as read.", "info");
      });
    }
  }

  /* ---------------------------------------------------------------------
     Password visibility + strength
     --------------------------------------------------------------------- */
  function initPasswordToggles() {
    $$("[data-password-toggle]").forEach((button) => {
      button.addEventListener("click", () => {
        const wrap = button.closest(".input-wrap");
        const input = wrap ? wrap.querySelector("input") : null;
        if (!input) return;
        const showing = input.type === "text";
        input.type = showing ? "password" : "text";
        button.setAttribute("aria-label", showing ? "Show password" : "Hide password");
        button.innerHTML = `<i data-lucide="${showing ? "eye" : "eye-off"}" class="h-4 w-4"></i>`;
        renderIcons();
      });
    });
  }

  function initStrengthMeters() {
    $$("[data-strength-input]").forEach((input) => {
      const field = input.closest(".field");
      if (!field) return;
      const bars = $$("[data-strength-bars] span", field);
      const label = $("[data-strength-label]", field);
      if (!bars.length) return;

      const labels = [
        "Use 8+ characters with a number or symbol.",
        "A little short — add a few more characters.",
        "Getting there. Add a number or symbol.",
        "Nice and sturdy. One more special touch?",
        "Beautifully strong password.",
      ];
      const colours = ["bg-line", "bg-rose-300", "bg-amber-300", "bg-sky-400", "bg-emerald-400"];

      input.addEventListener("input", () => {
        const value = input.value;
        let score = 0;
        if (value.length >= 8) score += 1;
        if (value.length >= 12) score += 1;
        if (/[a-z]/.test(value) && /[A-Z]/.test(value)) score += 1;
        if (/\d/.test(value)) score += 1;
        if (/[^a-zA-Z0-9]/.test(value)) score += 1;
        score = Math.min(score, 4);

        bars.forEach((bar, index) => {
          bar.className = "h-1 flex-1 rounded-full transition-colors duration-300";
          if (index < score) bar.classList.add(colours[score]);
          else bar.classList.add("bg-line");
        });
        if (label) {
          label.textContent = value ? labels[score] : labels[0];
          label.className =
            "text-[10px] font-medium " +
            (score >= 3 ? "text-emerald-600" : score === 2 ? "text-amber-600" : "text-slate/70");
        }
      });
    });
  }

  function initDemoFill() {
    $$("[data-fill-demo]").forEach((button) => {
      button.addEventListener("click", () => {
        const identifier = $('input[name="identifier"]');
        const password = $('input[name="password"]');
        if (identifier) {
          identifier.value = button.dataset.demoEmail || "alya@lumiva.app";
          identifier.dispatchEvent(new Event("input", { bubbles: true }));
        }
        if (password) {
          password.value = button.dataset.demoPassword || "lumiva123";
          password.dispatchEvent(new Event("input", { bubbles: true }));
        }
        toast("Demo credentials filled in. Ready when you are.", "info");
        password?.focus();
      });
    });
  }

  /* ---------------------------------------------------------------------
     Misc global helpers
     --------------------------------------------------------------------- */
  function initDemoToastLinks() {
    document.addEventListener("click", (event) => {
      const trigger = event.target.closest("[data-demo-toast]");
      if (!trigger) return;
      const href = trigger.getAttribute("href");
      if (!href || href === "#") event.preventDefault();
      toast(trigger.dataset.demoToast || "This is a UI preview — the action isn't connected yet.", "info");
    });
  }

  function initNewsletter() {
    $$("[data-newsletter]").forEach((form) => {
      form.addEventListener("submit", (event) => {
        event.preventDefault();
        const input = form.querySelector('input[type="email"]');
        if (input && !input.checkValidity()) {
          input.reportValidity();
          return;
        }
        toast("You're on the list. One bright note, now and then.", "success");
        form.reset();
      });
    });
  }

  function initSiteNav() {
    const nav = $("[data-site-nav]");
    if (!nav) return;
    const update = () => nav.classList.toggle("is-scrolled", window.scrollY > 10);
    update();
    window.addEventListener("scroll", update, { passive: true });
  }

  function initSearchShortcut() {
    document.addEventListener("keydown", (event) => {
      if (!(event.metaKey || event.ctrlKey) || event.key.toLowerCase() !== "k") return;
      const search = $("[data-global-search]") || $("[data-tool-search]");
      if (!search) return;
      event.preventDefault();
      search.focus();
      search.select?.();
    });
  }

  /* ---------------------------------------------------------------------
     Tool catalogue filtering
     --------------------------------------------------------------------- */
  function initToolFilters() {
    const grid = $("[data-tools-grid]");
    if (!grid) return;

    const cards = $$("[data-tool-card]", grid);
    const search = $("[data-tool-search]");
    const chips = $$("[data-tool-filter]");
    const count = $("[data-tool-count]");
    const empty = $("[data-tools-empty]");
    const clear = $("[data-tools-clear]");
    let category = chips.find((chip) => chip.classList.contains("is-active"))?.dataset.toolFilter || "all";

    const apply = () => {
      const query = (search?.value || "").trim().toLowerCase();
      let visible = 0;
      cards.forEach((card) => {
        const inCategory = category === "all" || card.dataset.category === category;
        const inSearch = !query || (card.dataset.search || "").includes(query);
        const match = inCategory && inSearch;
        card.style.display = match ? "" : "none";
        if (match) visible += 1;
      });
      if (count) count.textContent = `Showing ${visible} of ${cards.length} tools`;
      if (empty) empty.classList.toggle("hidden", visible !== 0);
    };

    chips.forEach((chip) => {
      chip.addEventListener("click", () => {
        chips.forEach((item) => item.classList.remove("is-active"));
        chip.classList.add("is-active");
        category = chip.dataset.toolFilter;
        apply();
      });
    });

    if (search) {
      search.addEventListener("input", apply);
      search.addEventListener("keydown", (event) => {
        if (event.key === "Escape") {
          search.value = "";
          apply();
        }
      });
    }

    if (clear) {
      clear.addEventListener("click", () => {
        if (search) search.value = "";
        category = "all";
        chips.forEach((chip) => chip.classList.toggle("is-active", chip.dataset.toolFilter === "all"));
        apply();
      });
    }

    apply();
  }

  /* ---------------------------------------------------------------------
     Tool workspace demos
     --------------------------------------------------------------------- */
  function initOptionChips() {
    $$("[data-option-group]").forEach((group) => {
      const chips = $$("[data-option-chip]", group);
      const multi = group.dataset.optionGroup === "multi";
      chips.forEach((chip) => {
        chip.addEventListener("click", () => {
          if (multi) {
            chip.classList.toggle("is-active");
          } else {
            chips.forEach((item) => item.classList.remove("is-active"));
            chip.classList.add("is-active");
          }
        });
      });
    });
  }

  function initCharacterCounts() {
    $$("[data-char-input]").forEach((input) => {
      const target = $(input.dataset.charTarget || "[data-char-count]");
      const update = () => {
        if (target) target.textContent = input.value.length.toLocaleString();
      };
      input.addEventListener("input", update);
      update();
    });
  }

  function initUploads() {
    $$("[data-dropzone]").forEach((dropzone) => {
      const input = $("[data-upload-input]", dropzone);
      const empty = $("[data-upload-empty]", dropzone);
      const fileState = $("[data-upload-file]", dropzone);
      const name = $("[data-upload-name]", dropzone);
      const meta = $("[data-upload-meta]", dropzone);
      if (!input) return;

      const showFile = (file) => {
        if (!file) return;
        dropzone.classList.add("has-file");
        empty?.classList.add("hidden");
        fileState?.classList.remove("hidden");
        if (name) name.textContent = file.name;
        if (meta) {
          const size =
            file.size > 1024 * 1024
              ? `${(file.size / (1024 * 1024)).toFixed(1)} MB`
              : `${Math.max(1, Math.round(file.size / 1024))} KB`;
          meta.textContent = `${file.type || "File"} · ${size}`;
        }
      };

      dropzone.addEventListener("click", (event) => {
        if (event.target.closest("button") && event.target.closest("[data-remove-file]")) return;
        input.click();
      });

      input.addEventListener("change", () => showFile(input.files?.[0]));

      ["dragenter", "dragover"].forEach((type) => {
        dropzone.addEventListener(type, (event) => {
          event.preventDefault();
          dropzone.classList.add("is-dragover");
        });
      });
      ["dragleave", "drop"].forEach((type) => {
        dropzone.addEventListener(type, (event) => {
          event.preventDefault();
          dropzone.classList.remove("is-dragover");
        });
      });
      dropzone.addEventListener("drop", (event) => {
        const file = event.dataTransfer?.files?.[0];
        if (file) {
          input.files = event.dataTransfer.files;
          showFile(file);
        }
      });

      $("[data-remove-file]", dropzone)?.addEventListener("click", (event) => {
        event.stopPropagation();
        input.value = "";
        dropzone.classList.remove("has-file");
        empty?.classList.remove("hidden");
        fileState?.classList.add("hidden");
      });
    });
  }

  function initGenerateButtons() {
    $$("[data-generate]").forEach((button) => {
      button.addEventListener("click", () => {
        const result = button.closest("[data-workspace]")?.querySelector("[data-result]");
        if (!result) return;

        const empty = $("[data-result-empty]", result);
        const loading = $("[data-result-loading]", result);
        const content = $("[data-result-content]", result);
        if (!content || button.disabled) return;

        const original = button.innerHTML;
        button.disabled = true;
        button.innerHTML = `<span class="loading-spinner"></span><span>${button.dataset.loadingLabel || "Creating…"}</span>`;
        empty?.classList.add("hidden");
        content.classList.add("hidden");
        loading?.classList.remove("hidden");

        setTimeout(() => {
          loading?.classList.add("hidden");
          content.classList.remove("hidden");
          content.classList.add("animate-fade-up");
          button.disabled = false;
          button.innerHTML = original;
          renderIcons();
          toast(button.dataset.success || "Demo preview ready. Gemini wiring comes next.", "success");
        }, 1250);
      });
    });
  }

  function initCopyButtons() {
    $$("[data-copy]").forEach((button) => {
      button.addEventListener("click", async () => {
        const selector = button.dataset.copy;
        const target = selector ? $(selector) : null;
        const text = target?.innerText?.trim() || button.dataset.copyText || "";
        if (!text) return;

        try {
          await navigator.clipboard.writeText(text);
          toast("Copied to clipboard.", "success");
        } catch {
          const area = document.createElement("textarea");
          area.value = text;
          area.style.position = "fixed";
          area.style.opacity = "0";
          document.body.appendChild(area);
          area.select();
          document.execCommand("copy");
          area.remove();
          toast("Copied to clipboard.", "success");
        }
      });
    });
  }

  function initWorkspaceExtras() {
    $$("[data-range]").forEach((range) => {
      const label = $(range.dataset.rangeTarget || "[data-range-value]");
      const update = () => {
        const suffix = range.dataset.suffix || "";
        if (label) label.textContent = `${range.value}${suffix}`;
      };
      range.addEventListener("input", update);
      update();
    });

    $$("[data-swap-selects]").forEach((button) => {
      button.addEventListener("click", () => {
        const wrap = button.closest("[data-workspace]") || document;
        const source = $("[data-source-language]", wrap);
        const target = $("[data-target-language]", wrap);
        if (!source || !target) return;
        const temp = source.value;
        source.value = target.value;
        target.value = temp;
        toast("Languages swapped.", "info");
      });
    });

    $$("[data-audio-play]").forEach((button) => {
      button.addEventListener("click", () => {
        const playing = button.dataset.playing === "true";
        button.dataset.playing = String(!playing);
        button.innerHTML = `<i data-lucide="${playing ? "play" : "pause"}" class="h-4 w-4 ${playing ? "ml-0.5" : ""} fill-current"></i>`;
        renderIcons();
        toast(playing ? "Preview paused." : "Playing the demo audio preview.", "info");
      });
    });
  }

  /* ---------------------------------------------------------------------
     History
     --------------------------------------------------------------------- */
  function initHistory() {
    const list = $("[data-history-list]");
    if (!list) return;

    const rows = $$("[data-history-row]", list);
    const search = $("[data-history-search]");
    const category = $("[data-history-category]");
    const status = $("[data-history-status]");
    const count = $("[data-history-count]");
    const empty = $("[data-history-empty]");

    const apply = () => {
      const query = (search?.value || "").trim().toLowerCase();
      let visible = 0;
      rows.forEach((row) => {
        if (row.dataset.removed === "true") return;
        const inCategory = !category || category.value === "all" || row.dataset.category === category.value;
        const inStatus = !status || status.value === "all" || row.dataset.status === status.value;
        const inSearch = !query || row.textContent.toLowerCase().includes(query);
        const match = inCategory && inStatus && inSearch;
        row.style.display = match ? "" : "none";
        if (match) visible += 1;
      });
      const total = rows.filter((row) => row.dataset.removed !== "true").length;
      if (count) count.textContent = `${visible} of ${total} activities`;
      if (empty) empty.classList.toggle("hidden", visible !== 0);
    };

    search?.addEventListener("input", apply);
    category?.addEventListener("change", apply);
    status?.addEventListener("change", apply);

    $("[data-history-export]")?.addEventListener("click", () => {
      toast("Export started. Your activity report will be ready shortly.", "info");
    });

    // Detail modal
    const modal = $("[data-history-modal]");
    if (modal) {
      const openModal = () => {
        modal.classList.add("is-open");
        document.body.classList.add("overflow-hidden");
      };
      const closeModal = () => {
        modal.classList.remove("is-open");
        document.body.classList.remove("overflow-hidden");
      };

      $$("[data-view-detail]").forEach((button) => {
        button.addEventListener("click", () => {
          const row = button.closest("[data-history-row]");
          if (!row) return;
          const data = row.dataset;
          const set = (field, value) => {
            const target = $(`[data-modal-field="${field}"]`, modal);
            if (target) target.textContent = value || "—";
          };
          set("tool", data.toolName);
          set("prompt", data.prompt);
          set("preview", data.preview);
          set("date", `${data.date} · ${data.time}`);
          set("meta", data.meta);
          set("category", data.categoryLabel);

          const icon = $("[data-modal-icon]", modal);
          if (icon) {
            icon.className = `icon-tile tone-${data.tone}`;
            icon.innerHTML = `<i data-lucide="${data.icon}" class="h-5 w-5"></i>`;
          }
          const statusPill = $("[data-modal-status]", modal);
          if (statusPill) {
            statusPill.textContent = data.status;
            statusPill.className = `status-pill status-${(data.status || "").toLowerCase()}`;
          }
          const toolLink = $("[data-modal-open-tool]", modal);
          if (toolLink) toolLink.href = data.toolUrl || "#";

          renderIcons();
          openModal();
        });
      });

      $$("[data-modal-close]", modal).forEach((button) => button.addEventListener("click", closeModal));
      modal.addEventListener("click", (event) => {
        if (event.target === modal) closeModal();
      });
      document.addEventListener("keydown", (event) => {
        if (event.key === "Escape" && modal.classList.contains("is-open")) closeModal();
      });
    }

    $$("[data-delete-history]").forEach((button) => {
      button.addEventListener("click", () => {
        const row = button.closest("[data-history-row]");
        if (!row) return;
        row.dataset.removed = "true";
        row.classList.add("is-removing");
        setTimeout(() => {
          row.style.display = "none";
          row.remove();
          apply();
        }, 240);
        toast("Activity removed from your history.", "info");
      });
    });

    apply();
  }

  /* ---------------------------------------------------------------------
     Settings tabs
     --------------------------------------------------------------------- */
  function initSettingsTabs() {
    const tabs = $$("[data-settings-tab]");
    if (!tabs.length) return;
    const panels = $$("[data-settings-panel]");

    const activate = (name, push) => {
      tabs.forEach((tab) => tab.classList.toggle("is-active", tab.dataset.settingsTab === name));
      panels.forEach((panel) => {
        const active = panel.dataset.settingsPanel === name;
        panel.hidden = !active;
      });
      if (push) {
        const url = new URL(window.location.href);
        url.searchParams.set("tab", name);
        window.history.replaceState({}, "", url);
      }
    };

    tabs.forEach((tab) => {
      tab.addEventListener("click", () => activate(tab.dataset.settingsTab, true));
      if (tab.tagName === "A") tab.setAttribute("href", "#");
    });

    const queryTab = new URLSearchParams(window.location.search).get("tab");
    const initial = tabs.find((tab) => tab.classList.contains("is-active"))?.dataset.settingsTab;
    activate(queryTab && tabs.some((tab) => tab.dataset.settingsTab === queryTab) ? queryTab : initial, false);
  }

  /* ---------------------------------------------------------------------
     Profile avatar preview
     --------------------------------------------------------------------- */
  function initBioCounter() {
    $$("[data-bio-input]").forEach((input) => {
      const target = $("[data-bio-count]", input.closest(".field") || document);
      const update = () => {
        if (target) target.textContent = `${input.value.length} / ${input.maxLength}`;
      };
      input.addEventListener("input", update);
      update();
    });
  }

  function initAvatarPreview() {
    const input = $("[data-avatar-input]");
    const preview = $("[data-avatar-preview]");
    const filename = $("[data-avatar-filename]");
    if (!input) return;

    input.addEventListener("change", () => {
      const file = input.files?.[0];
      if (!file) return;
      if (!file.type.startsWith("image/")) {
        toast("Please choose a JPG, PNG or WEBP image.", "error");
        return;
      }
      if (file.size > 5 * 1024 * 1024) {
        toast("That image is a little too big — 5 MB max.", "warning");
        return;
      }
      if (filename) filename.textContent = file.name;
      if (preview) {
        const reader = new FileReader();
        reader.onload = (event) => {
          preview.src = event.target.result;
          toast("New photo ready. Save your profile to keep it.", "info");
        };
        reader.readAsDataURL(file);
      }
    });
  }

  /* ---------------------------------------------------------------------
     Chatbot demo
     --------------------------------------------------------------------- */
  function initChat() {
    const form = $("[data-chat-form]");
    const input = $("[data-chat-input]");
    const stream = $("[data-chat-messages]");
    const scroller = $("[data-chat-scroll]");
    if (!form || !input || !stream) return;

    const welcome = $("[data-chat-welcome]");
    const avatar = $("[data-chat-avatar]")?.getAttribute("src") || "";
    let started = false;

    const scroll = () => {
      if (scroller) scroller.scrollTop = scroller.scrollHeight;
    };

    const respond = (message) => {
      const text = message.toLowerCase();
      if (/caption|instagram|social/.test(text)) {
        return "Here are three warm caption directions you can steal:\n\n1. “Soft light, clear mind, and a fresh page. Ready to make something good today.”\n2. “A quiet corner, a coffee, and a hundred little ideas waiting to be built.”\n3. “Design is mostly listening. The rest is making room for what you heard.”\n\nWant me to make them shorter, punchier, or more playful?";
      }
      if (/translat/.test(text)) {
        return "Happy to help with that. Send me the text and the target language — I'll keep the meaning intact and make sure it still sounds natural. For quick trials, the Translator tool is right here in your workspace.";
      }
      if (/study|plan|deadline|week/.test(text)) {
        return "Let's make the week realistic, not perfect. Start with three anchors:\n\n• Mon–Tue: one 90-minute deep-work block each, on the hardest task.\n• Wed: a lighter review block plus a proper break.\n• Thu: one admin sprint for the small stuff that keeps piling up.\n\nLeave Friday deliberately unplanned — that's your buffer. Want me to turn this into a day-by-day checklist?";
      }
      if (/email|message|reply/.test(text)) {
        return "Here's a friendly first draft:\n\n“Hi there — I've been quietly following your work and had a small idea that might be a nice fit. Would you be open to a 15-minute chat sometime next week? Either way, keep making lovely things.”\n\nTell me who it's for and I'll tune the tone.";
      }
      return "I'd love to think this through with you. In this UI preview I can show you how the conversation will feel — once Gemini is connected, I'll be able to research, reason and create alongside you properly.\n\nFor now: tell me a little more about what you're making, and I'll suggest a few directions.";
    };

    const addMessage = (role, text) => {
      const wrapper = document.createElement("div");
      if (role === "user") {
        wrapper.className = "flex justify-end gap-2.5";
        wrapper.innerHTML = `
          <div class="chat-bubble-user whitespace-pre-line">${escapeHtml(text)}</div>
          ${avatar ? `<img src="${avatar}" alt="" class="mt-1 h-7 w-7 shrink-0 rounded-full border border-line object-cover">` : ""}`;
      } else {
        wrapper.className = "flex items-start gap-2.5";
        wrapper.innerHTML = `
          <span class="mt-0.5 grid h-7 w-7 shrink-0 place-items-center rounded-full bg-gradient-to-br from-lavender-500 to-sky-400 text-white shadow-sm">
            <i data-lucide="sparkles" class="h-3.5 w-3.5"></i>
          </span>
          <div class="chat-bubble-ai whitespace-pre-line">${escapeHtml(text)}</div>`;
      }
      stream.appendChild(wrapper);
      renderIcons();
      scroll();
    };

    const addTyping = () => {
      const node = document.createElement("div");
      node.className = "flex items-start gap-2.5";
      node.setAttribute("data-chat-typing", "");
      node.innerHTML = `
        <span class="mt-0.5 grid h-7 w-7 shrink-0 place-items-center rounded-full bg-gradient-to-br from-lavender-500 to-sky-400 text-white shadow-sm">
          <i data-lucide="sparkles" class="h-3.5 w-3.5"></i>
        </span>
        <div class="chat-bubble-ai flex items-center gap-1">
          <span class="h-1.5 w-1.5 rounded-full bg-lavender-400 animate-typing"></span>
          <span class="h-1.5 w-1.5 rounded-full bg-lavender-400 animate-typing" style="animation-delay:.15s"></span>
          <span class="h-1.5 w-1.5 rounded-full bg-lavender-400 animate-typing" style="animation-delay:.3s"></span>
        </div>`;
      stream.appendChild(node);
      renderIcons();
      scroll();
      return node;
    };

    const send = () => {
      const value = input.value.trim();
      if (!value) return;
      if (!started) {
        welcome?.classList.add("hidden");
        started = true;
      }
      addMessage("user", value);
      input.value = "";
      input.style.height = "auto";
      const typing = addTyping();
      setTimeout(() => {
        typing.remove();
        addMessage("assistant", respond(value));
      }, 950);
    };

    form.addEventListener("submit", (event) => {
      event.preventDefault();
      send();
    });

    input.addEventListener("keydown", (event) => {
      if (event.key === "Enter" && !event.shiftKey) {
        event.preventDefault();
        send();
      }
    });

    input.addEventListener("input", () => {
      input.style.height = "auto";
      input.style.height = `${Math.min(input.scrollHeight, 150)}px`;
    });

    $$("[data-suggestion]").forEach((button) => {
      button.addEventListener("click", () => {
        input.value = button.dataset.suggestion || "";
        input.focus();
        input.dispatchEvent(new Event("input"));
      });
    });
  }

  /* ---------------------------------------------------------------------
     Boot
     --------------------------------------------------------------------- */
  function boot() {
    renderIcons();
    flushServerMessages();
    initSidebar();
    initPublicMenu();
    initDropdowns();
    initPasswordToggles();
    initStrengthMeters();
    initDemoFill();
    initDemoToastLinks();
    initNewsletter();
    initSiteNav();
    initSearchShortcut();
    initToolFilters();
    initOptionChips();
    initCharacterCounts();
    initUploads();
    initGenerateButtons();
    initCopyButtons();
    initWorkspaceExtras();
    initHistory();
    initSettingsTabs();
    initBioCounter();
    initAvatarPreview();
    initChat();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", boot);
  } else {
    boot();
  }
})();
