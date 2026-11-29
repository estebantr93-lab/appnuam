// Campos de fecha en formato chileno DD-MM-AAAA: agrega los guiones mientras se escribe.
// Es solo una ayuda: el servidor valida la fecha igual.
document.querySelectorAll("input.fecha-cl").forEach(function (campo) {
  campo.addEventListener("input", function (evento) {
    if (evento.inputType && evento.inputType.startsWith("delete")) return;
    const digitos = campo.value.replace(/\D/g, "").slice(0, 8);
    let texto = digitos.slice(0, 2);
    if (digitos.length > 2) texto += "-" + digitos.slice(2, 4);
    if (digitos.length > 4) texto += "-" + digitos.slice(4);
    if (digitos.length === 2 || digitos.length === 4) texto += "-";
    campo.value = texto;
  });
});
