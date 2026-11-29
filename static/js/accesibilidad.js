// Opciones de accesibilidad: tamaño de texto, alto contraste y enlaces subrayados.
// Las preferencias se guardan en este navegador (localStorage) y se aplican antes de pintar la página.
(function () {
  const raiz = document.documentElement;
  const CLAVE = "nuam-accesibilidad";
  const MIN = -1, MAX = 3;

  function leer() {
    try { return JSON.parse(localStorage.getItem(CLAVE)) || {}; } catch (e) { return {}; }
  }
  function guardar(pref) {
    try { localStorage.setItem(CLAVE, JSON.stringify(pref)); } catch (e) { /* modo privado: no se guarda */ }
  }
  function aplicar(pref) {
    const texto = pref.texto || 0;
    if (texto) { raiz.setAttribute("data-texto", String(texto)); } else { raiz.removeAttribute("data-texto"); }
    raiz.classList.toggle("alto-contraste", !!pref.contraste);
    raiz.classList.toggle("enlaces-subrayados", !!pref.subrayado);
  }

  let pref = leer();
  aplicar(pref);

  function actualizarMenu() {
    document.querySelectorAll("[data-acceso='contraste']").forEach((b) => b.setAttribute("aria-pressed", String(!!pref.contraste)));
    document.querySelectorAll("[data-acceso='subrayado']").forEach((b) => b.setAttribute("aria-pressed", String(!!pref.subrayado)));
    document.querySelectorAll("[data-acceso-estado]").forEach((e) => {
      const nivel = pref.texto || 0;
      e.textContent = nivel === 0 ? "normal" : (nivel > 0 ? "+" + nivel : String(nivel));
    });
  }

  document.addEventListener("DOMContentLoaded", function () {
    actualizarMenu();
    document.addEventListener("click", function (evento) {
      const boton = evento.target.closest("[data-acceso]");
      if (!boton) return;
      evento.preventDefault();
      const accion = boton.getAttribute("data-acceso");
      if (accion === "mas") pref.texto = Math.min(MAX, (pref.texto || 0) + 1);
      if (accion === "menos") pref.texto = Math.max(MIN, (pref.texto || 0) - 1);
      if (accion === "contraste") pref.contraste = !pref.contraste;
      if (accion === "subrayado") pref.subrayado = !pref.subrayado;
      if (accion === "restablecer") pref = {};
      guardar(pref);
      aplicar(pref);
      actualizarMenu();
      const aviso = document.getElementById("avisoAccesibilidad");
      if (aviso) aviso.textContent = "Preferencia de accesibilidad actualizada";
    });
  });
})();
