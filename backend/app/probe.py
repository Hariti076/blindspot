"""Read a live page into the probe dict the detectors already understand."""

PROBE_JS = r"""
() => {
  const parse = (value) => {
    const text = String(value || "").trim();
    const match = text.match(/^rgba?\(\s*([\d.]+)[ ,]+([\d.]+)[ ,]+([\d.]+)(?:\s*[,/]\s*([\d.]+))?\s*\)$/);
    if (!match) return null;
    return { r: Math.round(+match[1]), g: Math.round(+match[2]), b: Math.round(+match[3]), a: match[4] === undefined ? 1 : +match[4] };
  };
  const shown = (el) => {
    const style = getComputedStyle(el);
    if (style.display === "none" || style.visibility === "hidden") return false;
    const rect = el.getBoundingClientRect();
    return rect.width > 0.5 && rect.height > 0.5;
  };
  const box = (el) => {
    const rect = el.getBoundingClientRect();
    const w = window.innerWidth || 1;
    const h = window.innerHeight || 1;
    return { x: rect.left / w, y: rect.top / h, w: rect.width / w, h: rect.height / h };
  };
  const background = (el) => {
    for (let node = el; node; node = node.parentElement) {
      const color = parse(getComputedStyle(node).backgroundColor);
      if (color && color.a > 0.9) return [color.r, color.g, color.b];
    }
    return [255, 255, 255];
  };
  const markOf = (el) => {
    const existing = el.getAttribute("data-blindspot");
    if (existing) return existing;
    const id = "n" + (document.querySelectorAll("[data-blindspot]").length + 1);
    el.setAttribute("data-blindspot", id);
    return id;
  };
  const nodes = [];
  const seen = new Set();
  for (const el of document.querySelectorAll("h1,h2,h3,p,a,button,li,label,span,td,th,input")) {
    if (!shown(el) || seen.has(el)) continue;
    seen.add(el);
    const style = getComputedStyle(el);
    const fg = parse(style.color);
    const text = (el.innerText || el.getAttribute("placeholder") || "").replace(/\s+/g, " ").trim().slice(0, 80);
    if (!text || !fg) continue;
    nodes.push({
      mark: markOf(el),
      text,
      fg: [fg.r, fg.g, fg.b],
      bg: background(el),
      font_size: parseFloat(style.fontSize) || 16,
      font_weight: parseInt(style.fontWeight, 10) || 400,
      scroll_w: el.scrollWidth,
      client_w: el.clientWidth,
      scroll_h: el.scrollHeight,
      client_h: el.clientHeight,
      box: box(el)
    });
    if (nodes.length >= 180) break;
  }
  const controls = [];
  for (const el of document.querySelectorAll("button, a, input, select, textarea, [role='button']")) {
    if (!shown(el)) continue;
    const rect = el.getBoundingClientRect();
    controls.push({
      mark: markOf(el),
      text: (el.innerText || el.getAttribute("aria-label") || el.getAttribute("placeholder") || el.tagName).replace(/\s+/g, " ").trim().slice(0, 40),
      w: rect.width,
      h: rect.height,
      box: box(el)
    });
  }
  const groups = [];
  for (const parent of document.querySelectorAll("body *")) {
    const kids = [...parent.children].filter(shown).slice(0, 8);
    if (kids.length < 3) continue;
    const tops = kids.map((el) => el.getBoundingClientRect().top);
    const spread = Math.max(...tops) - Math.min(...tops);
    if (spread > 12) continue;
    groups.push({
      name: parent.className || parent.tagName,
      mode: "edge",
      items: kids.map((el) => {
        const rect = el.getBoundingClientRect();
        return {
          mark: markOf(el),
          text: (el.innerText || "").replace(/\s+/g, " ").trim().slice(0, 32),
          left: rect.left,
          inset: rect.left - parent.getBoundingClientRect().left,
          box: box(el)
        };
      })
    });
    if (groups.length >= 12) break;
  }
  const images = [...document.querySelectorAll("img")].filter(shown).map((el) => ({
    mark: markOf(el),
    src: el.currentSrc || el.getAttribute("src") || "",
    alt: el.hasAttribute("alt") ? el.getAttribute("alt") : null,
    box: box(el)
  }));
  const fields = [...document.querySelectorAll("input, textarea, select")].filter((el) => shown(el) && el.type !== "hidden").map((el) => {
    const id = el.id;
    const labelled = Boolean(
      (id && document.querySelector(`label[for="${CSS.escape(id)}"]`)) ||
      el.getAttribute("aria-label") ||
      el.getAttribute("aria-labelledby") ||
      el.closest("label")
    );
    return { mark: markOf(el), name: el.getAttribute("name") || el.type || "field", labelled, box: box(el) };
  });
  return { nodes, controls, groups, images, fields, width: window.innerWidth, height: window.innerHeight };
}
"""
