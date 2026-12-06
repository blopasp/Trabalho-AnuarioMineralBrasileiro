import pandas as pd


def converter_float(valor: str) -> float:
    if pd.isna(valor) or valor == '':
        return 0.0
    if isinstance(valor, str):
        valor = valor.replace('.', '').replace(',', '.')
    return float(valor)


