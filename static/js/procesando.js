// Indicador de «procesando» para formularios que pueden tardar (carga masiva, grabar).
// Al enviar: conserva el botón presionado, deshabilita los botones (evita el doble clic) y muestra
// el mensaje del atributo data-procesando con un indicador animado.
document.querySelectorAll("form[data-procesando]").forEach(function (formulario) {
  formulario.addEventListener("submit", function (evento) {
    const boton = evento.submitter;
    if (boton && boton.name) {
      const oculto = document.createElement("input");
      oculto.type = "hidden"; oculto.name = boton.name; oculto.value = boton.value;
      formulario.appendChild(oculto);
    }
    formulario.querySelectorAll("button").forEach((b) => { b.disabled = true; });
    if (boton) {
      boton.innerHTML = '<span class="spinner-border spinner-border-sm me-1" aria-hidden="true"></span>' +
        (boton.textContent.trim() === "Volver" ? "Volviendo…" : "Procesando…");
    }
    let aviso = formulario.querySelector(".aviso-procesando");
    if (!aviso) {
      aviso = document.createElement("p");
      aviso.className = "aviso-procesando small mt-2 mb-0";
      aviso.setAttribute("role", "status");
      aviso.setAttribute("aria-live", "polite");
      formulario.appendChild(aviso);
    }
    aviso.textContent = formulario.dataset.procesando;
  });
});
