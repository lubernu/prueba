import datetime
import pandas as pd
import streamlit as st

# ================= CONFIGURACIÓN DE LA CAMPAÑA (Meta Volante) =================
# Este archivo es un módulo independiente de corta duración: al terminar la
# campaña se elimina (detengase con app.py). La configuración está hardcodeada
# aquí para que borrar el archivo elimine todo el tracking.
#
# Campaña vigente: puntos acumulados por punto de venta, del 4 al 11 de
# diciembre de 2026. El premio es el del nivel más alto alcanzado (no acumulativo).

NOMBRE_CAMPANA = "¡Temporada de recompensas!"
SUBTITULO_CAMPANA = "¡Demuestra tu talento y supera tus límites!"
FECHA_INICIO = datetime.date(2026, 12, 4)
FECHA_FIN = datetime.date(2026, 12, 11)
MES_CAMPANA = "Diciembre"

REGLA_CIERRE = (
    "El premio corresponde al nivel más alto alcanzado según los puntos acumulados "
    "(no acumulativo)."
)

# Escala de premios por puntos (de mayor a menor). El premio puede ser un monto
# en pesos (int) o el nombre de un producto (str).
NIVELES = [
    {"puntos": 90, "premio": 1000000},
    {"puntos": 80, "premio": 800000},
    {"puntos": 70, "premio": 500000},
    {"puntos": 60, "premio": 400000},
    {"puntos": 50, "premio": 300000},
    {"puntos": 40, "premio": 200000},
    {"puntos": 30, "premio": 100000},
]

# Reglas de puntos por tipo de venta.
PUNTOS_IPHONE = 8
PUNTOS_EQUIPO_BAJO = 1
PUNTOS_EQUIPO_ALTO = 2
UMBRAL_EQUIPO_ALTO = 1500000

PUNTOS_DTH = 1
PUNTOS_POSPAGO = 2
PUNTOS_ACCESO = 3
PUNTOS_CLARO_UP = 2

# Referencia exacta con la que se debe registrar el iPhone para que sume puntos.
REFERENCIA_IPHONE = "iPhone 16 E"

# Tipos de venta que corresponden a equipos (se puntúan por valor).
TIPOS_EQUIPO = [
    "Kit Contado",
    "Kit a Cuotas",
    "Reposicion a Cuotas",
    "Reposicion cargo a la factura",
    "Reposicion pago Inmediato",
    "Tecnologia",
]

# Desglose de puntos para mostrar en pantalla (clave -> etiqueta).
DESGLOSE_COLUMNAS = {
    "iphone": "iPhone 16 E",
    "equipos_1pt": "Eq. 1 pto",
    "equipos_2pt": "Eq. 2 ptos",
    "dth": "DTH",
    "pospagos": "Pospagos",
    "accesos": "Accesos",
    "claro_up": "Claro Up",
}


def _normalizar_referencia(referencia):
    """Normaliza la referencia para comparar sin espacios ni mayúsculas."""
    return "".join(str(referencia or "").split()).upper()


def consultar_ventas_pdv(cliente, pdv):
    """Consulta todas las ventas del PDV dentro del rango de la campaña.

    Si viene fuera de rango o sin conexión, devuelve lista vacía.
    """
    try:
        respuesta = (
            cliente.table("ventas")
            .select(
                "punto_venta, fecha_venta, tipo_venta, "
                "valor_equipo_claro, acceso, referencia, claro_up"
            )
            .eq("punto_venta", pdv)
            .gte("fecha_venta", FECHA_INICIO.isoformat())
            .lte("fecha_venta", FECHA_FIN.isoformat())
            .execute()
        )
        ventas = respuesta.data or []
        # Normalizar fechas a datetime.date (vienen como string ISO)
        for v in ventas:
            try:
                fv = v.get("fecha_venta")
                if isinstance(fv, str):
                    v["fecha_venta"] = datetime.date.fromisoformat(fv[:10])
            except (ValueError, TypeError):
                v["fecha_venta"] = None
        return ventas
    except Exception:
        return []


def calcular_puntos(ventas):
    """Calcula los puntos de la campaña para un conjunto de ventas.

    Reglas:
      - iPhone 16 E (Referencia del Equipo): 8 puntos.
      - Equipos con valor < $1.500.000: 1 punto.
      - Equipos con valor >= $1.500.000: 2 puntos.
      - DTH (Hogar sin acceso): 1 punto.
      - Pospagos: 2 puntos.
      - Accesos (Hogar con acceso == 'SI'): 3 puntos.
      - Claro Up: 2 puntos.

    El iPhone se identifica por la casilla "Referencia del Equipo" y, cuando
    aplica, reemplaza los puntos de equipo (no se suman ambos).

    Devuelve dict con el desglose y el total en la clave ``puntos``.
    """
    referencia_iphone = _normalizar_referencia(REFERENCIA_IPHONE)
    desglose = {clave: 0 for clave in DESGLOSE_COLUMNAS}
    for venta in ventas:
        tv = venta.get("tipo_venta")
        es_iphone = _normalizar_referencia(venta.get("referencia")) == referencia_iphone

        if es_iphone:
            desglose["iphone"] += 1
        elif tv == "Postpago":
            desglose["pospagos"] += 1
        elif tv == "Hogar":
            if str(venta.get("acceso") or "").strip().upper() == "SI":
                desglose["accesos"] += 1
            else:
                desglose["dth"] += 1
        elif tv in TIPOS_EQUIPO:
            try:
                valor = float(venta.get("valor_equipo_claro") or 0)
            except (TypeError, ValueError):
                valor = 0
            if valor >= UMBRAL_EQUIPO_ALTO:
                desglose["equipos_2pt"] += 1
            elif valor > 0:
                desglose["equipos_1pt"] += 1

        if venta.get("claro_up") is True or str(venta.get("claro_up")).lower() == "true":
            desglose["claro_up"] += 1

    desglose["puntos"] = (
        desglose["iphone"] * PUNTOS_IPHONE
        + desglose["equipos_1pt"] * PUNTOS_EQUIPO_BAJO
        + desglose["equipos_2pt"] * PUNTOS_EQUIPO_ALTO
        + desglose["dth"] * PUNTOS_DTH
        + desglose["pospagos"] * PUNTOS_POSPAGO
        + desglose["accesos"] * PUNTOS_ACCESO
        + desglose["claro_up"] * PUNTOS_CLARO_UP
    )
    return desglose


def nivel_alcanzado(puntos):
    """Devuelve el nivel de premio más alto alcanzado (o None)."""
    for nivel in NIVELES:
        if puntos >= nivel["puntos"]:
            return nivel
    return None


def siguiente_nivel(puntos):
    """Devuelve el siguiente nivel por alcanzar (o None si ya es el máximo)."""
    pendientes = [n for n in NIVELES if puntos < n["puntos"]]
    return pendientes[-1] if pendientes else None


def formatear_premio(premio):
    """Formatea un premio: monto en pesos o nombre de producto."""
    if isinstance(premio, (int, float)):
        return f"${int(premio):,}".replace(",", ".")
    return str(premio)


def _encabezado(titulo, subtitulo):
    st.markdown(
        f"""
        <div style="text-align:center; padding:24px; border:2px solid #DA291C;
                    border-radius:12px; background:linear-gradient(135deg,#FFF0EF,#FFFFFF);">
            <div style="font-size:30px; font-weight:bold; color:#DA291C;">
                🏆 {titulo}
            </div>
            <div style="font-size:18px; color:#DA291C; margin-top:4px;">
                {subtitulo}
            </div>
            <div style="font-size:15px; color:#666; margin-top:10px;">
                Del {FECHA_INICIO.day} al {FECHA_FIN.day} de {MES_CAMPANA}
            </div>
            <div style="font-size:13px; color:#888; margin-top:4px; font-style:italic;">
                {REGLA_CIERRE}
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def _tabla_niveles(puntos):
    """Tabla con la escala de premios y el estado de cada nivel."""
    filas = []
    for nivel in NIVELES:
        cumplido = puntos >= nivel["puntos"]
        filas.append({
            "Puntos": nivel["puntos"],
            "Premio": formatear_premio(nivel["premio"]),
            "Estado": "✓ Alcanzado" if cumplido else "Pendiente",
        })
    st.dataframe(
        pd.DataFrame(filas),
        use_container_width=True,
        hide_index=True,
        column_config={
            "Puntos": st.column_config.NumberColumn("Puntos"),
            "Premio": st.column_config.TextColumn("Premio"),
            "Estado": st.column_config.TextColumn("Estado"),
        },
    )


def render_meta_volante(cliente, pdv, nombre_pdv):
    """Muestra el tracking de la Meta Volante para el PDV seleccionado.

    Llamada desde app.py tras elegir PDV (pantalla intermedia). Si hoy está
    fuera del rango de la campaña, muestra un aviso y no renderiza.
    """
    hoy = datetime.date.today()

    st.markdown("<div style='height: 30px;'></div>", unsafe_allow_html=True)
    _encabezado(NOMBRE_CAMPANA, SUBTITULO_CAMPANA)

    if hoy < FECHA_INICIO or hoy > FECHA_FIN:
        st.info("📅 La campaña Meta Volante no está activa en esta fecha.")
        return

    st.markdown(
        f"""
        <div class="nombre-vendedor" style="margin-top:18px;">
            📍 Punto de Venta: {nombre_pdv} ({pdv})
        </div>
        """,
        unsafe_allow_html=True,
    )

    ventas_pdv = consultar_ventas_pdv(cliente, pdv)
    desglose = calcular_puntos(ventas_pdv)
    puntos = desglose["puntos"]

    st.markdown("---")

    col_puntos, col_premio = st.columns([1, 1])
    with col_puntos:
        st.metric("PUNTOS ACUMULADOS", f"{puntos}")
    with col_premio:
        nivel = nivel_alcanzado(puntos)
        if nivel is not None:
            st.metric("PREMIO ACTUAL", formatear_premio(nivel["premio"]))
        else:
            minimo = NIVELES[-1]["puntos"]
            st.metric("PREMIO ACTUAL", "Sin premio", help=f"Necesitas al menos {minimo} puntos")

    progreso = min(puntos / NIVELES[0]["puntos"], 1.0)
    st.progress(progreso)

    cercano = siguiente_nivel(puntos)
    if cercano is not None:
        faltan = cercano["puntos"] - puntos
        st.caption(
            f"Faltan **{faltan} puntos** para alcanzar "
            f"**{formatear_premio(cercano['premio'])}** ({cercano['puntos']} puntos)."
        )
    else:
        st.success("🏁 ¡Nivel máximo alcanzado!")

    st.markdown("### 🎯 Puntos por tipo de venta")
    st.markdown(
        f"""
        - iPhone 16 E: **{PUNTOS_IPHONE} puntos**
        - Equipos menores a $1.500.000: **{PUNTOS_EQUIPO_BAJO} punto**
        - Equipos superiores a $1.500.000: **{PUNTOS_EQUIPO_ALTO} puntos**
        - DTH: **{PUNTOS_DTH} punto**
        - Pospagos: **{PUNTOS_POSPAGO} puntos**
        - Accesos: **{PUNTOS_ACCESO} puntos**
        - Claro Up: **{PUNTOS_CLARO_UP} puntos**
        """
    )
    st.warning(
        f"📌 Las ventas de iPhone deben registrarse con la **Referencia del Equipo** "
        f"exactamente como **{REFERENCIA_IPHONE}** para sumar {PUNTOS_IPHONE} puntos."
    )

    resumen = pd.DataFrame([{
        DESGLOSE_COLUMNAS[clave]: desglose[clave]
        for clave in DESGLOSE_COLUMNAS
    }])
    st.dataframe(resumen, use_container_width=True, hide_index=True)

    st.markdown("### 🏆 Escala de premios")
    _tabla_niveles(puntos)

    st.markdown("---")
    st.caption(f"Ventas registradas en el PDV durante la campaña: **{len(ventas_pdv)}**")


def resumen_meta_volante(cliente, pdv_disponibles):
    """Muestra cómo va la campaña: puntos por PDV y por producto (solo admin).

    Funciona durante y después de la campaña. Incluye una fila de totales y
    descarga en CSV.
    """
    hoy = datetime.date.today()

    st.markdown("---")
    st.markdown("### 🏁 Meta Volante — Puntos por PDV y Producto")
    st.caption(
        f"Campaña del {FECHA_INICIO.day} al {FECHA_FIN.day} de {MES_CAMPANA} "
        f"{FECHA_INICIO.year}. {REGLA_CIERRE}"
    )

    if hoy < FECHA_INICIO:
        st.info("📅 La campaña aún no ha comenzado.")
        return
    if hoy <= FECHA_FIN:
        st.info("🟢 Campaña en curso.")
    else:
        st.info("⚫ Campaña finalizada.")

    try:
        respuesta = (
            cliente.table("ventas")
            .select("punto_venta, fecha_venta, tipo_venta, valor_equipo_claro, acceso, referencia, claro_up")
            .gte("fecha_venta", FECHA_INICIO.isoformat())
            .lte("fecha_venta", FECHA_FIN.isoformat())
            .execute()
        )
    except Exception as e:
        st.warning(f"No se pudieron consultar las ventas de la campaña: {e}")
        return

    ventas_totales = respuesta.data or []

    ventas_por_pdv = {}
    for v in ventas_totales:
        pdv = v.get("punto_venta")
        if not pdv:
            continue
        ventas_por_pdv.setdefault(pdv, []).append(v)

    todos_los_pdv = dict(pdv_disponibles)
    for pdv in ventas_por_pdv:
        todos_los_pdv.setdefault(pdv, pdv)

    minimo = NIVELES[-1]["puntos"]

    filas = []
    totales = {clave: 0 for clave in DESGLOSE_COLUMNAS}
    total_puntos = 0
    total_ventas = 0
    pdv_participantes = 0
    for pdv, nombre in todos_los_pdv.items():
        ventas_pdv = ventas_por_pdv.get(pdv, [])
        desglose = calcular_puntos(ventas_pdv)
        nivel = nivel_alcanzado(desglose["puntos"])
        fila = {"Código": pdv, "PDV": nombre}
        for clave, etiqueta in DESGLOSE_COLUMNAS.items():
            fila[etiqueta] = desglose[clave]
            totales[clave] += desglose[clave]
        fila["Ventas"] = len(ventas_pdv)
        fila["Puntos"] = desglose["puntos"]
        fila["Premio"] = formatear_premio(nivel["premio"]) if nivel else "Sin premio"
        total_puntos += desglose["puntos"]
        total_ventas += len(ventas_pdv)
        if desglose["puntos"] > 0:
            pdv_participantes += 1
        filas.append(fila)

    if not filas:
        st.info("No hay puntos de venta registrados.")
        return

    df_res = pd.DataFrame(filas)
    df_res = df_res.sort_values(["Puntos", "Ventas"], ascending=False, ignore_index=True)

    fila_total = {"Código": "TOTAL", "PDV": "TOTAL"}
    for clave, etiqueta in DESGLOSE_COLUMNAS.items():
        fila_total[etiqueta] = totales[clave]
    fila_total["Ventas"] = total_ventas
    fila_total["Puntos"] = total_puntos
    fila_total["Premio"] = ""

    df_res = pd.concat([df_res, pd.DataFrame([fila_total])], ignore_index=True)

    cols_puntos, cols_premio, cols_pdv = st.columns(3)
    with cols_puntos:
        st.metric("Puntos acumulados", f"{total_puntos}")
    with cols_premio:
        st.metric("PDV con puntos", f"{pdv_participantes}")
    with cols_pdv:
        st.metric("Mínimo para premio", f"{minimo} puntos")

    def resaltar(fila):
        if fila["PDV"] == "TOTAL":
            return ["background-color: #F5F5F5; font-weight: bold;" for _ in fila]
        if fila["Puntos"] >= minimo:
            return ["background-color: #E8F5E9;" for _ in fila]
        return ["" for _ in fila]

    st.dataframe(
        df_res.style.apply(resaltar, axis=1),
        use_container_width=True,
        hide_index=True,
    )

    csv_resumen = df_res.to_csv(index=False).encode("utf-8")
    st.download_button(
        label="📥 Exportar resumen Meta Volante (CSV)",
        data=csv_resumen,
        file_name=f"meta_volante_{FECHA_INICIO.isoformat()}_{FECHA_FIN.isoformat()}.csv",
        mime="text/csv",
    )

    st.caption(
        "Puntos: iPhone 16 E = 8 · equipo < $1.500.000 = 1 · equipo ≥ $1.500.000 = 2 · "
        "DTH = 1 · Pospago = 2 · Acceso = 3 · Claro Up = 2. "
        f"Se resaltan los PDV con al menos {minimo} puntos."
    )


def resultados_meta_volante(cliente, pdv_disponibles):
    """Muestra los resultados finales de la campaña para los administradores.

    Tabla con TODOS los puntos de venta (los que no registraron ventas en la
    campaña aparecen con 0 puntos) y bloque de ganadores. Solo se muestra cuando
    la campaña ya terminó (hoy > FECHA_FIN).
    """
    hoy = datetime.date.today()

    if hoy <= FECHA_FIN:
        st.info("📅 La campaña aún no ha terminado. Los resultados finales se publicarán al cierre.")
        return

    st.markdown("---")
    st.markdown("<div style='height: 10px;'></div>", unsafe_allow_html=True)
    st.markdown(
        f"""
        <div style="text-align:center; padding:20px; border:2px solid #DA291C;
                    border-radius:12px; background:linear-gradient(135deg,#FFF0EF,#FFFFFF);">
            <div style="font-size:26px; font-weight:bold; color:#DA291C;">
                🏆 Resultados Meta Volante
            </div>
            <div style="font-size:15px; color:#666; margin-top:8px;">
                Campaña del {FECHA_INICIO.day} al {FECHA_FIN.day} de {MES_CAMPANA} {FECHA_INICIO.year} — cierre de resultados
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    respuesta = cliente.table("ventas").select(
        "punto_venta, fecha_venta, tipo_venta, valor_equipo_claro, acceso, referencia, claro_up"
    ).gte("fecha_venta", FECHA_INICIO.isoformat()).lte("fecha_venta", FECHA_FIN.isoformat()).execute()
    ventas_totales = respuesta.data or []

    ventas_por_pdv = {}
    for v in ventas_totales:
        pdv = v.get("punto_venta")
        if not pdv:
            continue
        ventas_por_pdv.setdefault(pdv, []).append(v)

    # Asegurar que aparezcan todos los PDV registrados, aunque no vendan.
    for pdv in pdv_disponibles:
        ventas_por_pdv.setdefault(pdv, [])

    minimo = NIVELES[-1]["puntos"]

    filas = []
    for pdv, ventas_pdv in ventas_por_pdv.items():
        desglose = calcular_puntos(ventas_pdv)
        puntos = desglose["puntos"]
        nivel = nivel_alcanzado(puntos)
        fila = {
            "Código": pdv,
            "PDV": pdv_disponibles.get(pdv, pdv),
            "Ventas": len(ventas_pdv),
        }
        for clave, etiqueta in DESGLOSE_COLUMNAS.items():
            fila[etiqueta] = desglose[clave]
        fila["Puntos"] = puntos
        fila["Premio"] = formatear_premio(nivel["premio"]) if nivel else "Sin premio"
        fila["Ganador"] = "Sí" if nivel else "No"
        filas.append(fila)

    if not filas:
        st.info("No hay puntos de venta ni ventas registradas para esta campaña.")
        return

    df_res = pd.DataFrame(filas)
    df_res = df_res.sort_values(["Puntos", "Ventas"], ascending=False, ignore_index=True)

    # ===== Bloque de ganadores =====
    ganadores = df_res[df_res["Puntos"] >= minimo] if not df_res.empty else df_res
    st.markdown("### 🎖️ Ganadores")
    if ganadores.empty:
        st.info(f"Ningún punto de venta alcanzó el mínimo de {minimo} puntos.")
    else:
        cols = st.columns(min(len(ganadores), 3))
        for col, (_, fila) in zip(cols, ganadores.head(3).iterrows()):
            with col:
                st.metric(
                    label=f"🏆 {fila['PDV']}",
                    value=f"{int(fila['Puntos'])} puntos",
                    delta=fila["Premio"],
                    help=f"Código: {fila['Código']}",
                )

    # ===== Tabla resumen general (todos los PDV) =====
    st.markdown("### 📊 Resumen por Punto de Venta")

    def resaltar_ganador(fila):
        return ["background-color: #E8F5E9; font-weight: bold;" if fila["Ganador"] == "Sí" else "" for _ in fila]

    df_estilo = df_res.style.apply(resaltar_ganador, axis=1)
    st.dataframe(df_estilo, use_container_width=True, hide_index=True)

    st.caption(
        f"🏁 Se resaltan en verde los PDV que alcanzaron al menos {minimo} puntos. "
        "El premio corresponde al nivel más alto alcanzado (no acumulativo). "
        "Los PDV sin registro en la campaña aparecen con 0 puntos."
    )
