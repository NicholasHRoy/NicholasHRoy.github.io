// Policy Publications Feed: filter by kind of work, and a timeline that follows the scroll.
(function () {
  var section = document.getElementById("feed");
  if (!section) return;
  var head = section.querySelector(".feed-head");
  var rail = section.querySelector(".timeline");
  var tabs = section.querySelectorAll(".tab");
  var years = Array.prototype.slice.call(section.querySelectorAll(".year"));
  var entries = Array.prototype.slice.call(section.querySelectorAll(".entry")); // newest first
  var stops = rail.querySelectorAll("button");
  var points = rail.querySelectorAll(".pt");
  var root = document.documentElement;

  // How far below the top of the window the list starts, under the two pinned bars.
  function pinned() {
    return head.getBoundingClientRect().top + head.offsetHeight;
  }
  var bio = document.querySelector(".bio"), top = document.querySelector(".top");
  function measure() {
    root.style.setProperty("--head-h", head.offsetHeight + "px");
    // A biography taller than the window pins by its bottom edge, so all of it can be reached
    // by scrolling the page.
    var under = top.offsetHeight + 24, room = window.innerHeight - bio.offsetHeight - 16;
    root.style.setProperty("--bio-top", Math.min(under, room) + "px");
  }
  function shown() {
    return entries.filter(function (item) { return !item.hidden; });
  }

  var nowT = 0; // where the list is now, as a fraction of the timeline
  // Move the bar to the date of the item at the top of the list, and mark its year.
  function mark() {
    var line = pinned() + 4, list = shown(), current = list[0];
    for (var i = 0; i < list.length; i++) {
      if (list[i].getBoundingClientRect().bottom > line) { current = list[i]; break; }
      current = list[i];
    }
    if (!current) return;
    nowT = parseFloat(current.dataset.t) || 0;
    rail.style.setProperty("--now", current.dataset.t);
    var year = current.closest(".year").dataset.year;
    stops.forEach(function (b) {
      if (b.dataset.year === year) b.setAttribute("aria-current", "true");
      else b.removeAttribute("aria-current");
    });
  }

  // Lay the timeline out for the items now showing: one slot for each year label and one for
  // each item under it, evenly spaced from top to bottom. points[i] is the dot of entries[i].
  function layout() {
    var list = shown(), seen = {}, nYears = 0;
    list.forEach(function (item) {
      var y = item.closest(".year").dataset.year;
      if (!seen[y]) { seen[y] = true; nYears++; }
    });
    var gaps = Array.prototype.slice.call(rail.querySelectorAll(".gap")); // the ellipsis beside a note
    var slots = list.length + nYears + gaps.length, k = 0, year = null;
    // An ellipsis sits after the last item of its year or later, before anything older.
    function placeGaps(before) {
      gaps = gaps.filter(function (g) {
        if (before !== null && Number(before) >= Number(g.dataset.year)) return true;
        g.style.setProperty("--t", (k + 0.5) / slots);
        k++;
        return false;
      });
    }
    stops.forEach(function (b) { b.hidden = !seen[b.dataset.year]; });
    entries.forEach(function (item, i) {
      points[i].hidden = item.hidden;
      if (item.hidden) return;
      var y = item.closest(".year").dataset.year;
      if (y !== year) {
        placeGaps(y);
        year = y;
        rail.querySelector('button[data-year="' + y + '"]').style.setProperty("--t", k / slots);
        k++;
      }
      var t = (k + 0.5) / slots;
      item.dataset.t = t;
      points[i].style.setProperty("--t", t);
      k++;
    });
    placeGaps(null);
  }

  function goTo(item, smooth) {
    // Measure from where the heading sits once it is pinned. Before that (a phone at the top of
    // the page, with the biography above the feed) its present position would land far too high.
    var under = (parseFloat(getComputedStyle(head).top) || 0) + head.offsetHeight;
    var y = item.getBoundingClientRect().top + window.scrollY - under - 14;
    window.scrollTo({ top: Math.max(0, y), behavior: smooth ? "auto" : "instant" });
  }

  // A point on the timeline is a date: go to the first item published on or before it.
  function scrub(clientY, smooth) {
    var r = rail.getBoundingClientRect();
    seek((clientY - r.top) / r.height, smooth);
  }
  function seek(t, smooth) {
    var list = shown();
    if (!list.length) return;
    t = Math.min(1, Math.max(0, t));
    var target = list[list.length - 1];
    for (var i = 0; i < list.length; i++) {
      if (parseFloat(list[i].dataset.t) >= t - 0.5 / (list.length + 6)) { target = list[i]; break; }
    }
    goTo(target, smooth);
  }

  function show(type) {
    tabs.forEach(function (t) {
      t.setAttribute("aria-pressed", String(t.dataset.filter === type));
    });
    years.forEach(function (y) {
      var any = false;
      y.querySelectorAll(".entry").forEach(function (item) {
        var on = type === "all" || item.dataset.type === type;
        item.hidden = !on;
        if (on) any = true;
      });
      y.hidden = !any;
    });
    layout();
    mark();
  }

  tabs.forEach(function (t) {
    t.addEventListener("click", function () { show(t.dataset.filter); });
  });

  // Keyboard and assistive tech: a year button jumps to the start of that year.
  stops.forEach(function (b) {
    b.addEventListener("click", function (ev) {
      if (ev.detail !== 0) return;
      var first = document.querySelector("#y" + b.dataset.year + " .entry:not([hidden])");
      if (first) goTo(first, true);
    });
  });

  // Pointer and touch: tap a spot to jump there. Sliding moves through the list from where it
  // is now, by the distance the finger travels, so putting a thumb down never jumps the page.
  var drag = null;
  rail.addEventListener("pointerdown", function (ev) {
    drag = { y: ev.clientY, t: nowT, h: rail.getBoundingClientRect().height, moved: false };
    try { rail.setPointerCapture(ev.pointerId); } catch (e) {}
  });
  rail.addEventListener("pointermove", function (ev) {
    if (!drag) return;
    if (Math.abs(ev.clientY - drag.y) > 5) drag.moved = true;
    if (drag.moved) seek(drag.t + (ev.clientY - drag.y) / drag.h, false);
  });
  rail.addEventListener("pointerup", function (ev) {
    if (drag && !drag.moved) scrub(ev.clientY, true);
    drag = null;
  });
  rail.addEventListener("pointercancel", function () { drag = null; });

  var waiting = false;
  window.addEventListener("scroll", function () {
    if (waiting) return;
    waiting = true;
    requestAnimationFrame(function () { waiting = false; mark(); });
  }, { passive: true });
  window.addEventListener("resize", function () { measure(); mark(); });
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(function () { measure(); mark(); });
  measure();
  mark();
})();
