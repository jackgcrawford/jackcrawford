(() => {
  "use strict";

  const siteHosts = new Set([
    window.location.hostname,
    "jackcrawford.net",
    "www.jackcrawford.net"
  ]);

  const original = new WeakMap();

  function restoreIfManaged(link) {
    const attrs = original.get(link);
    if (!attrs) return;
    for (const name of ["target", "rel"]) {
      if (attrs[name] === null) link.removeAttribute(name);
      else link.setAttribute(name, attrs[name]);
    }
    original.delete(link);
  }

  function updateLink(link) {
    const href = link.getAttribute("href");
    if (!href || link.hasAttribute("download")) return restoreIfManaged(link);

    let destination;
    try {
      destination = new URL(href, document.baseURI);
    } catch {
      return restoreIfManaged(link);
    }

    const isWebLink = destination.protocol === "https:" || destination.protocol === "http:";
    if (!isWebLink || siteHosts.has(destination.hostname)) return restoreIfManaged(link);

    if (!original.has(link)) {
      original.set(link, {
        target: link.getAttribute("target"),
        rel: link.getAttribute("rel")
      });
    }

    link.setAttribute("target", "_blank");
    link.relList.remove("opener");
    link.relList.add("noopener");
  }

  function updateLinksIn(node) {
    if (node.nodeType !== 1) return;
    if (node.matches("a[href]")) updateLink(node);
    node.querySelectorAll("a[href]").forEach(updateLink);
  }

  updateLinksIn(document.documentElement);

  // Also handle links inserted by site widgets after the page has loaded.
  const observer = new MutationObserver((changes) => {
    changes.forEach((change) => {
      if (change.type === "attributes") {
        if (change.target.matches("a")) updateLink(change.target);
      } else {
        change.addedNodes.forEach(updateLinksIn);
      }
    });
  });
  observer.observe(document.documentElement, {
    subtree: true,
    childList: true,
    attributes: true,
    attributeFilter: ["href", "download"]
  });
})();
