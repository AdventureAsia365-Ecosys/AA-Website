// Adventure Asia Partner site: the interactive parts of Mockup D (approved by the tech lead on 29/11/2026, S298).
// Loaded as an ES module file (script-src 'self'): no inline script, no eval, no network call, no storage, no cookie.
// Inline styles are never written as style="" (refused by style-src 'self'): classes, or the CSSOM (el.style.*),
// which the CSP allows. Sample data in the product demos is invented and labelled "Sample data" on the page.
var root = document.documentElement;
var reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
function $(s, r){ return (r || document).querySelector(s); }
function $$(s, r){ return Array.prototype.slice.call((r || document).querySelectorAll(s)); }
function fmt(n){ var r = Math.round(n * 100) / 100; return r.toLocaleString("en-US", { minimumFractionDigits: (r % 1) ? 2 : 0, maximumFractionDigits: 2 }); }
function restart(el, cls){ el.classList.remove(cls); void el.offsetWidth; el.classList.add(cls); }
function esc(s){ return String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;"); }
var CHECK = '<svg viewBox="0 0 12 12" aria-hidden="true"><path d="M2.5 6.2 5 8.5l4.5-5" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>';
var ARROW = '<svg viewBox="0 0 12 12" aria-hidden="true"><path d="M2 6h7M6.5 3 9.5 6l-3 3" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/></svg>';

/* ── Scenes (small illustrations inside the sample UIs, brand tints only) ── */
function scene(k){
  var s = '<svg viewBox="0 0 320 150" preserveAspectRatio="xMidYMid slice" aria-hidden="true"><rect class="sc-sky" width="320" height="150"/><circle class="sc-sun" cx="238" cy="52" r="24"/>';
  if (k === "vn") s += '<path class="sc-far" d="M0 116C10 72 18 46 34 46s20 40 26 70c6-42 14-64 30-64s22 36 26 64h18c6-30 14-48 28-48s20 26 24 48c8-44 18-72 34-72s24 42 30 72c6-26 14-40 26-40s18 18 22 40h22v34H0Z"/><path class="sc-mid" d="M40 120c6-34 12-54 24-54s18 28 22 54Zm152 0c8-42 16-62 28-62s20 34 24 62Z"/><rect class="sc-water" y="114" width="320" height="36"/><path class="sc-ink" d="M116 130q16 8 46 6l14-9q-32 5-60 3Z"/><path class="sc-gold" d="M138 128l7-24 15 22Z"/>';
  else if (k === "th") s += '<path class="sc-far" d="M0 104c50-26 90-34 140-22s100 6 180-18v86H0Z"/><path class="sc-mid" d="M0 124c60-18 120-20 180-8s100 4 140-6v40H0Z"/><path class="sc-gold" d="M150 118V90h40v28Zm-6-28 26-26 26 26Zm8-26 18-20 18 20Z"/><path class="sc-rig" d="M168 44v-14"/><rect class="sc-near" y="128" width="320" height="22"/>';
  else if (k === "kh") s += '<path class="sc-far" d="M0 120c80-10 160-14 320-6v36H0Z"/><path class="sc-mid" d="M92 120V96h14V78h10V62l8-18 8 18v16h10v18h14v24Zm76 0V90h12V72l8-16 8 16v18h12v30Zm-110 0V98h10V84l6-14 6 14v14h10v22Zm168 0V98h10V84l6-14 6 14v14h10v22Z"/><rect class="sc-water" y="120" width="320" height="30"/><path class="sc-glint" d="M120 132h40M184 138h30" stroke-width="2"/>';
  else s += '<path class="sc-far" d="M30 124 128 40l26 18 22-14 112 80Z"/><path class="sc-sky" d="M110 56l18-16 26 18 10-6-6 14-14-8-16 10Z"/><path class="sc-mid" d="M0 128c70-14 160-16 320-4v26H0Z"/><path class="sc-gold" d="M218 84h56v6h-56Zm4 10h48v4h-48Zm6 4h6v32h-6Zm36 0h6v32h-6Z"/>';
  return s + "</svg>";
}
$$("[data-scene]").forEach(function(el){ el.innerHTML = scene(el.getAttribute("data-scene")); });
/* One <span> per word with its index as --i (the CSS staggers the reveal). Built with the DOM and set through the
   CSSOM: a style="" attribute (also inside innerHTML) is refused by the edge CSP (style-src 'self'). */
function wordsify(el, text){
  el.textContent = "";
  text.split(" ").forEach(function(w, i){
    if (i) el.appendChild(document.createTextNode(" "));
    var s = document.createElement("span");
    s.className = "w"; s.textContent = w; s.style.setProperty("--i", String(i));
    el.appendChild(s);
  });
}

/* Animation delays of the hero map (data-d, seconds), set through the CSSOM before the intro classes start them. */
$$("[data-d]").forEach(function(el){ el.style.setProperty("--d", el.getAttribute("data-d") + "s"); });

/* ── HERO: one orchestrated moment. Landscape settles, routes draw one by one, the underline draws, then the tour-through starts ── */
var ROUTES = [
  { name: "Vietnam & Angkor", days: 12, countries: "Vietnam, Cambodia", stops: ["Hanoi", "Ha Long Bay", "Hoi An", "Siem Reap"] },
  { name: "Golden Triangle & Mekong", days: 10, countries: "Thailand, Laos", stops: ["Bangkok", "Chiang Mai", "Luang Prabang"] },
  { name: "Temples & Lakes of Myanmar", days: 8, countries: "Myanmar", stops: ["Yangon", "Bagan", "Inle Lake"] },
  { name: "Java, Bali & Komodo", days: 11, countries: "Indonesia", stops: ["Yogyakarta", "Ubud, Bali", "Labuan Bajo"] },
  { name: "Malaysia: Straits to Borneo", days: 9, countries: "Malaysia", stops: ["Penang", "Kuala Lumpur", "Kota Kinabalu"] },
  { name: "Classic Japan", days: 9, countries: "Japan", stops: ["Tokyo", "Kyoto", "Hiroshima"] }
];
var map = $("#heroMap"), h1 = $("#heroTitle"), horizon = $("#horizon");
var routes = $$(".route", map), stops = $$(".stop", map), tours = $$(".tour"), detail = $("#legendDetail");
var traveller = $("#traveller"), pauseBtn = $("#cyclePause");
var active = -1, timer = null, paused = reduce, visible = true, rafId = null;
function setActive(i){
  active = i;
  routes.forEach(function(r, k){ r.classList.toggle("on", k === i); r.classList.toggle("dim", k !== i); });
  var names = ROUTES[i].stops;
  stops.forEach(function(s){ s.classList.toggle("on", names.indexOf(s.querySelector(".city").textContent) !== -1); });
  tours.forEach(function(b, k){ b.setAttribute("aria-pressed", String(k === i)); });
  var r = ROUTES[i];
  detail.innerHTML = '<span class="label">' + r.days + " days · " + esc(r.countries) + " · example</span>" + '<span class="itin">' + esc(r.stops.join(" → ")) + "</span>";
  routes[i].parentNode.appendChild(routes[i]);
  travel(i);
}
function travel(i){
  if (rafId) cancelAnimationFrame(rafId);
  if (reduce) { traveller.setAttribute("cx", -20); return; }
  var p = document.getElementById("trace" + i), len = p.getTotalLength(), t0 = null, dur = 2600;
  function step(ts){
    if (!t0) t0 = ts;
    var k = Math.min((ts - t0) / dur, 1), e = k < .5 ? 2 * k * k : 1 - Math.pow(-2 * k + 2, 2) / 2;
    var pt = p.getPointAtLength(e * len);
    traveller.setAttribute("cx", pt.x); traveller.setAttribute("cy", pt.y);
    if (k < 1) rafId = requestAnimationFrame(step);
  }
  rafId = requestAnimationFrame(step);
}
function schedule(){ clearInterval(timer); if (paused) return; timer = setInterval(function(){ if (visible) setActive((active + 1) % ROUTES.length); }, 5000); }
function setPaused(v){
  paused = v;
  pauseBtn.setAttribute("aria-pressed", String(v));   /* fixed label "Pause …" + aria-pressed: one state, announced once */
  pauseBtn.innerHTML = v ? '<svg viewBox="0 0 14 14" aria-hidden="true"><path d="M3 1.5 L12 7 L3 12.5Z" fill="currentColor"/></svg>'
                         : '<svg viewBox="0 0 14 14" aria-hidden="true"><rect x="2" y="1.5" width="3.2" height="11" fill="currentColor"/><rect x="8.8" y="1.5" width="3.2" height="11" fill="currentColor"/></svg>';
  schedule();
}
pauseBtn.addEventListener("click", function(){ setPaused(!paused); });
tours.forEach(function(b, k){ b.addEventListener("click", function(){ setActive(k); setPaused(true); }); });
routes.forEach(function(r){
  var k = +r.getAttribute("data-route"), hit = r.querySelector(".route-hit");
  hit.addEventListener("click", function(){ setActive(k); setPaused(true); });
  hit.addEventListener("mouseenter", function(){ if (active !== k) setActive(k); clearInterval(timer); });
  hit.addEventListener("mouseleave", schedule);
});
if ("IntersectionObserver" in window) new IntersectionObserver(function(es){ visible = es[0].isIntersecting; }).observe(map);
if (!reduce){
  horizon.classList.add("intro"); map.classList.add("intro"); h1.classList.add("intro");
  setTimeout(function(){ setActive(0); schedule(); }, 3500);
} else { setActive(0); setPaused(true); }

/* landscape parallax (subtle; off for reduced motion) */
var layers = $$(".ls-layer"), hero = $("#top"), ticking = false;
function parallax(){
  ticking = false;
  var y = window.scrollY || 0, h = hero.offsetHeight;
  if (y > h) return;
  layers.forEach(function(l){ l.style.transform = "translate3d(0," + (y * (+l.getAttribute("data-depth")) * 0.5).toFixed(1) + "px,0)"; });
}
if (!reduce) window.addEventListener("scroll", function(){ if (!ticking){ ticking = true; requestAnimationFrame(parallax); } }, { passive: true });

/* departures ticker + landscape pause */
var mt = $("#motionToggle");
mt.addEventListener("click", function(){
  var on = !root.classList.contains("ambient-paused");
  root.classList.toggle("ambient-paused", on);
  mt.setAttribute("aria-pressed", String(on));   /* fixed label "Pause motion" + aria-pressed */
  $("#mtIcon").innerHTML = on ? '<path d="M4 2.5 L13 8 L4 13.5Z" fill="currentColor"/>' : '<rect x="3" y="2.5" width="3.4" height="11" rx="1" fill="currentColor"/><rect x="9.6" y="2.5" width="3.4" height="11" rx="1" fill="currentColor"/>';
});

/* ── PRODUCT TABS ── */
var pTabs = $$(".ptab"), pPanels = pTabs.map(function(t){ return document.getElementById(t.getAttribute("aria-controls")); });
function showP(i, focus){
  pTabs.forEach(function(t, k){ t.setAttribute("aria-selected", String(k === i)); t.tabIndex = k === i ? 0 : -1; pPanels[k].hidden = k !== i; });
  if (focus) pTabs[i].focus();
}
pTabs.forEach(function(t, i){
  t.addEventListener("click", function(){ showP(i); });
  t.addEventListener("keydown", function(e){
    var n = null;
    if (e.key === "ArrowRight" || e.key === "ArrowDown") n = (i + 1) % pTabs.length;
    if (e.key === "ArrowLeft" || e.key === "ArrowUp") n = (i + pTabs.length - 1) % pTabs.length;
    if (n !== null) { e.preventDefault(); showP(n, true); }
  });
});

/* Content Studio: brand-voice switch, channel preview, publish */
var TOURS = [
  { id: "vn", title: "Hanoi & Ha Long Bay", country: "Vietnam", days: 4, slug: "hanoi-ha-long-bay",
    src: "Day 1 arrive Hanoi, Old Quarter walking tour. Day 2 transfer to Ha Long Bay, overnight cruise, kayaking. Day 3 caves and Ti Top island, return to Hanoi. Day 4 departure.",
    tags: "#Vietnam #HaLongBay #Hanoi",
    v: { warm: "Start in Hanoi's Old Quarter, where the street food finds you before you find it. Then trade the city for Ha Long Bay: a night on the water, a kayak between limestone islands and a sunrise you will talk about at home.",
         expert: "Four days, two worlds. Hanoi's Old Quarter on foot with a local guide, then an overnight cruise on Ha Long Bay with kayaking, cave visits and Ti Top island before the return to Hanoi.",
         family: "Little explorers love this one. A gentle walk through Hanoi's busy Old Quarter, a night on a real boat in Ha Long Bay, kayaks for everyone and caves full of strange rock shapes to spot." } },
  { id: "th", title: "Chiang Mai & the northern hills", country: "Thailand", days: 5, slug: "chiang-mai-northern-hills",
    src: "Day 1 arrive Chiang Mai, Old City temples. Day 2 Doi Suthep. Day 3–4 hill village trek with homestay. Day 5 cooking class, departure.",
    tags: "#Thailand #ChiangMai #DoiSuthep",
    v: { warm: "Slow down in Chiang Mai. Wander the Old City's temples at golden hour, climb to Doi Suthep for the view, cook khao soi with a local family and spend a quiet night in a hill village.",
         expert: "Five days in northern Thailand: the Old City temples, Doi Suthep, a two-day guided trek to hill villages with a homestay, and a hands-on northern Thai cooking class.",
         family: "Temples with golden roofs, a mountain road to Doi Suthep, a cooking class where kids make their own noodles, and a night in a hill village where the stars come out properly." } },
  { id: "kh", title: "Angkor at sunrise", country: "Cambodia", days: 3, slug: "angkor-at-sunrise",
    src: "Day 1 Siem Reap arrival. Day 2 Angkor Wat sunrise, Angkor Thom, Bayon, Ta Prohm. Day 3 Banteay Srei, departure.",
    tags: "#Cambodia #Angkor #SiemReap",
    v: { warm: "Be at Angkor Wat when the sky turns pink. Over three days in Siem Reap you will lose track of time among Ta Prohm's tree roots and the hundreds of stone faces of the Bayon.",
         expert: "Three days in Siem Reap with a licensed guide: sunrise at Angkor Wat, the Bayon and Angkor Thom, Ta Prohm, and the outer temple of Banteay Srei, timed around the midday heat.",
         family: "A real-life adventure map: sunrise over Angkor Wat, giant tree roots wrapped around Ta Prohm and a game of counting the smiling stone faces at the Bayon. Short walks, long memories." } },
  { id: "jp", title: "Kyoto & Nara", country: "Japan", days: 4, slug: "kyoto-and-nara",
    src: "Day 1 Kyoto, Fushimi Inari, Kiyomizu-dera. Day 2 Arashiyama, Gion tea ceremony. Day 3 Nara day trip. Day 4 departure.",
    tags: "#Japan #Kyoto #Nara",
    v: { warm: "Kyoto rewards early risers: Fushimi Inari's gates before the crowds, a tea ceremony in Gion, then Nara's deer park and the great Buddha of Todai-ji on a day you will want to repeat.",
         expert: "Four days in Kansai: Fushimi Inari and Kiyomizu-dera, Arashiyama's bamboo grove, a tea ceremony in Gion and a day trip by rail to Nara for Todai-ji and the deer park.",
         family: "Thousands of orange gates to run through at Fushimi Inari, a bamboo forest that whispers, and friendly deer in Nara that bow for crackers. Japan's old capital, made for curious kids." } }
];
var VOICE_LABEL = { warm: "Voice: warm and personal", expert: "Voice: expert and concise", family: "Voice: family-friendly" };
var cs = { tour: 0, voice: "warm", chan: "wp" };
var tourList = $("#tour-list"), csText = $("#cs-text"), prev = $("#prev-card"), pubBtn = $("#publish-btn"), pubStatus = $("#pub-status");
TOURS.forEach(function(t, i){
  var b = document.createElement("button");
  b.type = "button"; b.className = "tour-btn"; b.setAttribute("aria-pressed", String(i === 0));
  b.innerHTML = "<b>" + esc(t.title) + "</b><small>" + t.country + " · " + t.days + " days</small>";
  b.addEventListener("click", function(){ cs.tour = i; $$(".tour-btn", tourList).forEach(function(x, k){ x.setAttribute("aria-pressed", String(k === i)); }); renderCS(true); });
  tourList.appendChild(b);
});
function renderPrev(anim){
  var t = TOURS[cs.tour], text = t.v[cs.voice];
  if (cs.chan === "wp") prev.innerHTML = '<div class="prev-url">youragency.com/tours/' + t.slug + '</div><div class="scene">' + scene(t.id) + '</div><div class="prev-body"><h5>' + esc(t.title) + ", " + t.days + " days</h5><p>" + esc(text) + "</p></div>";
  else prev.innerHTML = '<div class="fb-head"><span class="logo">YA</span><span><b>Your Agency</b><small>Facebook page · now</small></span></div><div class="prev-body fb"><p>' + esc(text.split(". ")[0].replace(/\.$/, "") + ".") + '</p><p class="tags">' + t.tags + '</p></div><div class="scene">' + scene(t.id) + "</div>";
  if (anim && !reduce) restart(prev, "flip");
}
function renderCS(anim){
  var t = TOURS[cs.tour];
  $("#cs-src").innerHTML = "<b>Catalogue source</b>" + esc(t.src);
  $("#cs-title").textContent = t.title + ", " + t.days + " days";
  $("#cs-voice span").textContent = VOICE_LABEL[cs.voice];
  wordsify(csText, t.v[cs.voice]);
  if (anim && !reduce) restart(csText, "rewrite");
  pubBtn.disabled = false; pubBtn.textContent = "Publish"; pubStatus.innerHTML = "";
  renderPrev(anim);
}
$$("#voice-seg button").forEach(function(b){ b.addEventListener("click", function(){ cs.voice = b.getAttribute("data-voice"); $$("#voice-seg button").forEach(function(x){ x.setAttribute("aria-pressed", String(x === b)); }); renderCS(true); }); });
$$("#chan-seg button").forEach(function(b){ b.addEventListener("click", function(){ cs.chan = b.getAttribute("data-chan"); $$("#chan-seg button").forEach(function(x){ x.setAttribute("aria-pressed", String(x === b)); }); renderPrev(true); }); });
pubBtn.addEventListener("click", function(){
  pubBtn.disabled = true; pubBtn.textContent = "Publishing…";
  var d = reduce ? 0 : 500;
  setTimeout(function(){ pubStatus.innerHTML = '<span class="pill pill-green">' + CHECK + "WordPress</span>"; }, d);
  setTimeout(function(){ pubStatus.innerHTML += ' <span class="pill pill-green">' + CHECK + "Facebook</span>"; pubBtn.textContent = "Published (sample)"; }, d * 2);
});
renderCS(false);

/* CRM: enquiry -> proposal (AI draft, team review) -> quote -> booking */
var COLS = ["Enquiry", "Proposal", "Quote sent", "Booked"];
var INIT = [
  { id: "emma", name: "Emma Clarke", trip: "Vietnam, 7 days · 2 travellers", value: 2170, stage: 0 },
  { id: "mori", name: "Kenji & Aiko Mori", trip: "Laos, Luang Prabang · 2 travellers", value: 1640, stage: 0 },
  { id: "rossi", name: "Marco Rossi", trip: "Indonesia, Bali & Lombok · 4 travellers", value: 4380, stage: 1 },
  { id: "patel", name: "The Patel family", trip: "Thailand, 12 days · 5 travellers", value: 6920, stage: 2 },
  { id: "lim", name: "Lim Wei Ling", trip: "Malaysia, Penang & Borneo · 2 travellers", value: 2860, stage: 3 },
  { id: "novak", name: "Jana Novak", trip: "Myanmar, Bagan & Inle · 1 traveller", value: 1190, stage: 3 }
];
var IC = [
  '<svg viewBox="0 0 18 18"><rect x="2.5" y="4" width="13" height="10" rx="1.5" fill="none" stroke="currentColor" stroke-width="1.6"/><path d="m3 5 6 5 6-5" fill="none" stroke="currentColor" stroke-width="1.6"/></svg>',
  '<svg viewBox="0 0 18 18"><path d="M9 2.5 10.6 7.4 15.5 9l-4.9 1.6L9 15.5 7.4 10.6 2.5 9l4.9-1.6z" fill="currentColor"/></svg>',
  '<svg viewBox="0 0 18 18"><path d="M4 2.5h10v13l-2-1.3-1.5 1.3L9 14.2l-1.5 1.3L6 14.2l-2 1.3z" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linejoin="round"/><path d="M6.5 6.5h5M6.5 9.5h5" stroke="currentColor" stroke-width="1.6" stroke-linecap="round"/></svg>',
  '<svg viewBox="0 0 18 18"><path d="m4 9.5 3 3 7-7.5" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>'
];
var deals = [], sel = "emma", pipe = $("#pipe"), lists = [], cards = {}, crmTimers = [];
COLS.forEach(function(c, i){
  var col = document.createElement("div");
  col.className = "col" + (i === 1 ? " review" : "") + (i === 3 ? " booked" : "");
  col.innerHTML = '<div class="col-head"><span>' + c + '</span><span class="n">0</span></div><div class="col-list"></div>';
  pipe.appendChild(col); lists.push($(".col-list", col));
});
function initials(n){ return n.replace("The ", "").split(/[ &]+/).filter(Boolean).slice(0, 2).map(function(w){ return w[0]; }).join(""); }
function dealBy(id){ for (var i = 0; i < deals.length; i++) if (deals[i].id === id) return deals[i]; return null; }
function cardHTML(d){
  var act;
  if (d.stage === 0) act = '<button type="button" class="move" data-act="draft">Draft proposal ' + ARROW + "</button>";
  else if (d.stage === 1) act = d.reviewed ? '<span class="rv-badge ok">' + CHECK + "Reviewed</span>" : '<button type="button" class="move" data-act="select">Review draft ' + ARROW + "</button>";
  else if (d.stage === 2) act = '<button type="button" class="move" data-act="book">Mark booked ' + ARROW + "</button>";
  else act = '<span class="booked-badge">' + CHECK + "Booked</span>";
  return '<div class="deal-top"><span class="av" aria-hidden="true">' + initials(d.name) + '</span><button type="button" class="deal-name" data-act="select" aria-pressed="' + (d.id === sel) + '">' + esc(d.name) + '</button></div><span class="trip">' + esc(d.trip) + '</span><div class="deal-foot"><span class="val">' + fmt(d.value) + " USD</span>" + act + "</div>";
}
function renderCards(){ deals.forEach(function(d){ var el = cards[d.id]; el.innerHTML = cardHTML(d); el.classList.toggle("sel", d.id === sel); }); }
function renderMetrics(){
  var open = 0, booked = 0;
  deals.forEach(function(d){ if (d.stage === 3) booked += d.value; else open += d.value; });
  $("#m-open").textContent = fmt(open) + " USD"; $("#m-booked").textContent = fmt(booked) + " USD";
  $$(".col", pipe).forEach(function(c, i){ $(".n", c).textContent = deals.filter(function(d){ return d.stage === i; }).length; });
}
function renderDetail(){
  var d = dealBy(sel), first = d.name.replace("The ", "").split(" ")[0];
  var draftBox = $("#d-draft"), acts = $("#d-actions");
  $("#d-ic").innerHTML = IC[d.stage];
  draftBox.hidden = d.stage !== 1;
  if (d.stage === 0){
    $("#d-title").textContent = d.name + " · Enquiry from your website form";
    $("#d-text").textContent = "Destination, dates and travellers arrive filled in, ready for your team.";
    acts.innerHTML = '<button type="button" class="btn btn-gold btn-sm" data-act="draft">Draft a proposal</button>';
  } else if (d.stage === 1){
    $("#d-title").textContent = d.name + " · Proposal drafted by AI";
    $("#d-text").textContent = "Built from your catalogue tours. Nothing is sent until someone on your team has reviewed it.";
    $("#d-draft-text").textContent = '"Hi ' + first + ", thank you for your enquiry. Here is a first plan built from our tours, with the prices attached. Tell us what you would like to change.\"";
    $("#d-draft-k").textContent = d.reviewed ? "Reviewed by your team · ready to send" : "AI draft · waiting for your team";
    draftBox.classList.toggle("ok", !!d.reviewed);
    acts.innerHTML = '<button type="button" class="btn btn-line btn-sm" data-act="review" aria-pressed="' + !!d.reviewed + '">' + (d.reviewed ? "Reviewed ✓" : "Mark as reviewed") + '</button><button type="button" class="btn btn-gold btn-sm" data-act="send"' + (d.reviewed ? "" : " disabled") + ">Send quote</button>";
  } else if (d.stage === 2){
    $("#d-title").textContent = d.name + " · Quote sent with live Adventure Asia prices";
    $("#d-text").textContent = "Lines priced from Adventure Asia at the moment you quote, in USD.";
    acts.innerHTML = '<button type="button" class="btn btn-gold btn-sm" data-act="book">Mark as booked</button>';
  } else {
    $("#d-title").textContent = d.name + " · Booked, all in one place";
    $("#d-text").textContent = "The booking sits with its enquiry and its quote, so anyone on the team can pick it up.";
    acts.innerHTML = '<span class="pill pill-green">' + CHECK + "Booking</span>";
  }
}
function select(id){ sel = id; renderCards(); renderDetail(); }
function move(id, to){
  var d = dealBy(id); if (!d || to <= d.stage) return;
  var first = {}; Object.keys(cards).forEach(function(k){ first[k] = cards[k].getBoundingClientRect(); });
  d.stage = to; sel = id; if (to === 1) d.reviewed = false;
  var el = cards[id]; lists[to].insertBefore(el, lists[to].firstChild);
  renderCards();
  if (!reduce && el.animate) Object.keys(cards).forEach(function(k){
    var l = cards[k].getBoundingClientRect(), dx = first[k].left - l.left, dy = first[k].top - l.top;
    if (dx || dy) cards[k].animate([{ transform: "translate(" + dx + "px," + dy + "px)" }, { transform: "none" }], { duration: 560, easing: "cubic-bezier(.2,.8,.2,1)" });
  });
  if (to === 3) restart(el, "burst");
  renderMetrics(); renderDetail();
}
function act(a, id){
  var d = dealBy(id); if (!d) return;
  if (a === "select") select(id);
  else if (a === "draft") move(id, 1);
  else if (a === "review"){ d.reviewed = !d.reviewed; sel = id; renderCards(); renderDetail(); }
  else if (a === "send" && d.reviewed) move(id, 2);
  else if (a === "book") move(id, 3);
}
function buildCRM(){
  crmTimers.forEach(clearTimeout); crmTimers = [];
  deals = INIT.map(function(d){ return Object.assign({ reviewed: false }, d); });
  lists.forEach(function(l){ l.innerHTML = ""; }); cards = {};
  deals.forEach(function(d){
    var el = document.createElement("article");
    el.className = "deal" + (d.stage === 3 ? " is-booked" : ""); el.setAttribute("data-id", d.id);
    cards[d.id] = el; lists[d.stage].appendChild(el);
  });
  renderCards(); renderMetrics(); renderDetail();
}
pipe.addEventListener("click", function(e){
  var card = e.target.closest(".deal"); if (!card) return;
  var b = e.target.closest("[data-act]");
  act(b ? b.getAttribute("data-act") : "select", card.getAttribute("data-id"));
});
$("#d-actions").addEventListener("click", function(e){ var b = e.target.closest("[data-act]"); if (b && !b.disabled) act(b.getAttribute("data-act"), sel); });
$("#crm-play").addEventListener("click", function(){
  sel = "emma"; buildCRM();
  var gap = reduce ? 450 : 1000;
  ["draft", "review", "send", "book"].forEach(function(a, n){ crmTimers.push(setTimeout(function(){ act(a, "emma"); }, gap * (n + 1))); });
});
$("#crm-reset").addEventListener("click", function(){ sel = "emma"; buildCRM(); });
buildCRM();

/* TripPlanner: stops linked to the day list, zoom on a stop, Hosted / Pro */
var STOPS = [
  { day: "Day 1–2", name: "Hanoi", note: "Old Quarter, Temple of Literature", x: 221.6, y: 355.1, lx: -4.5, ly: -3, a: "end" },
  { day: "Day 3", name: "Ha Long Bay", note: "Overnight cruise, kayaking", x: 241.3, y: 356.5, lx: 4.5, ly: -2.5, a: "start" },
  { day: "Day 4–5", name: "Hue", note: "Imperial City, Perfume River", x: 249.4, y: 431.5, lx: -4.5, ly: -1.5, a: "end" },
  { day: "Day 6–8", name: "Hoi An", note: "Old town, lantern evening", x: 261.3, y: 442, lx: 4.5, ly: 4, a: "start" },
  { day: "Day 9–10", name: "Ho Chi Minh City", note: "Cu Chi tunnels, Mekong Delta", x: 235.2, y: 525.8, lx: 4.5, ly: 3, a: "start" },
  { day: "Day 11–12", name: "Siem Reap", note: "Angkor Wat at sunrise", x: 189.8, y: 483.7, lx: -4.5, ly: -3, a: "end" }
];
var SEGS = ["M221.6 355.1Q232 347 241.3 356.5", "M241.3 356.5C206 372 196 412 249.4 431.5", "M249.4 431.5Q257 434 261.3 442", "M261.3 442Q262 494 235.2 525.8", "M235.2 525.8Q205 516 189.8 483.7"];
var NS = "http://www.w3.org/2000/svg", tpSvg = $("#tp-svg"), tpMap = $("#tp-map"), gR = $("#tp-routes"), gP = $("#tp-pins"), tpDays = $("#tp-days");
var pinEls = [], segEls = [], dayBtns = [], FULL = { x: 160, y: 338, w: 130, h: 205 }, vb = Object.assign({}, FULL), vbAnim = null;
SEGS.forEach(function(d){ var p = document.createElementNS(NS, "path"); p.setAttribute("d", d); p.setAttribute("class", "tp-seg"); gR.appendChild(p); segEls.push(p); });
STOPS.forEach(function(s, i){
  var g = document.createElementNS(NS, "g");
  g.setAttribute("class", "tp-pin");
  g.innerHTML = '<g class="pin-s"><circle class="halo" r="4.6"/><circle class="dot" r="2.6"/><text class="num" text-anchor="middle" y="0.95">' + (i + 1) + '</text><text x="' + s.lx + '" y="' + s.ly + '" text-anchor="' + s.a + '">' + s.name + "</text></g>";
  g.addEventListener("click", function(){ focusStop(i); });
  gP.appendChild(g); pinEls.push(g);
  var li = document.createElement("li"), b = document.createElement("button");
  b.type = "button"; b.className = "tp-day"; b.setAttribute("aria-pressed", "false");
  b.innerHTML = '<span class="dn">' + s.day + "</span><span><b>" + s.name + "</b><small>" + s.note + '</small></span><svg class="chev" viewBox="0 0 14 14" aria-hidden="true"><path d="m5 3 4 4-4 4" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/></svg>';
  b.addEventListener("click", function(){ if (b.getAttribute("aria-pressed") === "true") showAll(); else focusStop(i); });
  li.appendChild(b); tpDays.appendChild(li); dayBtns.push(b);
});
function applyVB(){
  tpSvg.setAttribute("viewBox", vb.x + " " + vb.y + " " + vb.w + " " + vb.h);
  var s = Math.max(0.42, vb.w / FULL.w);
  STOPS.forEach(function(st, i){ $(".pin-s", pinEls[i]).setAttribute("transform", "translate(" + st.x + "," + st.y + ") scale(" + s + ")"); });
  segEls.forEach(function(p){ p.style.strokeWidth = (1.5 * Math.max(0.5, s)) + "px"; });
}
function animateVB(to){
  if (vbAnim) cancelAnimationFrame(vbAnim);
  if (reduce) { vb = Object.assign({}, to); applyVB(); return; }
  var from = Object.assign({}, vb), t0 = performance.now(), ms = 750;
  (function step(t){
    var p = Math.min(1, (t - t0) / ms), e = p < .5 ? 4 * p * p * p : 1 - Math.pow(-2 * p + 2, 3) / 2;
    ["x", "y", "w", "h"].forEach(function(k){ vb[k] = from[k] + (to[k] - from[k]) * e; });
    applyVB(); if (p < 1) vbAnim = requestAnimationFrame(step);
  })(t0);
}
function focusStop(i){
  var s = STOPS[i], w = 58, h = 86;
  animateVB({ x: s.x - w / 2, y: s.y - h / 2, w: w, h: h });
  tpMap.classList.add("focus");
  pinEls.forEach(function(p, k){ p.classList.toggle("on", k === i); });
  segEls.forEach(function(p, k){ p.classList.toggle("on", k === i || k === i - 1); });
  dayBtns.forEach(function(b, k){ b.setAttribute("aria-pressed", String(k === i)); });
}
function showAll(){
  animateVB(FULL); tpMap.classList.remove("focus");
  pinEls.forEach(function(p){ p.classList.remove("on"); });
  dayBtns.forEach(function(b){ b.setAttribute("aria-pressed", "false"); });
}
$("#tp-all").addEventListener("click", showAll);
applyVB();
var tpAddr = $("#tp-addr");
$$("#tp-plan button").forEach(function(b){ b.addEventListener("click", function(){
  $$("#tp-plan button").forEach(function(x){ x.setAttribute("aria-pressed", String(x === b)); });
  $("span", tpAddr).textContent = b.getAttribute("data-plan") === "pro" ? "trips.youragency.com" : "Your hosted planner page";
  if (!reduce) restart(tpAddr, "flash");
}); });
$("#tp-send").addEventListener("click", function(){ $("#tp-toast").innerHTML = CHECK + "Trip sent to Your Agency (sample)"; });

/* ── HOW IT WORKS: current stop on scroll + the route fills as you go (all readable at rest) ── */
var rsteps = $$(".rstep"), routeSteps = $("#routeSteps"), routeFill = $("#routeFill"), hTick = false, wide = window.matchMedia("(min-width: 960px)");
function routeProgress(){
  hTick = false;
  var r = routeSteps.getBoundingClientRect(), vh = window.innerHeight, mid = vh * 0.55;
  var p = Math.max(0, Math.min(1, (mid - r.top) / r.height));
  routeFill.style.setProperty("--p", p.toFixed(3));
  var curI = -1;
  if (wide.matches) curI = p > 0 ? Math.min(rsteps.length - 1, Math.floor(p * rsteps.length)) : -1;   /* stops side by side */
  else rsteps.forEach(function(s, i){ var b = s.getBoundingClientRect(); if (b.top < mid) curI = i; });
  rsteps.forEach(function(s, i){ s.classList.toggle("is-current", i === curI); });
}
if (!reduce){
  window.addEventListener("scroll", function(){ if (!hTick){ hTick = true; requestAnimationFrame(routeProgress); } }, { passive: true });
  window.addEventListener("resize", routeProgress);
  routeProgress();
}

/* ── PRICING: one configurator, its estimate in the demo e-mail ──
   Every price and term comes from the page itself: tools/build.py writes content/pricing.json (the reviewed snapshot of
   the CIS admin values) into #estimator[data-pricing]. Nothing here is a price, a percentage or a plan list. */
var PRICING = JSON.parse($("#estimator").getAttribute("data-pricing"));
/* AA-1370 launch pricing (plan_fees_mode, a copy of the CIS setting): the prices are reference prices and plan fees
   are free at launch. The estimate stays the reference amount; only its labels and the explanation say so. */
var LAUNCH_FREE = PRICING.plan_fees_mode === "reference_only";
var T = PRICING.terms;
/* Plan key of the CIS (shared.plan: "<product>.<tier>") -> its monthly list price in the price file. */
function price(product, tier){
  if (product === "crm") return PRICING.crm[tier + "_per_seat"];
  return PRICING[product][tier];
}
/* The CIS founding rule (services/tenant_account/quote.py eligible()): the exact plan key, or "<product>.*". */
function covered(planKey){
  var product = planKey.split(".")[0];
  return T.founding_eligible_plans.some(function(p){ return p === planKey || p === product + ".*"; });
}
function tick(el, txt){ if (el.textContent === txt) return; el.textContent = txt; if (!reduce) restart(el, "tick"); }

/* Estimator: the founding discount on the eligible lines vs the combo discount when every combo product is taken;
   the larger applies (they never add up), and the page says which. */
var SEATS_MIN = PRICING.crm.seats_min, SEATS_MAX = PRICING.crm.seats_max, seatsIn = $("#e-seats"), seats = SEATS_MIN;
/* The radio groups are the state: a browser that restores them on reload restores the estimate too. */
function pick(name){ return $("#estimator input[name='" + name + "']:checked").value; }
function cap(s){ return s.charAt(0).toUpperCase() + s.slice(1); }
/* A seat of the price file is one user: the page says "user" everywhere. */
function userCount(n){ return n + (n === 1 ? " user" : " users"); }
/* What is typed in the seat field, or null while it is not a whole number inside the limits of the price file. */
function typedSeats(){
  var n = Number(seatsIn.value);
  return seatsIn.value !== "" && n % 1 === 0 && n >= SEATS_MIN && n <= SEATS_MAX ? n : null;
}
function renderEst(){
  var year = pick("period") === "year", per = year ? "year" : "month", m = year ? T.annual_months_paid : 1;
  var est = { content: pick("content"), crm: pick("crm"), tp: pick("tp"), founding: pick("founding") === "yes" };
  var lines = [], sub = 0, eligible = 0, taken = { content: true };
  function add(product, tier, label, qty){
    var v = price(product, tier) * qty * m;
    lines.push([label, v]); sub += v;
    if (covered(product + "." + tier)) eligible += v;
  }
  add("content", est.content, "Content Studio " + cap(est.content), 1);
  if (est.crm !== "none") { add("crm", est.crm, "CRM " + cap(est.crm) + ", " + userCount(seats), seats); taken.crm = true; }
  if (est.tp !== "none") { add("tripplanner", est.tp, "TripPlanner " + cap(est.tp), 1); taken.tripplanner = true; }
  var comboOn = T.combo_products.every(function(p){ return taken[p]; });
  var fPct = T.founding_discount_pct, cPct = T.combo_discount_pct;
  var combo = comboOn ? sub * cPct / 100 : 0, found = est.founding ? eligible * fPct / 100 : 0, disc = 0, why;
  var foundingTerms = fPct + "% off for " + T.founding_months + " months on " + PRICING.text.founding_plans + PRICING.text.founding_not_on;
  if (found > 0 && found >= combo){
    disc = found; lines.push(["Founding offer, " + fPct + "% off eligible plans", -found]);
    why = combo > 0 ? "The founding offer (" + fmt(found) + " USD) is larger than the " + cPct + "% combo discount (" + fmt(combo) + " USD), so the founding offer applies. They do not add up. " + fPct + "% off lasts " + T.founding_months + " months; the price is locked " + T.price_lock_months + " months."
                    : "The founding offer applies: " + foundingTerms + ". Your price is locked " + T.price_lock_months + " months.";
  } else if (combo > 0){
    disc = combo; lines.push(["Together, " + cPct + "% off", -combo]);
    why = est.founding ? "The " + cPct + "% combo discount (" + fmt(combo) + " USD) is larger than the founding offer here (" + fmt(found) + " USD: " + foundingTerms + "), so the combo discount applies. They do not add up."
                       : "The combo discount applies: " + PRICING.text.combo_products + " together, " + cPct + "% off.";
  } else {
    why = est.founding && found === 0 ? "The founding offer covers " + PRICING.text.founding_plans + PRICING.text.founding_not_on + ", and the combo discount needs " + PRICING.text.combo_products + " together."
                                      : "No discount yet: take " + PRICING.text.combo_products + " together for " + cPct + "% off.";
  }
  var ul = $("#e-lines");
  ul.textContent = "";
  lines.forEach(function(l){
    var li = document.createElement("li"), a = document.createElement("span"), b = document.createElement("span");
    if (l[1] < 0) li.className = "disc";
    a.textContent = l[0]; b.textContent = (l[1] < 0 ? "− " : "") + fmt(Math.abs(l[1])) + " USD";
    li.appendChild(a); li.appendChild(b); ul.appendChild(li);
  });
  tick($("#e-total"), fmt(sub - disc));
  $("#e-k").textContent = (LAUNCH_FREE ? "Reference estimate, per " : "Estimate, per ") + per;
  $("#e-per").textContent = "USD per " + per + (LAUNCH_FREE ? " at reference prices" : "") + ", excl. taxes";
  $("#e-why").textContent = LAUNCH_FREE ? "Free at launch: plan fees are free for every agency during launch pricing; these are reference prices. " + why : why;
  /* The price on each option follows the billing period: one price at a time, never both. */
  [["content", "content"], ["crm", "crm"], ["tp", "tripplanner"]].forEach(function(g){
    $$("#estimator input[name='" + g[0] + "']").forEach(function(input){
      if (input.value === "none") return;
      $(".amt", input.parentNode).textContent = fmt(price(g[1], input.value) * m);
      $(".unit", input.parentNode).textContent = "USD a " + per;
    });
  });
  var noCrm = est.crm === "none";
  seatsIn.disabled = noCrm;
  $("#e-minus").disabled = noCrm || seats <= SEATS_MIN;
  $("#e-plus").disabled = noCrm || seats >= SEATS_MAX;
  $("#e-seats-wrap").classList.toggle("is-off", noCrm);
  writeMessage(lines, sub - disc, year, est.founding);
}

/* The estimate in plain words: the body of the demo e-mail and the text of "Copy the estimate" (the same string). */
var used = false, demoLinks = $$("a[data-demo]").map(function(a){ return { el: a, href: a.getAttribute("href") }; });
function writeMessage(lines, total, year, founding){
  var text = ["Hello,", "", "I would like to book a demo of Adventure Asia Partner. This is my estimate from your website:", "",
    "Billing period: " + (year ? "yearly (12 months for the price of " + T.annual_months_paid + ")" : "monthly")]
    .concat(lines.map(function(l){ return l[0] + ": " + (l[1] < 0 ? "-" : "") + fmt(Math.abs(l[1])) + " USD"; }))
    .concat(["Founding agency: " + (founding ? "yes" : "no"),
      "Estimated total: " + fmt(total) + " USD per " + (year ? "year" : "month") + ", excluding taxes" + (LAUNCH_FREE ? " (reference price; plan fees are free at launch)" : ""),
      "", "Agency name: ", "Country: "]).join("\n");
  $("#e-text").textContent = text;
  /* RFC 6068: a line break in a mailto body is %0D%0A. The other demo links carry the estimate once it is the
     visitor's own (a choice was made), never the untouched default. */
  var body = "&body=" + encodeURIComponent(text.replace(/\n/g, "\r\n"));
  demoLinks.forEach(function(l){
    l.el.setAttribute("href", used || l.el.getAttribute("data-demo") === "always" ? l.href + body : l.href);
  });
}
function choose(){ used = true; renderEst(); }
function setSeats(n){ seats = Math.min(SEATS_MAX, Math.max(SEATS_MIN, n)); seatsIn.value = String(seats); choose(); }
$$("#estimator input[type='radio']").forEach(function(input){ input.addEventListener("change", choose); });
$("#e-minus").addEventListener("click", function(){ setSeats(seats - 1); });
$("#e-plus").addEventListener("click", function(){ setSeats(seats + 1); });
/* While typing, only a valid number counts ("1" on the way to "12" is not corrected); leaving the field corrects it
   to the nearest limit, or back to the last valid number when it is empty. */
seatsIn.addEventListener("input", function(){
  var n = typedSeats();
  seatsIn.setAttribute("aria-invalid", String(n === null));
  if (n !== null) { seats = n; choose(); }
});
seatsIn.addEventListener("change", function(){
  setSeats(seatsIn.value === "" ? seats : Math.round(Number(seatsIn.value)));
  seatsIn.removeAttribute("aria-invalid");
});
seats = typedSeats() || SEATS_MIN; seatsIn.value = String(seats);
renderEst();

/* ── FOUNDING: one pin per founding place (the count is a term of the price file) ── */
var pins = $("#pins"), NS_SVG = "http://www.w3.org/2000/svg";
for (var pi = 1; pi <= +pins.getAttribute("data-count"); pi++) {
  var pinSvg = document.createElementNS(NS_SVG, "svg"), pinPath = document.createElementNS(NS_SVG, "path");
  var pinDot = document.createElementNS(NS_SVG, "circle"), pinNum = document.createElementNS(NS_SVG, "text");
  pinSvg.setAttribute("viewBox", "0 0 44 52"); pinSvg.setAttribute("aria-hidden", "true");
  pinPath.setAttribute("d", "M22 50 C6 32 4 22 4 18 A18 18 0 0 1 40 18 C40 22 38 32 22 50Z");
  pinDot.setAttribute("cx", "22"); pinDot.setAttribute("cy", "18"); pinDot.setAttribute("r", "11");
  pinNum.setAttribute("x", "22"); pinNum.setAttribute("y", "22"); pinNum.setAttribute("text-anchor", "middle");
  pinNum.textContent = (pi < 10 ? "0" : "") + pi;
  pinSvg.appendChild(pinPath); pinSvg.appendChild(pinDot); pinSvg.appendChild(pinNum); pins.appendChild(pinSvg);
}

/* ── COPY: the address or the estimate, with a select-the-text fallback (a mailto link does nothing without a mail app) ── */
$$(".copy-btn").forEach(function(btn){
  var from = btn.getAttribute("data-copy-from"), state = document.getElementById(btn.getAttribute("aria-describedby"));
  var target = $(from || btn.getAttribute("data-select") || "#none") || btn.previousElementSibling;
  btn.addEventListener("click", function(){
    var text = from ? target.textContent : btn.getAttribute("data-copy");
    function ok(){ state.textContent = from ? "Estimate copied" : "Copied: " + text; setTimeout(function(){ state.textContent = ""; }, 2500); }
    function fallback(){
      try {
        var box = target.closest("details");
        if (box) box.open = true;
        var r = document.createRange(); r.selectNodeContents(target);
        var s = window.getSelection(); s.removeAllRanges(); s.addRange(r);
        state.textContent = "Selected: press Ctrl+C (or ⌘C)";
      } catch (e) { state.textContent = from ? "Copy the message below" : text; }
    }
    if (navigator.clipboard && window.isSecureContext) navigator.clipboard.writeText(text).then(ok, fallback); else fallback();
  });
});
