// The opening title and the small entrance animations, made with the GSAP library.
const GSAP_URL = "https://cdn.jsdelivr.net/npm/gsap@3.15.1/+esm";
const ELEMENTS = '.stMain [data-testid="stElementContainer"], .stMain [class*="st-key-card"]';

// Stage lights and a crowd behind the title, drawn with code in the colours of the design
function drawConcert(stage) {
  const canvas = stage.appendChild(document.createElement("canvas"));
  canvas.width = 960; canvas.height = 540;
  const c = canvas.getContext("2d");
  const style = getComputedStyle(document.documentElement);
  const [night, accent] = ["--night", "--accent"].map((name) => style.getPropertyValue(name).trim());
  const people = Array.from({ length: 46 }, (_, i) => ({ x: i * 21.5, r: 15 + (i * 7) % 9, d: (i * 13) % 34 }));
  (function draw(now) {
    if (!canvas.isConnected) return;
    const t = now / 1000;
    c.globalCompositeOperation = "source-over";
    c.fillStyle = night; c.fillRect(0, 0, 960, 540);
    c.globalCompositeOperation = "lighter";
    for (let i = 0; i < 9; i++) {
      const x = 60 + i * 105, end = x + Math.sin(t * 0.25 + i * 1.3) * 90;
      const light = c.createLinearGradient(x, 0, end, 500);
      light.addColorStop(0, (i % 3 ? accent : "#f2e6ff") + "8c");        // the last 2 digits are the transparency
      light.addColorStop(1, accent + "00");
      c.fillStyle = light;
      c.beginPath(); c.moveTo(x - 5, 0); c.lineTo(x + 5, 0); c.lineTo(end + 75, 520); c.lineTo(end - 75, 520); c.fill();
    }
    c.globalCompositeOperation = "source-over";
    c.fillStyle = night;
    people.forEach((p, i) => {
      const y = 440 + p.d + Math.sin(t * 2.5 + i) * 4;
      c.beginPath(); c.arc(p.x, y, p.r, 0, 7); c.fill();
      c.fillRect(p.x - p.r * 1.5, y + p.r, p.r * 3, 140);
      if (i % 4 === 0) c.fillRect(p.x + p.r, y - 62, 9, 100);   // a raised arm
    });
    requestAnimationFrame(draw);
  })(performance.now());
}

function playIntro(gsap) {
  const intro = document.createElement("div");
  intro.id = "intro";
  const letters = (word) => `<div class="line">${[...word].map((l) => `<span>${l}</span>`).join("")}</div>`;
  intro.innerHTML = `<div class="stage"></div><div class="shade"></div>
    <div class="title"><div aria-hidden="true">${letters("EVENT")}${letters("TICKETING")}</div>
    <p>Two ticket sellers. Four databases. One dashboard.</p></div><button type="button">Skip intro</button>`;
  document.body.append(intro);
  const stage = intro.querySelector(".stage");
  drawConcert(stage);

  const finish = () => { intro.remove(); removeEventListener("keydown", onKey); };
  const show = gsap.timeline({ onComplete: finish })
    .from(stage, { opacity: 0, scale: 1.2, duration: 1.6, ease: "power2.out" })
    .from(intro.querySelectorAll(".line span"), { yPercent: 115, rotation: 7, duration: 1.1, stagger: 0.05, ease: "power4.out" }, 0.35)
    .from(intro.querySelector("p"), { opacity: 0, y: 22, duration: 0.7, ease: "power2.out" }, 1.4)
    .addLabel("leave", 3.9)
    .to(intro.querySelectorAll(".line span"), { yPercent: -115, duration: 0.7, stagger: 0.02, ease: "power3.in" }, "leave")
    .to(intro.querySelectorAll("p, button"), { opacity: 0, duration: 0.3 }, "leave")
    .fromTo(intro, { clipPath: "inset(0% 0% 0% 0%)" }, { clipPath: "inset(0% 0% 100% 0%)", duration: 0.9, ease: "power4.inOut" }, "leave+=0.55");

  const skip = () => { if (show.time() < show.labels.leave) show.play("leave"); };
  const onKey = (e) => { if (e.key === "Escape") skip(); };
  intro.querySelector("button").onclick = skip;
  addEventListener("keydown", onKey);
}

// New things on the page slide up softly, one after another
function animateNewElements(gsap) {
  const seen = new WeakSet();
  const enter = () => {
    const fresh = [...document.querySelectorAll(ELEMENTS)].filter((e) => !seen.has(e) && !e.closest(".st-key-design"));
    fresh.forEach((e) => seen.add(e));
    // A card moves as one piece, so skip the things inside it
    const outer = fresh.filter((e) => !e.parentElement.closest('[class*="st-key-card"]'));
    if (outer.length) gsap.from(outer, { opacity: 0, y: 26, duration: 0.5, stagger: { amount: Math.min(0.4, outer.length * 0.06) }, ease: "power3.out", clearProps: "opacity,transform" });
  };
  enter();
  new MutationObserver(enter).observe(document.querySelector(".stMain") ?? document.body, { childList: true, subtree: true });
}

export default async function ({ data }) {
  if (window.ticketingAnimations) return;       // only once, not on every click
  window.ticketingAnimations = true;
  if (matchMedia("(prefers-reduced-motion: reduce)").matches) return;
  try {
    const { gsap } = await import(GSAP_URL);
    if (data.page === "Home") playIntro(gsap);
    animateNewElements(gsap);
  } catch (error) {
    console.warn("Animations are off, the dashboard still works:", error);
  }
}
