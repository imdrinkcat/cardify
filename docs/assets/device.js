// Interactive CardputerZero mock-up: keys 3/9 switch tabs, 4-8 press buttons.
(function () {
  var cfg = window.CARDIFY;
  if (!cfg) return;
  var tabs = cfg.tabs;
  var img = document.getElementById("screen-img");
  var nameEl = document.getElementById("tab-name");
  var capEl = document.getElementById("tab-caption");
  var i = 0;
  var paused = false;

  // preload
  tabs.forEach(function (t) { new Image().src = t.img; });
  new Image().src = cfg.paused;

  function show() {
    var t = tabs[i];
    var src = i === 0 && paused ? cfg.paused : t.img;
    if (img.getAttribute("src") === src) return;
    img.classList.add("fade");
    setTimeout(function () {
      img.src = src;
      img.alt = t.name;
      img.classList.remove("fade");
    }, 120);
    nameEl.textContent = t.name;
    capEl.textContent = t.caption;
  }

  function press(k) {
    var el = document.querySelector('.key[data-key="' + k + '"]');
    if (el) {
      el.classList.add("down");
      setTimeout(function () { el.classList.remove("down"); }, 140);
    }
    if (k === "3") { i = (i - 1 + tabs.length) % tabs.length; show(); }
    else if (k === "9") { i = (i + 1) % tabs.length; show(); }
    else if (k === "5" && i === 0) { paused = !paused; show(); }
    else if (k === "8" && i === 0) { i = 2; show(); } // Player: 8 = Queue
  }

  document.querySelectorAll(".key").forEach(function (el) {
    el.addEventListener("click", function () { press(el.dataset.key); });
  });
  document.addEventListener("keydown", function (e) {
    if (e.metaKey || e.ctrlKey || e.altKey) return;
    var map = { ArrowLeft: "3", ArrowRight: "9" };
    var k = map[e.key] || e.key;
    if (/^[3-9]$/.test(k)) { press(k); if (map[e.key]) e.preventDefault(); }
  });

  // copy buttons
  document.querySelectorAll(".code").forEach(function (box) {
    var btn = box.querySelector(".copy");
    if (!btn) return;
    btn.addEventListener("click", function () {
      var text = box.querySelector("pre").innerText.split("\n")
        .filter(function (l) { return l.trim() && l.trim()[0] !== "#"; }).join("\n");
      navigator.clipboard.writeText(text).then(function () {
        var old = btn.textContent;
        btn.textContent = btn.dataset.done || "Copied";
        btn.classList.add("ok");
        setTimeout(function () { btn.textContent = old; btn.classList.remove("ok"); }, 1400);
      });
    });
  });
})();
