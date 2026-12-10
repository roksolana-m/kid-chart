/*
 * Навігатор репо Kid Chart.
 *
 * Підключення (одна строка в <head> кожної HTML-сторінки):
 *   <script src="../_nav/nav.js" data-root="../" defer></script>
 * data-root — шлях від сторінки до кореня репо ("./" для кореня).
 *
 * Скрипт сам підтягує _nav/nav.css і _nav/tree.js, будує меню
 * зліва і позначає поточну сторінку. Працює з file:// і з GitHub Pages.
 */
(function () {
  "use strict";

  var me = document.currentScript;
  var root = (me && me.getAttribute("data-root")) || "./";
  if (root.slice(-1) !== "/") root += "/";

  function rootUrl(path) {
    return new URL(root + path, document.baseURI).href;
  }

  // Нормалізація для порівняння: без query/hash, ".../index.html" == ".../"
  function norm(href) {
    var u = new URL(href, document.baseURI);
    var p = u.pathname.replace(/index\.html?$/i, "");
    return u.protocol + "//" + u.host + p;
  }

  function loadCss() {
    var link = document.createElement("link");
    link.rel = "stylesheet";
    link.href = rootUrl("_nav/nav.css");
    document.head.appendChild(link);
  }

  function loadTree(done) {
    if (window.KC_NAV_TREE) return done();
    var s = document.createElement("script");
    s.src = rootUrl("_nav/tree.js");
    s.onload = done;
    s.onerror = function () {
      console.warn("[nav] не вдалося завантажити _nav/tree.js");
      window.KC_NAV_TREE = [];
      done();
    };
    document.head.appendChild(s);
  }

  var current = norm(location.href);

  function buildList(nodes, depth) {
    var ul = document.createElement("ul");
    ul.className = "kcnav-list";
    nodes.forEach(function (node) {
      var li = document.createElement("li");
      var hasKids = node.children && node.children.length;

      if (node.href) {
        var a = document.createElement("a");
        a.href = rootUrl(node.href);
        a.textContent = node.title;
        a.className = "kcnav-link";
        if (norm(a.href) === current) {
          a.setAttribute("aria-current", "page");
          li.classList.add("is-current");
        }
        li.appendChild(a);
      } else {
        var b = document.createElement("div");
        b.className = "kcnav-branch";
        b.textContent = node.title;
        li.appendChild(b);
      }

      if (hasKids) {
        var sub = buildList(node.children, depth + 1);
        sub.classList.add(node.href ? "kcnav-sub" : "kcnav-branch-list");
        li.appendChild(sub);
      }
      ul.appendChild(li);
    });
    return ul;
  }

  function render() {
    var nav = document.createElement("nav");
    nav.className = "kcnav";
    nav.setAttribute("aria-label", "Навігатор репо");

    var head = document.createElement("div");
    head.className = "kcnav-head";
    var home = document.createElement("a");
    home.href = rootUrl("index.html");
    home.textContent = "kid-chart";
    home.className = "kcnav-home";
    head.appendChild(home);
    nav.appendChild(head);

    nav.appendChild(buildList(window.KC_NAV_TREE || [], 0));

    var toggle = document.createElement("button");
    toggle.type = "button";
    toggle.className = "kcnav-toggle";
    toggle.setAttribute("aria-label", "Показати або сховати навігатор");
    toggle.textContent = "☰";
    toggle.addEventListener("click", function () {
      document.documentElement.classList.toggle("kcnav-open");
    });

    document.body.insertBefore(nav, document.body.firstChild);
    document.body.appendChild(toggle);
    document.documentElement.classList.add("kcnav-ready");
  }

  loadCss();
  function start() { loadTree(render); }
  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", start);
  } else {
    start();
  }
})();
