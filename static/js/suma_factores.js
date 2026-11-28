// Ayuda en pantalla del paso 3: recalcula la suma de los factores 8 a 19 mientras se ajustan.
// Solo es una ayuda: el servidor vuelve a validar al grabar. Se usa BigInt (8 decimales exactos),
// nunca números de punto flotante.
(function () {
  const campos = document.querySelectorAll(".factor-8-19");
  const texto = document.getElementById("sumaTexto");
  const boton = document.getElementById("botonGrabar");
  if (!texto || !boton) return;
  const caja = texto.closest(".caja-factor");

  function aEntero(valor) {
    const limpio = (valor || "0").trim().replace(",", ".");
    if (!/^\d*(\.\d{0,8})?$/.test(limpio)) return null;
    const [ent, dec = ""] = limpio.split(".");
    return BigInt(ent || "0") * 100000000n + BigInt((dec + "00000000").slice(0, 8));
  }

  function actualizar() {
    let total = 0n;
    for (const campo of campos) {
      const valor = aEntero(campo.value);
      if (valor === null) return;
      total += valor;
    }
    const entero = total / 100000000n;
    const decimales = (total % 100000000n).toString().padStart(8, "0");
    texto.textContent = entero + "," + decimales;
    const supera = total > 100000000n;
    boton.disabled = supera;
    caja.classList.toggle("suma-error", supera);
    caja.classList.toggle("suma-ok", !supera);
  }

  campos.forEach((campo) => campo.addEventListener("input", actualizar));
})();
