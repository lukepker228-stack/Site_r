// Scroll reveal, animated counters, commission calculator, async forms

(function () {
  const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  // ---------- reveal on scroll ----------
  const items = document.querySelectorAll(".reveal");
  if (reduce || !("IntersectionObserver" in window)) {
    items.forEach((el) => el.classList.add("in"));
  } else {
    const io = new IntersectionObserver(
      (entries) => {
        entries.forEach((e) => {
          if (e.isIntersecting) {
            e.target.classList.add("in");
            io.unobserve(e.target);
          }
        });
      },
      { threshold: 0.15 }
    );
    items.forEach((el) => io.observe(el));
  }

  // ---------- animated counters ----------
  const counters = document.querySelectorAll("[data-count]");

  function runCounter(el) {
    const target = parseFloat(el.dataset.count);
    const prefix = el.dataset.prefix || "";
    const duration = 1400;
    const start = performance.now();

    function frame(now) {
      const t = Math.min((now - start) / duration, 1);
      const eased = 1 - Math.pow(1 - t, 3);
      el.textContent = prefix + Math.round(target * eased).toLocaleString("ru-RU");
      if (t < 1) requestAnimationFrame(frame);
    }
    requestAnimationFrame(frame);
  }

  if (counters.length) {
    if (reduce || !("IntersectionObserver" in window)) {
      counters.forEach((el) => {
        el.textContent = (el.dataset.prefix || "") + parseFloat(el.dataset.count).toLocaleString("ru-RU");
      });
    } else {
      const cio = new IntersectionObserver(
        (entries) => {
          entries.forEach((e) => {
            if (e.isIntersecting) {
              runCounter(e.target);
              cio.unobserve(e.target);
            }
          });
        },
        { threshold: 0.6 }
      );
      counters.forEach((el) => cio.observe(el));
    }
  }

  // ---------- commission calculator ----------
  const amountInput = document.getElementById("calc-amount");
  if (amountInput) {
    const amountOut = document.getElementById("calc-amount-out");
    const resultOut = document.getElementById("calc-result");
    const rates = document.querySelectorAll('input[name="calc-rate"]');

    function currentRate() {
      const checked = document.querySelector('input[name="calc-rate"]:checked');
      return checked ? parseFloat(checked.value) : 2;
    }

    function recalc() {
      const millions = parseInt(amountInput.value, 10);
      const min = parseInt(amountInput.min, 10);
      const max = parseInt(amountInput.max, 10);
      amountInput.style.setProperty("--fill", ((millions - min) / (max - min)) * 100 + "%");
      amountOut.textContent = millions.toLocaleString("ru-RU") + " млн ₽";
      const reward = Math.round(millions * 1e6 * (currentRate() / 100));
      resultOut.textContent = reward.toLocaleString("ru-RU") + " ₽";
    }

    amountInput.addEventListener("input", recalc);
    rates.forEach((r) => r.addEventListener("change", recalc));
    recalc();
  }

  // ---------- async form helper ----------
  function bindForm(form, url, onSuccess) {
    if (!form) return;
    const errorEl = form.querySelector("[data-error]");
    const submitBtn = form.querySelector("[data-submit]");
    const idleLabel = submitBtn.textContent;

    form.addEventListener("submit", async (ev) => {
      ev.preventDefault();
      errorEl.classList.remove("show");
      submitBtn.disabled = true;
      submitBtn.textContent = "Отправляем...";
      try {
        const res = await fetch(url, { method: "POST", body: new FormData(form) });
        const data = await res.json();
        if (data.ok) {
          onSuccess(data, form);
        } else {
          errorEl.textContent = data.error || "Не получилось отправить форму. Попробуйте ещё раз.";
          errorEl.classList.add("show");
        }
      } catch (_) {
        errorEl.textContent = "Нет соединения с сервером. Попробуйте ещё раз.";
        errorEl.classList.add("show");
      } finally {
        submitBtn.disabled = false;
        submitBtn.textContent = idleLabel;
      }
    });
  }

  bindForm(document.getElementById("lead-form"), "/api/lead", (_, form) => {
    form.style.display = "none";
    document.getElementById("lead-success").classList.add("show");
  });

  bindForm(document.getElementById("reg-form"), "/api/register", (data) => {
    window.location.href = data.cabinet_url;
  });

  // ---------- copy referral link (cabinet page) ----------
  const copyBtn = document.getElementById("copy-link");
  if (copyBtn) {
    copyBtn.addEventListener("click", async () => {
      const input = document.getElementById("ref-link");
      try {
        await navigator.clipboard.writeText(input.value);
      } catch (_) {
        input.select();
        document.execCommand("copy");
      }
      const label = copyBtn.textContent;
      copyBtn.textContent = "Скопировано";
      setTimeout(() => (copyBtn.textContent = label), 1800);
    });
  }
})();
