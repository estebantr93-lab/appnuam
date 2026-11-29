// Modal de confirmación de eliminación: muestra qué se va a eliminar y apunta el formulario a esa calificación.
document.getElementById("modalEliminar")?.addEventListener("show.bs.modal", function (evento) {
  const boton = evento.relatedTarget;
  document.getElementById("formEliminar").action = boton.dataset.url;
  document.getElementById("descripcionEliminar").textContent = boton.dataset.descripcion;
});

// Ayuda «Cómo leer la grilla»: se muestra la primera vez; al cerrarla no vuelve a aparecer sola
// (se abre de nuevo con el botón). La preferencia se guarda en este navegador.
(function () {
  const ayuda = document.getElementById("ayudaGrilla");
  if (!ayuda) return;
  const CLAVE = "nuam-ayuda-grilla-vista";
  let vista = false;
  try { vista = localStorage.getItem(CLAVE) === "1"; } catch (e) { /* sin almacenamiento */ }
  ayuda.hidden = vista;
  document.addEventListener("click", function (evento) {
    const boton = evento.target.closest("[data-ayuda]");
    if (!boton) return;
    const mostrar = boton.dataset.ayuda === "mostrar";
    ayuda.hidden = !mostrar;
    if (mostrar) { ayuda.querySelector("h2").setAttribute("tabindex", "-1"); ayuda.querySelector("h2").focus(); }
    else { try { localStorage.setItem(CLAVE, "1"); } catch (e) { /* modo privado */ } }
  });
})();
