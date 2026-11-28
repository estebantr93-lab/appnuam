// Modal de confirmación de eliminación: muestra qué se va a eliminar y apunta el formulario a esa calificación.
document.getElementById("modalEliminar")?.addEventListener("show.bs.modal", function (evento) {
  const boton = evento.relatedTarget;
  document.getElementById("formEliminar").action = boton.dataset.url;
  document.getElementById("descripcionEliminar").textContent = boton.dataset.descripcion;
});
