import requests
import pandas as pd
from rapidfuzz import process, fuzz
from unidecode import unidecode

# ===============================
# CONFIGURAÇÕES
# ===============================

INPUT_FILE = "input.csv"
OUTPUT_FILE = "resultado.csv"

SUPABASE_FUNCTION_URL = "https://mynxlubykylncinttggu.functions.supabase.co/ibge-submit"

ACCESS_TOKEN = "SEU_ACCESS_TOKEN_AQUI" # Substitua pelo seu token de acesso real

# ===============================
# NORMALIZAÇÃO
# ===============================

def normalize(text):
    return unidecode(str(text)).lower().strip()


# ===============================
# CARREGAR MUNICÍPIOS IBGE
# ===============================

def carregar_municipios_ibge():

    print("Baixando municípios do IBGE...")

    response = requests.get(
        "https://servicodados.ibge.gov.br/api/v1/localidades/municipios",
        timeout=30
    )

    response.raise_for_status()

    data = response.json()

    municipios = {}

    for m in data:

        try:

            micro = m.get("microrregiao")

            if not micro:
                continue

            uf = micro["mesorregiao"]["UF"]["sigla"]
            regiao = micro["mesorregiao"]["UF"]["regiao"]["nome"]

            nome = m["nome"]

            municipios[nome] = {
                "uf": uf,
                "regiao": regiao,
                "id": m["id"]
            }

        except Exception:
            continue

    print(f"{len(municipios)} municípios carregados.")

    return municipios


# ===============================
# MATCHING DE MUNICÍPIO
# ===============================

def encontrar_municipio(nome_input, municipios_dict):

    nome_input_norm = normalize(nome_input)

    municipios_norm = {
        normalize(nome): nome
        for nome in municipios_dict.keys()
    }

    match = process.extractOne(
        nome_input_norm,
        municipios_norm.keys(),
        scorer=fuzz.WRatio,
        score_cutoff=80
    )

    if match:
        return municipios_norm[match[0]]

    return None


# ===============================
# PROCESSAMENTO
# ===============================

municipios_dict = carregar_municipios_ibge()

print("Lendo input.csv...")

df = pd.read_csv(INPUT_FILE)

resultado = []

for _, row in df.iterrows():

    municipio_input = row["municipio"]
    populacao = int(row["populacao"])

    try:

        municipio_match = encontrar_municipio(
            municipio_input,
            municipios_dict
        )

        if not municipio_match:

            resultado.append([
                municipio_input,
                populacao,
                "",
                "",
                "",
                "",
                "NAO_ENCONTRADO"
            ])

            continue

        dados = municipios_dict[municipio_match]

        resultado.append([
            municipio_input,
            populacao,
            municipio_match,
            dados["uf"],
            dados["regiao"],
            dados["id"],
            "OK"
        ])

    except Exception:

        resultado.append([
            municipio_input,
            populacao,
            "",
            "",
            "",
            "",
            "ERRO_API"
        ])


# ===============================
# GERAR RESULTADO CSV
# ===============================

resultado_df = pd.DataFrame(resultado, columns=[
    "municipio_input",
    "populacao_input",
    "municipio_ibge",
    "uf",
    "regiao",
    "id_ibge",
    "status"
])

resultado_df.to_csv(OUTPUT_FILE, index=False)

print("resultado.csv gerado com sucesso.")


# ===============================
# ESTATÍSTICAS
# ===============================

total_municipios = len(resultado_df)

total_ok = len(
    resultado_df[resultado_df["status"] == "OK"]
)

total_nao_encontrado = len(
    resultado_df[resultado_df["status"] == "NAO_ENCONTRADO"]
)

total_erro_api = len(
    resultado_df[resultado_df["status"] == "ERRO_API"]
)

pop_total_ok = int(
    resultado_df[
        resultado_df["status"] == "OK"
    ]["populacao_input"].sum()
)

ok_df = resultado_df[
    resultado_df["status"] == "OK"
]

medias_por_regiao = (
    ok_df
    .groupby("regiao")["populacao_input"]
    .mean()
    .round(2)
    .to_dict()
)

stats = {
    "stats": {
        "total_municipios": int(total_municipios),
        "total_ok": int(total_ok),
        "total_nao_encontrado": int(total_nao_encontrado),
        "total_erro_api": int(total_erro_api),
        "pop_total_ok": pop_total_ok,
        "medias_por_regiao": medias_por_regiao
    }
}

print("\nEstatísticas calculadas:")
print(stats)


# ===============================
# ENVIAR PARA API
# ===============================

print("\nEnviando resultados para API de correção...")

headers = {
    "Authorization": f"Bearer {ACCESS_TOKEN}",
    "Content-Type": "application/json"
}

try:

    response = requests.post(
        SUPABASE_FUNCTION_URL,
        json=stats,
        headers=headers,
        timeout=30
    )

    response.raise_for_status()

    resposta = response.json()

    print("\n===== RESULTADO DA AVALIAÇÃO =====")

    print("Email:", resposta.get("email"))
    print("Score:", resposta.get("score"))
    print("Feedback:", resposta.get("feedback"))

except Exception as e:

    print("Erro ao enviar resultados:", e)