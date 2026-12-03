// Evaluate this function on the active Favorites grid, one rendered batch at a time.
(panel) => {
  const hosts = new Set(["xiaohongshu.com", "www.xiaohongshu.com", "rednote.com", "www.rednote.com"]);
  const notePath = /^\/(?:explore|discovery\/item|search_result|user\/profile\/[a-f\d]{24})\/([a-f\d]{24})\/?$/i;
  const cardSelector = ".note-item, .note-card, [data-note-id], article";
  const videoBadge = [
    "video", ".play-icon", ".player-icon", ".video-icon",
    '[aria-label="视频"]', '[aria-label="video" i]', '[aria-label="播放视频"]', '[aria-label="play video" i]',
  ].join(", ");
  const imageBadge = '[aria-label="图文"], [aria-label="image-text" i]';
  const notes = new Map();

  function isRendered(element) {
    return element.getClientRects().length > 0 &&
      element.ownerDocument.defaultView.getComputedStyle(element).visibility === "visible";
  }

  function text(element) {
    return (element.innerText || "").replace(/\s+/g, " ").trim();
  }

  function firstText(container, selector) {
    for (const element of container.querySelectorAll(selector)) {
      if (!isRendered(element)) continue;
      const value = text(element);
      if (value) return value;
    }
    return "";
  }

  function noteId(anchor) {
    try {
      const url = new URL(anchor.getAttribute("href"), anchor.ownerDocument.baseURI);
      if (url.protocol === "https:" && hosts.has(url.hostname) && !url.port && !url.username && !url.password) {
        return url.pathname.match(notePath)?.[1].toLowerCase();
      }
    } catch {
      // A malformed link cannot identify a saved note.
    }
    return undefined;
  }

  function noteType(card) {
    const declaredType = card.getAttribute("data-note-type")?.toLowerCase();
    if (["video", "视频"].includes(declaredType) || [...card.querySelectorAll(videoBadge)].some(isRendered)) {
      return "video";
    }
    if (["normal", "image", "image_text", "image-text", "图文"].includes(declaredType) ||
        [...card.querySelectorAll(imageBadge)].some(isRendered)) {
      return "image_text";
    }
    return "unknown";
  }

  for (const anchor of panel.querySelectorAll("a[href]")) {
    const id = noteId(anchor);
    if (!id || anchor.closest('[hidden], [aria-hidden="true"]') || !isRendered(anchor)) continue;

    const wrapper = anchor.closest(cardSelector);
    const card = wrapper && panel.contains(wrapper) ? wrapper : anchor;
    const previous = notes.get(id);
    const title = firstText(card, ".title, .note-title, [data-note-title]") ||
      previous?.title || text(anchor);
    const author = firstText(card, ".author .name, .author-wrapper .name, .author-name, [data-note-author]") ||
      firstText(card, ".author");
    const currentType = noteType(card);
    let type = previous?.note_type || "unknown";
    if (currentType === "video" || type === "unknown") type = currentType;
    notes.set(id, {
      note_id: id,
      source_url: `https://www.xiaohongshu.com/explore/${id}`,
      title,
      author: author || previous?.author || "",
      note_type: type,
    });
  }

  return [...notes.values()];
}
