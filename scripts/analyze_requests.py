import argparse
import json
from pathlib import Path

from detector import PersonalDataDetector


def ler_linhas_arquivo(caminho: Path) -> list[str]:
    with caminho.open("r", encoding="utf-8") as f:
        return [linha.rstrip("\n") for linha in f]


def main() -> None:
    parser = argparse.ArgumentParser(
        description=(
            "Analisa pedidos de informação em texto (um por linha) e "
            "identifica dados pessoais como CPF, e-mail e possíveis nomes."
        )
    )
    parser.add_argument(
        "--input",
        "-i",
        required=True,
        help="Caminho para um arquivo .txt contendo um pedido por linha.",
    )
    parser.add_argument(
        "--output",
        "-o",
        required=False,
        help=(
            "Caminho opcional para salvar o resultado em JSON. "
            "Se não informado, o resultado será impresso na tela."
        ),
    )
    parser.add_argument(
        "--no-spacy",
        action="store_true",
        help="Desabilita a detecção de nomes via spaCy (apenas CPF e e-mail).",
    )

    args = parser.parse_args()
    caminho_input = Path(args.input)

    if not caminho_input.exists():
        raise SystemExit(f"Arquivo de entrada não encontrado: {caminho_input}")

    linhas = ler_linhas_arquivo(caminho_input)

    detector = PersonalDataDetector(use_spacy=not args.no_spacy)
    resultados = detector.detectar_por_linhas(linhas)

    if args.output:
        caminho_output = Path(args.output)
        with caminho_output.open("w", encoding="utf-8") as f:
            json.dump(resultados, f, ensure_ascii=False, indent=2)
    else:
        print(json.dumps(resultados, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()


