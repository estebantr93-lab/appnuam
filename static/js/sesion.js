// Aviso de cierre de sesión por inactividad: aparece bajo la barra cuando faltan pocos minutos.
// «Seguir conectado» renueva la sesión en el servidor; «No volver a mostrar» lo desactiva (se puede
// volver a activar en el menú «Aa»). La preferencia se guarda en este navegador.
(function () {
  const aviso = document.getElementById("avisoSesion");
  if (!aviso) return;
  const CLAVE = "nuam-accesibilidad";
  const duracion = Number(aviso.dataset.duracion) * 1000;
  const anticipacion = Number(aviso.dataset.aviso) * 1000;
  const mensaje = aviso.querySelector("[data-mensaje-sesion]");
  const botonSeguir = aviso.querySelector("[data-sesion='seguir']");
  const botonDesactivar = aviso.querySelector("[data-sesion='desactivar']");
  let vence = Date.now() + duracion;
  let reloj = null;

  function avisoActivo() {
    try { return (JSON.parse(localStorage.getItem(CLAVE)) || {}).avisoSesion !== false; } catch (e) { return true; }
  }
  function desactivar() {
    let pref = {};
    try { pref = JSON.parse(localStorage.getItem(CLAVE)) || {}; } catch (e) { /* sin almacenamiento */ }
    pref.avisoSesion = false;
    try { localStorage.setItem(CLAVE, JSON.stringify(pref)); } catch (e) { /* modo privado */ }
    aviso.hidden = true;
  }
  function textoRestante(ms) {
    const s = Math.max(0, Math.ceil(ms / 1000));
    const min = Math.floor(s / 60), seg = s % 60;
    return min > 0 ? `${min} min ${String(seg).padStart(2, "0")} s` : `${seg} s`;
  }
  function revisar() {
    const restante = vence - Date.now();
    if (restante <= 0) {
      aviso.classList.add("expirada");
      mensaje.textContent = "Su sesión se cerró por inactividad.";
      botonSeguir.textContent = "Volver a iniciar sesión";
      botonSeguir.dataset.sesion = "login";
      botonDesactivar.hidden = true;
      aviso.hidden = !avisoActivo();
      clearInterval(reloj);
      return;
    }
    if (restante <= anticipacion && avisoActivo()) {
      mensaje.textContent = `Su sesión se cerrará en ${textoRestante(restante)} por inactividad.`;
      aviso.hidden = false;
    }
  }
  function renovar() {
    const token = aviso.querySelector("input[name=csrfmiddlewaretoken]").value;
    fetch(aviso.dataset.urlRenovar, { method: "POST", headers: { "X-CSRFToken": token }, credentials: "same-origin" })
      .then((r) => {
        if (r.ok) {
          vence = Date.now() + duracion;
          aviso.hidden = true;
        } else {
          window.location.href = aviso.dataset.urlLogin;
        }
      });
  }

  aviso.addEventListener("click", function (evento) {
    const boton = evento.target.closest("[data-sesion]");
    if (!boton) return;
    if (boton.dataset.sesion === "seguir") renovar();
    if (boton.dataset.sesion === "desactivar") desactivar();
    if (boton.dataset.sesion === "login") window.location.href = aviso.dataset.urlLogin;
  });
  reloj = setInterval(revisar, 1000);
})();
