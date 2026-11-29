"""Mantenedor (HU-02), ingreso en 3 pasos (HU-03), modificar (HU-05) y eliminar (HU-09)."""
from datetime import date
from decimal import Decimal

from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from core.permisos import CONSULTOR, OPERADOR, SUPERVISOR, corredor_de, denegar, rol_requerido

from .calculo import COLUMNAS, calcular_factores, suma_8_19, validar_factores
from .columnas import MERCADOS, NOMBRES_COLUMNAS
from .forms import FactoresForm, FiltrosForm, MontosForm, Paso1Form
from .models import CalificacionVigente
from . import servicios

POR_PAGINA = 50
CLAVE_SESION = "ingreso"
MENSAJE_SIN_RESULTADOS = "No se encontraron registros para los filtros seleccionados"


# ---------------------------------------------------------------------------
# Mantenedor
# ---------------------------------------------------------------------------
@rol_requerido(CONSULTOR, OPERADOR, SUPERVISOR)
def mantenedor(request):
    corredor = corredor_de(request)
    filtros = FiltrosForm(request.GET or None)
    consulta = (
        CalificacionVigente.objects.select_related("evento__instrumento")
        .filter(Q(corredor__isnull=True) | Q(corredor=corredor))
        .order_by("-evento__ejercicio", "evento__instrumento__codigo", "evento__secuencia_evento")
    )
    if filtros.is_bound:
        if filtros.is_valid():
            datos = filtros.cleaned_data
            if datos["mercado"]:
                consulta = consulta.filter(evento__instrumento__mercado=datos["mercado"])
            if datos["origen"]:
                consulta = consulta.filter(origen=datos["origen"])
            if datos["ejercicio"]:
                consulta = consulta.filter(evento__ejercicio=datos["ejercicio"])
            if datos["instrumento"]:
                consulta = consulta.filter(evento__instrumento__codigo__icontains=datos["instrumento"])
        else:
            consulta = consulta.none()

    pagina = Paginator(consulta, POR_PAGINA).get_page(request.GET.get("pagina"))
    parametros = request.GET.copy()
    parametros.pop("pagina", None)
    return render(request, "calificaciones/mantenedor.html", {
        "filtros": filtros,
        "pagina": pagina,
        "columnas": list(COLUMNAS),
        "nombres_columnas": NOMBRES_COLUMNAS,
        "puede_editar": request.user.rol == OPERADOR,
        "parametros": parametros.urlencode(),
        "mensaje_sin_resultados": MENSAJE_SIN_RESULTADOS,
    })


# ---------------------------------------------------------------------------
# Ingreso y modificación en 3 pasos (los datos entre pasos quedan en la sesión)
# ---------------------------------------------------------------------------
def _estado(request):
    return request.session.get(CLAVE_SESION)


def _guardar_estado(request, estado):
    request.session[CLAVE_SESION] = estado
    request.session.modified = True


def _decimales(diccionario):
    if diccionario is None:
        return None
    return {int(n): Decimal(v) for n, v in diccionario.items()}


def _textos(diccionario):
    if diccionario is None:
        return None
    # format(..., "f") evita la notación científica ("0E-8") que no se podría volver a leer.
    return {str(n): format(Decimal(v), "f") for n, v in diccionario.items()}


def _contexto_base(estado):
    paso1 = estado.get("paso1") or {}
    mercados = dict(MERCADOS)
    return {
        "modo": estado["modo"],
        "es_bolsa": estado.get("es_bolsa", False),
        "resumen": {
            "mercado": mercados.get(paso1.get("mercado"), ""),
            "instrumento": paso1.get("instrumento", ""),
            "ejercicio": paso1.get("ejercicio", ""),
            "secuencia": paso1.get("secuencia", ""),
            "fecha_pago": (date.fromisoformat(paso1["fecha_pago"]).strftime("%d-%m-%Y")
                           if paso1.get("fecha_pago") else ""),
        },
    }


@rol_requerido(OPERADOR)
def ingresar(request):
    _guardar_estado(request, {"modo": "nuevo", "calificacion_id": None, "tipo": "MONTOS"})
    return redirect("calificaciones:paso1")


@rol_requerido(OPERADOR)
def modificar(request, pk):
    corredor = corredor_de(request)
    calificacion = servicios.calificacion_visible(corredor, pk)
    if calificacion is None:
        return denegar(request, llave=f"calificacion id={pk}", forma="MANUAL")
    evento = calificacion.evento
    montos = calificacion.montos()
    tiene_montos = any(v is not None for v in montos.values())
    _guardar_estado(request, {
        "modo": "modificar",
        "calificacion_id": calificacion.pk,
        "es_bolsa": calificacion.corredor_id is None,
        "tipo": "MONTOS" if tiene_montos else "FACTORES",
        "paso1": {
            "mercado": evento.instrumento.mercado,
            "instrumento": evento.instrumento.codigo,
            "ejercicio": evento.ejercicio,
            "secuencia": evento.secuencia_evento,
            "fecha_pago": calificacion.fecha_pago.isoformat(),
            "numero_dividendo": calificacion.numero_dividendo,
            "valor_historico": "" if calificacion.valor_historico is None else format(calificacion.valor_historico, "f"),
            "descripcion": calificacion.descripcion or "",
            "tipo_sociedad": calificacion.tipo_sociedad or "",
            "isfut": "1" if calificacion.isfut else "0",
        },
        "montos": _textos({n: (v or Decimal("0")) for n, v in montos.items()}) if tiene_montos else None,
        "factores": _textos(calificacion.factores()),
    })
    return redirect("calificaciones:paso1")


def _paso1_inicial(estado):
    inicial = dict(estado.get("paso1") or {})
    inicial.setdefault("isfut", "0")
    inicial.setdefault("ejercicio", date.today().year - 1)  # la DJ 1948 informa el año anterior
    return inicial


@rol_requerido(OPERADOR)
def paso1(request):
    estado = _estado(request)
    if not estado:
        return redirect("calificaciones:ingresar")
    corredor = corredor_de(request)
    llave_fija = estado["modo"] == "modificar"
    inicial = _paso1_inicial(estado)
    if request.method == "POST":
        form = Paso1Form(request.POST, initial=inicial, llave_fija=llave_fija)
        if form.is_valid():
            datos = form.cleaned_data
            if not llave_fija and servicios.existe_calificacion_propia(
                    corredor, datos["mercado"], datos["instrumento"], datos["ejercicio"], datos["secuencia"]):
                form.add_error("secuencia", servicios.MENSAJE_DUPLICADO)
            else:
                estado["paso1"] = {
                    "mercado": datos["mercado"],
                    "instrumento": datos["instrumento"],
                    "ejercicio": datos["ejercicio"],
                    "secuencia": datos["secuencia"],
                    "fecha_pago": datos["fecha_pago"].isoformat(),
                    "numero_dividendo": datos["numero_dividendo"],
                    "valor_historico": "" if datos["valor_historico"] is None else format(datos["valor_historico"], "f"),
                    "descripcion": datos["descripcion"],
                    "tipo_sociedad": datos["tipo_sociedad"],
                    "isfut": "1" if datos["isfut"] else "0",
                }
                _guardar_estado(request, estado)
                return redirect("calificaciones:paso2")
    else:
        form = Paso1Form(initial=inicial, llave_fija=llave_fija)

    instrumento_nuevo = False
    if form.is_bound and form.is_valid():
        instrumento_nuevo = servicios.buscar_instrumento(
            corredor, form.cleaned_data["mercado"], form.cleaned_data["instrumento"]) is None
    contexto = _contexto_base(estado)
    contexto.update({"form": form, "paso": 1, "instrumento_nuevo": instrumento_nuevo})
    return render(request, "calificaciones/ingreso_paso1.html", contexto)


def _filas_paso2(form, factores):
    filas = []
    for n, nombre, campo in form.filas():
        filas.append({"columna": n, "nombre": nombre, "campo": campo,
                      "factor": None if factores is None else factores.get(n)})
    return filas


@rol_requerido(OPERADOR)
def paso2(request):
    estado = _estado(request)
    if not estado or not estado.get("paso1"):
        return redirect("calificaciones:paso1")

    tipo = estado.get("tipo", "MONTOS")
    cambio = request.GET.get("tipo")
    if cambio in ("MONTOS", "FACTORES") and cambio != tipo:
        estado["tipo"] = tipo = cambio
        _guardar_estado(request, estado)

    factores = None
    error_calculo = None
    if tipo == "MONTOS":
        inicial = {f"m{n}": v for n, v in (estado.get("montos") or {}).items()}
        form = MontosForm(request.POST or None, initial=inicial)
    else:
        inicial = {f"f{n}": v for n, v in (estado.get("factores") or {}).items()}
        form = FactoresForm(request.POST or None, initial=inicial)

    if request.method == "POST":
        accion = request.POST.get("accion", "calcular")
        if form.is_valid():
            valores = form.valores()
            if tipo == "MONTOS":
                estado["montos"] = _textos(valores)
                try:
                    factores = calcular_factores(valores)
                except ValueError as error:
                    error_calculo = str(error)
            else:
                estado["montos"] = None
                factores = valores
            if factores is not None:
                estado["factores"] = _textos(factores)
            _guardar_estado(request, estado)
            if accion == "volver":
                return redirect("calificaciones:paso1")
            if accion == "siguiente" and factores is not None:
                return redirect("calificaciones:paso3")
        elif accion == "volver":
            return redirect("calificaciones:paso1")
    elif estado.get("factores") and tipo == "MONTOS" and estado.get("montos"):
        factores = _decimales(estado["factores"])
    elif tipo == "FACTORES" and estado.get("factores"):
        factores = _decimales(estado["factores"])

    suma = suma_8_19(factores) if factores is not None else None
    contexto = _contexto_base(estado)
    contexto.update({
        "form": form,
        "paso": 2,
        "tipo": tipo,
        "filas": _filas_paso2(form, factores if tipo == "MONTOS" else None),
        "suma": suma,
        "suma_supera": suma is not None and suma > 1,
        "error_calculo": error_calculo,
    })
    return render(request, "calificaciones/ingreso_paso2.html", contexto)


@rol_requerido(OPERADOR)
def paso3(request):
    estado = _estado(request)
    if not estado or not estado.get("paso1"):
        return redirect("calificaciones:paso1")
    if not estado.get("factores"):
        return redirect("calificaciones:paso2")

    corredor = corredor_de(request)
    inicial = {f"f{n}": v for n, v in estado["factores"].items()}
    form = FactoresForm(request.POST or None, initial=inicial)
    errores = []
    if request.method == "POST" and form.is_valid():
        factores = form.valores()
        estado["factores"] = _textos(factores)
        _guardar_estado(request, estado)
        if request.POST.get("accion") == "volver":
            return redirect("calificaciones:paso2")
        errores = validar_factores(factores)
        if not errores:
            datos = _datos_paso1(estado["paso1"])
            montos = _decimales(estado.get("montos"))
            try:
                if estado["modo"] == "modificar":
                    resultado = servicios.grabar_modificacion(
                        request, corredor, estado["calificacion_id"], datos, montos, factores)
                    if resultado is None:
                        request.session.pop(CLAVE_SESION, None)
                        return denegar(request, llave=f"calificacion id={estado['calificacion_id']}",
                                       forma="MANUAL")
                    mensaje = ("Se creó una copia de su corredor; la calificación de la Bolsa no cambió."
                               if estado.get("es_bolsa") else "Calificación modificada.")
                else:
                    servicios.grabar_ingreso(request, corredor, datos, montos, factores)
                    mensaje = "Calificación grabada."
            except servicios.ErrorGrabacion as error:
                errores = [str(error)]
            else:
                request.session.pop(CLAVE_SESION, None)
                messages.success(request, mensaje)
                return redirect("calificaciones:mantenedor")
    elif request.method == "POST" and request.POST.get("accion") == "volver":
        return redirect("calificaciones:paso2")

    if form.is_bound and form.is_valid():
        factores_vista = form.valores()
    else:
        factores_vista = _decimales(estado["factores"])
    suma = suma_8_19(factores_vista)
    instrumento_nuevo = estado["modo"] == "nuevo" and servicios.buscar_instrumento(
        corredor, estado["paso1"]["mercado"], estado["paso1"]["instrumento"]) is None
    contexto = _contexto_base(estado)
    contexto.update({
        "form": form,
        "paso": 3,
        "filas": [{"columna": n, "nombre": nombre, "campo": campo} for n, nombre, campo in form.filas()],
        "suma": suma,
        "suma_supera": suma > 1,
        "errores": errores,
        "instrumento_nuevo": instrumento_nuevo,
        "destacados": [(n, factores_vista[n]) for n in COLUMNAS if factores_vista[n]],
    })
    return render(request, "calificaciones/ingreso_paso3.html", contexto)


def _datos_paso1(paso1_sesion):
    return {
        "mercado": paso1_sesion["mercado"],
        "instrumento": paso1_sesion["instrumento"],
        "ejercicio": int(paso1_sesion["ejercicio"]),
        "secuencia": int(paso1_sesion["secuencia"]),
        "fecha_pago": date.fromisoformat(paso1_sesion["fecha_pago"]),
        "numero_dividendo": int(paso1_sesion["numero_dividendo"]),
        "valor_historico": Decimal(paso1_sesion["valor_historico"]) if paso1_sesion["valor_historico"] else None,
        "descripcion": paso1_sesion["descripcion"],
        "tipo_sociedad": paso1_sesion["tipo_sociedad"],
        "isfut": paso1_sesion["isfut"] == "1",
    }


@rol_requerido(OPERADOR)
@require_POST
def eliminar(request, pk):
    llave = servicios.eliminar(request, corredor_de(request), pk)
    if llave is None:
        return denegar(request, llave=f"calificacion id={pk}", forma="MANUAL")
    _, codigo, ejercicio, secuencia = llave.split("|")
    messages.success(request, f"Calificación eliminada: {codigo} · {ejercicio} · secuencia {secuencia}.")
    return redirect("calificaciones:mantenedor")

