"""Genera los datos ficticios de la demostración. No usa información real."""

import csv
import random
from pathlib import Path

random.seed(28)
DESTINO = Path(__file__).parent / "datos_demo"

CADENAS = {"PLAZA ANDINA": 101, "SUPER COSTA": 101, "MAXI HOGAR": 501}
SUPERVISORES = {
    "Lima": [("Supervisor 01", 0.90, 78), ("Supervisor 02", 0.80, 72), ("Supervisor 03", 0.72, 70)],
    "Provincia": [("Supervisor 04", 0.76, 69), ("Supervisor 05", 0.62, 64)],
}
SEMANAS = [f"2026-S{n}" for n in range(40, 48)]


def main():
    DESTINO.mkdir(exist_ok=True)
    contador = dict(CADENAS)
    tiendas = []
    for region, equipo in SUPERVISORES.items():
        for nombre, visita, nota in equipo:
            for _ in range(24):
                cadena = random.choice(list(CADENAS))
                codigo = contador[cadena]
                contador[cadena] += 1
                tiendas.append(
                    (region, cadena, codigo, f"{cadena.title()} {codigo}", nombre, visita, nota)
                )

    with open(DESTINO / "maestra.csv", "w", newline="", encoding="utf-8") as archivo:
        salida = csv.writer(archivo)
        salida.writerow(["region", "cadena", "codigo", "tienda", "supervisor"])
        salida.writerows(t[:5] for t in tiendas)

    with open(DESTINO / "evaluaciones.csv", "w", newline="", encoding="utf-8") as archivo:
        salida = csv.writer(archivo)
        salida.writerow(["semana", "codigo", "cadena", "nota"])
        for i, semana in enumerate(SEMANAS):
            for _, cadena, codigo, _, _, visita, nota in tiendas:
                if random.random() < min(visita - 0.14 + i * 0.03, 0.98):
                    valor = min(max(random.gauss(nota + i * 0.8, 12), 20), 100)
                    salida.writerow([semana, codigo, cadena, f"{valor:.1f}%"])


if __name__ == "__main__":
    main()
