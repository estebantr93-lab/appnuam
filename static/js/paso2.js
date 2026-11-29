// Paso 2 del ingreso: calcula los factores mientras se escriben los montos y permite pegar una fila
// copiada desde Excel. Usa la misma regla que el servidor (calificaciones/calculo.py): factor = monto ÷
// suma de los montos 8 a 19, redondeado a 8 decimales hacia arriba en la mitad (ROUND_HALF_UP), con
// enteros exactos (BigInt), nunca con números de punto flotante. Es solo una ayuda: el servidor recalcula.
(function () {
  const script = document.getElementById("scriptPaso2");
  if (!script || script.dataset.tipo !== "MONTOS") return;
  const campos = Array.from(document.querySelectorAll("input[data-columna]"));
  const valorSuma = document.getElementById("valorSuma");
  const estadoSuma = document.getElementById("estadoSuma");
  const cajaSuma = document.getElementById("cajaSuma");
  const ESCALA = 100000000n; // 8 decimales

  // Mismo criterio que el servidor: «192.770.580», «1234,56» o «1234.56»; vacío = 0. Devuelve centavos o null.
  function aCentavos(texto) {
    let valor = (texto || "").trim().replace(/\s/g, "");
    if (valor === "") return 0n;
    if (valor.includes(",")) valor = valor.replace(/\./g, "").replace(",", ".");
    else if (/^\d{1,3}(\.\d{3})+$/.test(valor)) valor = valor.replace(/\./g, "");
    if (!/^\d+(\.\d{1,2})?$/.test(valor)) return null;
    const [entero, decimales = ""] = valor.split(".");
    return BigInt(entero) * 100n + BigInt((decimales + "00").slice(0, 2));
  }

  function formato(escalado) {
    const entero = escalado / ESCALA;
    const decimales = (escalado % ESCALA).toString().padStart(8, "0");
    return entero.toString() + "," + decimales;
  }

  function calcular() {
    const montos = {};
    for (const campo of campos) {
      const centavos = aCentavos(campo.value);
      if (centavos === null) { estadoSuma.textContent = "(revise los montos marcados)"; return; }
      montos[campo.dataset.columna] = centavos;
    }
    let total = 0n;
    for (let n = 8; n <= 19; n++) total += montos[n] || 0n;
    if (total === 0n) {
      document.querySelectorAll("[data-factor]").forEach((c) => { c.textContent = "—"; });
      valorSuma.textContent = "—";
      estadoSuma.textContent = "(Sin montos: ingrese al menos un monto entre las columnas 8 y 19)";
      cajaSuma.classList.remove("suma-ok"); cajaSuma.classList.add("suma-error");
      return;
    }
    let suma = 0n;
    document.querySelectorAll("[data-factor]").forEach((celda) => {
      const n = Number(celda.dataset.factor);
      const factor = (2n * (montos[n] || 0n) * ESCALA + total) / (2n * total); // redondeo ROUND_HALF_UP
      if (n <= 19) suma += factor;
      celda.textContent = formato(factor);
    });
    const supera = suma > ESCALA;
    valorSuma.textContent = formato(suma);
    estadoSuma.textContent = supera ? "(supera 1: no se puede grabar)" : "(no supera 1)";
    cajaSuma.classList.toggle("suma-error", supera);
    cajaSuma.classList.toggle("suma-ok", !supera);
  }

  // Pegar una fila de Excel (valores separados por tabulador o «;») desde cualquier columna.
  campos.forEach((campo, indice) => {
    campo.addEventListener("input", calcular);
    campo.addEventListener("paste", function (evento) {
      const texto = (evento.clipboardData || window.clipboardData).getData("text");
      const valores = texto.replace(/\r?\n$/, "").split(/\t|;/);
      if (valores.length < 2) return; // un solo valor: pegado normal
      evento.preventDefault();
      valores.forEach((valor, desplazamiento) => {
        const destino = campos[indice + desplazamiento];
        if (destino) destino.value = valor.trim();
      });
      document.getElementById("columnas20a37")?.classList.add("show");
      calcular();
    });
  });
})();
