// Opciones de accesibilidad: tamaño de texto, alto contraste, enlaces subrayados y modo oscuro.
// Si la persona no ha elegido modo, se sigue la preferencia del sistema operativo.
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
  function oscuroActivo(pref) {
    if (pref.contraste) return false;  // el alto contraste (blanco y negro) tiene prioridad
    if (typeof pref.oscuro === "boolean") return pref.oscuro;
    return window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches;
  }
  function aplicar(pref) {
    const oscuro = oscuroActivo(pref);
    raiz.classList.toggle("modo-oscuro", oscuro);
    raiz.setAttribute("data-bs-theme", oscuro ? "dark" : "light");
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
    document.querySelectorAll("[data-acceso='aviso-sesion']").forEach((b) => b.setAttribute("aria-pressed", String(pref.avisoSesion !== false)));
    const oscuro = oscuroActivo(pref);
    document.querySelectorAll("[data-acceso='oscuro']").forEach((b) => {
      b.setAttribute("aria-pressed", String(oscuro));
      b.setAttribute("title", oscuro ? "Cambiar a modo claro" : "Cambiar a modo oscuro");
      const texto = b.querySelector("[data-texto-modo]");
      if (texto) texto.textContent = oscuro ? "Modo claro" : "Modo oscuro";
      const icono = b.querySelector("[data-icono-modo]");
      if (icono) icono.textContent = oscuro ? "☀" : "☾";
    });
    document.querySelectorAll("[data-acceso-estado]").forEach((e) => {
      const nivel = pref.texto || 0;
      e.textContent = nivel === 0 ? "normal" : (nivel > 0 ? "+" + nivel : String(nivel));
    });
  }

  document.addEventListener("DOMContentLoaded", function () {
    actualizarMenu();
    // Otras partes de la página (el aviso de sesión) también guardan preferencias: se releen al abrir el menú.
    document.addEventListener("show.bs.dropdown", function () { pref = leer(); actualizarMenu(); });
    document.addEventListener("click", function (evento) {
      const boton = evento.target.closest("[data-acceso]");
      if (!boton) return;
      evento.preventDefault();
      pref = leer();
      const accion = boton.getAttribute("data-acceso");
      if (accion === "mas") pref.texto = Math.min(MAX, (pref.texto || 0) + 1);
      if (accion === "menos") pref.texto = Math.max(MIN, (pref.texto || 0) - 1);
      if (accion === "contraste") pref.contraste = !pref.contraste;
      if (accion === "subrayado") pref.subrayado = !pref.subrayado;
      if (accion === "oscuro") {
        if (pref.contraste) { pref.contraste = false; pref.oscuro = true; }
        else { pref.oscuro = !oscuroActivo(pref); }
      }
      if (accion === "aviso-sesion") pref.avisoSesion = pref.avisoSesion === false;
      if (accion === "restablecer") pref = {};
      guardar(pref);
      aplicar(pref);
      actualizarMenu();
      const aviso = document.getElementById("avisoAccesibilidad");
      if (aviso) aviso.textContent = "Preferencia de accesibilidad actualizada";
    });
  });
})();
