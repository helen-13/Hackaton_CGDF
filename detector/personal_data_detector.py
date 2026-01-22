from dataclasses import dataclass
from typing import List, Dict, Any, Optional
import re

try:
    import spacy
except ImportError:  # pragma: no cover - handled at runtime
    spacy = None


CPF_REGEX = re.compile(
    r"\b(\d{3}\.?\d{3}\.?\d{3}-?\d{2})\b"
)

EMAIL_REGEX = re.compile(
    r"\b[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}\b"
)


@dataclass
class DetectionResult:
    tipo: str
    valor: str
    inicio: int
    fim: int
    metadados: Optional[Dict[str, Any]] = None


class PersonalDataDetector:
    """
    Detector simples de dados pessoais em texto livre:
    - CPF
    - e-mail
    - possíveis nomes de pessoas (via modelo spaCy pt_core_news_md/sm)
    """

    def __init__(
        self,
        use_spacy: bool = True,
        spacy_model: str = "pt_core_news_md",
    ) -> None:
        self.use_spacy = use_spacy and spacy is not None
        self.nlp = None

        if self.use_spacy:
            try:
                self.nlp = spacy.load(spacy_model)
            except Exception:
                # Modelo ainda não baixado ou erro de carga. O README explica como baixar.
                self.nlp = None
                self.use_spacy = False

    # ---------- Regras para CPF ----------
    @staticmethod
    def _apenas_digitos(cpf: str) -> str:
        return re.sub(r"\D", "", cpf)

    @staticmethod
    def _cpf_valido(cpf: str) -> bool:
        cpf = PersonalDataDetector._apenas_digitos(cpf)
        if len(cpf) != 11:
            return False
        if cpf == cpf[0] * 11:
            return False

        # primeiro dígito verificador
        soma = sum(int(d) * peso for d, peso in zip(cpf[:9], range(10, 1, -1)))
        dv1 = (soma * 10) % 11
        if dv1 == 10:
            dv1 = 0

        # segundo dígito verificador
        soma = sum(int(d) * peso for d, peso in zip(cpf[:10], range(11, 1, -1)))
        dv2 = (soma * 10) % 11
        if dv2 == 10:
            dv2 = 0

        return cpf[-2:] == f"{dv1}{dv2}"

    def _detectar_cpf(self, texto: str) -> List[DetectionResult]:
        resultados: List[DetectionResult] = []
        for match in CPF_REGEX.finditer(texto):
            cpf_str = match.group(1)
            valido = self._cpf_valido(cpf_str)
            if not valido:
                continue

            resultados.append(
                DetectionResult(
                    tipo="CPF",
                    valor=cpf_str,
                    inicio=match.start(1),
                    fim=match.end(1),
                    metadados={
                        "normalizado": self._apenas_digitos(cpf_str),
                        "valido": valido,
                    },
                )
            )
        return resultados

    # ---------- Regras para e-mail ----------
    def _detectar_email(self, texto: str) -> List[DetectionResult]:
        resultados: List[DetectionResult] = []
        for match in EMAIL_REGEX.finditer(texto):
            email = match.group(0)
            resultados.append(
                DetectionResult(
                    tipo="EMAIL",
                    valor=email,
                    inicio=match.start(0),
                    fim=match.end(0),
                    metadados=None,
                )
            )
        return resultados

    # ---------- Regras para nomes (spaCy NER) ----------
    def _detectar_nomes(self, texto: str) -> List[DetectionResult]:
        resultados: List[DetectionResult] = []
        if not self.use_spacy or self.nlp is None:
            return resultados

        doc = self.nlp(texto)
        for ent in doc.ents:
            if ent.label_ == "PER" or ent.label_ == "PERSON":
                resultados.append(
                    DetectionResult(
                        tipo="NOME_PESSOA",
                        valor=ent.text,
                        inicio=ent.start_char,
                        fim=ent.end_char,
                        metadados={"modelo": self.nlp.meta.get("name", "")},
                    )
                )
        return resultados

    # ---------- API pública ----------
    def detectar(self, texto: str) -> List[DetectionResult]:
        """
        Retorna uma lista de ocorrências de dados pessoais encontradas no texto.
        """
        resultados: List[DetectionResult] = []
        resultados.extend(self._detectar_cpf(texto))
        resultados.extend(self._detectar_email(texto))
        resultados.extend(self._detectar_nomes(texto))
        return sorted(resultados, key=lambda r: r.inicio)

    def detectar_por_linhas(self, linhas: List[str]) -> List[Dict[str, Any]]:
        """
        Recebe uma lista de textos (por exemplo, cada linha representando um
        pedido de informação) e devolve uma lista de dicionários com índice
        da linha e os dados encontrados.
        """
        saida: List[Dict[str, Any]] = []
        for idx, linha in enumerate(linhas):
            deteccoes = self.detectar(linha)
            saida.append(
                {
                    "indice_linha": idx,
                    "texto": linha,
                    "detecoes": [
                        {
                            "tipo": d.tipo,
                            "valor": d.valor,
                            "inicio": d.inicio,
                            "fim": d.fim,
                            "metadados": d.metadados,
                        }
                        for d in deteccoes
                    ],
                }
            )
        return saida


