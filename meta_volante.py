import datetime

import pandas as pd
import streamlit as st

# ================= METAS VOLANTES SIMULTÁNEAS (DICIEMBRE 2026) =================
# Módulo temporal de campañas. Al terminar, se elimina este archivo y se quitan
# los bloques try/except ImportError de app.py.
#
# Campañas vigentes:
#   1. Incentivo Navideño (créditos)     14 al 21 de diciembre  -> por PDV
#   2. Incentivo Pospago                 16 al 23 de diciembre  -> por PDV
#   3. Bono Especial Kit                 15 al 20 de diciembre  -> por asesor
#   4. Calendario de Adviento Oppo       1 al 31 de diciembre   -> por PDV

FECHA_MIN = datetime.date(2026, 12, 1)
FECHA_MAX = datetime.date(2026, 12, 31)

# ---- 1. Incentivo Navideño (créditos) ----
NAVIDENA_INICIO = datetime.date(2026, 12, 14)
NAVIDENA_FIN = datetime.date(2026, 12, 21)
NAVIDENA_META = 10
NAVIDENA_BONO_UNIDAD = 10000
NAVIDENA_FINANCIERAS = {"CELYA", "PAYJOY", "ALOCREDIT"}

# ---- 2. Incentivo Pospago ----
POSPAGO_INICIO = datetime.date(2026, 12, 16)
POSPAGO_FIN = datetime.date(2026, 12, 23)
POSPAGO_NIVELES = [
    {"cantidad": 50, "premio": "1 TV de 40\""},
    {"cantidad": 40, "premio": "Cena navideña + $500.000"},
    {"cantidad": 30, "premio": "Cena navideña + $300.000"},
    {"cantidad": 20, "premio": "Cena navideña + $200.000"},
    {"cantidad": 15, "premio": "1 vajilla"},
]

# ---- 3. Bono Especial Kit ----
BONO_KIT_INICIO = datetime.date(2026, 12, 15)
BONO_KIT_FIN = datetime.date(2026, 12, 20)
BONO_KIT_VALOR = 10000
SERIALES_BONO = frozenset({
    "865708080955612",
    "865708081076509",
    "865708081139794",
    "865708080956131",
    "865708081066468",
    "865708080949185",
    "865708080949946",
    "865708080949250",
    "865708080956149",
    "865708081076913",
    "865708080955539",
    "865708081076046",
    "865708080956172",
    "865708081076947",
    "865708081172555",
    "865708081036263",
    "865708081038152",
    "865708081020697",
    "865708081066955",
    "865708081020853",
    "865708081140156",
    "865708081019889",
    "354549780400055",
    "354549780173934",
    "869371080092674",
    "868693080052296",
    "868693080149373",
    "868693080241378",
    "868693080241097",
    "868693080241501",
    "868693080241337",
    "868693080193504",
    "868693080241394",
    "868693080241261",
    "868693080241428",
    "351487541255786",
    "351487541270355",
    "351487541254516",
    "351487541257352",
    "351487541255729",
    "354555939520883",
    "354555939629494",
    "354555939553645",
    "354555939545310",
    "354555939521030",
    "865569082118025",
    "865569082085729",
    "865569085185088",
    "864995070905605",
    "864995070884586",
    "864995070926288",
    "864995070896739",
    "864995070897620",
    "864995070847104",
    "864995070807462",
    "864995070831595",
    "864995070851544",
    "864995070807843",
})

# ---- 4. Calendario de Adviento Oppo ----
OPPO_INICIO = datetime.date(2026, 12, 1)
OPPO_FIN = datetime.date(2026, 12, 31)
OPPO_PDV_META_4 = {"GARA", "MIRA"}
OPPO_PDV_META_5 = {"VILL", "SAMA"}
OPPO_META_DEFECTO = 3

ZONA_COLOMBIA = datetime.timezone(datetime.timedelta(hours=-5))


# ================= UTILIDADES =================
def _norm(valor):
    """Normaliza a string en mayúsculas, sin espacios externos."""
    return str(valor or "").strip().upper()


def _norm_imei(valor):
    """Normaliza IMEI/serial quitando el sufijo .0 que dejan los floats."""
    texto = _norm(valor)
    if texto.endswith(".0"):
        texto = texto[:-2]
    return texto


def _pesos(valor):
    return f"${int(valor or 0):,}".replace(",", ".")


def _en_rango(venta, inicio, fin):
    fecha = venta.get("fecha_venta")
    return isinstance(fecha, datetime.date) and inicio <= fecha <= fin


def _estado_campana(inicio, fin, hoy):
    if hoy < inicio:
        return "no_iniciada"
    if hoy > fin:
        return "finalizada"
    return "en_curso"


def _aviso_estado(estado):
    if estado == "no_iniciada":
        st.info("La campaña aún no ha comenzado.")
        return True
    if estado == "finalizada":
        st.info("La campaña ya finalizó.")
        return True
    return False


def _cabecera_campana(titulo, subtitulo, inicio, fin):
    st.markdown(
        f"""
        <div style="padding:16px; border:1px solid #DA291C; border-radius:10px;
                    background:linear-gradient(135deg,#FFF0EF,#FFFFFF);">
            <div style="font-size:22px; font-weight:bold; color:#DA291C;">{titulo}</div>
            <div style="font-size:15px; color:#DA291C; margin-top:2px;">{subtitulo}</div>
            <div style="font-size:13px; color:#666; margin-top:6px;">
                Del {inicio.day} al {fin.day} de diciembre de {inicio.year}
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def _consultar_ventas(cliente, desde, hasta):
    """Consulta las ventas del rango. Devuelve None si falla la consulta."""
    try:
        respuesta = (
            cliente.table("ventas")
            .select(
                "punto_venta, fecha_venta, created_at, tipo_venta, referencia, imei, "
                "financiera, financiado, valor_credito, nombre_vendedor, cedula_vendedor"
            )
            .gte("fecha_venta", desde.isoformat())
            .lte("fecha_venta", hasta.isoformat())
            .execute()
        )
        ventas = respuesta.data or []
        for venta in ventas:
            fecha = venta.get("fecha_venta")
            if isinstance(fecha, str):
                try:
                    venta["fecha_venta"] = datetime.date.fromisoformat(fecha[:10])
                except ValueError:
                    venta["fecha_venta"] = None
        return ventas
    except Exception:
        return None


def _todos_los_pdv(ventas, pdv_disponibles):
    todos = dict(pdv_disponibles or {})
    for venta in ventas:
        pdv = _norm(venta.get("punto_venta"))
        if pdv:
            todos.setdefault(pdv, pdv)
    return todos


# ================= 1. INCENTIVO NAVIDEÑO =================
def _creditos_navidena(ventas):
    total = 0
    for venta in ventas:
        financiera = _norm(venta.get("financiera")).replace(" ", "")
        if financiera in NAVIDENA_FINANCIERAS:
            total += 1
    return total


def _bono_navidena(creditos):
    if creditos < NAVIDENA_META:
        return 0
    return creditos * NAVIDENA_BONO_UNIDAD


def _render_navidena(ventas, hoy):
    creditos = _creditos_navidena(
        [v for v in ventas if _en_rango(v, NAVIDENA_INICIO, NAVIDENA_FIN)]
    )
    bono = _bono_navidena(creditos)
    estado = _estado_campana(NAVIDENA_INICIO, NAVIDENA_FIN, hoy)

    _cabecera_campana(
        "Incentivo Navideño",
        "Celya · Payjoy · Aló Credit",
        NAVIDENA_INICIO,
        NAVIDENA_FIN,
    )
    if _aviso_estado(estado):
        return

    col_creditos, col_meta, col_bono = st.columns(3)
    col_creditos.metric("Créditos", creditos)
    col_meta.metric("Meta", NAVIDENA_META)
    col_bono.metric("Bono", _pesos(bono))
    st.progress(min(creditos / NAVIDENA_META, 1.0))

    if creditos < NAVIDENA_META:
        faltan = NAVIDENA_META - creditos
        st.caption(
            f"Faltan **{faltan} créditos** para desbloquear el bono de "
            f"{_pesos(NAVIDENA_BONO_UNIDAD)} por crédito."
        )
    else:
        st.success(
            f"Bono desbloqueado: {creditos} créditos × "
            f"{_pesos(NAVIDENA_BONO_UNIDAD)} = **{_pesos(bono)}**."
        )

    st.caption(
        f"El bono es de {_pesos(NAVIDENA_BONO_UNIDAD)} por cada crédito realizado "
        f"con Celya, Payjoy o Aló Credit, a partir de {NAVIDENA_META} créditos "
        f"(incluidos los primeros {NAVIDENA_META})."
    )


# ================= 2. INCENTIVO POSPAGO =================
def _contar_pospagos(ventas):
    return sum(1 for venta in ventas if _norm(venta.get("tipo_venta")) == "POSTPAGO")


def _nivel_pospago(cantidad):
    for nivel in POSPAGO_NIVELES:
        if cantidad >= nivel["cantidad"]:
            return nivel
    return None


def _siguiente_nivel_pospago(cantidad):
    pendientes = [n for n in POSPAGO_NIVELES if cantidad < n["cantidad"]]
    return pendientes[-1] if pendientes else None


def _render_pospago(ventas, hoy):
    cantidad = _contar_pospagos(
        [v for v in ventas if _en_rango(v, POSPAGO_INICIO, POSPAGO_FIN)]
    )
    estado = _estado_campana(POSPAGO_INICIO, POSPAGO_FIN, hoy)
    nivel = _nivel_pospago(cantidad)

    _cabecera_campana(
        "Incentivo Pospago",
        "Tu esfuerzo tiene premio",
        POSPAGO_INICIO,
        POSPAGO_FIN,
    )
    if _aviso_estado(estado):
        return

    col_pospagos, col_premio = st.columns(2)
    col_pospagos.metric("Pospagos", cantidad)
    col_premio.metric("Premio actual", nivel["premio"] if nivel else "Sin premio")
    st.progress(min(cantidad / POSPAGO_NIVELES[0]["cantidad"], 1.0))

    siguiente = _siguiente_nivel_pospago(cantidad)
    if siguiente is not None:
        faltan = siguiente["cantidad"] - cantidad
        st.caption(
            f"Faltan **{faltan} pospagos** para alcanzar "
            f"**{siguiente['premio']}** ({siguiente['cantidad']} pospagos)."
        )
    else:
        st.success("Nivel máximo alcanzado.")

    filas = [
        {
            "Pospagos": n["cantidad"],
            "Premio": n["premio"],
            "Estado": "Alcanzado" if cantidad >= n["cantidad"] else "Pendiente",
        }
        for n in POSPAGO_NIVELES
    ]
    st.dataframe(pd.DataFrame(filas), hide_index=True)

    st.caption(
        "El premio corresponde al nivel más alto alcanzado según el número de "
        "pospagos registrados en la campaña (no acumulativo)."
    )


# ================= 3. BONO ESPECIAL KIT =================
def _es_equipo_de_la_lista(venta):
    return _norm_imei(venta.get("imei")) in SERIALES_BONO


def _clave_asesor(venta):
    cedula = _norm_imei(venta.get("cedula_vendedor"))
    nombre = str(venta.get("nombre_vendedor") or "").strip()
    return cedula or nombre.upper() or "SIN ASESOR", nombre or cedula or "Sin asesor"


def _bono_kit_por_asesor(ventas):
    grupos = {}
    for venta in ventas:
        if not _es_equipo_de_la_lista(venta):
            continue
        clave, nombre = _clave_asesor(venta)
        grupo = grupos.setdefault(
            clave, {"cedula": clave, "nombre": nombre, "equipos": 0}
        )
        grupo["equipos"] += 1
    return grupos


def _render_bono_kit(ventas, hoy):
    ventas_rango = [v for v in ventas if _en_rango(v, BONO_KIT_INICIO, BONO_KIT_FIN)]
    grupos = _bono_kit_por_asesor(ventas_rango)
    estado = _estado_campana(BONO_KIT_INICIO, BONO_KIT_FIN, hoy)

    _cabecera_campana(
        "Bono Especial Kit",
        f"{_pesos(BONO_KIT_VALOR)} por equipo de la lista",
        BONO_KIT_INICIO,
        BONO_KIT_FIN,
    )
    if _aviso_estado(estado):
        return

    total_equipos = sum(g["equipos"] for g in grupos.values())
    col_equipos, col_bono = st.columns(2)
    col_equipos.metric("Equipos de la lista", total_equipos)
    col_bono.metric("Bono total", _pesos(total_equipos * BONO_KIT_VALOR))

    if not grupos:
        st.info("Aún no hay equipos de la lista vendidos en este punto de venta.")
    else:
        filas = [
            {
                "Asesor": g["nombre"],
                "Cédula": g["cedula"],
                "Equipos": g["equipos"],
                "Bono": g["equipos"] * BONO_KIT_VALOR,
            }
            for g in grupos.values()
        ]
        df = pd.DataFrame(filas).sort_values(
            ["Equipos", "Asesor"], ascending=[False, True], ignore_index=True
        )
        st.dataframe(
            df,
            hide_index=True,
            column_config={
                "Bono": st.column_config.NumberColumn("Bono", format="$%.0f"),
            },
        )

    st.caption(
        "Aplica cualquier tipo de venta cuyo IMEI esté en la lista de seriales "
        "en Kit. Los bonos se entregan antes del 24 de diciembre."
    )


# ================= 4. CALENDARIO DE ADVIENTO OPPO =================
def _es_oppo(venta):
    return "OPPO" in _norm(venta.get("referencia"))


def _meta_oppo(pdv):
    if pdv in OPPO_PDV_META_5:
        return 5
    if pdv in OPPO_PDV_META_4:
        return 4
    return OPPO_META_DEFECTO


def _fecha_creacion(venta):
    valor = venta.get("created_at")
    maximo = datetime.datetime.max.replace(tzinfo=datetime.timezone.utc)
    if not valor:
        return maximo
    try:
        fecha = datetime.datetime.fromisoformat(str(valor).replace("Z", "+00:00"))
        if fecha.tzinfo is None:
            fecha = fecha.replace(tzinfo=datetime.timezone.utc)
        return fecha
    except ValueError:
        return maximo


def _hora_local(valor):
    try:
        fecha = datetime.datetime.fromisoformat(str(valor).replace("Z", "+00:00"))
        if fecha.tzinfo is None:
            fecha = fecha.replace(tzinfo=datetime.timezone.utc)
        return fecha.astimezone(ZONA_COLOMBIA).strftime("%H:%M")
    except (ValueError, TypeError):
        return "-"


def _ganadores_oppo_por_dia(ventas):
    """Primer PDV que cumple su meta diaria de Oppo, según created_at."""
    por_dia = {}
    for venta in ventas:
        fecha = venta.get("fecha_venta")
        if isinstance(fecha, datetime.date):
            por_dia.setdefault(fecha, []).append(venta)

    ganadores = {}
    for dia, ventas_dia in sorted(por_dia.items()):
        conteo = {}
        for venta in sorted(ventas_dia, key=_fecha_creacion):
            pdv = _norm(venta.get("punto_venta"))
            if not pdv:
                continue
            conteo[pdv] = conteo.get(pdv, 0) + 1
            if conteo[pdv] == _meta_oppo(pdv):
                ganadores[dia] = {
                    "pdv": pdv,
                    "hora": _hora_local(venta.get("created_at")),
                }
                break
    return ganadores


def _dias_hasta_hoy(inicio, fin, hoy):
    ultimo = min(fin, hoy)
    if ultimo < inicio:
        return []
    dias = []
    dia = inicio
    while dia <= ultimo:
        dias.append(dia)
        dia += datetime.timedelta(days=1)
    return dias


def _render_oppo(ventas, pdv, hoy):
    ventas_oppo = [
        v for v in ventas if _en_rango(v, OPPO_INICIO, OPPO_FIN) and _es_oppo(v)
    ]
    ventas_pdv = [v for v in ventas_oppo if _norm(v.get("punto_venta")) == _norm(pdv)]
    meta = _meta_oppo(_norm(pdv))
    estado = _estado_campana(OPPO_INICIO, OPPO_FIN, hoy)

    _cabecera_campana(
        "Calendario de Adviento Oppo",
        f"Meta diaria: {meta} unidades",
        OPPO_INICIO,
        OPPO_FIN,
    )
    if _aviso_estado(estado):
        return

    unidades_hoy = sum(1 for v in ventas_pdv if v.get("fecha_venta") == hoy)
    col_hoy, col_meta = st.columns(2)
    col_hoy.metric("Oppo hoy", unidades_hoy)
    col_meta.metric("Meta diaria", meta)
    st.progress(min(unidades_hoy / meta, 1.0))

    if unidades_hoy >= meta:
        st.success(
            "Meta diaria cumplida. Escanea el código QR para reclamar el premio "
            "sorpresa JINCASE."
        )
    else:
        st.caption(
            f"Faltan **{meta - unidades_hoy} unidades Oppo** para cumplir la meta de hoy."
        )

    ganadores = _ganadores_oppo_por_dia(ventas_oppo)
    filas = []
    for dia in _dias_hasta_hoy(OPPO_INICIO, OPPO_FIN, hoy):
        unidades = sum(1 for v in ventas_pdv if v.get("fecha_venta") == dia)
        ganador = ganadores.get(dia)
        filas.append(
            {
                "Fecha": dia.strftime("%d/%m"),
                "Oppo": unidades,
                "Meta": meta,
                "Estado": "Cumplida" if unidades >= meta else f"Faltan {meta - unidades}",
                "Ganador del día": (
                    f"{ganador['pdv']} ({ganador['hora']})"
                    if ganador
                    else "-"
                ),
            }
        )
    st.dataframe(pd.DataFrame(filas), hide_index=True)

    st.caption(
        "Se identifica Oppo cuando la Referencia del Equipo contiene 'OPPO'. "
        "El primer PDV que cumpla su meta diaria y escanee el QR gana el premio "
        "sorpresa JINCASE."
    )


# ================= VISTA DEL VENDEDOR =================
def render_meta_volante(cliente, pdv, nombre_pdv):
    """Muestra las 4 metas volantes para el PDV seleccionado.

    Llamada desde app.py tras elegir PDV. Si hoy está fuera de todas las
    campañas, cada pestaña muestra su aviso.
    """
    hoy = datetime.date.today()
    ventas = _consultar_ventas(cliente, FECHA_MIN, FECHA_MAX)

    st.markdown(
        f"""
        <div style="text-align:center; padding:22px; border:2px solid #DA291C;
                    border-radius:12px; background:linear-gradient(135deg,#FFF0EF,#FFFFFF);">
            <div style="font-size:28px; font-weight:bold; color:#DA291C;">
                4 metas volantes de diciembre
            </div>
            <div style="font-size:16px; color:#DA291C; margin-top:4px;">
                ¡Cierra el año con todo!
            </div>
            <div style="font-size:14px; color:#666; margin-top:8px;">
                Punto de venta: {nombre_pdv} ({pdv})
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if ventas is None:
        st.warning("No se pudieron consultar las ventas de las campañas.")
        return

    ventas_pdv = [v for v in ventas if _norm(v.get("punto_venta")) == _norm(pdv)]

    tab_navidena, tab_pospago, tab_bono, tab_oppo = st.tabs(
        [
            "Incentivo Navideño",
            "Incentivo Pospago",
            "Bono Especial Kit",
            "Calendario Oppo",
        ]
    )
    with tab_navidena:
        _render_navidena(ventas_pdv, hoy)
    with tab_pospago:
        _render_pospago(ventas_pdv, hoy)
    with tab_bono:
        _render_bono_kit(ventas_pdv, hoy)
    with tab_oppo:
        _render_oppo(ventas, pdv, hoy)


# ================= VISTA ADMIN: SEGUIMIENTO =================
def _resumen_navidena(ventas, pdv_disponibles, hoy):
    ventas_rango = [v for v in ventas if _en_rango(v, NAVIDENA_INICIO, NAVIDENA_FIN)]
    todos = _todos_los_pdv(ventas, pdv_disponibles)
    conteo = {}
    for venta in ventas_rango:
        pdv = _norm(venta.get("punto_venta"))
        if not pdv:
            continue
        financiera = _norm(venta.get("financiera")).replace(" ", "")
        if financiera in NAVIDENA_FINANCIERAS:
            conteo[pdv] = conteo.get(pdv, 0) + 1

    estado = _estado_campana(NAVIDENA_INICIO, NAVIDENA_FIN, hoy)
    st.caption(
        f"Del {NAVIDENA_INICIO.day} al {NAVIDENA_FIN.day} de diciembre. "
        f"{_pesos(NAVIDENA_BONO_UNIDAD)} por crédito a partir de {NAVIDENA_META}."
    )
    if estado == "no_iniciada":
        st.info("La campaña aún no ha comenzado.")
        return

    filas = []
    total_creditos = 0
    total_bono = 0
    for pdv, nombre in todos.items():
        creditos = conteo.get(pdv, 0)
        bono = _bono_navidena(creditos)
        filas.append(
            {
                "Código": pdv,
                "PDV": nombre,
                "Créditos": creditos,
                "Meta": NAVIDENA_META,
                "Bono": bono,
                "Estado": "Desbloqueado" if creditos >= NAVIDENA_META else "Pendiente",
            }
        )
        total_creditos += creditos
        total_bono += bono

    if not filas:
        st.info("No hay puntos de venta registrados.")
        return

    filas.append(
        {
            "Código": "TOTAL",
            "PDV": "TOTAL",
            "Créditos": total_creditos,
            "Meta": NAVIDENA_META,
            "Bono": total_bono,
            "Estado": "",
        }
    )
    df = pd.DataFrame(filas)
    st.dataframe(
        df,
        hide_index=True,
        column_config={"Bono": st.column_config.NumberColumn("Bono", format="$%.0f")},
    )
    st.caption(f"Créditos acumulados: {total_creditos}. Bono total: {_pesos(total_bono)}.")


def _resumen_pospago(ventas, pdv_disponibles, hoy):
    ventas_rango = [v for v in ventas if _en_rango(v, POSPAGO_INICIO, POSPAGO_FIN)]
    todos = _todos_los_pdv(ventas, pdv_disponibles)
    conteo = {}
    for venta in ventas_rango:
        if _norm(venta.get("tipo_venta")) != "POSTPAGO":
            continue
        pdv = _norm(venta.get("punto_venta"))
        if pdv:
            conteo[pdv] = conteo.get(pdv, 0) + 1

    estado = _estado_campana(POSPAGO_INICIO, POSPAGO_FIN, hoy)
    st.caption(
        f"Del {POSPAGO_INICIO.day} al {POSPAGO_FIN.day} de diciembre. "
        "El premio es el nivel más alto alcanzado (no acumulativo)."
    )
    if estado == "no_iniciada":
        st.info("La campaña aún no ha comenzado.")
        return

    filas = []
    total_pospagos = 0
    for pdv, nombre in todos.items():
        cantidad = conteo.get(pdv, 0)
        nivel = _nivel_pospago(cantidad)
        siguiente = _siguiente_nivel_pospago(cantidad)
        filas.append(
            {
                "Código": pdv,
                "PDV": nombre,
                "Pospagos": cantidad,
                "Premio": nivel["premio"] if nivel else "Sin premio",
                "Siguiente": (
                    f"{siguiente['premio']} ({siguiente['cantidad']})"
                    if siguiente
                    else "Máximo"
                ),
            }
        )
        total_pospagos += cantidad

    if not filas:
        st.info("No hay puntos de venta registrados.")
        return

    filas.append(
        {
            "Código": "TOTAL",
            "PDV": "TOTAL",
            "Pospagos": total_pospagos,
            "Premio": "",
            "Siguiente": "",
        }
    )
    st.dataframe(pd.DataFrame(filas), hide_index=True)
    st.caption(f"Pospagos acumulados: {total_pospagos}.")


def _resumen_bono_kit(ventas, hoy):
    ventas_rango = [v for v in ventas if _en_rango(v, BONO_KIT_INICIO, BONO_KIT_FIN)]
    grupos = _bono_kit_por_asesor(ventas_rango)

    estado = _estado_campana(BONO_KIT_INICIO, BONO_KIT_FIN, hoy)
    st.caption(
        f"Del {BONO_KIT_INICIO.day} al {BONO_KIT_FIN.day} de diciembre. "
        f"{_pesos(BONO_KIT_VALOR)} por equipo cuyo IMEI esté en la lista. "
        "Bonos antes del 24 de diciembre."
    )
    if estado == "no_iniciada":
        st.info("La campaña aún no ha comenzado.")
        return

    if not grupos:
        st.info("Aún no hay equipos de la lista vendidos.")
        return

    filas = [
        {
            "Asesor": g["nombre"],
            "Cédula": g["cedula"],
            "Equipos": g["equipos"],
            "Bono": g["equipos"] * BONO_KIT_VALOR,
        }
        for g in grupos.values()
    ]
    df = pd.DataFrame(filas).sort_values(
        ["Equipos", "Asesor"], ascending=[False, True], ignore_index=True
    )
    total_equipos = int(df["Equipos"].sum())
    total_bono = total_equipos * BONO_KIT_VALOR
    fila_total = {
        "Asesor": "TOTAL",
        "Cédula": "",
        "Equipos": total_equipos,
        "Bono": total_bono,
    }
    df = pd.concat([df, pd.DataFrame([fila_total])], ignore_index=True)

    st.dataframe(
        df,
        hide_index=True,
        column_config={"Bono": st.column_config.NumberColumn("Bono", format="$%.0f")},
    )
    st.caption(
        f"Equipos de la lista: {total_equipos}. Bono total a entregar: {_pesos(total_bono)}."
    )


def _resumen_oppo(ventas, pdv_disponibles, hoy):
    ventas_oppo = [
        v for v in ventas if _en_rango(v, OPPO_INICIO, OPPO_FIN) and _es_oppo(v)
    ]
    todos = _todos_los_pdv(ventas, pdv_disponibles)
    estado = _estado_campana(OPPO_INICIO, OPPO_FIN, hoy)
    st.caption(
        f"Del {OPPO_INICIO.day} al {OPPO_FIN.day} de diciembre. "
        "Meta diaria por PDV; gana el primero que la cumpla y escanee el QR."
    )
    if estado == "no_iniciada":
        st.info("La campaña aún no ha comenzado.")
        return

    if estado == "en_curso":
        conteo_hoy = {}
        for venta in ventas_oppo:
            if venta.get("fecha_venta") != hoy:
                continue
            pdv = _norm(venta.get("punto_venta"))
            if pdv:
                conteo_hoy[pdv] = conteo_hoy.get(pdv, 0) + 1

        filas = []
        for pdv, nombre in todos.items():
            meta = _meta_oppo(pdv)
            unidades = conteo_hoy.get(pdv, 0)
            filas.append(
                {
                    "Código": pdv,
                    "PDV": nombre,
                    "Oppo hoy": unidades,
                    "Meta": meta,
                    "Estado": "Cumplida" if unidades >= meta else f"Faltan {meta - unidades}",
                }
            )
        st.markdown("**Avance de hoy**")
        st.dataframe(pd.DataFrame(filas), hide_index=True)

    ganadores = _ganadores_oppo_por_dia(ventas_oppo)
    if ganadores:
        filas_ganadores = [
            {
                "Fecha": dia.strftime("%d/%m"),
                "PDV ganador": todos.get(datos["pdv"], datos["pdv"]),
                "Hora": datos["hora"],
            }
            for dia, datos in sorted(ganadores.items())
        ]
        st.markdown("**Ganadores por día**")
        st.dataframe(pd.DataFrame(filas_ganadores), hide_index=True)
    else:
        st.info("Aún no hay un PDV ganador de la meta diaria.")


def resumen_meta_volante(cliente, pdv_disponibles):
    """Seguimiento de las 4 campañas para administradores (durante y después)."""
    hoy = datetime.date.today()
    ventas = _consultar_ventas(cliente, FECHA_MIN, FECHA_MAX)

    st.markdown("---")
    st.markdown("### Metas volantes de diciembre — seguimiento")
    st.caption("Cuatro campañas simultáneas: Navideño, Pospago, Bono Kit y Calendario Oppo.")

    if ventas is None:
        st.warning("No se pudieron consultar las ventas de las campañas.")
        return

    tab_navidena, tab_pospago, tab_bono, tab_oppo = st.tabs(
        [
            "Incentivo Navideño",
            "Incentivo Pospago",
            "Bono Especial Kit",
            "Calendario Oppo",
        ]
    )
    with tab_navidena:
        _resumen_navidena(ventas, pdv_disponibles, hoy)
    with tab_pospago:
        _resumen_pospago(ventas, pdv_disponibles, hoy)
    with tab_bono:
        _resumen_bono_kit(ventas, hoy)
    with tab_oppo:
        _resumen_oppo(ventas, pdv_disponibles, hoy)


# ================= VISTA ADMIN: RESULTADOS FINALES =================
def resultados_meta_volante(cliente, pdv_disponibles):
    """Resultados finales de cada campaña, una vez terminada."""
    hoy = datetime.date.today()
    finalizadas = [
        hoy > NAVIDENA_FIN,
        hoy > POSPAGO_FIN,
        hoy > BONO_KIT_FIN,
        hoy > OPPO_FIN,
    ]
    if not any(finalizadas):
        st.markdown("---")
        st.caption(
            "Los resultados finales de cada meta volante se publicarán al cierre "
            "de su campaña."
        )
        return

    ventas = _consultar_ventas(cliente, FECHA_MIN, FECHA_MAX)
    if ventas is None:
        st.warning("No se pudieron consultar las ventas de las campañas.")
        return

    st.markdown("---")
    st.markdown("### Resultados finales de las metas volantes")

    if hoy > NAVIDENA_FIN:
        st.markdown("#### Incentivo Navideño")
        _resumen_navidena(ventas, pdv_disponibles, hoy)
    if hoy > POSPAGO_FIN:
        st.markdown("#### Incentivo Pospago")
        _resumen_pospago(ventas, pdv_disponibles, hoy)
    if hoy > BONO_KIT_FIN:
        st.markdown("#### Bono Especial Kit")
        _resumen_bono_kit(ventas, hoy)
    if hoy > OPPO_FIN:
        st.markdown("#### Calendario de Oppo")
        _resumen_oppo(ventas, pdv_disponibles, hoy)
