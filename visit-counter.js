const visitCountElements = document.querySelectorAll("[data-visit-count]");

async function loadVisitCount() {
  visitCountElements.forEach((element) => {
    element.closest(".visit-counter")?.setAttribute("aria-busy", "true");
  });

  try {
    const controller = new AbortController();
    const timeoutId = window.setTimeout(() => controller.abort(), 8000);
    const response = await fetch("/.netlify/functions/visit-counter", {
      cache: "no-store",
      headers: { Accept: "application/json" },
      signal: controller.signal
    });
    window.clearTimeout(timeoutId);

    if (!response.ok) {
      throw new Error(`El contador respondió con HTTP ${response.status}`);
    }

    const result = await response.json();
    if (!Number.isSafeInteger(result.count) || result.count < 0) {
      throw new Error("El contador devolvió un valor inválido");
    }

    visitCountElements.forEach((element) => {
      element.textContent = result.count.toLocaleString("es");
      element.removeAttribute("title");
      element.closest(".visit-counter")?.removeAttribute("aria-busy");
      element.closest(".visit-counter")?.classList.remove("visit-counter-error");
    });
  } catch (error) {
    visitCountElements.forEach((element) => {
      element.textContent = "0";
      element.title = "El contador no está disponible temporalmente";
      element.closest(".visit-counter")?.removeAttribute("aria-busy");
      element.closest(".visit-counter")?.classList.add("visit-counter-error");
    });
    console.error("No se pudo cargar el contador de visitas.", error);
  }
}

if (visitCountElements.length > 0) {
  loadVisitCount();
}
