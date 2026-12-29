import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).parents[1]))
import procesamiento as pr


@pytest.fixture
def maestra():
    return pd.DataFrame(
        {
            "REGION": ["Lima", "Lima", "Provincia"],
            "CADENA": ["PLAZA ANDINA", "SUPER COSTA", "SUPER COSTA"],
            "CODIGO": ["101", "101", "102"],
            "TIENDA": ["A", "B", "C"],
            "SUPERVISOR": ["S1", "S1", "S2"],
        }
    )


@pytest.fixture
def evaluaciones():
    return pd.DataFrame(
        {
            "semana": ["S1", "S1", "S1"],
            "codigo": ["101", "101", "101"],
            "cadena": ["PLAZA ANDINA", "SUPER COSTA", "SUPER COSTA"],
            "nota": ["85%", "50%", "70%"],
        }
    )


def test_mismo_codigo_en_dos_cadenas_no_se_cruza(maestra, evaluaciones):
    datos = pr.procesar(maestra, evaluaciones).set_index("tienda")
    assert datos.loc["A", "nota"] == 85
    assert datos.loc["B", "nota"] == 70  # la mejor de sus dos notas


def test_tienda_sin_evaluacion_cuenta_como_pendiente(maestra, evaluaciones):
    datos = pr.procesar(maestra, evaluaciones)
    assert datos.set_index("tienda").loc["C", "categoria"] == pr.SIN_VISITA
    kpi = pr.indicadores(datos)
    assert (kpi["tiendas"], kpi["visitadas"], kpi["cobertura"]) == (3, 2, 66.7)


def test_la_region_sale_de_la_maestra(maestra, evaluaciones):
    datos = pr.procesar(maestra, evaluaciones)
    assert datos.set_index("supervisor").loc["S2", "region"] == "Provincia"


@pytest.mark.parametrize(
    "nota, esperado",
    [(0, pr.SIN_VISITA), (None, pr.SIN_VISITA), (0.1, pr.OPORTUNIDAD), (59.9, pr.OPORTUNIDAD),
     (60, pr.DESARROLLO), (79.9, pr.DESARROLLO), (80, pr.PERFECTA)],
)
def test_limites_de_clasificacion(nota, esperado):
    assert pr.clasificar(nota) == esperado


@pytest.mark.parametrize(
    "notas, esperado",
    [(["85%", "1%"], [85, 1]), (["0.85", "1"], [85, 100]), (["85,5", "40"], [85.5, 40]),
     (["0.5%", "0.2%"], [0.5, 0.2])],
)
def test_formatos_de_nota(notas, esperado):
    assert pr.convertir_nota(pd.Series(notas)).tolist() == esperado


def test_avisa_si_falta_una_columna(maestra, evaluaciones):
    with pytest.raises(pr.ArchivoInvalido, match="supervisor"):
        pr.procesar(maestra.drop(columns="SUPERVISOR"), evaluaciones)


def test_lee_csv_con_punto_y_coma_y_latin1(tmp_path):
    ruta = tmp_path / "maestra.csv"
    ruta.write_bytes("codigo;tienda\n1;Ñaña\n".encode("latin-1"))
    assert pr.leer_archivo(ruta).loc[0, "tienda"] == "Ñaña"
