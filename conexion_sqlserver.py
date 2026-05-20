"""
=============================================================
MÓDULO: CONEXIÓN Y CONSULTAS A POSTGRESQL (SUPABASE)
=============================================================
Este archivo maneja toda la comunicación con la base de datos
PostgreSQL alojada en Supabase.
Incluye:
  - Función de conexión
  - Consulta de vistas
  - Ejecución de procedimiento (función PostgreSQL)
  - Llamada a función escalar
  - Consultas avanzadas (JOIN, GROUP BY)

La base de datos está en Supabase (PostgreSQL en la nube),
por lo que no requiere instalación de drivers adicionales.
=============================================================
"""

import pg8000.dbapi
import pandas as pd
import streamlit as st


# ─────────────────────────────────────────
# DATOS DE CONEXIÓN — SUPABASE POSTGRESQL
# ─────────────────────────────────────────
# Credenciales del proyecto hospitalario leyendo de los Secrets de Streamlit.

POSTGRES_CONFIG = {
    "host":     st.secrets["postgres"]["host"],
    "port":     int(st.secrets["postgres"]["port"]),
    "database": st.secrets["postgres"]["database"],
    "user":     st.secrets["postgres"]["user"],
    "password": st.secrets["postgres"]["password"],
}


# ─────────────────────────────────────────
# FUNCIÓN: CONECTAR A POSTGRESQL
# ─────────────────────────────────────────
def conectar_sqlserver():
    """
    Crea y devuelve una conexión a PostgreSQL en Supabase usando pg8000.
    Devuelve el objeto de conexión si tiene éxito, o None si falla.
    """
    try:
        conexion = pg8000.dbapi.connect(
            host=POSTGRES_CONFIG["host"],
            port=POSTGRES_CONFIG["port"],
            database=POSTGRES_CONFIG["database"],
            user=POSTGRES_CONFIG["user"],
            password=POSTGRES_CONFIG["password"],
            ssl_context=True, # Esto equivale a sslmode="require"
            timeout=10        # Esto equivale a connect_timeout=10
        )
        return conexion
    except Exception as e:
        st.error(f"Error de conexión a PostgreSQL (Supabase): {e}")
        return None


# ─────────────────────────────────────────
# CONSULTAR VISTAS
# ─────────────────────────────────────────
def consultar_vista_citas():
    conn = conectar_sqlserver()
    if conn is None: return None
    try:
        df = pd.read_sql("SELECT * FROM vw_citas_detalle;", conn)
        return df
    except Exception as e:
        st.error(f"Error al consultar vista de citas: {e}")
        return None
    finally:
        conn.close()

def consultar_vista_medicos():
    conn = conectar_sqlserver()
    if conn is None: return None
    try:
        df = pd.read_sql("SELECT * FROM vw_medicos_especialidad_sede;", conn)
        return df
    except Exception as e:
        st.error(f"Error al consultar vista de médicos: {e}")
        return None
    finally:
        conn.close()

def consultar_vista_pacientes_habitaciones():
    conn = conectar_sqlserver()
    if conn is None: return None
    try:
        df = pd.read_sql("SELECT * FROM vw_pacientes_habitaciones;", conn)
        return df
    except Exception as e:
        st.error(f"Error al consultar vista de habitaciones: {e}")
        return None
    finally:
        conn.close()


# ─────────────────────────────────────────
# EJECUTAR PROCEDIMIENTO ALMACENADO (Función Tabla)
# ─────────────────────────────────────────
def ejecutar_procedimiento_citas_por_medico(id_medico: int):
    conn = conectar_sqlserver()
    if conn is None: return None
    try:
        sql = f"SELECT * FROM sp_citas_por_medico({id_medico});"
        df = pd.read_sql(sql, conn)
        return df
    except Exception as e:
        st.error(f"Error al ejecutar sp_citas_por_medico: {e}")
        return None
    finally:
        conn.close()


# ─────────────────────────────────────────
# EJECUTAR FUNCIÓN ESCALAR
# ─────────────────────────────────────────
def ejecutar_funcion_total_citas_paciente(id_paciente: int):
    conn = conectar_sqlserver()
    if conn is None: return None
    try:
        cursor = conn.cursor()
        sql = f"SELECT fn_total_citas_paciente({id_paciente});"
        cursor.execute(sql)
        resultado = cursor.fetchone()
        cursor.close()
        if resultado:
            return resultado[0]
        return 0
    except Exception as e:
        st.error(f"Error al ejecutar fn_total_citas_paciente: {e}")
        return None
    finally:
        conn.close()


# ─────────────────────────────────────────
# CONSULTAS AVANZADAS (DASHBOARD)
# ─────────────────────────────────────────
def consultar_join_avanzado(nombre_consulta: str):
    conn = conectar_sqlserver()
    if conn is None: return None

    consultas = {
        # GROUP BY: Citas agrupadas por su estado
        "Citas por estado (GROUP BY)": """
            SELECT 
                estado   AS "Estado de la Cita", 
                COUNT(*) AS "Total Citas"
            FROM cita
            GROUP BY estado;
        """,

        # JOIN MÚLTIPLE: Pacientes, su historial y tratamiento
        "Pacientes con su historial y tratamiento (JOIN múltiple)": """
            SELECT
                p.nombre || ' ' || p.apellido  AS "Paciente",
                hm.diagnostico                 AS "Diagnóstico",
                t.nombre                       AS "Tratamiento",
                hm.fecha                       AS "Fecha"
            FROM historial_medico hm
            JOIN paciente    p ON p.id_paciente    = hm.id_paciente
            JOIN tratamiento t ON t.id_tratamiento = hm.id_tratamiento
            ORDER BY hm.fecha
        """,

        # GROUP BY + JOIN: médicos y cuántas citas atendieron
        "Médicos y cantidad de citas atendidas (GROUP BY + JOIN)": """
            SELECT
                m.nombre                  AS "Médico",
                e.nombre                  AS "Especialidad",
                COUNT(c.id_cita)          AS "Citas Atendidas"
            FROM medico m
            JOIN especialidad e ON e.id_especialidad = m.id_especialidad
            LEFT JOIN cita    c ON c.id_medico = m.id_medico
                               AND c.estado = 'Atendida'
            GROUP BY m.nombre, e.nombre
            ORDER BY "Citas Atendidas" DESC
        """,
    }

    try:
        sql = consultas.get(nombre_consulta, "SELECT 1")
        df = pd.read_sql(sql, conn)
        return df
    except Exception as e:
        st.error(f"Error al ejecutar la consulta avanzada: {e}")
        return None
    finally:
        conn.close()
