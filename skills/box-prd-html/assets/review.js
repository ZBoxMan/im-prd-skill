/* Load this as a classic script. Product behavior can subscribe before initialization. */
(() => {
  "use strict";

  const root = document.documentElement;
  const pages = new Map();
  const screens = new Map();
  const states = new Map();
  let featurePages = [];
  let phone, conditions, featureSelect, firstPage, firstScreen, active;
  let initializing = true;

  function slug(page) {
    return page.id.startsWith("rules-") ? page.id.slice(6) : "";
  }

  function startScreen(page) {
    return screens.get(page.dataset.start) ||
      [...screens.values()].find(screen => screen.dataset.feature === slug(page)) || firstScreen;
  }

  function pageFor(screen) {
    return pages.get("rules-" + screen.dataset.feature) || firstPage;
  }

  function forPage(page) {
    const source = page.id === "overview" && !page.dataset.start ? firstPage : page;
    return { page, screen: startScreen(source), state: null, pane: "spec" };
  }

  function forScreen(screen, state = null) {
    return { page: pageFor(screen), screen, state, pane: "prototype" };
  }

  function decode(value) {
    try { return decodeURIComponent(value); }
    catch { return value; }
  }

  function fromHash(hash) {
    const id = decode(hash.replace(/^#/, ""));
    if (!id) return forPage(pages.get("overview") || firstPage);
    if (pages.has(id)) return forPage(pages.get(id));
    if (states.has(id)) return { ...states.get(id) };

    const target = document.getElementById(id);
    if (target) {
      const screen = target.closest(".phone > [data-screen]");
      if (screen && screens.has(screen.dataset.screen)) return { ...forScreen(screen), target };
      const page = target.closest(".doc-page");
      if (page && pages.has(page.id)) {
        const view = active && active.page === page ? { ...active } : forPage(page);
        return { ...view, pane: "spec", target };
      }
      const panel = target.closest(".preview-panel, .doc-panel");
      if (panel) {
        const view = active || forPage(pages.get("overview") || firstPage);
        return { ...view, pane: panel.matches(".doc-panel") ? "spec" : "prototype", target };
      }
    }

    // Existing numbered links address features in document order, starting at one.
    const params = new URLSearchParams(hash.replace(/^#/, ""));
    const docNumber = /^doc(\d+)$/.exec(id);
    const index = docNumber ? Number(docNumber[1]) : Number(params.get("p")) - 1;
    const page = featurePages[index];
    if (page) {
      const branch = states.get("state-" + slug(page) + "/" + params.get("b"));
      return branch ? { ...branch } : forPage(page);
    }
    return null;
  }

  function condition(key) {
    if (!conditions) return undefined;
    const fields = [...conditions.querySelectorAll("[data-condition]")]
      .filter(field => field.dataset.condition === key);
    const current = fields.find(field => !field.closest("[data-for][hidden]")) || fields[0];
    return current?.value;
  }

  function filterConditions(screen) {
    if (!conditions) return;
    for (const item of conditions.querySelectorAll("[data-for]")) {
      const names = item.dataset.for.trim().split(/\s+/);
      item.hidden = !names.includes(screen) && !names.includes("*");
    }
    const entries = [...conditions.querySelectorAll("[data-for], [data-condition]")];
    conditions.hidden = !entries.some(item => !item.closest("[data-for][hidden]"));
  }

  function sizeFrame() {
    if (!phone.offsetWidth) return;
    const panel = phone.closest(".preview-panel");
    const top = phone.getBoundingClientRect().top - panel.getBoundingClientRect().top + panel.scrollTop;
    phone.style.setProperty("--prd-fit-height", Math.max(0, panel.clientHeight - top - 16) + "px");
    const logical = Number(getComputedStyle(phone).getPropertyValue("--phone-width")) || 390;
    phone.style.setProperty("--prd-frame-scale", String(phone.getBoundingClientRect().width / logical));
    if (!conditions || conditions.parentElement !== phone.parentElement) return;
    const stacked = getComputedStyle(phone.parentElement).flexDirection === "column";
    // Keep keyboard and reading order aligned when the condition controls move above the frame.
    if (stacked === (conditions.nextElementSibling === phone)) return;
    const focus = conditions.contains(document.activeElement) ? document.activeElement : null;
    if (stacked) phone.before(conditions);
    else phone.after(conditions);
    focus?.focus({ preventScroll: true });
  }

  function setPane(pane) {
    root.dataset.reviewPane = pane;
    for (const button of document.querySelectorAll(".mast [data-pane]")) {
      button.setAttribute("aria-pressed", String(button.dataset.pane === pane));
    }
  }

  function selectPage(value) {
    const key = value.replace(/^#/, "");
    return pages.get(key) || pages.get("rules-" + key);
  }

  function takeFocus(node, scroll) {
    if (!node) return;
    if (!node.matches("a[href], button, select, input, textarea, summary, [tabindex]")) {
      node.tabIndex = -1;
    }
    node.focus({ preventScroll: true });
    if (scroll) node.scrollIntoView({ block: "nearest" });
  }

  function render(view, { focus = false, replay = false, source = "link" } = {}) {
    const previous = active;
    active = view;
    for (const page of pages.values()) page.hidden = page !== view.page;
    for (const screen of screens.values()) screen.hidden = screen !== view.screen;
    setPane(view.pane);
    sizeFrame();
    if (featureSelect) {
      const option = [...featureSelect.options].find(item => selectPage(item.value) === view.page);
      featureSelect.selectedIndex = option?.index ?? -1;
    }
    filterConditions(view.screen.dataset.screen);
    for (const link of document.querySelectorAll(".doc-page a[data-state-screen]")) {
      const item = states.get(decode(link.hash.slice(1)));
      if (item && item.page === view.page && item.state === view.state) {
        link.setAttribute("aria-current", "location");
      } else {
        link.removeAttribute("aria-current");
      }
    }
    if (previous?.page !== view.page) view.page.closest(".doc-panel").scrollTop = 0;
    if (previous?.screen !== view.screen) {
      view.screen.scrollTop = 0;
      phone.closest(".preview-panel").scrollTop = 0;
    }
    if (replay || previous?.screen !== view.screen || previous?.state !== view.state) {
      const snapshot = source === "initial" || source === "history" ? history.state?.prdReview?.snapshot : undefined;
      document.dispatchEvent(new CustomEvent("prd:show", { detail: {
        screen: view.screen.dataset.screen, feature: view.screen.dataset.feature, state: view.state,
        source, snapshot
      } }));
    }
    if (active !== view) return;
    if (view.target) {
      if (focus) takeFocus(view.target, false);
      view.target.scrollIntoView({ block: "start" });
    } else if (focus) {
      const area = view.pane === "prototype" ? view.screen : view.page;
      const heading = area.querySelector("h1, h2, h3, h4") || area;
      takeFocus(heading, view.pane === "spec" || heading !== area);
    }
  }

  function save(view, hash, replace, sameProductAnchor = false) {
    const record = {
      hash, page: view.page.id, screen: view.screen.dataset.screen,
      state: view.state, pane: view.pane
    };
    const previous = history.state?.prdReview;
    if (previous && "snapshot" in previous && (sameProductAnchor || (replace && previous.hash === hash))) {
      record.snapshot = previous.snapshot;
    }
    const data = { ...history.state, prdReview: record };
    if (replace) history.replaceState(data, "");
    else history.pushState(data, "", hash);
  }

  // Store a structured-cloneable product snapshot on this entry only. A fresh
  // deep link has no snapshot and can initialize its documented example state.
  function remember(value) {
    const entry = history.state?.prdReview;
    if (!active || !entry || entry.hash !== location.hash) return false;
    history.replaceState({ ...history.state, prdReview: { ...entry, snapshot: value } }, "");
    return true;
  }

  function visit(view, hash, options) {
    const sameProduct = active?.screen === view.screen && active?.state === view.state;
    const same = hash === location.hash && active?.page === view.page && sameProduct;
    // A local reference only changes reading position within the current product
    // screen. Its history entry must retain the draft already shown on that screen.
    save(view, hash, same, Boolean(view.target) && sameProduct);
    render(view, options);
  }

  function show(name, options = {}) {
    const screen = screens.get(name);
    if (!screen) return false;
    const key = options?.state || null;
    const view = forScreen(screen, key);
    const stateId = "state-" + screen.dataset.feature + "/" + key;
    if (key && states.get(stateId)?.screen !== screen) return false;
    const hash = "#" + (key ? stateId : view.page.id);
    const moveFocus = active?.screen !== screen || !phone.contains(document.activeElement);
    visit(view, hash, { focus: moveFocus, replay: true, source: "action" });
    return true;
  }

  function restore(source = "initial") {
    let view = fromHash(location.hash) || forPage(pages.get("overview") || firstPage);
    const saved = history.state?.prdReview;
    if (saved?.hash === location.hash && pages.has(saved.page) && screens.has(saved.screen)) {
      view = {
        ...view, page: pages.get(saved.page), screen: screens.get(saved.screen),
        state: saved.state, pane: saved.pane === "prototype" ? "prototype" : "spec"
      };
    } else if (source === "history") {
      source = "link";
    }
    save(view, location.hash, true);
    render(view, { focus: source !== "initial", replay: true, source });
  }

  function reset() {
    for (const field of conditions?.querySelectorAll("select[data-condition]") || []) {
      const option = [...field.options].find(item => item.defaultSelected) || field.options[0];
      field.selectedIndex = option?.index ?? -1;
    }
    document.dispatchEvent(new CustomEvent("prd:reset"));
    show(startScreen(firstPage).dataset.screen);
  }

  function onClick(event) {
    if (event.defaultPrevented || event.button !== 0 || event.altKey || event.ctrlKey ||
        event.metaKey || event.shiftKey || !(event.target instanceof Element)) return;
    const control = event.target.closest("[data-pane], [data-to], [data-reset], a[href^='#']");
    if (!control || control.hasAttribute("download") ||
        (control.target && control.target.toLowerCase() !== "_self")) return;
    if (control.matches(".mast [data-pane]")) {
      const pane = control.dataset.pane;
      if (pane !== "prototype" && pane !== "spec") return;
      event.preventDefault();
      active = { ...active, pane };
      setPane(pane);
      sizeFrame();
      save(active, location.hash, true);
    } else if (control.matches("[data-reset]")) {
      event.preventDefault();
      reset();
    } else if (control.matches("[data-to]")) {
      if (show(control.dataset.to)) event.preventDefault();
    } else if (control.hash) {
      const view = fromHash(control.hash);
      if (!view) return;
      event.preventDefault();
      visit(view, control.hash, { focus: true, replay: !!view.state && !view.target });
    }
  }

  function initialize() {
    if (!initializing) return;
    initializing = false;
    phone = document.querySelector(".stage .phone");
    if (!phone) return;
    for (const page of document.querySelectorAll(".doc-panel .doc-page[id]")) pages.set(page.id, page);
    for (const screen of phone.querySelectorAll(":scope > .screen[data-screen][data-feature]")) {
      screens.set(screen.dataset.screen, screen);
    }
    featurePages = [...pages.values()].filter(page => slug(page));
    firstPage = featurePages[0] || pages.values().next().value;
    firstScreen = screens.values().next().value;
    if (!firstPage || !firstScreen) return;
    for (const page of featurePages) {
      const prefix = "state-" + slug(page) + "/";
      for (const link of page.querySelectorAll("a[href^='#state-'][data-state-screen]")) {
        const id = decode(link.hash.slice(1));
        const screen = screens.get(link.dataset.stateScreen);
        if (id.startsWith(prefix) && id.length > prefix.length && screen?.dataset.feature === slug(page)) {
          states.set(id, forScreen(screen, id.slice(prefix.length)));
        }
      }
    }
    conditions = phone.closest(".stage").querySelector(".conditions");
    featureSelect = document.querySelector(".doc-nav [data-feature-select]");
    featureSelect?.addEventListener("change", () => {
      const page = selectPage(featureSelect.value);
      if (page) visit(forPage(page), "#" + page.id);
    });
    document.addEventListener("click", onClick);
    // A fragment traversal can fire both events. The saved view also distinguishes
    // two product screens that share the same feature and address.
    window.addEventListener("popstate", () => restore("history"));
    window.addEventListener("hashchange", () => {
      if (history.state?.prdReview?.hash !== location.hash) restore("link");
    });
    root.setAttribute("data-prd-interactive", "");
    restore();
    if ("ResizeObserver" in window) {
      const observer = new ResizeObserver(sizeFrame);
      observer.observe(phone);
      observer.observe(phone.parentElement);
    } else {
      window.addEventListener("resize", sizeFrame);
    }
  }

  window.PRD = { show, condition, remember };
  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", initialize, { once: true });
  } else {
    setTimeout(initialize, 0);
  }
})();
